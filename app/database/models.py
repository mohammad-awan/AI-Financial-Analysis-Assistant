from datetime import datetime
from enum import Enum

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class ReportStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class ChunkType(str, Enum):
    TEXT = "text"
    TABLE = "table"
    KPI = "kpi"


class QueryRoute(str, Enum):
    STRUCTURED = "structured"
    UNSTRUCTURED = "unstructured"
    MIXED = "mixed"
    COMPARISON = "comparison"
    SUMMARY = "summary"


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    ticker = Column(String(50), nullable=True, index=True)
    sector = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    reports = relationship("Report", back_populates="company")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True)

    company_name = Column(String(255), nullable=False, index=True)
    fiscal_year = Column(Integer, nullable=True, index=True)
    report_type = Column(String(100), default="annual_report")

    filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)

    status = Column(String(100), default=ReportStatus.UPLOADED.value)
    error_message = Column(Text, nullable=True)

    total_pages = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("Company", back_populates="reports")

    pages = relationship(
        "ReportPage",
        back_populates="report",
        cascade="all, delete-orphan",
    )

    chunks = relationship(
        "DocumentChunk",
        back_populates="report",
        cascade="all, delete-orphan",
    )

    tables = relationship(
        "FinancialTable",
        back_populates="report",
        cascade="all, delete-orphan",
    )

    metrics = relationship(
        "FinancialMetric",
        back_populates="report",
        cascade="all, delete-orphan",
    )


class ReportPage(Base):
    __tablename__ = "report_pages"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, index=True)

    page_number = Column(Integer, nullable=False, index=True)
    text = Column(Text, nullable=True)

    report = relationship("Report", back_populates="pages")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, index=True)

    chunk_type = Column(String(50), default=ChunkType.TEXT.value, index=True)
    text = Column(Text, nullable=False)

    page_start = Column(Integer, nullable=True, index=True)
    page_end = Column(Integer, nullable=True, index=True)

    token_count = Column(Integer, nullable=True)
    faiss_vector_id = Column(Integer, nullable=True, index=True)

    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    report = relationship("Report", back_populates="chunks")


class FinancialTable(Base):
    __tablename__ = "financial_tables"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, index=True)

    page_number = Column(Integer, nullable=True, index=True)
    table_index = Column(Integer, nullable=True)

    title = Column(String(500), nullable=True)
    raw_json = Column(JSON, nullable=True)
    markdown = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    report = relationship("Report", back_populates="tables")


class FinancialMetric(Base):
    __tablename__ = "financial_metrics"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, index=True)

    company_name = Column(String(255), nullable=False, index=True)
    fiscal_year = Column(Integer, nullable=True, index=True)

    metric_name = Column(String(255), nullable=False, index=True)
    metric_value = Column(Float, nullable=True)
    unit = Column(String(100), nullable=True)

    source_page = Column(Integer, nullable=True)
    confidence_score = Column(Float, nullable=True)

    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    report = relationship("Report", back_populates="metrics")


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    messages = relationship(
        "ChatMessage",
        back_populates="session",
        cascade="all, delete-orphan",
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=True)
    role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    route = Column(String(100), nullable=True)
    citations = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    session = relationship("ChatSession", back_populates="messages")