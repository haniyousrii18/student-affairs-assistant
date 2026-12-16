"""Session 1 experiment: call the LLM from Python.

Usage:
    uv run python scripts/try_llm.py "When does course registration close?"

Works WITHOUT an API key (mock provider answers that it has no
documents). If you put OPENAI_API_KEY in .env, the same script calls
the real OpenAI API through the openai client. The key is read from
.env / the environment and is never printed or committed.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from student_affairs_assistant.prompts.ask import build_ask_prompt  # noqa: E402
from student_affairs_assistant.providers.llm import (  # noqa: E402
    build_llm_provider_from_env,
)


def load_dotenv(path: Path = Path(".env")) -> None:
    """Tiny .env loader for this script (the app uses pydantic-settings)."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def main() -> None:
    load_dotenv()
    question = " ".join(sys.argv[1:]) or "When does course registration close?"
    provider = build_llm_provider_from_env()
    print(f"provider: {provider.name} (mock = no API key needed)")
    print(provider.generate(build_ask_prompt(question, []), sources=[]))


if __name__ == "__main__":
    main()
