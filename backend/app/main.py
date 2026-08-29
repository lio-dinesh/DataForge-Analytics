from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pathlib import Path

from backend.app.api.upload import router as upload_router
from backend.app.api.profiling import router as profiling_router
from backend.app.api.quality import router as quality_router
from backend.app.api.validation import router as validation_router
from backend.app.api.cleaning import router as cleaning_router
from backend.app.api.outlier import router as outlier_router
from backend.app.api.sql import router as sql_router
from backend.app.api.eda import router as eda_router
from backend.app.api.insights import router as insights_router
from backend.app.api.reports import router as reports_router
from backend.app.api.bundle import router as bundle_router
from backend.app.api.copilot import router as copilot_router
from backend.app.utils.logger import logger

app = FastAPI(
    title="DataForge Analytics API",
    description="Automated Data Quality, Cleaning & Exploratory Analytics Platform API",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(upload_router, prefix="/api")
app.include_router(profiling_router, prefix="/api")
app.include_router(quality_router, prefix="/api")
app.include_router(validation_router, prefix="/api")
app.include_router(cleaning_router, prefix="/api")
app.include_router(outlier_router, prefix="/api")
app.include_router(sql_router, prefix="/api")
app.include_router(eda_router, prefix="/api")
app.include_router(insights_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(bundle_router, prefix="/api")
app.include_router(copilot_router, prefix="/api")

# Static frontend paths
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "DataForge Analytics",
        "version": "1.0.0"
    }

@app.get("/")
def serve_index():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "DataForge Analytics API is running. Access /docs for API documentation."}

@app.get("/app")
def serve_app():
    app_file = FRONTEND_DIR / "app.html"
    if app_file.exists():
        return FileResponse(app_file)
    return FileResponse(FRONTEND_DIR / "index.html")

logger.info("DataForge Analytics FastAPI initialized successfully.")
