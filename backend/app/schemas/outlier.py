from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class OutlierDetectionConfig(BaseModel):
    method: str = "iqr" # 'iqr' or 'zscore'
    iqr_multiplier: float = 1.5
    zscore_threshold: float = 3.0
    columns: Optional[List[str]] = None # If None, all numeric columns

class ColumnOutlierDetail(BaseModel):
    column_name: str
    total_count: int
    outlier_count: int
    outlier_percentage: float
    method_used: str
    lower_bound: float
    upper_bound: float
    min_outlier: Optional[float] = None
    max_outlier: Optional[float] = None
    sample_outliers: List[float] = []

class OutlierRemediationRequest(BaseModel):
    column_name: str
    strategy: str # 'flag', 'keep', 'remove_rows', 'winsorize'
    method: str = "iqr"
    threshold: float = 1.5

class OutlierAnalysisReport(BaseModel):
    dataset_id: str
    dataset_type: str
    method_used: str
    total_numeric_columns: int
    columns_with_outliers_count: int
    total_outliers_detected: int
    details: List[ColumnOutlierDetail]
