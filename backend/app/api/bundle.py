from fastapi import APIRouter, HTTPException, Query
from typing import Optional, Dict, Any

from backend.app.services.ingestion_service import IngestionService
from backend.app.services.profiling_service import ProfilingService
from backend.app.services.quality_score_service import QualityScoreService
from backend.app.services.validation_service import ValidationService
from backend.app.services.cleaning_service import CleaningService
from backend.app.services.outlier_service import OutlierService
from backend.app.services.eda_service import EDAService
from backend.app.services.insight_service import InsightService
from backend.app.services.sql_service import SQLService
from backend.app.schemas.cleaning import CleaningConfig
from backend.app.schemas.outlier import OutlierDetectionConfig
from backend.app.utils.logger import logger

router = APIRouter(prefix="/analytics", tags=["Analytics Bundle"])

@router.get("/bundle/{dataset_id}")
def get_analytics_bundle(
    dataset_id: str,
    outlier_method: str = "iqr"
):
    """
    Blazing fast unified analytics engine.
    Executes all profiling, quality evaluation, cleaning, EDA, outliers, 
    and business intelligence in a single pass.
    """
    try:
        # 1. Raw Dataset Profiling, Quality & Schema Validation
        profile_raw = ProfilingService.profile_dataset(dataset_id, "raw")
        quality_report = QualityScoreService.assess_quality(dataset_id, "raw")
        validation_report = ValidationService.validate_dataset(dataset_id, "raw")

        # 2. Automated Cleaning Pipeline
        cleaning_result = CleaningService.clean_dataset(dataset_id, CleaningConfig())

        # 3. Cleaned Dataset Analytics
        profile_cleaned = ProfilingService.profile_dataset(dataset_id, "cleaned")
        eda_summary = EDAService.generate_eda(dataset_id, "cleaned")
        insights = InsightService.generate_insights(dataset_id, "cleaned")
        
        # Outlier Detection
        outlier_cfg = OutlierDetectionConfig(method=outlier_method.upper())
        outliers = OutlierService.detect_outliers(dataset_id, "cleaned", outlier_cfg)
        
        # SQL Examples
        sql_examples = SQLService.get_example_queries(dataset_id)

        # Metadata
        metadata = {
            "dataset_id": dataset_id,
            "original_filename": f"{dataset_id}.csv",
            "row_count": profile_raw.total_rows,
            "column_count": profile_raw.total_columns,
            "has_cleaned_version": True
        }

        logger.info(f"Analytics bundle processed successfully for dataset '{dataset_id}'")

        return {
            "dataset_id": dataset_id,
            "metadata": metadata,
            "profile_raw": profile_raw,
            "profile_cleaned": profile_cleaned,
            "quality_report": quality_report,
            "validation_report": validation_report,
            "cleaning_result": cleaning_result,
            "eda_summary": eda_summary,
            "insights": insights,
            "outliers": outliers,
            "sql_examples": sql_examples
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Bundle processing error for dataset '{dataset_id}': {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analytics processing failed: {str(e)}")
