import json
from dataclasses import dataclass

from openai import OpenAI

from app.config import settings


@dataclass
class QueryClassification:
    route: str
    needs_tables: bool
    needs_text: bool
    needs_comparison: bool
    reasoning: str


class QueryRouter:
    """
    Advanced RAG query router.

    Version 1 uses financial keyword routing.
    It also includes an LLM classifier method you can enable later.
    """

    STRUCTURED_KEYWORDS = {
        "revenue",
        "sales",
        "profit",
        "income",
        "margin",
        "eps",
        "assets",
        "liabilities",
        "equity",
        "cash flow",
        "operating cash",
        "free cash flow",
        "growth",
        "yoy",
        "year over year",
        "quarter",
        "q1",
        "q2",
        "q3",
        "q4",
    }

    UNSTRUCTURED_KEYWORDS = {
        "risk",
        "risks",
        "strategy",
        "management",
        "discussion",
        "outlook",
        "explain",
        "summary",
        "summarize",
        "why",
        "cause",
        "drivers",
        "competitive",
        "business model",
    }

    COMPARISON_KEYWORDS = {
        "compare",
        "versus",
        "vs",
        "difference",
        "better",
        "higher",
        "lower",
        "between",
    }

    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def classify(self, query: str) -> QueryClassification:
        q = query.lower()

        has_structured = any(keyword in q for keyword in self.STRUCTURED_KEYWORDS)
        has_unstructured = any(keyword in q for keyword in self.UNSTRUCTURED_KEYWORDS)
        has_comparison = any(keyword in q for keyword in self.COMPARISON_KEYWORDS)
        is_summary = "summarize" in q or "summary" in q

        if has_comparison:
            return QueryClassification(
                route="comparison",
                needs_tables=True,
                needs_text=True,
                needs_comparison=True,
                reasoning="Comparison query usually needs both financial metrics and explanatory text.",
            )

        if is_summary:
            return QueryClassification(
                route="summary",
                needs_tables=False,
                needs_text=True,
                needs_comparison=False,
                reasoning="Summary query mainly needs unstructured report sections.",
            )

        if has_structured and has_unstructured:
            return QueryClassification(
                route="mixed",
                needs_tables=True,
                needs_text=True,
                needs_comparison=False,
                reasoning="Query asks for financial numbers and explanation.",
            )

        if has_structured:
            return QueryClassification(
                route="structured",
                needs_tables=True,
                needs_text=False,
                needs_comparison=False,
                reasoning="Query appears to ask for financial metrics or tabular values.",
            )

        return QueryClassification(
            route="unstructured",
            needs_tables=False,
            needs_text=True,
            needs_comparison=False,
            reasoning="Query appears to ask for narrative information.",
        )

    def classify_with_llm(self, query: str) -> QueryClassification:
        """
        Optional advanced classifier using OpenAI structured JSON output.

        You can switch chat.py/rag_engine.py to use this after basic routing works.
        """

        schema = {
            "name": "financial_query_classification",
            "schema": {
                "type": "object",
                "properties": {
                    "route": {
                        "type": "string",
                        "enum": ["structured", "unstructured", "mixed", "comparison", "summary"],
                    },
                    "needs_tables": {"type": "boolean"},
                    "needs_text": {"type": "boolean"},
                    "needs_comparison": {"type": "boolean"},
                    "reasoning": {"type": "string"},
                },
                "required": [
                    "route",
                    "needs_tables",
                    "needs_text",
                    "needs_comparison",
                    "reasoning",
                ],
                "additionalProperties": False,
            },
            "strict": True,
        }

        response = self.client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You classify financial analysis questions for a RAG system. "
                        "Choose the best retrieval route."
                    ),
                },
                {"role": "user", "content": query},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": schema,
            },
        )

        content = response.choices[0].message.content or "{}"
        data = json.loads(content)

        return QueryClassification(**data)