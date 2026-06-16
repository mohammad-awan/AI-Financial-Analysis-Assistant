from dataclasses import dataclass

from openai import OpenAI
from sqlalchemy.orm import Session

from app.config import settings
from app.database.models import ChatMessage, DocumentChunk, FinancialMetric, Report
from app.schemas.chat import Citation
from app.services.embeddings import EmbeddingService
from app.services.query_router import QueryRouter
from app.services.vector_store import FAISSVectorStore


@dataclass
class RetrievedContext:
    chunk_id: int
    text: str
    score: float
    report_id: int
    company_name: str
    fiscal_year: int | None
    page_start: int | None
    page_end: int | None
    chunk_type: str


class RAGEngine:
    """
    Advanced RAG engine.

    Supports:
    - unstructured vector retrieval
    - structured metric retrieval
    - mixed retrieval
    - comparison routing
    - citations
    """

    def __init__(self, db: Session):
        self.db = db
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.embeddings = EmbeddingService()
        self.vector_store = FAISSVectorStore()
        self.router = QueryRouter()

    def answer(
        self,
        query: str,
        report_id: int | None = None,
        company_names: list[str] | None = None,
        fiscal_years: list[int] | None = None,
        session_id: int | None = None,
        top_k: int | None = None,
    ) -> dict:
        top_k = top_k or settings.RETRIEVAL_TOP_K

        classification = self.router.classify(query)

        filters = {
            "report_id": report_id,
            "company_names": company_names,
            "fiscal_years": fiscal_years,
        }

        contexts: list[RetrievedContext] = []

        if classification.route in {"unstructured", "mixed", "comparison", "summary"}:
            contexts.extend(
                self._retrieve_vector_context(
                    query=query,
                    filters={**filters, "chunk_types": ["text"]},
                    top_k=top_k,
                )
            )

        if classification.route in {"structured", "mixed", "comparison"}:
            table_contexts = self._retrieve_vector_context(
                query=query,
                filters={**filters, "chunk_types": ["table", "kpi"]},
                top_k=top_k,
            )
            contexts.extend(table_contexts)

            metric_contexts = self._retrieve_structured_metrics(
                query=query,
                report_id=report_id,
                company_names=company_names,
                fiscal_years=fiscal_years,
            )
            contexts.extend(metric_contexts)

        contexts = self._deduplicate_contexts(contexts)
        contexts = contexts[: max(top_k, 8)]

        answer = self._generate_answer(
            query=query,
            route=classification.route,
            contexts=contexts,
        )

        citations = [
            Citation(
                report_id=context.report_id,
                company_name=context.company_name,
                fiscal_year=context.fiscal_year,
                page_start=context.page_start,
                page_end=context.page_end,
                chunk_id=context.chunk_id,
                score=context.score,
            )
            for context in contexts
            if context.chunk_id > 0
        ]

        self._save_chat_message(
            session_id=session_id,
            role="user",
            content=query,
            route=classification.route,
            citations=None,
        )

        self._save_chat_message(
            session_id=session_id,
            role="assistant",
            content=answer,
            route=classification.route,
            citations=[citation.model_dump() for citation in citations],
        )

        return {
            "answer": answer,
            "route": classification.route,
            "citations": citations,
            "retrieved_context_count": len(contexts),
        }

    def _retrieve_vector_context(
        self,
        query: str,
        filters: dict,
        top_k: int,
    ) -> list[RetrievedContext]:
        query_embedding = self.embeddings.embed_query(query)

        vector_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            candidate_k=settings.RETRIEVAL_CANDIDATE_K,
            filters=filters,
        )

        if not vector_results:
            return []

        chunk_ids = [result.chunk_id for result in vector_results]

        chunks = (
            self.db.query(DocumentChunk)
            .filter(DocumentChunk.id.in_(chunk_ids))
            .all()
        )

        chunk_map = {chunk.id: chunk for chunk in chunks}

        contexts: list[RetrievedContext] = []

        for result in vector_results:
            chunk = chunk_map.get(result.chunk_id)

            if not chunk:
                continue

            report = self.db.query(Report).filter(Report.id == chunk.report_id).first()

            if not report:
                continue

            contexts.append(
                RetrievedContext(
                    chunk_id=chunk.id,
                    text=chunk.text,
                    score=result.score,
                    report_id=report.id,
                    company_name=report.company_name,
                    fiscal_year=report.fiscal_year,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                    chunk_type=chunk.chunk_type,
                )
            )

        return contexts

    def _retrieve_structured_metrics(
        self,
        query: str,
        report_id: int | None,
        company_names: list[str] | None,
        fiscal_years: list[int] | None,
    ) -> list[RetrievedContext]:
        metric_query = self.db.query(FinancialMetric)

        if report_id is not None:
            metric_query = metric_query.filter(FinancialMetric.report_id == report_id)

        if company_names:
            metric_query = metric_query.filter(FinancialMetric.company_name.in_(company_names))

        if fiscal_years:
            metric_query = metric_query.filter(FinancialMetric.fiscal_year.in_(fiscal_years))

        metrics = metric_query.limit(30).all()

        contexts: list[RetrievedContext] = []

        for metric in metrics:
            text = (
                f"Structured financial metric:\n"
                f"Company: {metric.company_name}\n"
                f"Fiscal year: {metric.fiscal_year}\n"
                f"Metric: {metric.metric_name}\n"
                f"Value: {metric.metric_value}\n"
                f"Unit: {metric.unit}\n"
                f"Source page: {metric.source_page}"
            )

            contexts.append(
                RetrievedContext(
                    chunk_id=-metric.id,
                    text=text,
                    score=1.0,
                    report_id=metric.report_id,
                    company_name=metric.company_name,
                    fiscal_year=metric.fiscal_year,
                    page_start=metric.source_page,
                    page_end=metric.source_page,
                    chunk_type="structured_metric",
                )
            )

        return contexts

    def _generate_answer(
        self,
        query: str,
        route: str,
        contexts: list[RetrievedContext],
    ) -> str:
        context_text = self._format_context(contexts)

        system_prompt = self._load_prompt("financial_qa.txt")

        user_prompt = f"""
Query route: {route}

User question:
{query}

Retrieved financial context:
{context_text}

Instructions:
- Answer only from the retrieved context.
- If the context is insufficient, say what is missing.
- Include financial reasoning when useful.
- Mention source pages naturally, for example: "page 12".
- Do not invent financial numbers.
"""

        response = self.client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

        return response.choices[0].message.content or ""

    def _format_context(self, contexts: list[RetrievedContext]) -> str:
        if not contexts:
            return "No relevant context found."

        blocks: list[str] = []

        for index, context in enumerate(contexts, start=1):
            blocks.append(
                f"""
[Context {index}]
Company: {context.company_name}
Fiscal year: {context.fiscal_year}
Report ID: {context.report_id}
Chunk ID: {context.chunk_id}
Chunk type: {context.chunk_type}
Pages: {context.page_start}-{context.page_end}
Similarity score: {context.score}

{context.text}
"""
            )

        return "\n\n".join(blocks)

    def _deduplicate_contexts(
        self,
        contexts: list[RetrievedContext],
    ) -> list[RetrievedContext]:
        seen: set[int] = set()
        unique: list[RetrievedContext] = []

        for context in contexts:
            if context.chunk_id in seen:
                continue

            seen.add(context.chunk_id)
            unique.append(context)

        return unique

    def _load_prompt(self, filename: str) -> str:
        prompt_path = settings.STORAGE_DIR.parent / "app" / "prompts" / filename

        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8")

        fallback_path = f"app/prompts/{filename}"

        try:
            with open(fallback_path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return "You are a careful financial analysis assistant."

    def _save_chat_message(
        self,
        session_id: int | None,
        role: str,
        content: str,
        route: str | None,
        citations: list[dict] | None,
    ) -> None:
        message = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            route=route,
            citations=citations,
        )

        self.db.add(message)
        self.db.commit()