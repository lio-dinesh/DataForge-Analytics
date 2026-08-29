import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.ingestion_service import IngestionService
from backend.app.copilot.security import SQLValidator
from backend.app.copilot.intent import IntentDetector
from backend.app.copilot.context import DatasetContextManager
from backend.app.copilot.tools import CopilotTools

client = TestClient(app)

def test_sql_validator_security():
    # Valid queries
    valid_1, sql_1 = SQLValidator.validate_and_sanitize("SELECT * FROM dataset;")
    assert valid_1 is True
    assert "LIMIT 500" in sql_1

    valid_2, sql_2 = SQLValidator.validate_and_sanitize("WITH cte AS (SELECT * FROM dataset) SELECT count(*) FROM cte;")
    assert valid_2 is True

    # Dangerous blocked queries
    invalid_1, err_1 = SQLValidator.validate_and_sanitize("DROP TABLE dataset;")
    assert invalid_1 is False
    assert "Security Violation" in err_1

    invalid_2, err_2 = SQLValidator.validate_and_sanitize("DELETE FROM dataset WHERE 1=1;")
    assert invalid_2 is False
    assert "Security Violation" in err_2

    invalid_3, err_3 = SQLValidator.validate_and_sanitize("UPDATE dataset SET price = 0;")
    assert invalid_3 is False
    assert "Security Violation" in err_3

def test_intent_detector():
    ctx = {}
    assert IntentDetector.detect_intent("What is the quality score?", ctx) == "DATA_QUALITY"
    assert IntentDetector.detect_intent("Show missing values", ctx) == "MISSING_VALUES"
    assert IntentDetector.detect_intent("Explain outliers", ctx) == "OUTLIERS"
    assert IntentDetector.detect_intent("Which category has the highest revenue?", ctx) == "AGGREGATION"
    assert IntentDetector.detect_intent("Show revenue trend over time", ctx) == "TREND_ANALYSIS"
    assert IntentDetector.detect_intent("How many rows are there?", ctx) == "DATASET_OVERVIEW"

def test_copilot_chat_api():
    # Load demo dataset first
    meta = IngestionService.load_demo_dataset()
    dataset_id = meta.dataset_id if hasattr(meta, "dataset_id") else str(meta)

    # Test /api/copilot/chat
    payload = {
        "dataset_id": dataset_id,
        "conversation_id": "test_conv",
        "message": "Which category generated the highest total revenue?"
    }
    response = client.post("/api/copilot/chat", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["type"] == "analysis"
    assert "answer" in data
    assert "evidence" in data
    assert data["evidence"]["dataset_id"] == dataset_id
    assert data["evidence"]["rows_analyzed"] > 0

def test_copilot_quick_prompts_api():
    meta = IngestionService.load_demo_dataset()
    dataset_id = meta.dataset_id if hasattr(meta, "dataset_id") else str(meta)
    response = client.get(f"/api/copilot/quick-prompts/{dataset_id}")
    assert response.status_code == 200
    data = response.json()
    assert "prompts" in data
    assert len(data["prompts"]) >= 4
