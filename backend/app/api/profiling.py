from fastapi import APIRouter, HTTPException, Query
from backend.app.schemas.profiling import DatasetProfile
from backend.app.services.profiling_service import ProfilingService
from backend.app.utils.logger import logger

router = APIRouter(prefix="/profiling", tags=["Data Profiling"])

@router.get("/{dataset_id}", response_model=DatasetProfile)
async def get_dataset_profile(
    dataset_id: str,
    dataset_type: str = Query("raw", enum=["raw", "cleaned"])
):
    try:
        profile = ProfilingService.profile_dataset(dataset_id, dataset_type)
        return profile
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Profiling error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
