from fastapi import APIRouter, HTTPException, Query
from backend.app.schemas.quality import DataQualityReport
from backend.app.services.quality_score_service import QualityScoreService
from backend.app.utils.logger import logger

router = APIRouter(prefix="/quality", tags=["Data Quality & Scoring"])

@router.get("/{dataset_id}", response_model=DataQualityReport)
async def get_data_quality_report(
    dataset_id: str,
    dataset_type: str = Query("raw", enum=["raw", "cleaned"])
):
    try:
        report = QualityScoreService.assess_quality(dataset_id, dataset_type)
        return report
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Quality assessment error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
