"""Document store + keyword retrieval (Session 3; upload in Session 4).

Chunks keep their metadata (document name, page/section) so answers
can cite exactly where a fact came from. Retrieval is simple keyword
scoring — no embeddings/vector DB in this scope (see RFC non-goals).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from student_affairs_assistant.core.config import Settings
from student_affairs_assistant.core.errors import NotFoundError
from student_affairs_assistant.core.logging import get_logger

logger = get_logger(__name__)

_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_STOPWORDS = {
    "the", "a", "an", "is", "are", "what", "when", "how", "much",
    "many", "do", "does", "i", "my", "me", "to", "of", "for", "in",
    "on", "and", "or", "can", "please",
    "في", "من", "إلى", "على", "ما", "هو", "هي", "كم", "متى", "ازاي",
}


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in _TOKEN_RE.findall(text.lower())
        if len(token) > 1 and token not in _STOPWORDS
    ]


@dataclass(frozen=True)
class Chunk:
    document_id: str
    document_name: str
    page: int | None
    section: str | None
    chunk_index: int
    text: str

    @property
    def location(self) -> str:
        if self.page is not None:
            return f"page {self.page}"
        if self.section:
            return f"section: {self.section}"
        return "document"

    @property
    def citation_label(self) -> str:
        return f"[{self.document_name}, {self.location}]"


@dataclass
class DocumentRecord:
    id: str
    name: str
    content_type: str
    size_bytes: int
    chunk_count: int
    page_count: int | None = None
    stored_name: str | None = None  # random disk name, never user input
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class DocumentService:
    """In-memory chunk store (resets on restart; see RFC constraints)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._documents: dict[str, DocumentRecord] = {}
        self._chunks: list[Chunk] = []

    @property
    def document_count(self) -> int:
        return len(self._documents)

    def add_document(self, record: DocumentRecord, chunks: list[Chunk]) -> DocumentRecord:
        record.chunk_count = len(chunks)
        self._documents[record.id] = record
        self._chunks.extend(chunks)
        logger.info(
            "document_added",
            document_id=record.id,
            name=record.name,
            chunks=len(chunks),
        )
        return record

    def list_documents(self) -> list[DocumentRecord]:
        return list(self._documents.values())

    def get_document(self, document_id: str) -> DocumentRecord:
        record = self._documents.get(document_id)
        if record is None:
            raise NotFoundError(
                f"Document {document_id!r} was not found.",
                details={"document_id": document_id},
            )
        return record

    def search(self, query: str, top_k: int = 4) -> list[Chunk]:
        """Keyword retrieval: rank chunks by query-token overlap."""
        query_tokens = set(tokenize(query))
        if not query_tokens or not self._chunks:
            return []
        scored: list[tuple[float, Chunk]] = []
        for chunk in self._chunks:
            chunk_tokens = tokenize(chunk.text)
            if not chunk_tokens:
                continue
            hits = sum(1 for token in chunk_tokens if token in query_tokens)
            if hits:
                # Normalise a little so long chunks don't always win.
                scored.append((hits / (1 + len(chunk_tokens) / 200), chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [chunk for _, chunk in scored[:top_k]]
