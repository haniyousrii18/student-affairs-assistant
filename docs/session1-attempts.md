# Session 1 — Four Attempts and Where Each One Fails

Idea: a **university student-affairs assistant**. A student asks about
registration, transcripts, ID cards, attendance, appeals... and can
submit a **service request** (support ticket) and get a tracking id.

Session 1 rule applied first: the API key lives in `.env`, and
`.env` was added to `.gitignore` **before the first commit**.
`.env.example` (no real key) is the only env file in git.
The project also runs **without any key**: a mock provider is the
default, and the OpenAI provider is used only when
`OPENAI_API_KEY` is set in `.env`. Try it:

```bash
uv run python scripts/try_llm.py "When does course registration close?"
```

Below are the four domain attempts. Each one is a real way a beginner
would try to build this with an LLM, and exactly where it breaks.
(Try them yourself with `scripts/try_llm.py` once you have a key;
the failure modes below are what to look for — do not trust a fluent
answer just because it sounds confident.)

## Attempt 1 — No information: just ask the LLM

Prompt: *"When does course registration close at my university, and
how much is an official transcript?"* — with no documents given.

**Where it fails:** the model does not know *my* university's rules.
It answers from general knowledge / other universities, or invents a
plausible deadline and fee. A confident, fluent, **wrong** answer is
worse than no answer: a student could miss registration because of
it. There is also no citation to check.

**Lesson:** the assistant must answer from *our* documents, and must
say "I don't have this information" when it has none. (This is why
the mock provider refuses to invent an answer with no sources.)

## Attempt 2 — One document: paste the student guide

Prompt: paste `sample_documents/student-guide.md`, then ask:
*"How much absence is allowed before I am deprived of the final
exam?"*

**Where it fails:** the attendance rule (75%) is in the
**regulations**, not in the guide. With only one document pasted,
the model either says it doesn't know (good but useless) or fills
the gap from general knowledge (hallucination). Real student
questions cross documents: guide + regulations + fees.

**Lesson:** we need *all* the documents searchable, and retrieval
that picks the relevant parts per question — not one pasted file.

## Attempt 3 — All documents: paste everything every time

Prompt: paste the guide + regulations + fees (and imagine the real
versions: hundreds of pages of PDFs) into every question.

**Where it fails:**

- **Cost/limits:** paying to re-send the whole corpus per question;
  real guides exceed the context window.
- **Dilution:** the relevant paragraph drowns in irrelevant text;
  answers get vaguer and citations point nowhere precise.
- **Conflicts/staleness:** old and new versions pasted together —
  the model cannot tell which rule is current, and neither can we.
- **No structure:** page/section information is lost, so the student
  cannot verify the answer in the original document.

**Lesson:** split documents into **chunks** (Session 4: 800 chars,
120 overlap), keep page/section metadata, retrieve only the few
relevant chunks, and cite them.

## Attempt 4 — Action: ask the LLM to create the service request

Prompt: *"Create a transcript request for student 202100123 and give
me the tracking id."*

**Where it fails:** the LLM cannot *do* anything. It will happily
reply "Your request was created, tracking id SR-12345" — a
**hallucinated tracking id**. Nothing was stored, nobody received
the request, and the student waits forever for a transcript that was
never requested. This is the most dangerous failure: it looks like
success.

**Lesson:** actions belong in **our code**, not in the prompt. The
project therefore has a real endpoint, `POST /service-requests`,
which validates the input, stores the request, and returns a real
tracking id the student can query with
`GET /service-requests/{tracking_id}`. The LLM only helps answer
questions from documents; it never invents ids, fees, or deadlines.

## Summary

| Attempt | Input | Failure |
|---|---|---|
| 1. No info | question only | Hallucinated deadline/fee, no citation |
| 2. One document | guide pasted | Answer lives in another document |
| 3. All documents | everything pasted | Cost, context limit, dilution, no citations |
| 4. Action | "create my request" | Fake tracking id, nothing actually stored |

These four failures are the requirements for Sessions 2–4:
an RFC and layered design (S2), a real API contract with validated
inputs and unified errors (S3), and secure document upload with
loaders and chunking for grounded, cited answers (S4).
