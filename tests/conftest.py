"""Shared test client. No API key: settings force the mock provider
and ignore any developer .env file, so tests pass fully offline."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from student_affairs_assistant.api.app import create_app
from student_affairs_assistant.core.config import Settings


@pytest.fixture()
def client(tmp_path):
    settings = Settings(
        _env_file=None,
        openai_api_key="",
        upload_dir=tmp_path / "uploads",
        max_upload_bytes=10_000,
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client
