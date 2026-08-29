import re
from typing import Dict, Any

class IntentDetector:
    @staticmethod
    def detect_intent(message: str, context: Dict[str, Any]) -> str:
        msg = message.lower().strip()

        if any(w in msg for w in ["quality score", "quality issues", "health score", "defects"]):
            return "DATA_QUALITY"

        if any(w in msg for w in ["missing", "null", "blank", "empty"]):
            return "MISSING_VALUES"

        if any(w in msg for w in ["duplicate", "duplicated", "repeats"]):
            return "DUPLICATES"

        if any(w in msg for w in ["outlier", "outliers", "extreme value", "anomalies"]):
            return "OUTLIERS"

        if any(w in msg for w in ["cleaning", "cleaned", "remediated", "imputed", "transformations"]):
            return "CLEANING"

        if any(w in msg for w in ["explain", "why did", "how does"]):
            return "EXPLAIN"

        if any(w in msg for w in ["trend", "monthly", "over time", "timeline", "by date", "by month"]):
            return "TREND_ANALYSIS"

        if any(w in msg for w in ["highest", "top", "best", "total", "sum", "average", "avg", "max", "min", "most", "revenue", "profit", "sales"]):
            return "AGGREGATION"

        if any(w in msg for w in ["compare", "vs", "versus", "difference between"]):
            return "COMPARISON"

        if any(w in msg for w in ["sql", "query", "select *"]):
            return "SQL_GENERATION"

        if any(w in msg for w in ["overview", "rows", "columns", "summary", "how many records", "dataset"]):
            return "DATASET_OVERVIEW"

        return "GENERAL_DATA_QUESTION"
