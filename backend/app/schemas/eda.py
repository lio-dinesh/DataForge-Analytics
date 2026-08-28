from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class NumericalDistribution(BaseModel):
    column_name: str
    bin_edges: List[float]
    counts: List[int]
    stats: Dict[str, Any]
    kde_x: Optional[List[float]] = None
    kde_y: Optional[List[float]] = None

class CategoricalDistribution(BaseModel):
    column_name: str
    categories: List[str]
    counts: List[int]
    percentages: List[float]

class TimeSeriesTrend(BaseModel):
    date_column: str
    metric_column: str
    time_grain: str # 'daily', 'weekly', 'monthly'
    timestamps: List[str]
    values: List[float]
    moving_average_7d: Optional[List[Optional[float]]] = None

class CorrelationMatrix(BaseModel):
    columns: List[str]
    matrix: List[List[float]]
    strong_correlations: List[Dict[str, Any]]

class EDASummary(BaseModel):
    dataset_id: str
    dataset_type: str
    numerical_distributions: List[NumericalDistribution]
    categorical_distributions: List[CategoricalDistribution]
    time_series_trends: List[TimeSeriesTrend]
    correlation_matrix: Optional[CorrelationMatrix] = None
    domain_type: str # 'ecommerce', 'workforce', 'product', 'generic'
    domain_analytics: Optional[Dict[str, Any]] = None
