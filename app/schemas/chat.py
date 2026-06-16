from typing import Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=2)
    report_id: Optional[int] = None
    company_names: Optional[list[str]] = None
    fiscal_years: Optional[list[int]] = None
    session_id: Optional[int] = None
    top_k: int = 6


class Citation(BaseModel):
    report_id: int
    company_name: str
    fiscal_year: Optional[int] = None
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    chunk_id: int
    score: Optional[float] = None


class ChatResponse(BaseModel):
    answer: str
    route: str
    citations: list[Citation]
    retrieved_context_count: int