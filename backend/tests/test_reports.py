import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.report_service import ReportService

client = TestClient(app)

def test_report_generation_and_download():
    # 1. Ingest dataset
    csv_data = "order_id,product,amount,category\nORD-1,Widget A,100,Hardware\nORD-2,Widget B,200,Hardware\nORD-3,Widget C,150,Software\n"
    meta = IngestionService.ingest_uploaded_file(csv_data.encode("utf-8"), "test_report_dataset.csv")
    dataset_id = meta.dataset_id

    # 2. Test html report generation directly
    report_res = ReportService.generate_html_report(dataset_id, "Test Executive Report")
    assert report_res.dataset_id == dataset_id
    assert report_res.format == "html"

    # 3. Test API GET download html report
    response = client.get(f"/api/reports/download/{dataset_id}/html")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "DataForge Analytics Engine" in response.text
    assert "Test Executive Report" in response.text

    # 4. Test API GET download cleaned CSV
    cleaned_res = client.get(f"/api/reports/download/{dataset_id}/cleaned")
    assert cleaned_res.status_code == 200
    assert "text/csv" in cleaned_res.headers["content-type"]

    # 5. Test API GET download raw CSV
    raw_res = client.get(f"/api/reports/download/{dataset_id}/raw")
    assert raw_res.status_code == 200
    assert "text/csv" in raw_res.headers["content-type"]

    # 6. Test API GET download quality CSV
    quality_res = client.get(f"/api/reports/download/{dataset_id}/quality_csv")
    assert quality_res.status_code == 200
    assert "text/csv" in quality_res.headers["content-type"]

def test_missing_dataset_serverless_fallback():
    # Request report download for non-existent / serverless reset dataset ID
    missing_id = "non_existent_dataset_12345"
    response = client.get(f"/api/reports/download/{missing_id}/html")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "DataForge Analytics Engine" in response.text
