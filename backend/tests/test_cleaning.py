import pytest
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.cleaning_service import CleaningService
from backend.app.schemas.cleaning import CleaningConfig
from backend.app.services.outlier_service import OutlierService
from backend.app.schemas.outlier import OutlierDetectionConfig, OutlierRemediationRequest

def test_cleaning_service():
    csv_data = (
        "order_id,quantity,price,discount,category,gender,date\n"
        "ORD1,2,$100.00,10%,electronics,male,2025/01/15\n"
        "ORD2,-3,50,0.05,ELECTRONICS,M,2025-01-16\n"
        "ORD3,1,$200.00,15%,Home &amp; Kitchen,female,17-01-2025\n"
        "ORD4,,,20%,Fashion,Female,2025-01-18\n" # Missing quantity and price
        "ORD1,2,$100.00,10%,electronics,male,2025/01/15\n" # Duplicate row
    )
    meta = IngestionService.ingest_uploaded_file(csv_data.encode("utf-8"), "clean_test.csv")
    config = CleaningConfig(
        handle_missing_numeric="median",
        handle_missing_categorical="mode",
        handle_duplicates="remove",
        standardize_text=True,
        clean_currency_percentage=True,
        remediate_invalid_values=True
    )
    res = CleaningService.clean_dataset(meta.dataset_id, config)

    assert res.success is True
    assert res.before_rows == 5
    assert res.after_rows == 4 # duplicate removed
    assert res.after_missing_cells == 0 # imputed
    assert len(res.audit_logs) > 0

    # Test cleaned df
    cleaned_df = IngestionService.get_dataset_df(meta.dataset_id, "cleaned")
    assert (cleaned_df["quantity"] >= 0).all() # negative fixed
    assert "Male" in cleaned_df["gender"].values
    assert "Electronics" in cleaned_df["category"].values

def test_outlier_service():
    csv_data = (
        "id,amount\n"
        "1,10\n2,12\n3,11\n4,13\n5,12\n6,14\n7,11\n8,1000\n" # 1000 is an outlier
    )
    meta = IngestionService.ingest_uploaded_file(csv_data.encode("utf-8"), "outlier_test.csv")
    CleaningService.clean_dataset(meta.dataset_id, CleaningConfig())

    report = OutlierService.detect_outliers(meta.dataset_id, "cleaned", OutlierDetectionConfig(method="iqr"))
    assert report.total_outliers_detected >= 1
    detail = next(d for d in report.details if d.column_name == "amount")
    assert detail.outlier_count >= 1

    # Test remediation via winsorizing
    rem_res = OutlierService.remediate_outliers(
        meta.dataset_id,
        OutlierRemediationRequest(column_name="amount", strategy="winsorize", method="iqr", threshold=1.5)
    )
    assert rem_res["success"] is True
    
    cleaned_df = IngestionService.get_dataset_df(meta.dataset_id, "cleaned")
    assert cleaned_df["amount"].max() < 1000 # capped
