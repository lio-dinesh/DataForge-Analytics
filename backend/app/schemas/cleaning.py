from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class CleaningConfig(BaseModel):
    handle_missing_numeric: str = "median" # 'median', 'mean', 'zero', 'constant', 'drop_row'
    numeric_constant_value: Optional[float] = 0.0
    handle_missing_categorical: str = "mode" # 'mode', 'unknown', 'drop_row'
    categorical_constant_value: Optional[str] = "Unknown"
    handle_missing_date: str = "ffill" # 'ffill', 'bfill', 'drop_row'
    handle_duplicates: str = "remove" # 'remove', 'keep'
    standardize_text: bool = True
    standardize_dates: bool = True
    clean_currency_percentage: bool = True
    remediate_invalid_values: bool = True # e.g. fix negative quantities/revenue if applicable
    custom_column_strategies: Optional[Dict[str, str]] = None

class CleaningAuditLogEntry(BaseModel):
    timestamp: str
    step_name: str
    column: Optional[str] = None
    action_applied: str
    records_affected: int
    details: str

class BeforeAfterMetric(BaseModel):
    metric_name: str
    before_value: Any
    after_value: Any
    delta: Any
    change_type: str # 'improved', 'neutral', 'reduced'

class CleaningResult(BaseModel):
    dataset_id: str
    success: bool
    message: str
    before_rows: int
    after_rows: int
    before_missing_cells: int
    after_missing_cells: int
    before_duplicates: int
    after_duplicates: int
    metrics_comparison: List[BeforeAfterMetric]
    audit_logs: List[CleaningAuditLogEntry]
    cleaned_file_url: str
