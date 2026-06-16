from dataclasses import dataclass
from pathlib import Path

import fitz


@dataclass
class ExtractedPage:
    page_number: int
    text: str



class PDFExtractor:
    """
    Extracts page-aware text from PDF files.

    Page-aware extraction is important because citations need page numbers.
    """

    def extract_text_by_page(self, pdf_path: str | Path) -> list[ExtractedPage]:
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        pages: list[ExtractedPage] = []

        with fitz.open(pdf_path) as doc:
            for index, page in enumerate(doc):
                text = page.get_text("text") or ""
                clean_text = self._clean_text(text)
                pages.append(
                    ExtractedPage(
                        page_number=index + 1,
                        text=clean_text,
                    )
                )

        return pages
    

    def clean_text(self, text:str) -> str:
        lines = [line.strip() for line in text.splitlines()]
        lines = [line for line in lines if line]
        return "\n".join(lines)


