from __future__ import annotations

import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from salidanaga.config import INPUT_DIR
from salidanaga.processor import AppState, process_file


class ReportHandler(FileSystemEventHandler):
    def __init__(self, state: AppState) -> None:
        self.state = state
        self._pending: dict[str, float] = {}

    def on_created(self, event) -> None:
        if event.is_directory:
            return
        self._schedule(event.src_path)

    def on_modified(self, event) -> None:
        if event.is_directory:
            return
        self._schedule(event.src_path)

    def _schedule(self, src_path: str) -> None:
        path = Path(src_path)
        if path.suffix.lower() != ".xlsx":
            return
        if path.name.startswith("~$"):
            return
        self._pending[str(path)] = time.time()

    def process_pending(self) -> None:
        now = time.time()
        ready = [p for p, ts in list(self._pending.items()) if now - ts >= 1.0]
        for path_str in ready:
            del self._pending[path_str]
            path = Path(path_str)
            if not path.exists():
                continue
            try:
                process_file(self.state, path)
            except Exception:
                pass


def start_watcher(state: AppState) -> tuple[Observer, ReportHandler]:
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    handler = ReportHandler(state)
    observer = Observer()
    observer.schedule(handler, str(INPUT_DIR), recursive=False)
    observer.start()

    for existing in INPUT_DIR.glob("*.xlsx"):
        if existing.name.startswith("~$"):
            continue
        try:
            process_file(state, existing)
        except Exception:
            pass

    return observer, handler
