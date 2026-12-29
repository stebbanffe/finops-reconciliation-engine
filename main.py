"""Orquestador principal del pipeline de conciliación financiera."""

from pathlib import Path
import pandas as pd
from src.data_generator import generate_sample_datasets
from src.reconciler import run_reconciliation
from src.reporter import export_reports


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "data"
    output_dir = base_dir / "output"

    erp_path, bank_path = generate_sample_datasets(data_dir)
    erp_df = pd.read_csv(erp_path)
    bank_df = pd.read_csv(bank_path)

    result = run_reconciliation(
        erp_df=erp_df,
        bank_df=bank_df,
        amount_tolerance=15.0,
        max_days_lag=3,
    )

    excel_path, json_path = export_reports(result, output_dir)

    print("\n=== CONCILIACIÓN FINANCIERA COMPLETADA ===")
    for key, value in result.kpis.items():
        print(f" - {key}: {value}")
    print(f"\nReporte Excel generado en: {excel_path}")
    print(f"Payload JSON para IA en:   {json_path}\n")


if __name__ == "__main__":
    main()
