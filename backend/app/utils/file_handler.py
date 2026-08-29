import os
import re
import uuid
import shutil
from pathlib import Path
from typing import Tuple, Optional
import pandas as pd
from backend.app.config import RAW_DATA_DIR, PROCESSED_DATA_DIR, ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_MB
from backend.app.utils.logger import logger

def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal and special character issues."""
    name = Path(filename).name
    name = re.sub(r'[^a-zA-Z0-9_.-]', '_', name)
    return name

def validate_file_extension(filename: str) -> bool:
    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS

def save_uploaded_file(file_content: bytes, original_filename: str) -> Tuple[str, Path]:
    """Saves uploaded raw file securely with a unique dataset ID."""
    sanitized = sanitize_filename(original_filename)
    dataset_id = str(uuid.uuid4())[:8]
    ext = Path(sanitized).suffix.lower()
    saved_filename = f"{dataset_id}_{sanitized}"
    target_path = RAW_DATA_DIR / saved_filename

    # Size check
    size_mb = len(file_content) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_SIZE_MB:
        raise ValueError(f"File size ({size_mb:.1f}MB) exceeds limit of {MAX_UPLOAD_SIZE_MB}MB")

    with open(target_path, "wb") as f:
        f.write(file_content)

    logger.info(f"Saved uploaded file: {saved_filename} ({size_mb:.2f} MB)")
    return dataset_id, target_path

def load_dataframe_safely(file_path: Path) -> pd.DataFrame:
    """Loads CSV or Excel dataset with robust encoding detection and error handling."""
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = file_path.suffix.lower()
    if ext == ".csv":
        # Try common encodings
        encodings = ["utf-8", "utf-8-sig", "latin1", "cp1252", "iso-8859-1"]
        df = None
        for enc in encodings:
            try:
                df = pd.read_csv(file_path, encoding=enc, low_memory=False)
                break
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue
        if df is None:
            # Fallback with python engine and error replacement
            df = pd.read_csv(file_path, encoding="utf-8", encoding_errors="replace", engine="python")
        return df

    elif ext in [".xlsx", ".xls"]:
        return pd.read_excel(file_path)
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

def save_processed_dataframe(df: pd.DataFrame, dataset_id: str, suffix: str = "cleaned") -> Path:
    """Saves cleaned or transformed dataframe."""
    target_path = PROCESSED_DATA_DIR / f"{dataset_id}_{suffix}.csv"
    df.to_csv(target_path, index=False)
    return target_path

def get_raw_filepath(dataset_id: str) -> Optional[Path]:
    """Finds raw file path for a dataset_id with serverless fallback to demo dataset."""
    if not RAW_DATA_DIR.exists():
        try:
            RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass

    for f in RAW_DATA_DIR.iterdir():
        if f.name.startswith(f"{dataset_id}_"):
            return f

    # Serverless fallback: If dataset file is missing in ephemeral /tmp or dataset_id is demo
    demo_bundled = Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "demo_sales.csv"
    demo_target = RAW_DATA_DIR / f"{dataset_id}_demo_sales.csv"

    if demo_bundled.exists():
        if not demo_target.exists():
            try:
                shutil.copyfile(demo_bundled, demo_target)
            except Exception:
                return demo_bundled
        return demo_target
    else:
        try:
            from backend.app.utils.generate_demo import generate_demo_dataset
            generate_demo_dataset(demo_target)
            return demo_target
        except Exception:
            pass

    return None

def get_processed_filepath(dataset_id: str, suffix: str = "cleaned") -> Optional[Path]:
    """Finds processed file path for a dataset_id, auto-generating cleaned dataset if missing."""
    if not PROCESSED_DATA_DIR.exists():
        try:
            PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass

    p = PROCESSED_DATA_DIR / f"{dataset_id}_{suffix}.csv"
    if p.exists():
        return p

    # Auto-generate cleaned version if raw file is available
    raw_path = get_raw_filepath(dataset_id)
    if raw_path and raw_path.exists():
        try:
            from backend.app.services.cleaning_service import CleaningService
            from backend.app.schemas.cleaning import CleaningConfig
            CleaningService.clean_dataset(dataset_id, CleaningConfig())
            if p.exists():
                return p
        except Exception as e:
            logger.error(f"Auto-cleaning fallback failed for dataset '{dataset_id}': {e}")

    return None

