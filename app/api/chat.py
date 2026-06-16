from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.models import Report, ReportStatus
from app.database.sessions import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag_engine import RAGEngine

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
):
    if request.report_id is not None:
        report = db.query(Report).filter(Report.id == request.report_id).first()

        if not report:
            raise HTTPException(status_code=404, detail="Report not found.")

        if report.status != ReportStatus.READY.value:
            raise HTTPException(
                status_code=400,
                detail=f"Report is not ready yet. Current status: {report.status}",
            )

    rag_engine = RAGEngine(db)

    result = rag_engine.answer(
        query=request.query,
        report_id=request.report_id,
        company_names=request.company_names,
        fiscal_years=request.fiscal_years,
        session_id=request.session_id,
        top_k=request.top_k,
    )

    return ChatResponse(**result)