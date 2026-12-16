"""Document loaders, one per format (Session 4).

Each loader preserves where text came from — page number for PDF,
section heading for txt/md — so chunks can be cited precisely.
Also contains magic-byte sniffing: we trust the file's first bytes,
never the filename or the client-sent content type.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass

from student_affairs_assistant.core.errors import InvalidDocumentError

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}

_BINARY_SIGNATURES = (
    b"PK\x03\x04",  # zip / docx / xlsx / jar
    b"\x89PNG\r\n\x1a\n",  # png
    b"\xff\xd8\xff",  # jpeg
    b"GIF8",  # gif
    b"MZ",  # windows executable
    b"\x7fELF",  # linux executable
)


def sniff_kind(data: bytes) -> str:
    """Return 'pdf', 'text', or 'binary' from the first bytes."""
    if data.startswith(b"%PDF-"):
        return "pdf"
    if any(data.startswith(signature) for signature in _BINARY_SIGNATURES):
        return "binary"
    if b"\x00" in data[:4096]:
        return "binary"
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return "binary"
    return "text"


@dataclass(frozen=True)
class LoadedSection:
    text: str
    page: int | None = None
    section: str | None = None


def clean_text(text: str) -> str:
    """Normalise extracted text: line endings, spaces, blank lines."""
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


_HEADING_RE = re.compile(r"^(?:#{1,6}\s+(.+)|(.{2,60}):)$")


def _load_text(data: bytes) -> list[LoadedSection]:
    text = clean_text(data.decode("utf-8-sig"))
    sections: list[LoadedSection] = []
    current_title: str | None = None
    current_lines: list[str] = []

    def flush() -> None:
        body = clean_text("\n".join(current_lines))
        if body:
            sections.append(LoadedSection(text=body, section=current_title))

    for line in text.split("\n"):
        match = _HEADING_RE.match(line)
        # A "Heading:" line only counts if it has no sentence punctuation.
        is_heading = bool(match) and (
            line.startswith("#") or not re.search(r"[.!?؟]", line)
        )
        if is_heading:
            flush()
            current_title = (match.group(1) or match.group(2)).strip()
            current_lines = [line]  # keep heading inside its section text
        else:
            current_lines.append(line)
    flush()
    return sections


def _load_pdf(data: bytes) -> tuple[list[LoadedSection], int]:
    from pypdf import PdfReader  # lazy: only needed for PDF uploads

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise InvalidDocumentError("PDF is encrypted and cannot be read.")
        sections = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = clean_text(page.extract_text() or "")
            if text:
                sections.append(LoadedSection(text=text, page=page_number))
        return sections, len(reader.pages)
    except InvalidDocumentError:
        raise
    except Exception as exc:
        raise InvalidDocumentError(f"Could not read PDF: {exc}") from exc


def load_document(
    extension: str, data: bytes
) -> tuple[list[LoadedSection], int | None]:
    """Dispatch to the loader for `extension`; returns (sections, pages)."""
    if extension == ".pdf":
        return _load_pdf(data)
    return _load_text(data), None
