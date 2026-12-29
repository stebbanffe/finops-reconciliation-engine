"""Generador de datos financieros sintéticos para pruebas de conciliación."""

from pathlib import Path
import numpy as np
import pandas as pd


def generate_sample_datasets(data_dir: Path, seed: int = 42) -> tuple[Path, Path]:
    """Crea un extracto bancario y un libro auxiliar contable con casos borde."""
    rng = np.random.default_rng(seed)
    data_dir.mkdir(parents=True, exist_ok=True)

    n_records = 60
    dates = pd.date_range("2026-11-01", periods=30, freq="D")

    base_dates = rng.choice(dates, size=n_records)
    amounts = np.round(rng.uniform(150.0, 8500.0, size=n_records), 2)
    references = [f"OP-{1000 + i}" for i in range(n_records)]
    counterparties = rng.choice(
        [
            "Proveedor Logistico SAC",
            "Servicios Cloud Latam",
            "Distribuidora Andina",
            "Cliente Corporativo Alfa",
            "Consultoria Tributaria Peru",
            "Telecomunicaciones Empresariales",
        ],
        size=n_records,
    )

    erp_df = pd.DataFrame(
        {
            "id_erp": [f"ERP-{2000 + i}" for i in range(n_records)],
            "fecha_contable": pd.to_datetime(base_dates),
            "referencia": references,
            "contraparte": counterparties,
            "monto_pen": amounts,
        }
    )

    bank_df = erp_df.sample(frac=0.90, random_state=seed).copy()
    bank_df["id_banco"] = [f"BNK-{9000 + i}" for i in range(len(bank_df))]
    bank_df["fecha_valor"] = bank_df["fecha_contable"] + pd.to_timedelta(
        rng.choice([0, 0, 1, 2], size=len(bank_df)), unit="D"
    )
    bank_df["monto_banco"] = bank_df["monto_pen"]

    fee_idx = bank_df.index[:4]
    bank_df.loc[fee_idx, "monto_banco"] = np.round(
        bank_df.loc[fee_idx, "monto_banco"] - rng.uniform(3.0, 12.0, size=4), 2
    )

    duplicate_row = bank_df.iloc[[5]].copy()
    duplicate_row["id_banco"] = "BNK-9991"

    unrecorded_rows = pd.DataFrame(
        {
            "id_banco": ["BNK-9992", "BNK-9993"],
            "fecha_valor": pd.to_datetime(["2026-11-28", "2026-11-29"]),
            "referencia": ["ITF-MENSUAL", "COM-MANT-CTA"],
            "contraparte": ["Cargo Automatico Banco", "Comision Mantenimiento"],
            "monto_banco": [48.50, 125.00],
        }
    )

    bank_clean = pd.concat(
        [
            bank_df[["id_banco", "fecha_valor", "referencia", "contraparte", "monto_banco"]],
            duplicate_row[["id_banco", "fecha_valor", "referencia", "contraparte", "monto_banco"]],
            unrecorded_rows,
        ],
        ignore_index=True,
    )

    erp_path = data_dir / "libro_auxiliar_erp.csv"
    bank_path = data_dir / "extracto_bancario.csv"

    erp_df.to_csv(erp_path, index=False)
    bank_clean.to_csv(bank_path, index=False)

    return erp_path, bank_path
