from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class InsightItem(BaseModel):
    category: str # 'Executive', 'Revenue & Margin', 'Quality Alert', 'Customer Behavior', 'Operational'
    headline: str
    detail: str
    impact_level: str # 'High', 'Medium', 'Low'
    supporting_metric: str
    recommendation: Optional[str] = None

class ReportGenerateRequest(BaseModel):
    dataset_id: str
    title: str = "Automated Data Quality & Analytics Executive Report"
    include_sections: List[str] = [
        "executive_summary",
        "dataset_overview",
        "data_quality_assessment",
        "cleaning_operations",
        "outlier_analysis",
        "sql_analytics",
        "exploratory_data_analysis",
        "business_insights",
        "recommendations"
    ]
    report_format: str = "html" # 'html' or 'pdf'

class ReportGenerateResponse(BaseModel):
    dataset_id: str
    report_id: str
    format: str
    download_url: str
    generated_at: str
