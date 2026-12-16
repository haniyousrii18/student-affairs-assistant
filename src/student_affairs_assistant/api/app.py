"""FastAPI app factory (Session 3).

Settings are validated at startup and services are built ONCE in
the lifespan, then injected into routes via Depends (api/deps.py).
Runs without an API key: the provider is mock unless OPENAI_API_KEY
is set in .env.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from student_affairs_assistant.api.errors import register_exception_handlers
from student_affairs_assistant.api.routes import router
from student_affairs_assistant.core.config import Settings, get_settings
from student_affairs_assistant.core.logging import configure_logging, get_logger
from student_affairs_assistant.providers.llm import build_llm_provider
from student_affairs_assistant.services.ask import AskService
from student_affairs_assistant.services.documents import DocumentService
from student_affairs_assistant.services.service_requests import (
    ServiceRequestService,
)

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()  # validated here, fail fast
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        provider = build_llm_provider(settings)
        document_service = DocumentService(settings)
        app.state.settings = settings
        app.state.provider_name = provider.name
        app.state.document_service = document_service
        app.state.ask_service = AskService(provider, document_service)
        app.state.service_request_service = ServiceRequestService()
        logger.info(
            "app_started",
            app=settings.app_name,
            llm_provider=provider.name,
            api_key_required=False,
        )
        yield
        logger.info("app_stopped")

    app = FastAPI(
        title=settings.app_name,
        description=(
            "Ask questions over student-guide documents with citations, "
            "and submit service requests with a tracking id. "
            "Runs without an API key (mock provider by default)."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )
    register_exception_handlers(app)
    app.include_router(router)
    return app
