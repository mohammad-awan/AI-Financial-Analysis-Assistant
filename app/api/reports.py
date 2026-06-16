from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.models import DocumentChunk, FinancialMetric, FinancialTable, Report, ReportPage
from app.database.sessions import get_db
from app.schemas.kpi import FinancialMetricResponse, FinancialTableResponse
from app.schemas.report import ChunkResponse, ReportPageResponse, ReportResponse

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("", response_model=list[ReportResponse])
def list_reports(
    db: Session = Depends(get_db),
):
    return db.query(Report).order_by(Report.created_at.desc()).all()


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id).first()

    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    return report


@router.get("/{report_id}/pages", response_model=list[ReportPageResponse])
def get_report_pages(
    report_id: int,
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id).first()

    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    return (
        db.query(ReportPage)
        .filter(ReportPage.report_id == report_id)
        .order_by(ReportPage.page_number.asc())
        .all()
    )


@router.get("/{report_id}/chunks", response_model=list[ChunkResponse])
def get_report_chunks(
    report_id: int,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id).first()

    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    return (
        db.query(DocumentChunk)
        .filter(DocumentChunk.report_id == report_id)
        .order_by(DocumentChunk.id.asc())
        .limit(limit)
        .all()
    )


@router.get("/{report_id}/tables", response_model=list[FinancialTableResponse])
def get_report_tables(
    report_id: int,
    db: Session = Depends(get_db),
):
    return (
        db.query(FinancialTable)
        .filter(FinancialTable.report_id == report_id)
        .order_by(FinancialTable.page_number.asc())
        .all()
    )


@router.get("/{report_id}/metrics", response_model=list[FinancialMetricResponse])
def get_report_metrics(
    report_id: int,
    db: Session = Depends(get_db),
):
    return (
        db.query(FinancialMetric)
        .filter(FinancialMetric.report_id == report_id)
        .order_by(FinancialMetric.metric_name.asc())
        .all()
    )