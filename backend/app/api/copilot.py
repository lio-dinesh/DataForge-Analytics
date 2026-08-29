from fastapi import APIRouter, HTTPException, Depends
from backend.app.copilot.schemas import (
    CopilotChatRequest, CopilotChatResponse, ExplainRequest, QuickPromptResponse
)
from backend.app.copilot.orchestrator import CopilotOrchestrator
from backend.app.copilot.context import DatasetContextManager
from backend.app.utils.logger import logger

router = APIRouter(prefix="/copilot", tags=["DataForge Copilot"])

@router.post("/chat", response_model=CopilotChatResponse)
async def chat_with_copilot(req: CopilotChatRequest):
    """Primary chat endpoint for DataForge Copilot AI Data Analyst."""
    try:
        response = await CopilotOrchestrator.chat(req)
        return response
    except Exception as e:
        logger.error(f"Copilot chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Copilot engine error: {str(e)}")

@router.post("/explain", response_model=CopilotChatResponse)
def explain_feature(req: ExplainRequest):
    """Provides inline Copilot explanations for quality scores, outliers, cleaning rules, and metrics."""
    try:
        response = CopilotOrchestrator.explain_feature(req)
        return response
    except Exception as e:
        logger.error(f"Copilot explain error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Copilot explain error: {str(e)}")

@router.get("/quick-prompts/{dataset_id}", response_model=QuickPromptResponse)
def get_quick_prompts(dataset_id: str):
    """Retrieves dataset-specific quick prompt suggestions for the Copilot UI."""
    try:
        return CopilotOrchestrator.get_quick_prompts(dataset_id)
    except Exception as e:
        logger.error(f"Copilot quick prompts error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Quick prompts error: {str(e)}")

@router.get("/context/{dataset_id}")
def get_dataset_context(dataset_id: str):
    """Retrieves structured multi-layer dataset metadata context."""
    try:
        return DatasetContextManager.build_context(dataset_id)
    except Exception as e:
        logger.error(f"Copilot context error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Context error: {str(e)}")
