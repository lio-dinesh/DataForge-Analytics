from fastapi import APIRouter, HTTPException, Query
from typing import Optional, Dict, Any

from backend.app.services.ingestion_service import IngestionService
from backend.app.services.profiling_service import ProfilingService
from backend.app.services.quality_service import QualityService
from backend.app.services.validation_service import ValidationService
from backend.app.services.cleaning_service import CleaningService
from backend.app.services.outlier_service import OutlierService
from backend.app.services.eda_service import EDAService
from backend.app.services.insights_service import InsightsService
from backend.app.services.sql_service import SQLService
from backend.app.schemas.cleaning import CleaningConfig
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
    and business intelligence in a single in-memory pass.
    """
    try:
        # 1. Load Raw Dataset once
        raw_df = IngestionService.get_dataset_df(dataset_id, "raw")
        
        # 2. In-memory Profiling, Quality & Schema Validation
        profile_raw = ProfilingService.profile_dataset(raw_df, dataset_id, "raw")
        quality_report = QualityService.evaluate_quality(raw_df, dataset_id, "raw")
        validation_report = ValidationService.validate_schema(raw_df, dataset_id)

        # 3. In-memory Automated Cleaning
        cleaning_result = CleaningService.clean_dataset(dataset_id, CleaningConfig())

        # 4. In-memory Cleaned Analytics
        cleaned_df = IngestionService.get_dataset_df(dataset_id, "cleaned")
        profile_cleaned = ProfilingService.profile_dataset(cleaned_df, dataset_id, "cleaned")
        eda_summary = EDAService.generate_eda_summary(cleaned_df, dataset_id)
        insights = InsightsService.generate_business_insights(cleaned_df, dataset_id)
        outliers = OutlierService.detect_outliers(cleaned_df, dataset_id, outlier_method)
        sql_examples = SQLService.get_example_queries(dataset_id)

        logger.info(f"Analytics bundle processed in single pass for dataset '{dataset_id}'")

        metadata = {
            "dataset_id": dataset_id,
            "original_filename": f"{dataset_id}.csv",
            "row_count": int(len(raw_df)),
            "column_count": int(len(raw_df.columns)),
            "has_cleaned_version": True
        }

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
