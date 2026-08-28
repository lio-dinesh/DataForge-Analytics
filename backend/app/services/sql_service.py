import time
import duckdb
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional

from backend.app.schemas.sql import SQLQueryRequest, SQLQueryResult, ExampleQuery
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.type_inference import infer_column_type
from backend.app.utils.logger import logger

class SQLService:
    @staticmethod
    def execute_query(dataset_id: str, req: SQLQueryRequest) -> SQLQueryResult:
        start_time = time.time()
        
        try:
            # Load DataFrames
            df_raw = IngestionService.get_dataset_df(dataset_id, "raw")
            df_cleaned = IngestionService.get_dataset_df(dataset_id, "cleaned")

            # Create DuckDB connection
            con = duckdb.connect(database=":memory:")
            
            # Register tables
            con.register("dataset_raw", df_raw)
            con.register("dataset_cleaned", df_cleaned)
            
            # Default table alias
            active_df = df_cleaned if req.dataset_type == "cleaned" else df_raw
            con.register("dataset", active_df)

            # Query execution
            query_str = req.query.strip()
            # Clean trailing semicolons if any
            if query_str.endswith(";"):
                query_str = query_str[:-1]

            result_df = con.execute(query_str).fetchdf()
            execution_time_ms = round((time.time() - start_time) * 1000, 2)

            # Limit rows if exceeded
            total_res_rows = len(result_df)
            if total_res_rows > req.limit:
                result_df = result_df.head(req.limit)

            columns = list(result_df.columns)
            col_types = {col: infer_column_type(result_df[col]) for col in columns}

            # Suggest visualization
            chart_suggestion = SQLService._suggest_chart_type(result_df, col_types)

            # Convert to dict cleanly
            records = result_df.replace({np.nan: None}).to_dict(orient="records")

            return SQLQueryResult(
                success=True,
                columns=columns,
                column_types=col_types,
                data=records,
                row_count=total_res_rows,
                execution_time_ms=execution_time_ms,
                error=None,
                suggested_chart_type=chart_suggestion
            )

        except Exception as e:
            execution_time_ms = round((time.time() - start_time) * 1000, 2)
            logger.error(f"SQL execution error for dataset {dataset_id}: {str(e)}")
            return SQLQueryResult(
                success=False,
                columns=[],
                column_types={},
                data=[],
                row_count=0,
                execution_time_ms=execution_time_ms,
                error=str(e),
                suggested_chart_type=None
            )

    @staticmethod
    def _suggest_chart_type(df: pd.DataFrame, col_types: Dict[str, str]) -> str:
        if len(df) == 0 or len(df.columns) < 2:
            return "table"

        cols = list(df.columns)
        types = [col_types.get(c, "text") for c in cols]

        # 2 columns: Date + Numeric -> Line
        if len(cols) == 2:
            if ("datetime" in types) and any("numeric" in t for t in types):
                return "line"
            if any(t in ["category", "text"] for t in types) and any("numeric" in t for t in types):
                return "bar"
            if types[0] in ["numeric_integer", "numeric_float"] and types[1] in ["numeric_integer", "numeric_float"]:
                return "scatter"

        # 3 columns: Date + Category + Numeric -> Multi-line
        if len(cols) == 3 and "datetime" in types and any("numeric" in t for t in types):
            return "line"

        # Multiple numerics with a category -> Bar
        if any(t in ["category", "text"] for t in types) and sum(1 for t in types if "numeric" in t) >= 1:
            return "bar"

        return "table"

    @staticmethod
    def get_example_queries(dataset_id: str) -> List[ExampleQuery]:
        df = IngestionService.get_dataset_df(dataset_id, "cleaned")
        cols = [c.lower() for c in df.columns]
        
        examples: List[ExampleQuery] = [
            ExampleQuery(
                title="1. Dataset Head & Schema Check",
                description="Inspect the first 10 records and column values from the cleaned dataset.",
                category="Exploration",
                sql="SELECT * FROM dataset LIMIT 10;"
            ),
            ExampleQuery(
                title="2. Record Count & Aggregation Summary",
                description="Calculate the total row count and general summary metrics.",
                category="Summary",
                sql="SELECT count(*) AS total_records FROM dataset;"
            )
        ]

        # E-commerce / Sales queries
        has_revenue = any(c in cols for c in ["revenue", "sales", "total_amount", "amount", "total_price"])
        has_category = any(c in cols for c in ["category", "product_category", "dept", "department"])
        has_profit = any(c in cols for c in ["profit", "margin", "net_profit"])
        has_date = any(c in cols for c in ["order_date", "date", "created_at", "transaction_date"])
        has_customer = any(c in cols for c in ["customer_id", "customer_name", "user_id", "client_id"])
        has_region = any(c in cols for c in ["region", "country", "state", "city", "location"])

        rev_col = next((c for c in df.columns if c.lower() in ["revenue", "sales", "total_amount", "amount", "total_price"]), "revenue")
        cat_col = next((c for c in df.columns if c.lower() in ["category", "product_category", "department"]), "category")
        prof_col = next((c for c in df.columns if c.lower() in ["profit", "margin", "net_profit"]), "profit")
        date_col = next((c for c in df.columns if c.lower() in ["order_date", "date", "created_at", "transaction_date"]), "order_date")
        cust_col = next((c for c in df.columns if c.lower() in ["customer_id", "customer_name", "user_id"]), "customer_id")
        reg_col = next((c for c in df.columns if c.lower() in ["region", "country", "state", "location"]), "region")

        if has_revenue and has_category:
            examples.append(ExampleQuery(
                title="3. Total Revenue & Order Count by Category",
                description="Aggregates revenue and order volume by category, ranked from highest to lowest.",
                category="Sales Analytics",
                sql=f"""SELECT 
    {cat_col},
    COUNT(*) AS total_orders,
    ROUND(SUM({rev_col}), 2) AS total_revenue,
    ROUND(AVG({rev_col}), 2) AS avg_order_value
FROM dataset
GROUP BY {cat_col}
ORDER BY total_revenue DESC;"""
            ))

        if has_revenue and has_profit and has_category:
            examples.append(ExampleQuery(
                title="4. Profit Margin Analysis by Category",
                description="Computes total revenue, total profit, and gross profit margin % per category.",
                category="Financial Analytics",
                sql=f"""SELECT 
    {cat_col},
    ROUND(SUM({rev_col}), 2) AS total_revenue,
    ROUND(SUM({prof_col}), 2) AS total_profit,
    ROUND((SUM({prof_col}) / NULLIF(SUM({rev_col}), 0)) * 100, 2) AS profit_margin_pct
FROM dataset
GROUP BY {cat_col}
ORDER BY profit_margin_pct DESC;"""
            ))

        if has_date and has_revenue:
            examples.append(ExampleQuery(
                title="5. Monthly Sales Revenue Trend",
                description="Time-series monthly revenue aggregation.",
                category="Time Series",
                sql=f"""SELECT 
    SUBSTRING(CAST({date_col} AS VARCHAR), 1, 7) AS order_month,
    COUNT(*) AS orders_count,
    ROUND(SUM({rev_col}), 2) AS monthly_revenue
FROM dataset
GROUP BY order_month
ORDER BY order_month ASC;"""
            ))

        if has_customer and has_revenue:
            examples.append(ExampleQuery(
                title="6. Top 10 High-Value Customers (Window Ranking)",
                description="Identifies top customer accounts using analytical window functions.",
                category="Customer Analytics",
                sql=f"""WITH customer_summary AS (
    SELECT 
        {cust_col},
        COUNT(*) AS total_purchases,
        ROUND(SUM({rev_col}), 2) AS total_spent,
        ROUND(AVG({rev_col}), 2) AS avg_ticket
    FROM dataset
    GROUP BY {cust_col}
)
SELECT 
    DENSE_RANK() OVER (ORDER BY total_spent DESC) AS spending_rank,
    {cust_col},
    total_purchases,
    total_spent,
    avg_ticket
FROM customer_summary
LIMIT 10;"""
            ))

        if has_region and has_revenue:
            examples.append(ExampleQuery(
                title="7. Regional Revenue & Market Share CTE",
                description="Uses a Common Table Expression (CTE) to calculate regional contribution percentage.",
                category="Advanced SQL",
                sql=f"""WITH total_market AS (
    SELECT SUM({rev_col}) AS grand_total FROM dataset
),
regional_sales AS (
    SELECT 
        {reg_col},
        SUM({rev_col}) AS regional_revenue
    FROM dataset
    GROUP BY {reg_col}
)
SELECT 
    r.{reg_col},
    ROUND(r.regional_revenue, 2) AS revenue,
    ROUND((r.regional_revenue / t.grand_total) * 100, 2) AS market_share_pct
FROM regional_sales r
CROSS JOIN total_market t
ORDER BY revenue DESC;"""
            ))

        return examples
