"""Session 3 tests: health, ask without docs, action, error shape."""

VALID_REQUEST = {
    "student_name": "Hanii",
    "student_id": "202100123",
    "request_type": "transcript",
    "description": "I need an official transcript in English please.",
    "contact_email": "hanii@example.com",
}


def assert_error_shape(body, code):
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)
    assert isinstance(body["error"]["details"], dict)


def test_health_reports_mock_provider_without_key(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["llm_provider"] == "mock"
    assert body["documents"] == 0


def test_ask_without_documents_says_it_does_not_know(client):
    response = client.post(
        "/ask", json={"question": "How much is an official transcript?"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["grounded"] is False
    assert body["citations"] == []
    assert "don't have information" in body["answer"]


def test_service_request_create_and_get_by_tracking_id(client):
    created = client.post("/service-requests", json=VALID_REQUEST)
    assert created.status_code == 201
    body = created.json()
    assert body["tracking_id"].startswith("SR-")
    assert body["status"] == "received"

    fetched = client.get(f"/service-requests/{body['tracking_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["tracking_id"] == body["tracking_id"]
    assert fetched.json()["request_type"] == "transcript"


def test_service_request_unknown_tracking_id_404_shape(client):
    response = client.get("/service-requests/SR-DOESNOTEXIST")
    assert response.status_code == 404
    assert_error_shape(response.json(), "not_found")


def test_validation_error_uses_unified_shape(client):
    response = client.post("/ask", json={"question": "x"})
    assert response.status_code == 422
    assert_error_shape(response.json(), "validation_error")

    bad_request = dict(VALID_REQUEST, contact_email="not-an-email")
    response = client.post("/service-requests", json=bad_request)
    assert response.status_code == 422
    assert_error_shape(response.json(), "validation_error")
