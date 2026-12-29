"""Exportación de resultados a Excel ejecutivo y resumen JSON para agentes de IA."""

import json
from pathlib import Path
import pandas as pd
from openpyxl.styles import Font, PatternFill
from src.reconciler import ReconciliationResult


def export_reports(result: ReconciliationResult, output_dir: Path) -> tuple[Path, Path]:
    """Genera un libro Excel multi-hoja formateado y un archivo JSON estructurado."""
    output_dir.mkdir(parents=True, exist_ok=True)
    excel_path = output_dir / "reporte_conciliacion_ejecutivo.xlsx"
    json_path = output_dir / "resumen_auditoria_ia.json"

    kpi_df = pd.DataFrame(
        [{"Indicador": k.replace("_", " ").upper(), "Valor": v} for k, v in result.kpis.items()]
    )

    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        kpi_df.to_excel(writer, sheet_name="Resumen_Ejecutivo", index=False)
        result.matched_exact.to_excel(writer, sheet_name="Conciliados_Exactos", index=False)
        result.matched_tolerance.to_excel(writer, sheet_name="Conciliados_Tolerancia", index=False)
        result.unmatched_bank.to_excel(writer, sheet_name="Pendientes_Banco", index=False)
        result.unmatched_erp.to_excel(writer, sheet_name="Pendientes_ERP", index=False)
        result.anomalies.to_excel(writer, sheet_name="Alertas_Anomalias", index=False)

        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)

        for sheet in writer.book.worksheets:
            for cell in sheet[1]:
                cell.fill = header_fill
                cell.font = header_font
            for col in sheet.columns:
                max_len = max(len(str(cell.value or "")) for cell in col)
                sheet.column_dimensions[col[0].column_letter].width = min(max_len + 4, 38)

    ai_payload = {
        "proceso": "Conciliación Bancaria Automatizada",
        "kpis": result.kpis,
        "hallazgos_criticos": result.anomalies.to_dict(orient="records"),
        "prompt_sugerido_para_llm": (
            "Actúa como Controller Financiero. Redacta un informe ejecutivo de 3 párrafos "
            "analizando la tasa de conciliación, el impacto de comisiones bancarias y las "
            "acciones inmediatas sobre las alertas detectadas en este JSON."
        ),
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(ai_payload, f, indent=2, ensure_ascii=False, default=str)

    return excel_path, json_path
