from abc import ABC, abstractmethod
from typing import Dict, Any
from backend.app.copilot.schemas import CopilotChatResponse

class AIProvider(ABC):
    @abstractmethod
    async def process_chat(
        self,
        dataset_id: str,
        message: str,
        intent: str,
        context: Dict[str, Any]
    ) -> CopilotChatResponse:
        """Process chat prompt and return structured analytical response."""
        pass
