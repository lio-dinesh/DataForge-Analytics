from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from typing import Optional
from backend.app.schemas.dataset import DatasetMetadata, DatasetPreviewResponse, DatasetFilterRequest
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.file_handler import validate_file_extension
from backend.app.utils.logger import logger

router = APIRouter(prefix="/upload", tags=["Upload & Dataset Ingestion"])

@router.post("", response_model=DatasetMetadata)
async def upload_dataset(file: UploadFile = File(...)):
    if not validate_file_extension(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format. Supported extensions are .csv, .xlsx, .xls"
        )
    
    try:
        content = await file.read()
        metadata = IngestionService.ingest_uploaded_file(content, file.filename)
        return metadata
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/demo", response_model=DatasetMetadata)
async def load_demo_dataset():
    try:
        metadata = IngestionService.load_demo_dataset()
        return metadata
    except Exception as e:
        logger.error(f"Demo loading failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/preview/{dataset_id}", response_model=DatasetPreviewResponse)
async def get_dataset_preview(
    dataset_id: str,
    dataset_type: str = Query("raw", enum=["raw", "cleaned"]),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    sort_column: Optional[str] = None,
    sort_order: str = Query("asc", enum=["asc", "desc"]),
    search: Optional[str] = None
):
    try:
        preview = IngestionService.preview_dataset(
            dataset_id=dataset_id,
            dataset_type=dataset_type,
            page=page,
            page_size=page_size,
            sort_column=sort_column,
            sort_order=sort_order,
            search_query=search
        )
        return preview
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Preview error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
