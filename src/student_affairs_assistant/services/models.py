"""Shared service-layer data models (avoids circular imports)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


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
