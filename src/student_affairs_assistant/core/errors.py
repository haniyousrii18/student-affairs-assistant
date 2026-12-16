"""Application errors (Sessions 2-3).

Services raise these; exactly one place in the API layer
(`api/errors.py`) converts them to the unified HTTP error shape:
``{"error": {"code": ..., "message": ..., "details": {...}}}``.
"""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class DocumentTooLargeError(AppError):
    status_code = 413
    code = "document_too_large"


class UnsupportedDocumentError(AppError):
    status_code = 415
    code = "unsupported_document_type"


class InvalidDocumentError(AppError):
    status_code = 422
    code = "invalid_document"


class ProviderUnavailableError(AppError):
    status_code = 502
    code = "llm_provider_unavailable"
