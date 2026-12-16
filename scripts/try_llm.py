"""Session 1 experiment, updated in Session 2: call the LLM from Python.

Usage:
    uv run python scripts/try_llm.py "When does course registration close?"

Works WITHOUT an API key (mock provider). If you put OPENAI_API_KEY
in .env, the same script calls the real OpenAI API through the
openai client. Settings are validated by pydantic-settings; the key
is never printed or committed.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from student_affairs_assistant.core.config import get_settings  # noqa: E402
from student_affairs_assistant.core.logging import configure_logging  # noqa: E402
from student_affairs_assistant.prompts.ask import build_ask_prompt  # noqa: E402
from student_affairs_assistant.providers.llm import build_llm_provider  # noqa: E402


def main() -> None:
    settings = get_settings()  # validated at startup
    configure_logging(settings.log_level)
    question = " ".join(sys.argv[1:]) or "When does course registration close?"
    provider = build_llm_provider(settings)
    print(f"provider: {provider.name} (mock = no API key needed)")
    print(provider.generate(build_ask_prompt(question, []), sources=[]))


if __name__ == "__main__":
    main()
