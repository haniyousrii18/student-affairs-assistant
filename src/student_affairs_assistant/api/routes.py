"""HTTP routes only — no business logic here (Session 3).

Contract (every status code): docs/contract.md
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Request, UploadFile, status

from student_affairs_assistant.api.deps import (
    get_ask_service,
    get_document_service,
    get_service_request_service,
)
from student_affairs_assistant.api.schemas import (
    AskRequest,
    AskResponse,
    Citation,
    DocumentListResponse,
    DocumentResponse,
    HealthResponse,
    ServiceRequestCreate,
    ServiceRequestResponse,
)
from student_affairs_assistant.services.ask import AskService
from student_affairs_assistant.services.documents import DocumentService
from student_affairs_assistant.services.models import DocumentRecord
from student_affairs_assistant.services.service_requests import (
    ServiceRequest,
    ServiceRequestService,
)

router = APIRouter()


def _request_response(request: ServiceRequest) -> ServiceRequestResponse:
    return ServiceRequestResponse(
        tracking_id=request.tracking_id,
        student_name=request.student_name,
        student_id=request.student_id,
        request_type=request.request_type,
        description=request.description,
        contact_email=request.contact_email,
        status=request.status,
        created_at=request.created_at,
    )


@router.get("/health", response_model=HealthResponse, tags=["health"])
def health(
    request: Request,
    documents: DocumentService = Depends(get_document_service),
) -> HealthResponse:
    return HealthResponse(
        app=request.app.state.settings.app_name,
        llm_provider=request.app.state.provider_name,
        documents=documents.document_count,
    )


@router.post("/ask", response_model=AskResponse, tags=["ask"])
def ask(
    payload: AskRequest,
    ask_service: AskService = Depends(get_ask_service),
) -> AskResponse:
    result = ask_service.ask(payload.question)
    return AskResponse(
        answer=result.answer,
        grounded=result.grounded,
        citations=[
            Citation(
                document_id=chunk.document_id,
                document_name=chunk.document_name,
                page=chunk.page,
                section=chunk.section,
                chunk_index=chunk.chunk_index,
            )
            for chunk in result.citations
        ],
    )


@router.post(
    "/service-requests",
    response_model=ServiceRequestResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["service-requests"],
)
def create_service_request(
    payload: ServiceRequestCreate,
    service: ServiceRequestService = Depends(get_service_request_service),
) -> ServiceRequestResponse:
    created = service.create(
        student_name=payload.student_name,
        student_id=payload.student_id,
        request_type=payload.request_type,
        description=payload.description,
        contact_email=payload.contact_email,
    )
    return _request_response(created)


@router.get(
    "/service-requests/{tracking_id}",
    response_model=ServiceRequestResponse,
    tags=["service-requests"],
)
def get_service_request(
    tracking_id: str,
    service: ServiceRequestService = Depends(get_service_request_service),
) -> ServiceRequestResponse:
    return _request_response(service.get(tracking_id))


def _document_response(record: DocumentRecord) -> DocumentResponse:
    # stored_name (random disk name) is deliberately not exposed.
    return DocumentResponse(
        id=record.id,
        name=record.name,
        content_type=record.content_type,
        size_bytes=record.size_bytes,
        chunk_count=record.chunk_count,
        page_count=record.page_count,
        created_at=record.created_at,
    )


@router.post(
    "/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["documents"],
)
async def upload_document(
    file: UploadFile = File(...),
    documents: DocumentService = Depends(get_document_service),
) -> DocumentResponse:
    # Read at most limit+1 bytes: enough for the service to reject
    # oversize files with 413 without loading a huge file into memory.
    data = await file.read(documents.max_upload_bytes + 1)
    record = documents.process_upload(file.filename or "", data)
    return _document_response(record)


@router.get(
    "/documents", response_model=DocumentListResponse, tags=["documents"]
)
def list_documents(
    documents: DocumentService = Depends(get_document_service),
) -> DocumentListResponse:
    records = documents.list_documents()
    return DocumentListResponse(
        documents=[_document_response(record) for record in records],
        total=len(records),
    )


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    tags=["documents"],
)
def get_document(
    document_id: str,
    documents: DocumentService = Depends(get_document_service),
) -> DocumentResponse:
    return _document_response(documents.get_document(document_id))
