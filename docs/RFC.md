# RFC — University Student-Affairs Assistant

Author: Hanii. Status: implemented (Sessions 1–4).
Deadline context: Sunday 2026-12-20.

## Problem

Students repeatedly ask student affairs (شؤون الطلاب) the same
questions — registration deadlines, transcript fees, attendance
rules, grade appeals — and queue at the office for answers that are
already written in the student guide and regulations. When they need
an actual service (transcript, enrollment certificate, ID card
replacement...), there is no simple way to submit the request and
follow it up with a tracking id.

A naive LLM chatbot makes this worse, as shown in
`docs/session1-attempts.md`: without documents it hallucinates
deadlines and fees, and asked to "create a request" it invents a
tracking id while storing nothing.

## Goals

1. Answer student questions **only from uploaded student-guide /
   regulations documents**, with a citation (document name +
   page/section) the student can verify.
2. Say clearly "I don't have this information" instead of guessing.
3. Let a student **submit a service request** (support ticket) and
   receive a real **tracking id**, then query its status by that id.
4. Run and pass tests **without an OpenAI API key** (mock provider
   by default); use OpenAI only when a key is provided in `.env`.
5. Apply Sessions 1–4 properly: env safety, RFC + layered design,
   API contract + unified errors, secure upload + chunking.

## Non-goals

- Not an official university system; sample documents are synthetic
  and clearly labelled. It does not replace the student-affairs
  office or official announcements.
- No student authentication / authorization in this version
  (anyone with a tracking id can query that request — see "who can
  be harmed").
- No payments, no integration with the university SIS/database.
- No vector database / embeddings yet: retrieval is simple keyword
  scoring over chunks (enough for this scope; embeddings are future
  work).
- The LLM never performs actions: creating a request is normal
  validated code, never a prompt.

## Requirements (each with its source)

| # | Requirement | Source |
|---|---|---|
| R1 | LLM called from Python via the `openai` client; key in `.env`; `.env` in `.gitignore` before first commit | Session 1 |
| R2 | Four domain attempts documented where they fail (no info / one doc / all docs / action) | Session 1 |
| R3 | This RFC: problem, goals, non-goals, requirements+source, constraints, who can be harmed | Session 2 |
| R4 | Layers `core / providers / services / prompts / api`, one-way dependencies | Session 2 |
| R5 | Settings via pydantic-settings, validated at startup; structlog logs, not `print`; one provider class; one timeout | Session 2 |
| R6 | Contract table: endpoint / method / every status code | Session 3 (`docs/contract.md`) |
| R7 | FastAPI `/health` + core endpoints; schemas validate input; errors raised in services; one file converts to HTTP unified error shape; services built once in lifespan; `Depends` | Session 3 |
| R8 | `POST /documents`: allowlist txt/md/pdf, random disk name, size limit, sniff first bytes (magic bytes), reject wrong extension/content | Session 4 |
| R9 | Loader per format preserving page/section; clean text; chunks of 800 chars with 120 overlap | Session 4 |
| R10 | Answer from chunks with citations (document name + page/section) | Sessions 1+4 (attempts 1–3 lessons) |
| R11 | Action endpoint creates a service request with tracking id; GET by id | Session 1 attempt 4 lesson + project idea |
| R12 | Works with **no API key** (mock default); OpenAI optional via `.env` | Project constraint (no key yet) |
| R13 | Deadline Sunday 2026-12-20; push to own GitHub and submit the form | Course instructions |

## Constraints

- Solo project, short deadline (2026-12-20): prefer simple,
  explainable code over frameworks. In-memory stores for documents'
  chunks and service requests (data resets on restart — acceptable
  for the demo, stated honestly in the README).
- No OpenAI API key / billing yet → mock provider default (R12).
- Uploaded files are untrusted input → allowlist + magic-byte
  sniffing + size limit + random disk names (R8).
- Arabic + English content must both work (tokenization and the
  mock answer handle Arabic text).
- One timeout for the LLM call, configured in settings.

## Who can be harmed, and how we reduce it

- **A student misled by a wrong deadline/fee** could miss
  registration or an appeal window. → Answers are grounded in
  uploaded documents with citations; with no relevant chunk the
  assistant says it doesn't know; sample documents are labelled
  synthetic/not official.
- **A student whose request is "created" by an LLM hallucination**
  waits for a service that was never requested. → Requests are
  created only by the validated `POST /service-requests` endpoint
  returning a real stored tracking id (attempt 4 lesson).
- **A student whose personal data leaks**: name, student id, email
  in a service request; anyone who guesses/gets a tracking id can
  read that request (no auth in this version). → Tracking ids are
  random (unguessable-ish), logs never contain the API key, and
  auth is listed as required future work before real deployment.
- **The university / office staff** if students treat synthetic
  sample fees as official. → Samples are labelled everywhere;
  README says upload the real guide and verify with the office.
- **The developer (me)** if the API key leaks via git. → `.env` in
  `.gitignore` from before the first commit; only `.env.example`
  is committed; key never logged.
- **The server** via malicious uploads (executables renamed to
  `.pdf`, huge files, path traversal in filenames). → Extension
  allowlist + magic-byte sniffing + size limit + random disk name
  (original filename never used as a path).

## Design — layers and one-way dependencies

```
api        HTTP only: routes, schemas, Depends, error conversion
 │         depends on services + core
services   business logic: documents, ask, service requests
 │         depends on providers + prompts + core
providers  outside world: LLM (mock default / OpenAI optional)
 │         depends on core
prompts    pure text builders, no I/O
 │         depends on nothing
core       settings, logging, errors
           depends on nothing
```

Dependencies point one way only: `api → services → providers/prompts
→ core`. Core never imports services; services never import FastAPI;
the API layer contains no business logic.

- **Settings** (`core/config.py`): pydantic-settings, validated at
  startup; invalid config fails fast.
- **Logging** (`core/logging.py`): structlog everywhere in app code,
  no `print`.
- **Provider** (`providers/llm.py`): one interface, mock default,
  OpenAI when a key exists, one timeout from settings.
- **Errors**: services raise `AppError` subclasses (`core/errors.py`);
  `api/errors.py` is the single place converting them (plus
  validation/HTTP errors) to
  `{"error": {"code", "message", "details"}}`.
- **Services built once** in the FastAPI lifespan and injected with
  `Depends` (`api/deps.py`).
- **Contract**: see `docs/contract.md` for every endpoint, method,
  and status code.
- **Documents** (Session 4): secure upload → loader per format
  (page for PDF, section for md/txt) → clean text → 800/120 chunks
  with metadata → keyword retrieval → cited answer.
