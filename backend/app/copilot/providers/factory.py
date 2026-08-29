import os
from backend.app.copilot.providers.base import AIProvider
from backend.app.copilot.providers.fallback_provider import FallbackProvider
from backend.app.copilot.providers.gemini_provider import GeminiProvider

class ProviderFactory:
    @staticmethod
    def get_provider() -> AIProvider:
        gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if gemini_key:
            return GeminiProvider(gemini_key)
        
        # Default to Fallback Engine (Deterministic Tool Analytical Engine)
        return FallbackProvider()
