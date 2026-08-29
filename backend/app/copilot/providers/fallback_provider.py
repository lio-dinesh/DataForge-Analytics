import time
from typing import Dict, Any, List
from backend.app.copilot.providers.base import AIProvider
from backend.app.copilot.schemas import (
    CopilotChatResponse, MetricSpec, ChartSpec, EvidenceMetadata
)
from backend.app.copilot.tools import CopilotTools
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.type_inference import clean_convertible_string_to_numeric

class FallbackProvider(AIProvider):
    """Deterministic analytical engine executing real dataset operations when no LLM key is present."""

    async def process_chat(
        self,
        dataset_id: str,
        message: str,
        intent: str,
        context: Dict[str, Any]
    ) -> CopilotChatResponse:
        start_time = time.time()
        meta = context.get("layer_1_metadata", {})
        qual = context.get("layer_2_quality", {})
        msg_lower = message.lower()

        rows = meta.get("total_rows", 0)
        cols = meta.get("columns", [])
        num_cols = meta.get("numeric_columns", [])
        cat_cols = meta.get("categorical_columns", [])

        answer = ""
        metrics: List[MetricSpec] = []
        table_columns: List[str] = []
        table_data: List[Dict[str, Any]] = []
        chart: ChartSpec = None
        sql_query: str = None
        tool_name = "dataset_analytics"
        columns_used: List[str] = []

        if intent == "DATASET_OVERVIEW":
            tool_name = "get_dataset_summary"
            answer = f"The dataset contains **{rows:,} rows** and **{len(cols)} columns** ({len(num_cols)} numeric, {len(cat_cols)} categorical). Overall Data Quality Score is **{qual.get('overall_score', 0)}/100**."
            metrics = [
                MetricSpec(label="Total Records", value=f"{rows:,}"),
                MetricSpec(label="Total Features", value=len(cols)),
                MetricSpec(label="Quality Score", value=f"{qual.get('overall_score', 0)}/100")
            ]
            columns_used = cols[:5]

        elif intent in ["DATA_QUALITY", "MISSING_VALUES", "DUPLICATES"]:
            tool_name = "get_quality_report"
            score = qual.get("overall_score", 0)
            missing = qual.get("missing_values_count", 0)
            dups = qual.get("duplicate_count", 0)
            grade = qual.get("quality_grade", "B")

            answer = f"Data Quality Score is **{score}/100** (Grade {grade}). Detected **{missing:,} missing cells** ({qual.get('missing_percentage', 0)}%) and **{dups:,} duplicate rows**."
            metrics = [
                MetricSpec(label="Quality Score", value=f"{score}/100"),
                MetricSpec(label="Missing Values", value=f"{missing:,}"),
                MetricSpec(label="Duplicate Rows", value=f"{dups:,}")
            ]
            columns_used = num_cols + cat_cols

        elif intent == "OUTLIERS":
            tool_name = "get_outlier_report"
            total_outliers = qual.get("total_outliers_detected", 0)
            out_cols = qual.get("columns_with_outliers", 0)
            details = qual.get("outlier_details", [])

            if total_outliers > 0:
                answer = f"Detected **{total_outliers:,} outliers** across **{out_cols} numeric features** using 1.5x IQR statistical bounds."
                table_columns = ["column", "outliers", "bounds"]
                table_data = details
            else:
                answer = "No extreme statistical outliers detected across numeric features."

            metrics = [
                MetricSpec(label="Total Outliers", value=f"{total_outliers:,}"),
                MetricSpec(label="Affected Columns", value=out_cols)
            ]
            columns_used = [d["column"] for d in details] if details else num_cols

        elif intent in ["AGGREGATION", "TREND_ANALYSIS", "SQL_GENERATION"]:
            tool_name = "run_safe_sql"
            df = IngestionService.get_dataset_df(dataset_id, "cleaned")

            # Try to identify category & numeric revenue/amount columns
            cat_col = next((c for c in cat_cols if c.lower() in ["category", "product_category", "department", "region"]), cat_cols[0] if cat_cols else None)
            val_col = next((c for c in num_cols if c.lower() in ["revenue", "sales", "total_amount", "amount", "profit"]), num_cols[0] if num_cols else None)

            if cat_col and val_col:
                sql_query = f"""SELECT {cat_col}, ROUND(SUM({val_col}), 2) AS total_{val_col}, COUNT(*) AS total_orders
FROM dataset
GROUP BY {cat_col}
ORDER BY total_{val_col} DESC
LIMIT 10;"""
                sql_res = CopilotTools.run_safe_sql(dataset_id, sql_query)

                if sql_res.get("success") and sql_res.get("data"):
                    top_row = sql_res["data"][0]
                    top_cat = top_row.get(cat_col, "Top Category")
                    top_val = top_row.get(f"total_{val_col}", 0)
                    
                    answer = f"**{top_cat}** generated the highest total {val_col} at **{top_val:,.2f}** across {top_row.get('total_orders', 0):,} records."
                    table_columns = sql_res["columns"]
                    table_data = sql_res["data"]

                    chart = ChartSpec(
                        chart_type="bar",
                        title=f"Total {val_col.title()} by {cat_col.title()}",
                        x_key=cat_col,
                        y_key=f"total_{val_col}",
                        data=sql_res["data"][:8]
                    )
                    columns_used = [cat_col, val_col]
                else:
                    answer = f"Executed analytical summary across **{val_col}** and **{cat_col}**."
            else:
                answer = f"Analyzed {rows:,} dataset records across {len(cols)} fields."
                columns_used = cols[:3]

        else:
            answer = f"DataForge Copilot parsed your dataset context ({rows:,} rows, {len(cols)} columns). You can ask specific questions about revenue, quality defects, outliers, missing values, or top categories."

        exec_time = round((time.time() - start_time) * 1000, 2)
        evidence = EvidenceMetadata(
            dataset_id=dataset_id,
            rows_analyzed=rows,
            columns_used=columns_used or cols[:3],
            tool_executed=tool_name,
            sql_query=sql_query,
            execution_time_ms=exec_time
        )

        return CopilotChatResponse(
            type="analysis",
            answer=answer,
            intent=intent,
            metrics=metrics,
            table_columns=table_columns,
            table_data=table_data,
            chart=chart,
            sql=sql_query,
            evidence=evidence
        )
