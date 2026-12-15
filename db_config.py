import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parent / ".env")


def get_db_password():
    password = os.environ.get("ERP_SANDBOX_DB_PASSWORD")
    if not password:
        raise RuntimeError("Set ERP_SANDBOX_DB_PASSWORD in the project .env file.")
    return password