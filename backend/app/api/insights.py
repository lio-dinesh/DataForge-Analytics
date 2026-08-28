from fastapi import APIRouter, HTTPException, Query
from typing import List
from backend.app.schemas.reports import InsightItem
from backend.app.services.insight_service import InsightService
from backend.app.utils.logger import logger

router = APIRouter(prefix="/insights", tags=["Automated Insights"])

@router.get("/{dataset_id}", response_model=List[InsightItem])
async def get_dataset_insights(
    dataset_id: str,
    dataset_type: str = Query("cleaned", enum=["raw", "cleaned"])
):
    try:
        insights = InsightService.generate_insights(dataset_id, dataset_type)
        return insights
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Insight generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
