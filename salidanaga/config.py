from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT_DIR / "input"
OUTPUT_DIR = ROOT_DIR / "output"
DATA_DIR = ROOT_DIR / "data"
SAMPLES_DIR = ROOT_DIR / "samples"
DB_PATH = DATA_DIR / "salidanaga.db"
WEB_DIR = Path(__file__).resolve().parent / "web"

HOST = "127.0.0.1"
PORT = 8765

UNCategorized_NAME = "Sin clasificar"
