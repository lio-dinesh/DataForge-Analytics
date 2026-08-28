import sys
import urllib.request
import json

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def test_api():
    base_url = "http://127.0.0.1:8000"
    print("Testing DataForge API Endpoints...")

    # 1. Health Check
    res = urllib.request.urlopen(f"{base_url}/api/health")
    assert res.status == 200
    print(" [OK] /api/health")

    # 2. Demo Ingestion
    req = urllib.request.Request(f"{base_url}/api/upload/demo", method="POST")
    res = urllib.request.urlopen(req)
    meta = json.loads(res.read().decode("utf-8"))
    dataset_id = meta["dataset_id"]
    print(f" [OK] /api/upload/demo -> Dataset ID: {dataset_id} ({meta['row_count']} rows)")

    # 3. Profiling
    res = urllib.request.urlopen(f"{base_url}/api/profiling/{dataset_id}?dataset_type=raw")
    prof = json.loads(res.read().decode("utf-8"))
    print(f" [OK] /api/profiling -> Columns: {prof['total_columns']}, Missing: {prof['total_missing_cells']}")

    # 4. Quality Scoring
    res = urllib.request.urlopen(f"{base_url}/api/quality/{dataset_id}?dataset_type=raw")
    qual = json.loads(res.read().decode("utf-8"))
    print(f" [OK] /api/quality -> Score: {qual['overall_score']}/100, Grade: {qual['grade']}, Issues: {qual['total_issues_count']}")

    # 5. Data Cleaning Pipeline
    clean_req = urllib.request.Request(
        f"{base_url}/api/cleaning/{dataset_id}",
        data=json.dumps({}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    res = urllib.request.urlopen(clean_req)
    clean = json.loads(res.read().decode("utf-8"))
    print(f" [OK] /api/cleaning -> Rows: {clean['before_rows']} -> {clean['after_rows']}, Missing: {clean['before_missing_cells']} -> {clean['after_missing_cells']}")

    # 6. DuckDB Analytical SQL
    sql_payload = {
        "query": "SELECT category, count(*) AS orders, round(sum(revenue),2) AS total_rev FROM dataset GROUP BY category ORDER BY total_rev DESC;",
        "dataset_type": "cleaned"
    }
    sql_req = urllib.request.Request(
        f"{base_url}/api/sql/{dataset_id}/execute",
        data=json.dumps(sql_payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    res = urllib.request.urlopen(sql_req)
    sql_res = json.loads(res.read().decode("utf-8"))
    print(f" [OK] /api/sql/execute -> DuckDB Execution: {sql_res['execution_time_ms']} ms, Rows: {sql_res['row_count']}")

    # 7. EDA & Insights
    res = urllib.request.urlopen(f"{base_url}/api/eda/{dataset_id}?dataset_type=cleaned")
    eda = json.loads(res.read().decode("utf-8"))
    print(f" [OK] /api/eda -> Domain: {eda['domain_type']}, Numerical Dists: {len(eda['numerical_distributions'])}")

    res = urllib.request.urlopen(f"{base_url}/api/insights/{dataset_id}?dataset_type=cleaned")
    insights = json.loads(res.read().decode("utf-8"))
    print(f" [OK] /api/insights -> Generated {len(insights)} calculated business insights")

    # 8. Report Generation
    rep_req = urllib.request.Request(f"{base_url}/api/reports/{dataset_id}/generate", method="POST")
    res = urllib.request.urlopen(rep_req)
    rep = json.loads(res.read().decode("utf-8"))
    print(f" [OK] /api/reports/generate -> Report ID: {rep['report_id']}, URL: {rep['download_url']}")

    print("\nALL API ENDPOINTS VERIFIED & FUNCTIONING WITH 100% SUCCESS!")

if __name__ == "__main__":
    test_api()
