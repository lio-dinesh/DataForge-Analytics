import pytest
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.cleaning_service import CleaningService
from backend.app.schemas.cleaning import CleaningConfig
from backend.app.services.sql_service import SQLService
from backend.app.schemas.sql import SQLQueryRequest
from backend.app.services.eda_service import EDAService
from backend.app.services.insight_service import InsightService

def test_duckdb_sql_service():
    csv_data = (
        "category,revenue,quantity\n"
        "Electronics,1000,5\n"
        "Electronics,500,2\n"
        "Fashion,300,3\n"
        "Fashion,200,2\n"
    )
    meta = IngestionService.ingest_uploaded_file(csv_data.encode("utf-8"), "sql_test.csv")
    CleaningService.clean_dataset(meta.dataset_id, CleaningConfig())

    req = SQLQueryRequest(
        query="SELECT category, SUM(revenue) AS total_rev, SUM(quantity) AS total_qty FROM dataset GROUP BY category ORDER BY total_rev DESC",
        dataset_type="cleaned"
    )
    res = SQLService.execute_query(meta.dataset_id, req)

    assert res.success is True
    assert res.row_count == 2
    assert res.data[0]["category"] == "Electronics"
    assert res.data[0]["total_rev"] == 1500
    assert res.execution_time_ms > 0
    assert res.suggested_chart_type in ["bar", "table"]

def test_eda_and_insights():
    csv_data = (
        "order_id,category,revenue,profit,order_date,customer_id\n"
        "O1,Electronics,1000,300,2025-01-01,C1\n"
        "O2,Electronics,800,240,2025-01-02,C1\n"
        "O3,Fashion,500,100,2025-02-01,C2\n"
        "O4,Fashion,400,80,2025-02-02,C3\n"
    )
    meta = IngestionService.ingest_uploaded_file(csv_data.encode("utf-8"), "eda_test.csv")
    CleaningService.clean_dataset(meta.dataset_id, CleaningConfig())

    eda = EDAService.generate_eda(meta.dataset_id, "cleaned")
    assert eda.domain_type == "ecommerce"
    assert len(eda.numerical_distributions) > 0
    assert len(eda.categorical_distributions) > 0
    
    insights = InsightService.generate_insights(meta.dataset_id, "cleaned")
    assert len(insights) > 0
    assert any("Revenue" in ins.headline or "Gross" in ins.headline for ins in insights)
