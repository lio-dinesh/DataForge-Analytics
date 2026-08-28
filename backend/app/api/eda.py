from fastapi import APIRouter, HTTPException, Query
from backend.app.schemas.eda import EDASummary
from backend.app.services.eda_service import EDAService
from backend.app.utils.logger import logger

router = APIRouter(prefix="/eda", tags=["Exploratory Data Analysis"])

@router.get("/{dataset_id}", response_model=EDASummary)
async def get_eda_summary(
    dataset_id: str,
    dataset_type: str = Query("cleaned", enum=["raw", "cleaned"])
):
    try:
        eda = EDAService.generate_eda(dataset_id, dataset_type)
        return eda
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"EDA summary error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
