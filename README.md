# Student-Affairs Assistant

A university student-affairs assistant: ask questions over the
student guide / regulations documents and get cited answers, and
submit a service request (support ticket) with a tracking id.

**No API key is required.** The project runs and all tests pass
offline with a built-in mock LLM provider. An OpenAI provider is
available optionally via `.env` (see `.env.example`).

```bash
uv sync
uv run python scripts/try_llm.py "When does course registration close?"
```

See `docs/session1-attempts.md` for the Session 1 experiments.
