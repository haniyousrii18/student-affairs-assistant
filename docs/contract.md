# API Contract (Session 3, extended in Session 4)

Base URL (local): `http://127.0.0.1:8000`
Interactive docs: `http://127.0.0.1:8000/docs`

**Every error** uses the unified shape:

```json
{"error": {"code": "not_found", "message": "...", "details": {}}}
```

## Endpoints and every status code

| Endpoint | Method | Success | Error status codes |
|---|---|---|---|
| `/health` | GET | `200` `{status, app, llm_provider, documents}` | `500` internal_error |
| `/documents` | POST (multipart `file`) | `201` document `{id, name, content_type, size_bytes, chunk_count, page_count, created_at}` | `413` document_too_large, `415` unsupported_document_type, `422` invalid_document / validation_error, `500` internal_error |
| `/documents` | GET | `200` `{documents[], total}` | `500` internal_error |
| `/documents/{document_id}` | GET | `200` document | `404` not_found, `500` internal_error |
| `/ask` | POST | `200` `{answer, grounded, citations[]}` | `422` validation_error, `502` llm_provider_unavailable, `500` internal_error |
| `/service-requests` | POST | `201` service request with `tracking_id` | `422` validation_error, `500` internal_error |
| `/service-requests/{tracking_id}` | GET | `200` service request | `404` not_found, `500` internal_error |
| any unknown path | any | — | `404` not_found (unified shape) |

## Notes

- `llm_provider` in `/health` is `"mock"` when no API key is set
  (the default — **no key is required to run or test**) and
  `"openai"` when `OPENAI_API_KEY` is set in `.env`.
- `/ask` with no uploaded/relevant documents returns `200` with
  `grounded: false`, empty `citations`, and an answer saying the
  information is not in the uploaded documents. It never invents a
  rule, fee, or deadline.
- Citations contain `document_id`, `document_name`, `page`
  (PDF) or `section` (txt/md), and `chunk_index`.
- `tracking_id` looks like `SR-1A2B3C4D`. Keep it: it is the only
  handle for `GET /service-requests/{tracking_id}`.
- Upload rules (Session 4): only `.txt` / `.md` / `.pdf`
  (allowlist, else `415`); max size from `MAX_UPLOAD_BYTES`
  (default 2,000,000 bytes, else `413`); the first bytes are
  sniffed — content that doesn't match the extension (text renamed
  to `.pdf`, PDF/executable renamed to `.txt`) is rejected `422`;
  empty/no-text files are `422`. Files are stored under a random
  disk name (never exposed in the API). Text is cleaned and split
  into 800-char chunks with 120 overlap, preserving page (PDF) or
  section (txt/md) for citations.
- Validation rules: question 3–1000 chars; student_id 4–20
  letters/digits/dashes; description 10–2000 chars; contact_email
  must look like an email; request_type must be one of
  `transcript`, `enrollment_certificate`, `id_card_replacement`,
  `grade_appeal`, `registration_help`, `medical_excuse`, `other`.
