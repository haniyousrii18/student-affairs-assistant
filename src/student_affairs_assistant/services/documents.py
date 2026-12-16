"""Document service: secure upload, store, keyword retrieval.

Session 3: in-memory chunk store + retrieval.
Session 4: `process_upload` — allowlist, size limit, magic-byte
sniffing, random disk name, loader per format, clean text,
800/120 chunking with page/section metadata.

Chunks keep their metadata so answers cite exactly where a fact
came from. Retrieval is simple keyword scoring — no embeddings /
vector DB in this scope (see RFC non-goals).
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from student_affairs_assistant.core.config import Settings
from student_affairs_assistant.core.errors import (
    DocumentTooLargeError,
    InvalidDocumentError,
    NotFoundError,
    UnsupportedDocumentError,
)
from student_affairs_assistant.core.logging import get_logger
from student_affairs_assistant.services.chunking import chunk_sections
from student_affairs_assistant.services.loaders import (
    ALLOWED_EXTENSIONS,
    load_document,
    sniff_kind,
)
from student_affairs_assistant.services.models import Chunk, DocumentRecord

__all__ = ["Chunk", "DocumentRecord", "DocumentService", "tokenize"]

logger = get_logger(__name__)

_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_STOPWORDS = {
    "the", "a", "an", "is", "are", "what", "when", "how", "much",
    "many", "do", "does", "i", "my", "me", "to", "of", "for", "in",
    "on", "and", "or", "can", "please",
    "في", "من", "إلى", "على", "ما", "هو", "هي", "كم", "متى", "ازاي",
}

_CONTENT_TYPES = {
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".pdf": "application/pdf",
}


def tokenize(text: str) -> list[str]:
    tokens = []
    for token in _TOKEN_RE.findall(text.lower()):
        # Arabic normalisation: drop diacritics/tatweel and the
        # definite article so "الحضور" matches "حضور".
        token = re.sub(r"[\u064b-\u0652\u0640]", "", token)
        if token.startswith("ال") and len(token) > 4:
            token = token[2:]
        if len(token) > 1 and token not in _STOPWORDS:
            tokens.append(token)
    return tokens


class DocumentService:
    """In-memory chunk store (resets on restart; see RFC constraints)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._documents: dict[str, DocumentRecord] = {}
        self._chunks: list[Chunk] = []

    @property
    def document_count(self) -> int:
        return len(self._documents)

    @property
    def max_upload_bytes(self) -> int:
        return self._settings.max_upload_bytes

    # -- Session 4: secure upload -------------------------------------

    def process_upload(self, filename: str, data: bytes) -> DocumentRecord:
        """Validate, store, load, clean, and chunk one uploaded file.

        Rejects (with unified-shape errors via api/errors.py):
        - extension outside the txt/md/pdf allowlist -> 415
        - file larger than the configured limit      -> 413
        - content whose magic bytes don't match the
          extension (e.g. text renamed to .pdf, or a
          PDF/executable renamed to .txt)            -> 422
        - empty file / no extractable text           -> 422
        The file is stored under a RANDOM name; the original
        filename is never used as a disk path (no traversal).
        """
        name = Path(filename or "").name.strip()
        extension = Path(name).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise UnsupportedDocumentError(
                f"File type {extension or '(none)'!r} is not allowed. "
                "Upload a .txt, .md, or .pdf document.",
                details={"allowed_extensions": sorted(ALLOWED_EXTENSIONS)},
            )
        if len(data) == 0:
            raise InvalidDocumentError("Uploaded file is empty.")
        if len(data) > self._settings.max_upload_bytes:
            raise DocumentTooLargeError(
                f"File is {len(data)} bytes; the limit is "
                f"{self._settings.max_upload_bytes} bytes.",
                details={
                    "size_bytes": len(data),
                    "max_upload_bytes": self._settings.max_upload_bytes,
                },
            )

        kind = sniff_kind(data)
        expected = "pdf" if extension == ".pdf" else "text"
        if kind != expected:
            raise InvalidDocumentError(
                f"File content ({kind}) does not match its "
                f"{extension} extension.",
                details={"extension": extension, "detected_content": kind},
            )

        sections, page_count = load_document(extension, data)
        document_id = uuid.uuid4().hex
        chunks = chunk_sections(
            sections,
            document_id=document_id,
            document_name=name,
            chunk_size=self._settings.chunk_size,
            chunk_overlap=self._settings.chunk_overlap,
        )
        if not chunks:
            raise InvalidDocumentError(
                "No readable text could be extracted from this document."
            )

        stored_name = f"{uuid.uuid4().hex}{extension}"  # random disk name
        upload_dir = self._settings.upload_dir
        upload_dir.mkdir(parents=True, exist_ok=True)
        (upload_dir / stored_name).write_bytes(data)

        record = DocumentRecord(
            id=document_id,
            name=name,
            content_type=_CONTENT_TYPES[extension],
            size_bytes=len(data),
            chunk_count=len(chunks),
            page_count=page_count,
            stored_name=stored_name,
        )
        logger.info(
            "document_uploaded",
            document_id=document_id,
            name=name,
            size_bytes=len(data),
            chunks=len(chunks),
            pages=page_count,
        )
        return self.add_document(record, chunks)

    # -- Store + retrieval (Session 3) --------------------------------

    def add_document(
        self, record: DocumentRecord, chunks: list[Chunk]
    ) -> DocumentRecord:
        record.chunk_count = len(chunks)
        self._documents[record.id] = record
        self._chunks.extend(chunks)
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
        if not scored:
            return []
        best = scored[0][0]
        return [
            chunk for score, chunk in scored[:top_k] if score >= 0.4 * best
        ]
