import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.database.models import (
    DocumentChunk,
    FinancialMetric,
    FinancialTable,
    Report,
    ReportPage,
    ReportStatus,
)
from app.database.sessions import SessionLocal, get_db
from app.schemas.report import ReportUploadResponse
from app.services.chunker import FinancialChunker
from app.services.embeddings import EmbeddingService
from app.services.financial_analyzer import FinancialAnalyzer
from app.services.pdf_extractor import PDFExtractor
from app.services.table_extractor import TableExtractor
from app.services.vector_store import FAISSVectorStore

router = APIRouter(prefix="/upload", tags=["Upload"])


@router.post("/report", response_model=ReportUploadResponse)
def upload_report(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    company_name: str = Form(...),
    fiscal_year: int | None = Form(None),
    report_type: str = Form("annual_report"),
    db: Session = Depends(get_db),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    unique_name = f"{uuid.uuid4()}_{file.filename}"
    file_path = Path(settings.REPORTS_DIR) / unique_name

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    report = Report(
        company_name=company_name,
        fiscal_year=fiscal_year,
        report_type=report_type,
        filename=file.filename,
        file_path=str(file_path),
        status=ReportStatus.UPLOADED.value,
    )

    db.add(report)
    db.commit()
    db.refresh(report)

    background_tasks.add_task(process_report_pipeline, report.id)

    return ReportUploadResponse(
        report_id=report.id,
        status=report.status,
        message="Report uploaded. Processing started.",
    )


def process_report_pipeline(report_id: int) -> None:
    db = SessionLocal()

    try:
        report = db.query(Report).filter(Report.id == report_id).first()

        if not report:
            return

        report.status = ReportStatus.PROCESSING.value
        db.commit()

        pdf_extractor = PDFExtractor()
        table_extractor = TableExtractor()
        chunker = FinancialChunker()
        embedding_service = EmbeddingService()
        vector_store = FAISSVectorStore()
        financial_analyzer = FinancialAnalyzer()

        pages = pdf_extractor.extract_text_by_page(report.file_path)

        report.total_pages = len(pages)

        for page in pages:
            db.add(
                ReportPage(
                    report_id=report.id,
                    page_number=page.page_number,
                    text=page.text,
                )
            )

        db.commit()

        text_chunks = chunker.chunk_pages(
            pages=pages,
            report_id=report.id,
            company_name=report.company_name,
            fiscal_year=report.fiscal_year,
        )

        chunk_records: list[DocumentChunk] = []

        for chunk in text_chunks:
            record = DocumentChunk(
                report_id=report.id,
                chunk_type=chunk.chunk_type,
                text=chunk.text,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                token_count=len(chunk.text.split()),
                metadata_json=chunk.metadata,
            )

            db.add(record)
            chunk_records.append(record)

        db.flush()

        tables = table_extractor.extract_tables(report.file_path)

        table_chunk_records: list[DocumentChunk] = []

        for table in tables:
            db.add(
                FinancialTable(
                    report_id=report.id,
                    page_number=table.page_number,
                    table_index=table.table_index,
                    title=None,
                    raw_json={"rows": table.rows},
                    markdown=table.markdown,
                )
            )

            table_chunk = chunker.chunk_table(
                table_markdown=table.markdown,
                report_id=report.id,
                company_name=report.company_name,
                fiscal_year=report.fiscal_year,
                page_number=table.page_number,
                table_index=table.table_index,
            )

            table_chunk_record = DocumentChunk(
                report_id=report.id,
                chunk_type=table_chunk.chunk_type,
                text=table_chunk.text,
                page_start=table_chunk.page_start,
                page_end=table_chunk.page_end,
                token_count=len(table_chunk.text.split()),
                metadata_json=table_chunk.metadata,
            )

            db.add(table_chunk_record)
            table_chunk_records.append(table_chunk_record)

        db.flush()

        all_chunk_records = chunk_records + table_chunk_records

        if all_chunk_records:
            embeddings = embedding_service.embed_texts(
                [chunk.text for chunk in all_chunk_records]
            )

            chunk_ids = [chunk.id for chunk in all_chunk_records]
            metadatas = []

            for chunk in all_chunk_records:
                chunk.faiss_vector_id = chunk.id
                metadata = chunk.metadata_json or {}
                metadata["chunk_id"] = chunk.id
                metadatas.append(metadata)

            vector_store.add_embeddings(
                chunk_ids=chunk_ids,
                embeddings=embeddings,
                metadatas=metadatas,
            )

        # Basic KPI candidate extraction from first version text chunks.
        for page in pages:
            metric_candidates = financial_analyzer.extract_metric_candidates(
                text=page.text,
                source_page=page.page_number,
            )

            for candidate in metric_candidates:
                db.add(
                    FinancialMetric(
                        report_id=report.id,
                        company_name=report.company_name,
                        fiscal_year=report.fiscal_year,
                        metric_name=candidate.metric_name,
                        metric_value=candidate.metric_value,
                        unit=candidate.unit,
                        source_page=candidate.source_page,
                        confidence_score=candidate.confidence_score,
                    )
                )

        report.status = ReportStatus.READY.value
        report.error_message = None
        db.commit()

    except Exception as exc:
        db.rollback()

        report = db.query(Report).filter(Report.id == report_id).first()

        if report:
            report.status = ReportStatus.FAILED.value
            report.error_message = str(exc)
            db.commit()

    finally:
        db.close()