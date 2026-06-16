from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.models import Company, FinancialMetric, Report
from app.database.sessions import get_db

router = APIRouter(prefix="/companies", tags=["Companies"])


@router.get("")
def list_companies(
    db: Session = Depends(get_db),
):
    companies_from_reports = (
        db.query(Report.company_name)
        .distinct()
        .order_by(Report.company_name.asc())
        .all()
    )

    return [
        {"company_name": row[0]}
        for row in companies_from_reports
    ]


@router.get("/{company_name}/reports")
def get_company_reports(
    company_name: str,
    db: Session = Depends(get_db),
):
    reports = (
        db.query(Report)
        .filter(Report.company_name.ilike(company_name))
        .order_by(Report.fiscal_year.desc())
        .all()
    )

    return reports


@router.get("/{company_name}/metrics")
def get_company_metrics(
    company_name: str,
    db: Session = Depends(get_db),
):
    metrics = (
        db.query(FinancialMetric)
        .filter(FinancialMetric.company_name.ilike(company_name))
        .order_by(FinancialMetric.fiscal_year.desc())
        .all()
    )

    return metrics


@router.post("")
def create_company(
    name: str,
    ticker: str | None = None,
    sector: str | None = None,
    db: Session = Depends(get_db),
):
    company = Company(
        name=name,
        ticker=ticker,
        sector=sector,
    )

    db.add(company)
    db.commit()
    db.refresh(company)

    return company