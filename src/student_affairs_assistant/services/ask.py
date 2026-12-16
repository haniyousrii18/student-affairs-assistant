"""Ask service: retrieve chunks -> grounded, cited answer.

The LLM never answers from its own knowledge here: with no relevant
chunk, the answer is an honest "I don't have this information"
(Session 1, attempt 1 lesson).
"""

from __future__ import annotations

from dataclasses import dataclass

from student_affairs_assistant.core.logging import get_logger
from student_affairs_assistant.prompts.ask import build_ask_prompt
from student_affairs_assistant.providers.llm import LLMProvider, SourceSnippet
from student_affairs_assistant.services.documents import Chunk, DocumentService

logger = get_logger(__name__)


@dataclass(frozen=True)
class AskResult:
    answer: str
    grounded: bool
    citations: list[Chunk]


class AskService:
    def __init__(self, provider: LLMProvider, documents: DocumentService) -> None:
        self._provider = provider
        self._documents = documents

    def ask(self, question: str) -> AskResult:
        chunks = self._documents.search(question, top_k=4)
        excerpts = [(chunk.citation_label, chunk.text) for chunk in chunks]
        sources = [
            SourceSnippet(
                document_name=chunk.document_name,
                location=chunk.location,
                text=chunk.text,
            )
            for chunk in chunks
        ]
        answer = self._provider.generate(
            build_ask_prompt(question, excerpts), sources=sources
        )
        logger.info(
            "question_answered",
            provider=self._provider.name,
            grounded=bool(chunks),
            citations=len(chunks),
        )
        return AskResult(answer=answer, grounded=bool(chunks), citations=chunks)
