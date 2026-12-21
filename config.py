import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Load variables from .env if present
load_dotenv(BASE_DIR / ".env")


class Config:
    # Read secret key from environment; generate a temporary one if not set
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    # Path to the SQLite database file
    DATABASE_PATH = str(
        BASE_DIR / os.environ.get("DATABASE_PATH", "college_events.db")
    )

    # Folder where generated certificate PDFs will be saved
    CERTIFICATES_DIR = str(BASE_DIR / "certificates")

    COLLEGE_NAME = os.environ.get("COLLEGE_NAME", "UPTTI Kanpur")
    BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000")
