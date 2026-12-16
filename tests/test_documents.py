"""Session 4 tests: secure upload, loaders, chunking, cited answers."""

from student_affairs_assistant.services.chunking import chunk_sections
from student_affairs_assistant.services.loaders import LoadedSection
from tests.test_api import assert_error_shape

GUIDE = """# Student Guide

## Official Transcript
An official transcript can be requested from student affairs.
The transcript fee is 100 EGP for the Arabic copy and the
transcript is issued within three working days after payment.

## Registration
Course registration closes at the end of the second week.
"""


def make_text_pdf(text: str) -> bytes:
    """Build a minimal one-page PDF containing `text` (no extra deps)."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
        + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n".encode()
    pdf += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF"
    ).encode()
    return bytes(pdf)


def test_upload_markdown_then_ask_with_citation(client):
    uploaded = client.post(
        "/documents",
        files={"file": ("student-guide.md", GUIDE.encode(), "text/markdown")},
    )
    assert uploaded.status_code == 201
    document = uploaded.json()
    assert document["name"] == "student-guide.md"
    assert document["chunk_count"] >= 1

    listed = client.get("/documents")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    fetched = client.get(f"/documents/{document['id']}")
    assert fetched.status_code == 200

    answer = client.post(
        "/ask", json={"question": "How much is the transcript fee?"}
    )
    assert answer.status_code == 200
    body = answer.json()
    assert body["grounded"] is True
    assert "100 EGP" in body["answer"]
    assert body["citations"][0]["document_name"] == "student-guide.md"
    assert body["citations"][0]["section"] == "Official Transcript"


def test_arabic_question_over_arabic_text(client):
    text = (
        "الحضور:\n"
        "الحضور مطلوب بنسبة 75% على الأقل، والغياب أكثر من 25% "
        "بدون عذر مقبول يؤدي إلى الحرمان من الامتحان النهائي.\n"
    )
    uploaded = client.post(
        "/documents",
        files={"file": ("regulations.txt", text.encode(), "text/plain")},
    )
    assert uploaded.status_code == 201
    answer = client.post(
        "/ask", json={"question": "كام نسبة الحضور المطلوبة قبل الحرمان؟"}
    )
    body = answer.json()
    assert body["grounded"] is True
    assert "75%" in body["answer"]


def test_upload_pdf_preserves_page_in_citation(client):
    pdf = make_text_pdf("The enrollment certificate is free of charge")
    uploaded = client.post(
        "/documents", files={"file": ("guide.pdf", pdf, "application/pdf")}
    )
    assert uploaded.status_code == 201
    assert uploaded.json()["page_count"] == 1

    answer = client.post(
        "/ask",
        json={"question": "Is the enrollment certificate free of charge?"},
    )
    body = answer.json()
    assert body["grounded"] is True
    assert body["citations"][0]["page"] == 1


def test_upload_rejects_disallowed_type_415(client):
    response = client.post(
        "/documents",
        files={"file": ("program.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert response.status_code == 415
    assert_error_shape(response.json(), "unsupported_document_type")


def test_upload_rejects_wrong_magic_bytes_422(client):
    # Plain text renamed to .pdf
    response = client.post(
        "/documents",
        files={"file": ("fake.pdf", b"just text, not a pdf", "application/pdf")},
    )
    assert response.status_code == 422
    assert_error_shape(response.json(), "invalid_document")

    # Real PDF bytes renamed to .txt
    response = client.post(
        "/documents",
        files={"file": ("fake.txt", make_text_pdf("hello"), "text/plain")},
    )
    assert response.status_code == 422
    assert_error_shape(response.json(), "invalid_document")


def test_upload_rejects_oversize_413(client):
    # Test settings cap uploads at 10_000 bytes (tests/conftest.py).
    response = client.post(
        "/documents",
        files={"file": ("big.txt", b"a " * 6000, "text/plain")},
    )
    assert response.status_code == 413
    assert_error_shape(response.json(), "document_too_large")


def test_get_unknown_document_404_shape(client):
    response = client.get("/documents/nope")
    assert response.status_code == 404
    assert_error_shape(response.json(), "not_found")


def test_chunking_800_with_120_overlap():
    text = " ".join(f"word{i}" for i in range(600))  # ~4k chars
    chunks = chunk_sections(
        [LoadedSection(text=text, section="Guide")],
        document_id="doc1",
        document_name="guide.md",
        chunk_size=800,
        chunk_overlap=120,
    )
    assert len(chunks) > 3
    assert all(len(chunk.text) <= 800 for chunk in chunks)
    assert all(chunk.section == "Guide" for chunk in chunks)
    # Overlap: the start of chunk 2 appears inside chunk 1.
    assert chunks[1].text[:40] in chunks[0].text
