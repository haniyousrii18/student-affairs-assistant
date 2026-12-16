"""LLM providers (Session 1, refined in Session 2).

One provider interface, two implementations:

- ``MockLLMProvider`` — the DEFAULT. Needs no API key and no network.
  It answers extractively from the retrieved document chunks, so the
  whole project runs and every test passes offline.
- ``OpenAIProvider`` — optional. Used only when ``OPENAI_API_KEY`` is
  set in ``.env``. Calls the LLM from Python through the official
  ``openai`` client, with ONE explicit timeout for the whole call.

Nothing in this project requires an API key to run or to test.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from student_affairs_assistant.core.errors import ProviderUnavailableError
from student_affairs_assistant.core.logging import get_logger

if TYPE_CHECKING:
    from student_affairs_assistant.core.config import Settings

logger = get_logger(__name__)

# Backwards-compatible name; converted to HTTP 502 by api/errors.py.
ProviderError = ProviderUnavailableError


@dataclass(frozen=True)
class SourceSnippet:
    """One retrieved chunk handed to the provider for grounding."""

    document_name: str
    location: str  # e.g. "page 2" or "section: Registration"
    text: str

    @property
    def citation(self) -> str:
        return f"[{self.document_name}, {self.location}]"


class LLMProvider(Protocol):
    name: str

    def generate(self, prompt: str, sources: list[SourceSnippet]) -> str:
        """Return an answer for ``prompt`` grounded in ``sources``."""
        ...


class MockLLMProvider:
    """Offline extractive provider: answers from the chunks themselves.

    It never invents facts: with no sources it says it does not know,
    and with sources it quotes the most relevant chunk and cites it.
    This is what makes the project demoable without an API key.
    """

    name = "mock"

    def generate(self, prompt: str, sources: list[SourceSnippet]) -> str:
        question = prompt.rsplit("Question:", 1)[-1]
        arabic = bool(re.search(r"[\u0600-\u06FF]", question))
        if not sources:
            if arabic:
                return (
                    "معنديش معلومة عن الموضوع ده في مستندات شؤون الطلاب "
                    "المرفوعة لحد دلوقتي. ارفع دليل الطالب أو اللائحة "
                    "الأول وبعدين اسأل تاني."
                )
            return (
                "I don't have information about that in the uploaded "
                "student-affairs documents yet. Upload the student guide "
                "or regulations first, then ask again."
            )
        best = sources[0]
        snippet = " ".join(best.text.split())
        if len(snippet) > 600:
            snippet = snippet[:600].rstrip() + "..."
        if arabic:
            return f"حسب المستندات المرفوعة: {snippet} {best.citation}"
        return f"Based on the uploaded documents: {snippet} {best.citation}"


class OpenAIProvider:
    """Real LLM call from Python via the official ``openai`` client.

    The API key comes from the environment (loaded from ``.env`` by the
    settings layer); it is never hardcoded and never logged. One
    timeout (``timeout_seconds``) bounds the whole request.
    """

    name = "openai"

    def __init__(self, api_key: str, model: str, timeout_seconds: float) -> None:
        from openai import OpenAI  # imported lazily: mock mode needs no SDK call

        # The ONE timeout for the whole LLM call.
        self._client = OpenAI(api_key=api_key, timeout=timeout_seconds)
        self._model = model
        self._timeout_seconds = timeout_seconds

    def generate(self, prompt: str, sources: list[SourceSnippet]) -> str:
        # `sources` are already embedded in the prompt by the prompts
        # layer; the parameter keeps one interface for both providers.
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a university student-affairs assistant. "
                            "Answer ONLY from the provided document excerpts, "
                            "cite them like [document, page/section], and say "
                            "clearly when the excerpts do not contain the answer."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            )
        except Exception as exc:  # auth, network, timeout, rate limit...
            raise ProviderError(f"OpenAI request failed: {exc}") from exc
        content = response.choices[0].message.content
        if not content:
            raise ProviderError("OpenAI returned an empty answer.")
        return content


def build_llm_provider(settings: "Settings") -> LLMProvider:
    """One provider class chosen from validated settings (Session 2).

    No API key -> mock provider (the default; nothing requires a key).
    Key present in .env -> OpenAI provider with the one timeout.
    The key itself is never logged.
    """
    if not settings.use_openai:
        logger.info("llm_provider_selected", provider="mock", reason="no_api_key")
        return MockLLMProvider()
    logger.info(
        "llm_provider_selected",
        provider="openai",
        model=settings.openai_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
    return OpenAIProvider(
        api_key=settings.openai_api_key.strip(),
        model=settings.openai_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
