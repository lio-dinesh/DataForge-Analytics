from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class MetricSpec(BaseModel):
    label: str
    value: Any
    unit: Optional[str] = None
    change_direction: Optional[str] = None

class ChartSpec(BaseModel):
    chart_type: str  # 'bar', 'line', 'pie', 'doughnut', 'radar', 'scatter'
    title: str
    x_key: str
    y_key: str
    data: List[Dict[str, Any]] = Field(default_factory=list)

class EvidenceMetadata(BaseModel):
    dataset_id: str
    rows_analyzed: int = 0
    columns_used: List[str] = Field(default_factory=list)
    tool_executed: str = "general_analysis"
    sql_query: Optional[str] = None
    execution_time_ms: float = 0.0

class CopilotChatRequest(BaseModel):
    dataset_id: str
    conversation_id: str = "default"
    message: str

class CopilotChatResponse(BaseModel):
    type: str = "analysis"  # 'analysis', 'text', 'error'
    answer: str
    intent: str
    metrics: List[MetricSpec] = Field(default_factory=list)
    table_columns: List[str] = Field(default_factory=list)
    table_data: List[Dict[str, Any]] = Field(default_factory=list)
    chart: Optional[ChartSpec] = None
    sql: Optional[str] = None
    evidence: EvidenceMetadata

class ExplainRequest(BaseModel):
    dataset_id: str
    feature_type: str  # 'quality_score', 'outliers', 'cleaning_rule', 'chart', 'metric', 'sql'
    context_data: Dict[str, Any] = Field(default_factory=dict)

class QuickPromptItem(BaseModel):
    id: str
    label: str
    icon: str
    prompt: str

class QuickPromptResponse(BaseModel):
    dataset_id: str
    prompts: List[QuickPromptItem]
