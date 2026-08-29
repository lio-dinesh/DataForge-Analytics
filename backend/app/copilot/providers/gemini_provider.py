import os
import json
import urllib.request
from typing import Dict, Any
from backend.app.copilot.providers.base import AIProvider
from backend.app.copilot.providers.fallback_provider import FallbackProvider
from backend.app.copilot.schemas import CopilotChatResponse
from backend.app.utils.logger import logger

class GeminiProvider(AIProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.fallback = FallbackProvider()

    async def process_chat(
        self,
        dataset_id: str,
        message: str,
        intent: str,
        context: Dict[str, Any]
    ) -> CopilotChatResponse:
        # First execute the deterministic tool analysis to ground answer in verified calculations
        fallback_res = await self.fallback.process_chat(dataset_id, message, intent, context)

        if not self.api_key:
            return fallback_res

        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
            
            prompt = f"""You are DataForge Copilot — AI Data Analyst.
Dataset ID: {dataset_id}
User Question: "{message}"
Detected Intent: {intent}
Verified Analytics Data: {fallback_res.answer}
Metadata Context: {json.dumps(context.get('layer_1_metadata', {}))}

Rule: Explain the analytical answer concisely in 2-3 sentences based STRICTLY on the verified analytics data. Do not invent numbers or columns. Keep tone professional."""

            payload = {
                "contents": [{"parts": [{"text": prompt}]}]
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )

            with urllib.request.urlopen(req, timeout=5) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                text = res_data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    fallback_res.answer = text
                    return fallback_res
        except Exception as e:
            logger.warning(f"Gemini API call warning (using fallback engine): {str(e)}")

        return fallback_res
