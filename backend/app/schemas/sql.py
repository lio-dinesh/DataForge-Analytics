from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class SQLQueryRequest(BaseModel):
    query: str
    dataset_type: str = "cleaned" # 'raw' or 'cleaned'
    limit: int = 1000

class SQLQueryResult(BaseModel):
    success: bool
    columns: List[str]
    column_types: Dict[str, str]
    data: List[Dict[str, Any]]
    row_count: int
    execution_time_ms: float
    error: Optional[str] = None
    suggested_chart_type: Optional[str] = None

class ExampleQuery(BaseModel):
    title: str
    description: str
    category: str
    sql: str
