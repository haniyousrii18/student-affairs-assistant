"""Chunking (Session 4): 800 characters with 120 overlap.

Overlap keeps a rule that straddles a chunk boundary findable from
either side. Chunk boundaries prefer whitespace so words are not
cut in half, and every chunk keeps its page/section metadata.
"""

from __future__ import annotations

from student_affairs_assistant.services.loaders import LoadedSection
from student_affairs_assistant.services.models import Chunk


def chunk_sections(
    sections: list[LoadedSection],
    *,
    document_id: str,
    document_name: str,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in sections:
        text = section.text
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                # Prefer breaking at the last whitespace in the back
                # half of the window instead of mid-word.
                boundary = max(
                    text.rfind(" ", start + chunk_size // 2, end),
                    text.rfind("\n", start + chunk_size // 2, end),
                )
                if boundary > start:
                    end = boundary
            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    Chunk(
                        document_id=document_id,
                        document_name=document_name,
                        page=section.page,
                        section=section.section,
                        chunk_index=len(chunks),
                        text=piece,
                    )
                )
            if end >= len(text):
                break
            # Step back by the overlap, then forward to a word start.
            start = max(end - chunk_overlap, start + 1)
            while start < end and not text[start - 1].isspace():
                start += 1
    return chunks
