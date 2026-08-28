from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class QualityDimension(BaseModel):
    name: str # Completeness, Uniqueness, Validity, Consistency, Schema Conformity, Outlier Health
    score: float # 0.0 - 100.0
    weight: float
    description: str
    status: str # 'optimal', 'acceptable', 'needs_attention', 'critical'
    impact_factor: str

class QualityIssue(BaseModel):
    id: str
    dimension: str
    severity: str # 'critical', 'warning', 'info'
    column: Optional[str] = None
    affected_rows: int
    affected_percentage: float
    issue_type: str # 'missing_values', 'duplicates', 'invalid_range', 'inconsistent_casing', 'mixed_types', 'outliers'
    message: str
    suggested_action: str

class DataQualityReport(BaseModel):
    dataset_id: str
    overall_score: float # 0.0 - 100.0
    grade: str # 'A+ (Excellent)', 'A (Good)', 'B (Fair)', 'C (Poor)', 'D (Critical)'
    summary: str
    dimensions: List[QualityDimension]
    issues: List[QualityIssue]
    total_issues_count: int
    critical_issues_count: int
    warning_issues_count: int
    info_issues_count: int
