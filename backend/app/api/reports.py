import io
import pandas as pd
from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import FileResponse, StreamingResponse
from backend.app.schemas.reports import ReportGenerateRequest, ReportGenerateResponse
from backend.app.services.report_service import ReportService
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.quality_score_service import QualityScoreService
from backend.app.config import REPORTS_DIR
from backend.app.utils.file_handler import get_raw_filepath, get_processed_filepath
from backend.app.utils.logger import logger

router = APIRouter(prefix="/reports", tags=["Report Generation & Downloads"])

@router.post("/{dataset_id}/generate", response_model=ReportGenerateResponse)
async def generate_report(
    dataset_id: str,
    title: str = Query("DataForge Analytics — Executive Report")
):
    try:
        response = ReportService.generate_html_report(dataset_id, title)
        return response
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Report generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/download/{dataset_id}/html")
async def download_html_report(dataset_id: str):
    try:
        report_file = REPORTS_DIR / f"{dataset_id}_report.html"
        if not report_file.exists():
            # Auto-generate if not yet present
            ReportService.generate_html_report(dataset_id)
            
        if not report_file.exists():
            raise HTTPException(status_code=404, detail="Report not found")
            
        return FileResponse(
            path=report_file,
            filename=f"DataForge_Report_{dataset_id}.html",
            media_type="text/html"
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating/downloading HTML report for '{dataset_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {str(e)}")

@router.get("/download/{dataset_id}/cleaned")
async def download_cleaned_csv(dataset_id: str):
    try:
        path = get_processed_filepath(dataset_id, "cleaned")
        if not path or not path.exists():
            # Fallback to raw if not cleaned
            path = get_raw_filepath(dataset_id)
        if not path or not path.exists():
            raise HTTPException(status_code=404, detail="Dataset file not found")
            
        return FileResponse(
            path=path,
            filename=f"cleaned_dataset_{dataset_id}.csv",
            media_type="text/csv"
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error downloading cleaned CSV for '{dataset_id}': {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/download/{dataset_id}/raw")
async def download_raw_csv(dataset_id: str):
    try:
        path = get_raw_filepath(dataset_id)
        if not path or not path.exists():
            raise HTTPException(status_code=404, detail="Raw dataset not found")
            
        return FileResponse(
            path=path,
            filename=f"raw_dataset_{dataset_id}.csv",
            media_type="text/csv"
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error downloading raw CSV for '{dataset_id}': {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/download/{dataset_id}/quality_csv")
async def download_quality_issues_csv(dataset_id: str):
    try:
        quality_rep = QualityScoreService.assess_quality(dataset_id, "raw")
        issues_data = [
            {
                "issue_id": iss.id,
                "dimension": iss.dimension,
                "severity": iss.severity,
                "column": iss.column or "Dataset-level",
                "affected_rows": iss.affected_rows,
                "affected_percentage": iss.affected_percentage,
                "issue_type": iss.issue_type,
                "message": iss.message,
                "suggested_action": iss.suggested_action
            }
            for iss in quality_rep.issues
        ]
        df_issues = pd.DataFrame(issues_data)
        
        stream = io.StringIO()
        df_issues.to_csv(stream, index=False)
        
        response = Response(content=stream.getvalue(), media_type="text/csv")
        response.headers["Content-Disposition"] = f"attachment; filename=quality_issues_{dataset_id}.csv"
        return response
    except Exception as e:
        logger.error(f"Quality CSV export error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
