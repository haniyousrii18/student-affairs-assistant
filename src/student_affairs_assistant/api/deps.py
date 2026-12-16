"""Dependency injection (Session 3).

Services are built ONCE in the app lifespan (api/app.py) and stored
on app.state; routes receive them through Depends — never construct
services inside a route.
"""

from __future__ import annotations

from fastapi import Request

from student_affairs_assistant.services.ask import AskService
from student_affairs_assistant.services.documents import DocumentService
from student_affairs_assistant.services.service_requests import (
    ServiceRequestService,
)


def get_document_service(request: Request) -> DocumentService:
    return request.app.state.document_service


def get_ask_service(request: Request) -> AskService:
    return request.app.state.ask_service


def get_service_request_service(request: Request) -> ServiceRequestService:
    return request.app.state.service_request_service
