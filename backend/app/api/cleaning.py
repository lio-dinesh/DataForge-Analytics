from fastapi import APIRouter, HTTPException, Body
from backend.app.schemas.cleaning import CleaningConfig, CleaningResult
from backend.app.services.cleaning_service import CleaningService
from backend.app.utils.logger import logger

router = APIRouter(prefix="/cleaning", tags=["Data Cleaning Pipeline"])

@router.post("/{dataset_id}", response_model=CleaningResult)
async def clean_dataset(
    dataset_id: str,
    config: CleaningConfig = Body(default_factory=CleaningConfig)
):
    try:
        result = CleaningService.clean_dataset(dataset_id, config)
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Cleaning execution error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{dataset_id}/default-config", response_model=CleaningConfig)
async def get_default_cleaning_config(dataset_id: str):
    return CleaningConfig()
