from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class DatasetMetadata(BaseModel):
    dataset_id: str
    filename: str
    original_filename: str
    file_size_kb: float
    uploaded_at: str
    has_cleaned_version: bool = False
    row_count: int
    column_count: int

class DatasetPreviewResponse(BaseModel):
    dataset_id: str
    dataset_type: str # 'raw' or 'cleaned'
    total_rows: int
    total_columns: int
    page: int
    page_size: int
    columns: List[str]
    column_types: Dict[str, str]
    data: List[Dict[str, Any]]

class DatasetFilterRequest(BaseModel):
    page: int = 1
    page_size: int = 50
    sort_column: Optional[str] = None
    sort_order: str = "asc" # 'asc' or 'desc'
    search_query: Optional[str] = None
    dataset_type: str = "raw" # 'raw' or 'cleaned'
