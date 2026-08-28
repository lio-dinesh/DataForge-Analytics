import pytest
import io
import pandas as pd
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.file_handler import validate_file_extension, sanitize_filename

def test_file_extension_validation():
    assert validate_file_extension("sales.csv") is True
    assert validate_file_extension("data.XLSX") is True
    assert validate_file_extension("report.pdf") is False
    assert validate_file_extension("script.py") is False

def test_sanitize_filename():
    assert sanitize_filename("../../../etc/passwd.csv") == "passwd.csv"
    assert sanitize_filename("my sales file #1 (2025).csv") == "my_sales_file__1__2025_.csv"

def test_ingest_and_preview():
    csv_data = "order_id,product,amount\nORD-001,Laptop,1200\nORD-002,Mouse,25\nORD-003,Keyboard,75\n"
    meta = IngestionService.ingest_uploaded_file(csv_data.encode("utf-8"), "test_orders.csv")
    
    assert meta.dataset_id is not None
    assert meta.row_count == 3
    assert meta.column_count == 3

    preview = IngestionService.preview_dataset(meta.dataset_id, page=1, page_size=10)
    assert preview.total_rows == 3
    assert len(preview.data) == 3
    assert preview.columns == ["order_id", "product", "amount"]
