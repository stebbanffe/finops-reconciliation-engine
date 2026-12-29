"""Motor de conciliación financiera y detección de anomalías operativas."""

from dataclasses import dataclass
import numpy as np
import pandas as pd


@dataclass
class ReconciliationResult:
    matched_exact: pd.DataFrame
    matched_tolerance: pd.DataFrame
    unmatched_bank: pd.DataFrame
    unmatched_erp: pd.DataFrame
    anomalies: pd.DataFrame
    kpis: dict


def run_reconciliation(
    erp_df: pd.DataFrame,
    bank_df: pd.DataFrame,
    amount_tolerance: float = 15.0,
    max_days_lag: int = 3,
) -> ReconciliationResult:
    """Ejecuta conciliación en dos niveles (exacta y por tolerancia) y audita anomalías."""
    erp = erp_df.copy()
    bank = bank_df.copy()

    erp["fecha_contable"] = pd.to_datetime(erp["fecha_contable"])
    bank["fecha_valor"] = pd.to_datetime(bank["fecha_valor"])

    bank["es_duplicado"] = bank.duplicated(subset=["referencia", "monto_banco"], keep="first")
    duplicates = bank[bank["es_duplicado"]].copy()
    duplicates["tipo_alerta"] = "Posible cargo duplicado en banco"

    bank_valid = bank[~bank["es_duplicado"]].copy()

    merged = pd.merge(
        erp,
        bank_valid,
        on="referencia",
        how="outer",
        suffixes=("_erp", "_banco"),
        indicator=True,
    )

    both = merged[merged["_merge"] == "both"].copy()
    both["diff_monto"] = np.round(both["monto_pen"] - both["monto_banco"], 2)
    both["dias_desfase"] = (both["fecha_valor"] - both["fecha_contable"]).dt.days

    exact_mask = (both["diff_monto"].abs() < 0.01) & (
        both["dias_desfase"].abs() <= max_days_lag
    )
    matched_exact = both[exact_mask].copy()
    matched_exact["estado"] = "Conciliado Exacto"

    tolerance_mask = (
        (~exact_mask)
        & (both["diff_monto"].abs() <= amount_tolerance)
        & (both["dias_desfase"].abs() <= max_days_lag)
    )
    matched_tolerance = both[tolerance_mask].copy()
    matched_tolerance["estado"] = "Conciliado con Tolerancia (Comisión/Desfase)"

    other_both = both[~(exact_mask | tolerance_mask)].copy()

    erp_merged_cols = ["id_erp", "fecha_contable", "referencia", "contraparte_erp", "monto_pen"]
    bank_merged_cols = ["id_banco", "fecha_valor", "referencia", "contraparte_banco", "monto_banco"]

    unmatched_erp = pd.concat(
        [
            merged[merged["_merge"] == "left_only"][erp_merged_cols],
            other_both[erp_merged_cols],
        ],
        ignore_index=True,
    ).rename(columns={"contraparte_erp": "contraparte"})

    unmatched_bank = pd.concat(
        [
            merged[merged["_merge"] == "right_only"][bank_merged_cols],
            other_both[bank_merged_cols],
        ],
        ignore_index=True,
    ).rename(columns={"contraparte_banco": "contraparte"})

    anomalies_list = [duplicates[["id_banco", "fecha_valor", "referencia", "monto_banco", "tipo_alerta"]]]
    if not unmatched_bank.empty and unmatched_bank["monto_banco"].std() > 0:
        z_scores = (
            unmatched_bank["monto_banco"] - unmatched_bank["monto_banco"].mean()
        ) / unmatched_bank["monto_banco"].std()
        outliers = unmatched_bank[z_scores.abs() > 2.5].copy()
        if not outliers.empty:
            outliers["tipo_alerta"] = "Monto atípico no conciliado (Z-score > 2.5)"
            anomalies_list.append(
                outliers[["id_banco", "fecha_valor", "referencia", "monto_banco", "tipo_alerta"]]
            )

    anomalies = pd.concat(anomalies_list, ignore_index=True)

    total_erp_amount = float(erp["monto_pen"].sum())
    conciliated_amount = float(
        matched_exact["monto_pen"].sum() + matched_tolerance["monto_pen"].sum()
    )

    kpis = {
        "total_operaciones_erp": int(len(erp)),
        "total_operaciones_banco": int(len(bank)),
        "conciliadas_exactas": int(len(matched_exact)),
        "conciliadas_tolerancia": int(len(matched_tolerance)),
        "pendientes_erp": int(len(unmatched_erp)),
        "pendientes_banco": int(len(unmatched_bank)),
        "alertas_anomalia": int(len(anomalies)),
        "monto_total_erp_pen": round(total_erp_amount, 2),
        "monto_conciliado_pen": round(conciliated_amount, 2),
        "tasa_conciliacion_pct": round((conciliated_amount / total_erp_amount) * 100, 2),
        "diferencia_comisiones_pen": round(float(matched_tolerance["diff_monto"].sum()), 2),
    }

    return ReconciliationResult(
        matched_exact=matched_exact,
        matched_tolerance=matched_tolerance,
        unmatched_bank=unmatched_bank,
        unmatched_erp=unmatched_erp,
        anomalies=anomalies,
        kpis=kpis,
    )
