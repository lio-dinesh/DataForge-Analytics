# DataForge Analytics Configuration
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Serverless environment detection (e.g. Vercel, AWS Lambda)
IS_SERVERLESS = os.environ.get("VERCEL", "0") == "1" or os.environ.get("AWS_LAMBDA_FUNCTION_NAME") is not None

if IS_SERVERLESS:
    TMP_DIR = Path("/tmp")
    DATA_DIR = TMP_DIR / "data"
    RAW_DATA_DIR = DATA_DIR / "raw"
    PROCESSED_DATA_DIR = DATA_DIR / "processed"
    REPORTS_DIR = TMP_DIR / "reports"
    CONFIG_DIR = BASE_DIR / "config"
else:
    DATA_DIR = BASE_DIR / "data"
    RAW_DATA_DIR = DATA_DIR / "raw"
    PROCESSED_DATA_DIR = DATA_DIR / "processed"
    REPORTS_DIR = BASE_DIR / "reports"
    CONFIG_DIR = BASE_DIR / "config"

try:
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass

if not CONFIG_DIR.exists():
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

# Security & Upload Limits
MAX_UPLOAD_SIZE_MB = 100
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

# DuckDB database file / memory settings
DUCKDB_PATH = ":memory:"
