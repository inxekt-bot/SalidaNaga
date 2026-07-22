from __future__ import annotations

import threading
import time

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from salidanaga.api.routes import router
from salidanaga.config import HOST, INPUT_DIR, OUTPUT_DIR, PORT, WEB_DIR
from salidanaga.db.repository import Database
from salidanaga.processor import AppState
from salidanaga.watcher import start_watcher


def create_app() -> FastAPI:
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    db = Database()
    db.initialize()

    app = FastAPI(title="SalidaNaga", version="0.1.0")
    app.state.app_state = AppState(db=db)
    app.include_router(router)
    app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")
    return app


def main() -> None:
    app = create_app()
    observer, handler = start_watcher(app.state.app_state)

    def poll_watcher() -> None:
        while True:
            time.sleep(1)
            handler.process_pending()

    threading.Thread(target=poll_watcher, daemon=True).start()

    print(f"SalidaNaga corriendo en http://{HOST}:{PORT}")
    print(f"Coloca reportes .xlsx en: {INPUT_DIR}")
    try:
        uvicorn.run(app, host=HOST, port=PORT, log_level="info")
    finally:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    main()
