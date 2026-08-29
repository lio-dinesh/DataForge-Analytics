import sys
import os
import traceback
from pathlib import Path

# Force UTF-8 stdout
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

def run_all_tests():
    print("=" * 60)
    print("[TEST] Running DataForge Analytics Test Suite")
    print("=" * 60)
    
    from backend.tests.test_ingestion import (
        test_file_extension_validation,
        test_sanitize_filename,
        test_ingest_and_preview
    )
    from backend.tests.test_profiling import (
        test_profiling_service,
        test_quality_scoring
    )
    from backend.tests.test_cleaning import (
        test_cleaning_service,
        test_outlier_service
    )
    from backend.tests.test_sql import (
        test_duckdb_sql_service,
        test_eda_and_insights
    )
    from backend.tests.test_reports import (
        test_report_generation_and_download,
        test_missing_dataset_serverless_fallback
    )
    from backend.tests.test_copilot import (
        test_sql_validator_security,
        test_intent_detector,
        test_copilot_chat_api,
        test_copilot_quick_prompts_api
    )

    tests = [
        ("File Extension Validation", test_file_extension_validation),
        ("Sanitize Filename", test_sanitize_filename),
        ("Ingest & Preview Dataset", test_ingest_and_preview),
        ("Profiling Service Metrics", test_profiling_service),
        ("Data Quality Scoring Engine", test_quality_scoring),
        ("Cleaning & Transformation Service", test_cleaning_service),
        ("Outlier Detection & Remediation", test_outlier_service),
        ("DuckDB Analytical SQL Service", test_duckdb_sql_service),
        ("EDA Distributions & Insights", test_eda_and_insights),
        ("Report Generation & Downloads", test_report_generation_and_download),
        ("Missing Dataset Serverless Fallback", test_missing_dataset_serverless_fallback),
        ("Copilot Read-Only SQL Security", test_sql_validator_security),
        ("Copilot Intent Classifier", test_intent_detector),
        ("Copilot Chat Analytics Engine API", test_copilot_chat_api),
        ("Copilot Quick Prompts API", test_copilot_quick_prompts_api),
    ]

    passed = 0
    failed = 0

    for name, test_fn in tests:
        try:
            test_fn()
            print(f"  [PASS] {name}")
            passed += 1
        except Exception as e:
            print(f"  [FAIL] {name} -> {e}")
            traceback.print_exc()
            failed += 1

    print("=" * 60)
    print(f"Test Summary: {passed} passed, {failed} failed")
    print("=" * 60)
    if failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    run_all_tests()
