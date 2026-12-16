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

import os
import re
from dataclasses import dataclass
from typing import Protocol


class ProviderError(Exception):
    """The LLM provider failed (network, auth, timeout, ...)."""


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
        arabic = bool(re.search(r"[\u0600-\u06FF]", prompt))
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

        self._client = OpenAI(api_key=api_key, timeout=timeout_seconds)
        self._model = model
        self._timeout_seconds = timeout_seconds

    def generate(self, prompt: str, sources: list[SourceSnippet]) -> str:
        # `sources` are already embedded in the prompt by the prompts
        # layer; the parameter keeps one interface for both providers.
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                timeout=self._timeout_seconds,  # the one timeout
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


def build_llm_provider_from_env() -> LLMProvider:
    """Session 1 factory: read the key from the environment.

    No key -> mock provider (project still runs). Key -> OpenAI.
    Session 2 replaces this with validated pydantic-settings.
    """
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return MockLLMProvider()
    return OpenAIProvider(
        api_key=api_key,
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "30")),
    )
