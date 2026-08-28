from fastapi import APIRouter, HTTPException, Query
from backend.app.schemas.validation import DatasetValidationReport
from backend.app.services.validation_service import ValidationService
from backend.app.utils.logger import logger

router = APIRouter(prefix="/validation", tags=["Schema Validation"])

@router.get("/{dataset_id}", response_model=DatasetValidationReport)
async def validate_dataset_schema(
    dataset_id: str,
    dataset_type: str = Query("raw", enum=["raw", "cleaned"])
):
    try:
        report = ValidationService.validate_dataset(dataset_id, dataset_type)
        return report
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
