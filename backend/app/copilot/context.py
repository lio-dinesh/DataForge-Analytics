from typing import Dict, Any, List, Optional
from backend.app.copilot.tools import CopilotTools

class DatasetContextManager:
    @staticmethod
    def build_context(dataset_id: str) -> Dict[str, Any]:
        """Extracts multi-layered metadata context for prompt construction."""
        summary = CopilotTools.get_dataset_summary(dataset_id)
        quality = CopilotTools.get_quality_report(dataset_id)
        outliers = CopilotTools.get_outlier_report(dataset_id)
        eda = CopilotTools.get_eda_summary(dataset_id)

        # Extract KPI metrics if present in domain analytics
        kpis = {}
        if eda.get("domain_analytics") and eda["domain_analytics"].get("kpis"):
            kpis = eda["domain_analytics"]["kpis"]

        return {
            "dataset_id": dataset_id,
            "layer_1_metadata": {
                "total_rows": summary["total_rows"],
                "total_columns": summary["total_columns"],
                "columns": summary["columns"],
                "numeric_columns": summary["numeric_columns"],
                "categorical_columns": summary["categorical_columns"],
                "datetime_columns": summary["datetime_columns"]
            },
            "layer_2_quality": {
                "overall_score": quality.get("overall_score", 0),
                "quality_grade": quality.get("quality_grade", "N/A"),
                "missing_values_count": summary["missing_count"],
                "missing_percentage": summary["missing_percentage"],
                "duplicate_count": summary["duplicate_count"],
                "total_outliers_detected": outliers.get("total_outliers_detected", 0),
                "columns_with_outliers": outliers.get("columns_with_outliers_count", 0),
                "outlier_details": [
                    {
                        "column": d["column_name"],
                        "outliers": d["outlier_count"],
                        "bounds": [d["lower_bound"], d["upper_bound"]]
                    }
                    for d in outliers.get("details", []) if d.get("outlier_count", 0) > 0
                ]
            },
            "layer_3_analytics": {
                "kpis": kpis,
                "insights_count": len(eda.get("insights", [])),
                "insights_headlines": [i.get("headline") for i in eda.get("insights", [])[:5]]
            }
        }
