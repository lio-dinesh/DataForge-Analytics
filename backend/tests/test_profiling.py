import pytest
import pandas as pd
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.profiling_service import ProfilingService
from backend.app.services.quality_score_service import QualityScoreService

def test_profiling_service():
    csv_data = (
        "id,category,price,units,order_date\n"
        "1,Electronics,100.50,2,2025-01-10\n"
        "2,Electronics,200.00,1,2025-01-11\n"
        "3,Fashion,50.00,,2025-01-12\n"
        "1,Electronics,100.50,2,2025-01-10\n" # Duplicate row
    )
    meta = IngestionService.ingest_uploaded_file(csv_data.encode("utf-8"), "profile_test.csv")
    profile = ProfilingService.profile_dataset(meta.dataset_id, "raw")

    assert profile.total_rows == 4
    assert profile.total_columns == 5
    assert profile.duplicate_rows_count == 1
    assert profile.total_missing_cells == 1
    
    price_col = next(c for c in profile.columns if c.name == "price")
    assert price_col.inferred_type in ["numeric_float", "numeric_integer"]
    assert price_col.mean is not None

def test_quality_scoring():
    csv_data = (
        "order_id,age,revenue,category\n"
        "ORD1,25,500,Electronics\n"
        "ORD2,-5,100,electronics\n" # negative age, lowercase category
        "ORD3,200,-50,ELECTRONICS\n" # impossible age, negative revenue
        "ORD4,,,Fashion\n" # missing age and revenue
    )
    meta = IngestionService.ingest_uploaded_file(csv_data.encode("utf-8"), "quality_test.csv")
    report = QualityScoreService.assess_quality(meta.dataset_id, "raw")

    assert report.overall_score < 90
    assert len(report.dimensions) == 6
    assert any(iss.issue_type == "missing_values" for iss in report.issues)
    assert any(iss.issue_type in ["invalid_range", "impossible_age"] for iss in report.issues)
    assert any(iss.issue_type == "inconsistent_casing" for iss in report.issues)
