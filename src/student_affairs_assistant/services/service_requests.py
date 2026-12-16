"""Service requests (the action): real stored tickets with tracking ids.

This is the fix for Session 1 attempt 4: the LLM never creates a
request or invents a tracking id — validated code does, and the id
can be queried afterwards.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from student_affairs_assistant.core.errors import NotFoundError
from student_affairs_assistant.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ServiceRequest:
    tracking_id: str
    student_name: str
    student_id: str
    request_type: str
    description: str
    contact_email: str
    status: str = "received"
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ServiceRequestService:
    """In-memory store (resets on restart; see RFC constraints)."""

    def __init__(self) -> None:
        self._requests: dict[str, ServiceRequest] = {}

    def create(
        self,
        *,
        student_name: str,
        student_id: str,
        request_type: str,
        description: str,
        contact_email: str,
    ) -> ServiceRequest:
        tracking_id = f"SR-{uuid.uuid4().hex[:8].upper()}"
        while tracking_id in self._requests:  # practically impossible
            tracking_id = f"SR-{uuid.uuid4().hex[:8].upper()}"
        request = ServiceRequest(
            tracking_id=tracking_id,
            student_name=student_name,
            student_id=student_id,
            request_type=request_type,
            description=description,
            contact_email=contact_email,
        )
        self._requests[tracking_id] = request
        logger.info(
            "service_request_created",
            tracking_id=tracking_id,
            request_type=request_type,
        )
        return request

    def get(self, tracking_id: str) -> ServiceRequest:
        request = self._requests.get(tracking_id.strip().upper())
        if request is None:
            raise NotFoundError(
                f"Service request {tracking_id!r} was not found.",
                details={"tracking_id": tracking_id},
            )
        return request
