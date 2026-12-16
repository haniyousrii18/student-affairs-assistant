# Student-Affairs Assistant 🎓

A university **student-affairs assistant** built for the AI
Engineering course (Sessions 1–4), by Hanii.

- **Ask** questions over uploaded student-guide / regulations
  documents and get answers **with citations** (document name +
  page/section). If the documents don't contain the answer, it
  says so instead of hallucinating a rule, fee, or deadline.
- **Act**: submit a **service request** (transcript, enrollment
  certificate, ID card replacement, grade appeal...) and receive a
  real **tracking id** you can query later. The LLM never creates
  requests or invents ids — validated code does.

> ⚠️ The documents in `sample_documents/` are **synthetic samples**
> written for this project, not official university documents.
> Upload your real student guide/regulations to use it for real,
> and always verify important deadlines with the office.

## ⭐ No API key required

**The project runs and all tests pass WITHOUT an OpenAI API key.**
By default it uses a built-in **mock LLM provider** that answers
extractively from the retrieved document chunks. The OpenAI
provider is optional and only activates if you put
`OPENAI_API_KEY` in `.env` (see below). `GET /health` tells you
which provider is active (`"mock"` or `"openai"`).

## Run it

Requires [uv](https://docs.astral.sh/uv/) and Python ≥ 3.11.

```bash
uv sync
uv run fastapi dev src/student_affairs_assistant/main.py
```

Then open <http://127.0.0.1:8000/docs> for the interactive API docs.
(Alternative: `uv run uvicorn student_affairs_assistant.main:app --reload`)

### Try it end to end (curl)

```bash
# 1) Health — note llm_provider: "mock" (no key needed)
curl http://127.0.0.1:8000/health

# 2) Upload the sample documents (txt/md/pdf only, max 2 MB)
curl -F "file=@sample_documents/student-guide.md" http://127.0.0.1:8000/documents
curl -F "file=@sample_documents/regulations.txt" http://127.0.0.1:8000/documents

# 3) Ask — answer is grounded in the chunks, with citations
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How much is the transcript fee?"}'

# 4) Create a service request — returns a tracking id like SR-1A2B3C4D
curl -X POST http://127.0.0.1:8000/service-requests \
  -H "Content-Type: application/json" \
  -d '{"student_name":"Hanii","student_id":"202100123",
       "request_type":"transcript",
       "description":"I need an official transcript in English please.",
       "contact_email":"hanii@example.com"}'

# 5) Check it by tracking id
curl http://127.0.0.1:8000/service-requests/SR-XXXXXXXX
```

### Run the tests (offline, no key)

```bash
uv run pytest
```

## Optional: use the real OpenAI provider

You do **not** need this to run, demo, or submit the project. If
you want real LLM answers later:

1. Create an account / sign in at <https://platform.openai.com>.
2. Add billing / credits (Settings → Billing). API usage is paid
   separately from a ChatGPT subscription; a small credit is enough
   for this project. Set a usage limit to be safe.
3. Create an API key (API keys → Create new secret key) and copy it
   once — it won't be shown again.
4. Copy `.env.example` to `.env` and put the key there:
   `OPENAI_API_KEY=sk-...`
5. Restart the app. `/health` should now show
   `"llm_provider": "openai"`.

🔒 **Never commit `.env` or share your key.** `.env` is already in
`.gitignore` (it was added before the first commit). Only
`.env.example` (empty key) belongs in git. If a key ever leaks,
revoke it immediately on the platform and create a new one.

## How the four sessions map to this project

| Session | Where |
|---|---|
| 1. LLM from Python, key in `.env`, `.gitignore` first, four attempts | `scripts/try_llm.py`, `providers/llm.py`, `docs/session1-attempts.md` |
| 2. RFC, layered structure, settings, structlog, one provider, one timeout | `docs/RFC.md`, `core/`, `providers/llm.py` |
| 3. Contract table, FastAPI, schemas, unified errors, lifespan + `Depends` | `docs/contract.md`, `api/` |
| 4. Secure upload (allowlist, random name, size limit, magic bytes), loaders, clean text, 800/120 chunks | `services/documents.py`, `services/loaders.py`, `services/chunking.py` |

Layers (one-way dependencies): `api → services → providers/prompts → core`.

```
src/student_affairs_assistant/
  core/       settings (pydantic-settings), structlog logging, errors
  providers/  LLM provider: mock default / OpenAI optional, one timeout
  prompts/    pure prompt builders
  services/   documents (upload/load/chunk/retrieve), ask, service requests
  api/        routes, schemas, Depends, the one error converter, app factory
  main.py     entry point
docs/         session1-attempts.md, RFC.md, contract.md
sample_documents/  synthetic student guide / regulations / fees
tests/        health, ask, upload security, action, error shape
```

Every error response has the unified shape
`{"error": {"code": "...", "message": "...", "details": {...}}}` —
see `docs/contract.md` for every endpoint and status code.

Known limits (honest scope): documents' chunks and service
requests are stored in memory and reset on restart; retrieval is
keyword-based (no embeddings yet); there is no authentication yet.
See `docs/RFC.md` (non-goals / who can be harmed).

## Push to your own GitHub and submit

Deadline context: **Sunday 2026-12-20**.

1. Create a **new public repository** on your GitHub account
   (e.g. `student-affairs-assistant`). Do **not** initialise it
   with a README/.gitignore — this project already has history
   (4 commits, one per session) that you will push as-is.
2. In this project folder:

   ```bash
   git remote add origin https://github.com/<your-username>/student-affairs-assistant.git
   git branch -M main
   git push -u origin main
   ```

3. Open the repo on GitHub and check: 4 commits, README renders,
   and **no `.env` file** anywhere.
4. Submit the repository link through the course form:
   <https://forms.gle/SGj5zU3s728waphK9>
