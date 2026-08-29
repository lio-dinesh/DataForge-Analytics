from typing import Dict, Any, List
from backend.app.copilot.schemas import (
    CopilotChatRequest, CopilotChatResponse, ExplainRequest, QuickPromptItem, QuickPromptResponse
)
from backend.app.copilot.context import DatasetContextManager
from backend.app.copilot.intent import IntentDetector
from backend.app.copilot.providers.factory import ProviderFactory
from backend.app.copilot.tools import CopilotTools

class CopilotOrchestrator:
    @staticmethod
    async def chat(req: CopilotChatRequest) -> CopilotChatResponse:
        context = DatasetContextManager.build_context(req.dataset_id)
        intent = IntentDetector.detect_intent(req.message, context)
        provider = ProviderFactory.get_provider()
        
        response = await provider.process_chat(
            dataset_id=req.dataset_id,
            message=req.message,
            intent=intent,
            context=context
        )
        return response

    @staticmethod
    def explain_feature(req: ExplainRequest) -> CopilotChatResponse:
        context = DatasetContextManager.build_context(req.dataset_id)
        qual = context.get("layer_2_quality", {})

        answer = ""
        if req.feature_type == "quality_score":
            score = qual.get("overall_score", 0)
            missing = qual.get("missing_percentage", 0)
            dups = qual.get("duplicate_count", 0)
            answer = f"The Overall Data Quality Score is **{score}/100**. This metric synthesizes completeness (missing values: {missing}%), uniqueness ({dups} duplicates), validity, and schema health computed by the DataForge Quality Engine."
        elif req.feature_type == "outliers":
            outliers = qual.get("total_outliers_detected", 0)
            cols = qual.get("columns_with_outliers", 0)
            answer = f"Outlier Studio detected **{outliers} extreme values** across **{cols} numeric columns** using 1.5x IQR statistical bounds ($Q_1 - 1.5 \\times IQR$, $Q_3 + 1.5 \\times IQR$)."
        elif req.feature_type == "cleaning_rule":
            answer = "DataForge Cleaning Lab applies standardized transformations: missing values are imputed via median/mode strategies, duplicates removed, and string columns normalized."
        else:
            answer = f"Analysis for feature '{req.feature_type}' based on verified dataset state ({context['layer_1_metadata']['total_rows']} rows)."

        return CopilotChatResponse(
            type="analysis",
            answer=answer,
            intent="EXPLAIN",
            metrics=[],
            table_columns=[],
            table_data=[],
            chart=None,
            sql=None,
            evidence={
                "dataset_id": req.dataset_id,
                "rows_analyzed": context["layer_1_metadata"]["total_rows"],
                "columns_used": context["layer_1_metadata"]["columns"][:3],
                "tool_executed": "explain_feature",
                "sql_query": None,
                "execution_time_ms": 1.2
            }
        )

    @staticmethod
    def get_quick_prompts(dataset_id: str) -> QuickPromptResponse:
        context = DatasetContextManager.build_context(dataset_id)
        meta = context.get("layer_1_metadata", {})
        num_cols = meta.get("numeric_columns", [])
        cat_cols = meta.get("categorical_columns", [])

        target_cat = cat_cols[0] if cat_cols else "category"
        target_num = num_cols[0] if num_cols else "revenue"

        prompts = [
            QuickPromptItem(
                id="summary",
                label="Dataset Overview",
                icon="📊",
                prompt="Provide a general summary of my dataset."
            ),
            QuickPromptItem(
                id="quality",
                label="Find Data-Quality Problems",
                icon="⚠️",
                prompt="What are the biggest data-quality problems in this dataset?"
            ),
            QuickPromptItem(
                id="top_categories",
                label=f"Top {target_cat.title()} by {target_num.title()}",
                icon="🏆",
                prompt=f"Which {target_cat} has the highest total {target_num}?"
            ),
            QuickPromptItem(
                id="outliers",
                label="Explain Outliers",
                icon="🔍",
                prompt="Explain the detected outliers in my dataset."
            ),
            QuickPromptItem(
                id="cleaning",
                label="Explain Cleaning History",
                icon="✨",
                prompt="What cleaning transformations were applied to this data?"
            )
        ]
        return QuickPromptResponse(dataset_id=dataset_id, prompts=prompts)
