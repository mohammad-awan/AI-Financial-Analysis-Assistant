from dataclasses import dataclass
from typing import Optional

from app.config import settings
from app.services.pdf_extractor import ExtractedPage


@dataclass
class Chunk:
    text: str
    page_start: int
    page_end: int
    chunk_type: str = "text"
    metadata: Optional[dict] = None


class FinancialChunker:
    """
    Page-aware chunker for financial documents.

    This creates chunks with metadata so your Advanced RAG system can return:
    - source report
    - company name
    - fiscal year
    - page number
    - chunk type
    """

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    def chunk_pages(
        self,
        pages: list[ExtractedPage],
        report_id: int,
        company_name: str,
        fiscal_year: int | None,
    ) -> list[Chunk]:
        chunks: list[Chunk] = []

        for page in pages:
            page_chunks = self._chunk_text(page.text)

            for chunk_text in page_chunks:
                chunks.append(
                    Chunk(
                        text=chunk_text,
                        page_start=page.page_number,
                        page_end=page.page_number,
                        chunk_type="text",
                        metadata={
                            "report_id": report_id,
                            "company_name": company_name,
                            "fiscal_year": fiscal_year,
                            "page_start": page.page_number,
                            "page_end": page.page_number,
                            "chunk_type": "text",
                        },
                    )
                )

        return chunks

    def chunk_table(
        self,
        table_markdown: str,
        report_id: int,
        company_name: str,
        fiscal_year: int | None,
        page_number: int,
        table_index: int,
    ) -> Chunk:
        return Chunk(
            text=f"Financial table from page {page_number}, table {table_index}:\n\n{table_markdown}",
            page_start=page_number,
            page_end=page_number,
            chunk_type="table",
            metadata={
                "report_id": report_id,
                "company_name": company_name,
                "fiscal_year": fiscal_year,
                "page_start": page_number,
                "page_end": page_number,
                "chunk_type": "table",
                "table_index": table_index,
            },
        )

    def _chunk_text(self, text: str) -> list[str]:
        if not text:
            return []

        text = text.strip()

        if len(text) <= self.chunk_size:
            return [text]

        chunks: list[str] = []
        start = 0

        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]

            if end < len(text):
                last_period = chunk.rfind(".")
                last_newline = chunk.rfind("\n")
                boundary = max(last_period, last_newline)

                if boundary > self.chunk_size * 0.6:
                    end = start + boundary + 1
                    chunk = text[start:end]

            chunk = chunk.strip()

            if chunk:
                chunks.append(chunk)

            next_start = end - self.chunk_overlap

            if next_start <= start:
                next_start = end

            start = next_start

        return chunks