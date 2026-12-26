from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
INSTANCE_DIR = BASE_DIR / "instance"
LABELS_XLSX = DATA_DIR / "neofiable_accessories_labels.xlsx"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "tshoot-v2-secret-key")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{(INSTANCE_DIR / 'tshoot.db').as_posix()}",
    )