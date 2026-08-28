from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class ColumnProfile(BaseModel):
    name: str
    data_type: str
    inferred_type: str
    missing_count: int
    missing_percentage: float
    unique_count: int
    cardinality_ratio: float
    mean: Optional[float] = None
    median: Optional[float] = None
    std: Optional[float] = None
    min_val: Optional[Any] = None
    max_val: Optional[Any] = None
    q25: Optional[float] = None
    q50: Optional[float] = None
    q75: Optional[float] = None
    top_values: Optional[List[Dict[str, Any]]] = None
    sample_values: List[Any] = []

class DatasetProfile(BaseModel):
    dataset_id: str
    dataset_type: str
    total_rows: int
    total_columns: int
    memory_usage_mb: float
    duplicate_rows_count: int
    duplicate_rows_percentage: float
    total_cells: int
    total_missing_cells: int
    overall_missing_percentage: float
    numerical_columns_count: int
    categorical_columns_count: int
    datetime_columns_count: int
    boolean_columns_count: int
    columns: List[ColumnProfile]
