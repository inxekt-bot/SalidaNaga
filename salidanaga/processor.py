from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from salidanaga.db.models import ReportRow
from salidanaga.db.repository import Database
from salidanaga.exporter import export_materials_txt, export_report_xlsx
from salidanaga.parser import parse_raw_report
from salidanaga.transformer import rows_to_quantity_map, transform_report


@dataclass
class AppState:
    db: Database
    lock: threading.Lock = field(default_factory=threading.Lock)
    latest_rows: list[ReportRow] = field(default_factory=list)
    latest_source: str = ""
    latest_output: str = ""
    latest_txt: str = ""
    latest_missing_bom: list[str] = field(default_factory=list)
    last_error: str = ""


def process_file(state: AppState, file_path: Path) -> None:
    with state.lock:
        try:
            items = parse_raw_report(file_path)
            rows = transform_report(state.db, items)
            output_path = export_report_xlsx(rows, file_path.name)
            state.db.save_report(file_path.name, rows, str(output_path))
            quantities = rows_to_quantity_map(rows)
            totals, missing = state.db.aggregate_materials(quantities)
            txt_path = ""
            if totals:
                txt_output = export_materials_txt(totals)
                txt_path = str(txt_output)
            state.latest_rows = rows
            state.latest_source = file_path.name
            state.latest_output = str(output_path)
            state.latest_txt = txt_path
            state.latest_missing_bom = missing
            state.last_error = ""
        except Exception as exc:
            state.last_error = str(exc)
            raise


def reprocess_latest(state: AppState, input_dir: Path) -> Optional[Path]:
    if not state.latest_source:
        candidates = sorted(input_dir.glob("*.xlsx"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not candidates:
            return None
        file_path = candidates[0]
    else:
        file_path = input_dir / state.latest_source
        if not file_path.exists():
            return None
    process_file(state, file_path)
    return file_path


def generate_materials_txt(state: AppState) -> tuple[Optional[Path], list[str]]:
    with state.lock:
        quantities = rows_to_quantity_map(state.latest_rows)
        totals, missing = state.db.aggregate_materials(quantities)
        if not totals:
            return None, missing
        output = export_materials_txt(totals)
        state.latest_txt = str(output)
        state.latest_missing_bom = missing
        return output, missing
