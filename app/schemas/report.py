from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field



class ReportUploadResponse(BaseModel):
    report_id: int
    status: str
    message: str



class ReportResponse(BaseModel):
    id: int
    company_name: str
    fiscal_year: Optional[int] = None
    report_type: str
    filename: str
    status: str
    total_pages: Optional[int] = None
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True



class ReportPageResponse(BaseModel):
    page_number: int
    text: Optional[str] = None

    class Config:
        from_attributes = True



class ChunkResponse(BaseModel):
    id: int
    chunk_type: str
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    text: str = Field(..., max_length=5000)

    class Config:
        from_attributes = True
