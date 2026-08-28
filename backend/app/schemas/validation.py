from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class ColumnSchemaRule(BaseModel):
    name: str
    expected_type: str # string, integer, float, category, date, boolean
    required: bool = False
    allow_null: bool = True
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    allowed_values: Optional[List[str]] = None
    regex_pattern: Optional[str] = None

class SchemaValidationResult(BaseModel):
    column_name: str
    status: str # 'valid', 'missing_column', 'type_mismatch', 'null_violation', 'range_violation', 'category_violation'
    expected_type: str
    actual_type: Optional[str] = None
    violation_count: int = 0
    message: str

class DatasetValidationReport(BaseModel):
    dataset_id: str
    is_valid: bool
    total_expected_columns: int
    matched_columns: int
    missing_columns: List[str]
    unexpected_columns: List[str]
    column_results: List[SchemaValidationResult]
