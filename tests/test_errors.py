import logging
from unittest.mock import patch

from rest_framework.exceptions import PermissionDenied, Throttled, ValidationError
from rest_framework.test import APIClient

from apps.core.errors import exception_handler


def test_unhandled_exception_is_logged_and_hidden(caplog):
    client = APIClient(raise_request_exception=False)
    with (
        patch("apps.health.views.dependencies", side_effect=RuntimeError("private detail")),
        caplog.at_level(logging.ERROR, logger="django.request"),
    ):
        response = client.get("/api/v1/health/ready/")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "http_500"
    assert response.json()["error"]["request_id"] == response["X-Request-ID"]
    assert b"private detail" not in response.content
    assert any(r.exc_info and r.exc_info[0] is RuntimeError for r in caplog.records)


def test_error_headers_are_preserved():
    response = exception_handler(Throttled(wait=7), {})
    assert response.status_code == 429
    assert response["Retry-After"] == "7"


def test_only_validation_errors_expose_details():
    invalid = exception_handler(ValidationError({"url": ["Required."]}), {})
    assert invalid.status_code == 400
    assert invalid.data["error"]["details"] == {"url": ["Required."]}

    denied = exception_handler(PermissionDenied("internal reason"), {})
    assert denied.status_code == 403
    assert "details" not in denied.data["error"]
    assert "internal reason" not in str(denied.data)
