"""Request/response schemas: input validation lives here (Session 3)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

RequestType = Literal[
    "transcript",
    "enrollment_certificate",
    "id_card_replacement",
    "grade_appeal",
    "registration_help",
    "medical_excuse",
    "other",
]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    app: str
    llm_provider: str  # "mock" (no key needed) or "openai"
    documents: int


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)

    @field_validator("question")
    @classmethod
    def _strip(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("question is too short")
        return value


class Citation(BaseModel):
    document_id: str
    document_name: str
    page: int | None = None
    section: str | None = None
    chunk_index: int


class AskResponse(BaseModel):
    answer: str
    grounded: bool
    citations: list[Citation]


class DocumentResponse(BaseModel):
    id: str
    name: str
    content_type: str
    size_bytes: int
    chunk_count: int
    page_count: int | None = None
    created_at: datetime


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    total: int


class ServiceRequestCreate(BaseModel):
    student_name: str = Field(min_length=2, max_length=100)
    student_id: str = Field(pattern=r"^[A-Za-z0-9-]{4,20}$")
    request_type: RequestType
    description: str = Field(min_length=10, max_length=2000)
    contact_email: str = Field(
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=200
    )

    @field_validator("student_name", "description", "contact_email")
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()


class ServiceRequestResponse(BaseModel):
    tracking_id: str
    student_name: str
    student_id: str
    request_type: str
    description: str
    contact_email: str
    status: str
    created_at: datetime
