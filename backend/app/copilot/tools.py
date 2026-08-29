import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional

from backend.app.services.ingestion_service import IngestionService
from backend.app.services.profiling_service import ProfilingService
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.profiling_service import ProfilingService
from backend.app.services.quality_score_service import QualityScoreService
from backend.app.services.outlier_service import OutlierService
from backend.app.services.eda_service import EDAService
from backend.app.services.sql_service import SQLService
from backend.app.schemas.sql import SQLQueryRequest
from backend.app.copilot.security import SQLValidator
from backend.app.utils.type_inference import clean_convertible_string_to_numeric

class CopilotTools:
    @staticmethod
    def get_dataset_summary(dataset_id: str) -> Dict[str, Any]:
        profile = ProfilingService.profile_dataset(dataset_id, "cleaned")
        return {
            "dataset_id": dataset_id,
            "total_rows": profile.total_rows,
            "total_columns": profile.total_columns,
            "columns": [c.name for c in profile.columns],
            "numeric_columns": [c.name for c in profile.columns if "numeric" in c.inferred_type],
            "categorical_columns": [c.name for c in profile.columns if c.inferred_type in ["category", "text"]],
            "datetime_columns": [c.name for c in profile.columns if c.inferred_type == "datetime"],
            "missing_count": profile.total_missing_cells,
            "missing_percentage": profile.overall_missing_percentage,
            "duplicate_count": profile.duplicate_rows_count
        }

    @staticmethod
    def get_quality_report(dataset_id: str) -> Dict[str, Any]:
        report = QualityScoreService.assess_quality(dataset_id, "cleaned")
        return report.model_dump()

    @staticmethod
    def get_outlier_report(dataset_id: str, method: str = "iqr") -> Dict[str, Any]:
        report = OutlierService.detect_outliers(dataset_id, "cleaned")
        return report.model_dump()

    @staticmethod
    def get_eda_summary(dataset_id: str) -> Dict[str, Any]:
        summary = EDAService.generate_eda(dataset_id, "cleaned")
        return summary.model_dump()

    @staticmethod
    def run_safe_sql(dataset_id: str, query_str: str) -> Dict[str, Any]:
        is_valid, sanitized_sql = SQLValidator.validate_and_sanitize(query_str)
        if not is_valid:
            return {"success": False, "error": sanitized_sql, "data": []}

        req = SQLQueryRequest(query=sanitized_sql, dataset_type="cleaned")
        res = SQLService.execute_query(dataset_id, req)
        return res.model_dump()

    @staticmethod
    def run_aggregation(dataset_id: str, group_col: str, target_col: str, agg_func: str = "sum") -> Dict[str, Any]:
        df = IngestionService.get_dataset_df(dataset_id, "cleaned")
        if group_col not in df.columns or target_col not in df.columns:
            return {"success": False, "error": "Specified column not found in dataset."}

        df_target = clean_convertible_string_to_numeric(df[target_col])
        grouped = df.groupby(group_col)[target_col].agg(agg_func.lower()).reset_index()
        grouped.columns = [group_col, f"{agg_func.lower()}_{target_col}"]
        grouped = grouped.sort_values(by=grouped.columns[1], ascending=False)

        records = grouped.head(50).replace({np.nan: None}).to_dict(orient="records")
        return {
            "success": True,
            "columns": list(grouped.columns),
            "data": records,
            "row_count": len(grouped)
        }
