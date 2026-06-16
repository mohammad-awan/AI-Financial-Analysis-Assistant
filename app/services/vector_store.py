import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import faiss
import numpy as np

from app.config import settings


@dataclass
class VectorSearchResult:
    chunk_id: int
    score: float
    metadata: dict


class FAISSVectorStore:
    """
    Local FAISS vector store.

    Uses cosine similarity by:
    - normalizing vectors
    - searching with inner product
    """

    def __init__(self):
        self.index_path = Path(settings.FAISS_INDEX_PATH)
        self.metadata_path = Path(settings.FAISS_METADATA_PATH)
        self.index: Optional[faiss.Index] = None
        self.metadata: dict[str, dict] = {}
    

    def _load(self) -> None:
         if self.index_path.exists():
            self.index = faiss.read_index(str(self.index_path))

         if self.metadata_path.exists():
            with open(self.metadata_path, "r", encoding="utf-8") as f:
                self.metadata = json.load(f)
    
    def _save(self) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)

        if self.index is not None:
            faiss.write_index(self.index, str(self.index_path))

        with open(self.metadata_path, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, indent=2)

    def _normalize(self, vectors: np.ndarray) -> np.ndarray:
        vectors = vectors.astype("float32")
        faiss.normalize_L2(vectors)
        return vectors

    def add_embeddings(
        self,
        chunk_ids: list[int],
        embeddings: list[list[float]],
        metadatas: list[dict],
    ) -> None:
        if not embeddings:
            return

        vectors = np.array(embeddings, dtype="float32")
        vectors = self._normalize(vectors)

        dimension = vectors.shape[1]

        if self.index is None:
            base_index = faiss.IndexFlatIP(dimension)
            self.index = faiss.IndexIDMap(base_index)

        ids = np.array(chunk_ids, dtype="int64")

        self.index.add_with_ids(vectors, ids)

        for chunk_id, metadata in zip(chunk_ids, metadatas):
            self.metadata[str(chunk_id)] = metadata

        self._save()

    def search(
        self,
        query_embedding: list[float],
        top_k: int,
        candidate_k: int,
        filters: Optional[dict] = None,
    ) -> list[VectorSearchResult]:
        if self.index is None or self.index.ntotal == 0:
            return []

        query_vector = np.array([query_embedding], dtype="float32")
        query_vector = self._normalize(query_vector)

        scores, ids = self.index.search(query_vector, candidate_k)

        results: list[VectorSearchResult] = []

        for score, chunk_id in zip(scores[0], ids[0]):
            if chunk_id == -1:
                continue

            metadata = self.metadata.get(str(chunk_id), {})

            if not self._matches_filters(metadata, filters):
                continue

            results.append(
                VectorSearchResult(
                    chunk_id=int(chunk_id),
                    score=float(score),
                    metadata=metadata,
                )
            )

            if len(results) >= top_k:
                break

        return results

    def _matches_filters(self, metadata: dict, filters: Optional[dict]) -> bool:
        if not filters:
            return True

        report_id = filters.get("report_id")
        if report_id is not None and metadata.get("report_id") != report_id:
            return False

        company_names = filters.get("company_names")
        if company_names:
            metadata_company = str(metadata.get("company_name", "")).lower()
            wanted = [name.lower() for name in company_names]
            if metadata_company not in wanted:
                return False

        fiscal_years = filters.get("fiscal_years")
        if fiscal_years:
            if metadata.get("fiscal_year") not in fiscal_years:
                return False

        chunk_types = filters.get("chunk_types")
        if chunk_types:
            if metadata.get("chunk_type") not in chunk_types:
                return False

        return True
