import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///" + str(BASE_DIR / "backtest.db"))
BACKTEST_START_BUFFER_DAYS = int(os.environ.get("BACKTEST_START_BUFFER_DAYS", "30"))
