import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ExtractedMetricCandidate:
    metric_name: str
    metric_value: Optional[float]
    unit: Optional[str]
    source_page: Optional[int]
    confidence_score: float


class FinancialAnalyzer:
    """
    Basic financial metric extractor.

    This is intentionally simple for version 1.
    Later, replace or improve this with:
    - LLM structured extraction
    - table normalization
    - currency/unit detection
    - multi-year metric mapping
    """

    METRIC_PATTERNS = {
        "revenue": r"(revenue|net sales|sales)\D+([\d,]+\.?\d*)",
        "net_income": r"(net income|net earnings)\D+([\d,]+\.?\d*)",
        "operating_income": r"(operating income)\D+([\d,]+\.?\d*)",
        "gross_profit": r"(gross profit)\D+([\d,]+\.?\d*)",
        "eps": r"(earnings per share|eps)\D+([\d,]+\.?\d*)",
    }

    def extract_metric_candidates(
        self,
        text: str,
        source_page: Optional[int] = None,
    ) -> list[ExtractedMetricCandidate]:
        candidates: list[ExtractedMetricCandidate] = []

        normalized = text.lower()

        for metric_name, pattern in self.METRIC_PATTERNS.items():
            match = re.search(pattern, normalized)

            if not match:
                continue

            raw_value = match.group(2)
            value = self._parse_number(raw_value)

            candidates.append(
                ExtractedMetricCandidate(
                    metric_name=metric_name,
                    metric_value=value,
                    unit=None,
                    source_page=source_page,
                    confidence_score=0.45,
                )
            )

        return candidates

    def _parse_number(self, raw: str) -> Optional[float]:
        try:
            return float(raw.replace(",", ""))
        except ValueError:
            return None