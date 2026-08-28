# DataForge Analytics ⚡
### *Automated Data Quality, Cleaning & Exploratory Analytics Platform*

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![DuckDB](https://img.shields.io/badge/DuckDB-1.0%2B-FFF000.svg)](https://duckdb.org/)
[![Pandas](https://img.shields.io/badge/Pandas-2.2%2B-150458.svg)](https://pandas.pydata.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 🌟 Executive Overview

**DataForge Analytics** is an end-to-end, production-grade Data Quality, Cleaning, SQL Analytics, and Exploratory Data Analysis (EDA) platform. Designed for modern data teams and analytics engineers, it automates the full lifecycle of data validation:

$$\text{Messy Data Ingestion} \longrightarrow \text{Automated Profiling} \longrightarrow \text{Transparent Quality Scoring} \longrightarrow \text{Configurable Cleaning} \longrightarrow \text{DuckDB SQL Analytics} \longrightarrow \text{Automated Insights} \longrightarrow \text{Executive Reports}$$

---

## 🏛️ System Architecture

```text
                 ┌──────────────────────────────────────┐
                 │          Frontend UI (SaaS)          │
                 │   HTML5 / CSS3 / JS / Chart.js       │
                 └──────────────────┬───────────────────┘
                                    │ REST API
                                    ▼
                 ┌──────────────────────────────────────┐
                 │           FastAPI Gateway            │
                 │    Pydantic Schemas & Validation     │
                 └──────────────────┬───────────────────┘
                                    │
    ┌───────────────────────┬───────┴───────────────┬────────────────────────┐
    ▼                       ▼                       ▼                        ▼
┌───────────────┐   ┌───────────────┐       ┌───────────────┐        ┌───────────────┐
│ Ingestion &   │   │  Quality &    │       │  DuckDB SQL   │        │ Automated     │
│ Profiler      │   │  Cleaning Lab │       │  Workbench    │        │ Report Engine │
├───────────────┤   ├───────────────┤       ├───────────────┤        ├───────────────┤
│ Pandas/NumPy  │   │ Imputation,   │       │ Analytical    │        │ Standalone    │
│ Type Inference│   │ Deduplication,│       │ SQL, CTEs,    │        │ HTML / PDF    │
│ 6-Dim Scoring │   │ Winsorization │       │ Window Funcs  │        │ Reports       │
└───────────────┘   └───────────────┘       └───────────────┘        └───────────────┘
```

---

## 🎯 Key Capabilities

### 1. 📊 Deep Data Profiling Engine
- In-depth column metrics: Inferred data types (numeric, datetime, categorical, currency), missing rates, cardinality ratios, mean, median, standard deviation, and quantile distributions.
- Categorical frequency distribution pills and sample values.

### 2. 🛡️ Transparent Data Quality Score (0–100)
Evaluates data integrity across 6 objective, mathematically defined dimensions:
- **Completeness (25%)**: Penalizes missing and null values.
- **Uniqueness (20%)**: Detects exact row duplicates and identifier collisions.
- **Validity (20%)**: Flags domain violations (e.g. negative quantities/revenues, impossible ages $<16$ or $>110$).
- **Consistency (15%)**: Identifies semantic category casing conflicts (`Male` vs `male` vs `M`) and mixed formatting (`$1,250` vs `1250`).
- **Schema Conformity (10%)**: Validates column syntax, required fields, and expected types against configurable YAML definitions.
- **Outlier Health (10%)**: Measures distribution dispersion and extreme statistical anomalies.

### 3. 🧹 Configurable Data Cleaning & Audit Trail
- **Numerical Imputation**: Median, Mean, Zero, Constant, or Row-Drop.
- **Categorical Imputation**: Mode (most frequent) or `'Unknown'` placeholder.
- **Deduplication**: Retains single canonical records with 100% traceability.
- **Type Normalization**: Strips currency signs, commas, and percentage characters safely.
- **Before vs After Impact**: Instant metrics comparison (Rows, Missing Cells, Duplicates, Memory).
- **Cleaning Audit Log**: Timestamped, step-by-step transformation ledger.

### 4. 📈 Statistical Outlier Studio
- **IQR Method** ($Q_1 - 1.5 \times \text{IQR} \dots Q_3 + 1.5 \times \text{IQR}$) and **Z-Score Method** ($|Z| > 3.0$).
- Remediation actions: Flag with boolean column, Winsorize/Cap at bounds, or Drop rows.

### 5. ⚡ In-Memory DuckDB Analytical SQL Workbench
- Full SQL dialect support: Aggregations, CTEs (`WITH ...`), Window functions (`DENSE_RANK() OVER (...)`), Subqueries.
- Dynamic Query Suggestions generated directly from the dataset's actual schema.
- **Automated Visualization**: Dynamically graphs query results into Bar, Line, Scatter, or Pie charts.

### 6. 💡 Automated Business Insights & Executive Reports
- Rule-based business metric calculations: Revenue, Profit Margins, Average Order Value (AOV), Customer Retention, Regional Performance.
- 1-Click download of standalone **Executive HTML Reports** (printable to PDF), Cleaned Datasets (`.csv`), and Audit Logs.

---

## 🛠️ Technology Stack

- **Backend**: Python 3.12+, FastAPI, Pydantic, Pandas, NumPy, SciPy, DuckDB, PyYAML, Uvicorn
- **Frontend**: Modern Vanilla HTML5, CSS3 (Dark SaaS Theme), JavaScript (ES6+), Chart.js
- **Testing**: pytest, Python Unit Testing Suite

---

## 🚀 Quickstart & Installation

### 1. Clone Repository
```bash
git clone https://github.com/lio-dinesh/DataForge-Analytics.git
cd DataForge-Analytics
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
python run.py
```

Open your browser at **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.
- **Landing Page**: `http://127.0.0.1:8000/`
- **Interactive Workspace**: `http://127.0.0.1:8000/app?demo=true`
- **Swagger API Docs**: `http://127.0.0.1:8000/docs`

---

## 🧪 Running Unit Tests

Run the complete test suite:
```bash
python run_tests.py
```
Or via pytest:
```bash
pytest backend/tests -v
```

---

## 📁 Repository Structure

```text
DataForge-Analytics/
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI Application Entry
│   │   ├── config.py                   # Configuration & Path Management
│   │   ├── api/                        # REST API Endpoints
│   │   │   ├── upload.py               # Ingestion & Preview Router
│   │   │   ├── profiling.py            # Data Profiling Router
│   │   │   ├── quality.py              # Quality Score Router
│   │   │   ├── validation.py           # Schema Validation Router
│   │   │   ├── cleaning.py             # Data Cleaning Router
│   │   │   ├── outlier.py              # Outlier Detection Router
│   │   │   ├── sql.py                  # DuckDB SQL Router
│   │   │   ├── eda.py                  # EDA & Distributions Router
│   │   │   ├── insights.py             # Business Insights Router
│   │   │   └── reports.py              # Report Generation Router
│   │   ├── services/                   # Business Logic & Analytics Services
│   │   ├── schemas/                    # Pydantic Request/Response Models
│   │   └── utils/                      # File Handling, Loggers, Type Inference
│   └── tests/                          # Comprehensive Unit Test Suite
├── frontend/
│   ├── index.html                      # Modern SaaS Landing Page
│   ├── app.html                        # Multi-Studio Analytics Workspace
│   ├── css/styles.css                  # Modern Dark Theme Stylesheet
│   └── js/                             # Client Controllers & Visualizers
├── data/
│   └── raw/demo_sales.csv              # Synthetic Demo E-Commerce Dataset
├── config/
│   ├── pipeline.yaml                   # Configurable Pipeline Settings
│   └── default_schema.yaml             # Schema Validation Rules
├── sql/
│   └── example_queries.sql             # Reference DuckDB SQL Queries
├── requirements.txt                    # Project Dependencies
├── run.py                              # Server Startup Script
└── run_tests.py                        # Test Runner
```

---

## 📄 License
Distributed under the MIT License.
