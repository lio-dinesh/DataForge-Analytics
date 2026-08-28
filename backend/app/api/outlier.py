from fastapi import APIRouter, HTTPException, Query, Body
from backend.app.schemas.outlier import OutlierDetectionConfig, OutlierAnalysisReport, OutlierRemediationRequest
from backend.app.services.outlier_service import OutlierService
from backend.app.utils.logger import logger

router = APIRouter(prefix="/outlier", tags=["Outlier Analysis & Remediation"])

@router.post("/{dataset_id}/detect", response_model=OutlierAnalysisReport)
async def detect_outliers(
    dataset_id: str,
    dataset_type: str = Query("cleaned", enum=["raw", "cleaned"]),
    config: OutlierDetectionConfig = Body(default_factory=OutlierDetectionConfig)
):
    try:
        report = OutlierService.detect_outliers(dataset_id, dataset_type, config)
        return report
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Outlier detection error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{dataset_id}/remediate")
async def remediate_outliers(
    dataset_id: str,
    req: OutlierRemediationRequest
):
    try:
        result = OutlierService.remediate_outliers(dataset_id, req)
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Outlier remediation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
