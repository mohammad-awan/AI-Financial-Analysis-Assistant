from dataclasses import dataclass
from pathlib import Path

from pandas import pandas as pd
import pdfplumber


@dataclass
class ExtractedTable:
    page_number: int
    table_index: int
    rows: list[list[str]]
    markdown: str


class TableExtractor:
    #  """
    # Basic table extractor.

    # This is the first structured-RAG hook.
    # Later you can improve this with:
    # - Camelot
    # - Tabula
    # - layout-aware extraction
    # - LLM-based table cleaning
    # """
    
    def extract_tables(self, pdf_path: str | Path) -> list[ExtractedTable]:
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        extracted: list[ExtractedTable] = []

        with pdfplumber.open(str(pdf_path)) as pdf:
            for page_index, page in enumerate(pdf.pages):
                tables = page.extract_tables() or []

                for table_index, table in enumerate(tables):
                    cleaned_rows = self._clean_table(table)

                    if not cleaned_rows:
                        continue

                    markdown = self._rows_to_markdown(cleaned_rows)

                    extracted.append(
                        ExtractedTable(
                            page_number=page_index + 1,
                            table_index=table_index,
                            rows=cleaned_rows,
                            markdown=markdown,
                        )
                    )

        return extracted

    def _clean_table(self, table: list[list[str | None]]) -> list[list[str]]:
        cleaned: list[list[str]] = []

        for row in table:
            clean_row = [
                str(cell).strip() if cell is not None else ""
                for cell in row
            ]

            if any(cell for cell in clean_row):
                cleaned.append(clean_row)

        return cleaned

    def _rows_to_markdown(self, rows: list[list[str]]) -> str:
        if not rows:
            return ""

        max_cols = max(len(row) for row in rows)
        normalized = [row + [""] * (max_cols - len(row)) for row in rows]

        df = pd.DataFrame(normalized[1:], columns=normalized[0])
        return df.to_markdown(index=False)
    


