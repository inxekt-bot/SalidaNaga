from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Union

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from salidanaga.config import OUTPUT_DIR
from salidanaga.db.models import ReportRow


YELLOW_FILL = PatternFill(start_color="FFF3B0", end_color="FFF3B0", fill_type="solid")
HEADER_FONT = Font(bold=True)


def export_report_xlsx(rows: list[ReportRow], source_name: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    stem = Path(source_name).stem
    output_path = OUTPUT_DIR / f"Reporte_{stem}_{timestamp}.xlsx"

    wb = Workbook()
    ws = wb.active
    ws.title = "facApz"
    ws.append(["Clave", "Descripcion", "Cantidad"])

    for cell in ws[1]:
        cell.font = HEADER_FONT

    for row in rows:
        if row.row_type == "section":
            ws.append([row.section])
            section_row = ws.max_row
            ws.cell(section_row, 1).fill = YELLOW_FILL
            ws.cell(section_row, 1).font = HEADER_FONT
        else:
            quantity = "" if row.quantity is None else row.quantity
            ws.append([row.clave, row.description, quantity])

    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 70
    ws.column_dimensions["C"].width = 12
    wb.save(output_path)
    return output_path


def export_materials_txt(totals: dict[str, int], filename: str = "materia_prima.txt") -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / filename
    lines = [f"{clave},{qty}" for clave, qty in sorted(totals.items())]
    lines.append(",0")
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path
