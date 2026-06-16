from typing import Optional

from pydantic import BaseModel


class FinancialMetricResponse(BaseModel):
    id: int
    report_id: int
    company_name: str
    fiscal_year: Optional[int] = None
    metric_name: str
    metric_value: Optional[float] = None
    unit: Optional[str] = None
    source_page: Optional[int] = None
    confidence_score: Optional[float] = None

    class Config:
        from_attributes = True


class FinancialTableResponse(BaseModel):
    id: int
    report_id: int
    page_number: Optional[int] = None
    table_index: Optional[int] = None
    title: Optional[str] = None
    markdown: Optional[str] = None

    class Config:
        from_attributes = True