# DataForge Analytics Configuration
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

def detect_serverless() -> bool:
    if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME") or os.environ.get("LAMBDA_TASK_ROOT"):
        return True
    try:
        test_dir = BASE_DIR / "data" / ".test_write"
        test_dir.mkdir(parents=True, exist_ok=True)
        test_file = test_dir / "test.tmp"
        with open(test_file, "w") as f:
            f.write("ok")
        test_file.unlink(missing_ok=True)
        test_dir.rmdir()
        return False
    except Exception:
        return True

IS_SERVERLESS = detect_serverless()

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
