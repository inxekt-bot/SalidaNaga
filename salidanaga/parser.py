from __future__ import annotations

from pathlib import Path
from typing import Union

from openpyxl import load_workbook

from salidanaga.db.models import ParsedReportItem


def _normalize_text(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    return text.rstrip("_").strip()


def _normalize_quantity(value: object) -> int:
    text = _normalize_text(value)
    if not text:
        return 0
    try:
        return int(float(text))
    except ValueError:
        return 0


def parse_raw_report(path: Union[str, Path]) -> list[ParsedReportItem]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    workbook.close()
    if not rows:
        return []

    header = [_normalize_text(cell).upper() for cell in rows[0]]
    clave_idx = _find_column(header, {"CLAVE"})
    producto_idx = _find_column(header, {"PRODUCTO"})
    qty_idx = _find_column(header, {"TOTAL DE PIEZAS", "CANTIDAD", "TOTAL"})
    warehouse_idx = _find_column(header, {"ALMACEN", "ALMACÉN"})

    items: list[ParsedReportItem] = []
    for row in rows[1:]:
        if not row or all(cell is None or str(cell).strip() == "" for cell in row):
            continue
        clave = _normalize_text(row[clave_idx]) if clave_idx is not None and clave_idx < len(row) else ""
        if not clave:
            continue
        description = _normalize_text(row[producto_idx]) if producto_idx is not None and producto_idx < len(row) else ""
        quantity = _normalize_quantity(row[qty_idx]) if qty_idx is not None and qty_idx < len(row) else 0
        warehouse = _normalize_text(row[warehouse_idx]) if warehouse_idx is not None and warehouse_idx < len(row) else ""
        items.append(ParsedReportItem(clave=clave, description=description, quantity=quantity, warehouse=warehouse))
    return items


def parse_expected_report(path: Union[str, Path]) -> list[dict]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    workbook.close()

    parsed: list[dict] = []
    current_section = ""
    for row in rows[1:]:
        if not row or all(cell is None or str(cell).strip() == "" for cell in row):
            continue
        clave = _normalize_text(row[0]) if len(row) > 0 else ""
        description = _normalize_text(row[1]) if len(row) > 1 else ""
        quantity_raw = row[2] if len(row) > 2 else None
        if clave and not description:
            current_section = clave
            parsed.append({"type": "section", "section": current_section})
            continue
        quantity = None
        if quantity_raw is not None and str(quantity_raw).strip() != "":
            quantity = _normalize_quantity(quantity_raw)
        parsed.append(
            {
                "type": "product",
                "clave": clave,
                "description": description,
                "quantity": quantity,
                "section": current_section,
            }
        )
    return parsed


def _find_column(header: list[str], candidates: set[str]) -> int | None:
    for idx, name in enumerate(header):
        if name in candidates:
            return idx
    return None
