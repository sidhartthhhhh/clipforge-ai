import pytest
from rest_framework.test import APIClient

from apps.core.views import client_address

pytestmark = pytest.mark.django_db
LOGIN = "/accounts/login/"


def test_session_reports_user_and_csrf_token_works(staff):
    client = APIClient(enforce_csrf_checks=True)
    anonymous = client.get("/api/v1/session/").json()
    assert (anonymous["username"], anonymous["is_staff"]) == (None, False)

    client.login(username="operator", password="test-only")
    session = client.get("/api/v1/session/").json()
    assert (session["username"], session["is_staff"]) == ("operator", True)
    assert client.post("/api/v1/creators/", {"name": "A"}, format="json").status_code == 403
    allowed = client.post(
        "/api/v1/creators/", {"name": "A"}, format="json", HTTP_X_CSRFTOKEN=session["csrf_token"]
    )
    assert allowed.status_code == 201


@pytest.mark.parametrize(("same", "attempts"), [("address", 10), ("username", 50)])
def test_repeated_failures_are_throttled(staff, same, attempts):
    client = APIClient()
    for n in range(attempts):
        username = "operator" if same == "username" else f"user{n}"
        address = f"192.0.2.{n + 2}" if same == "username" else "192.0.2.1"
        body = {"username": username, "password": "wrong"}
        assert client.post(LOGIN, body, REMOTE_ADDR=address).status_code == 200
    valid = {"username": "operator", "password": "test-only"}
    blocked = client.post(LOGIN, valid, REMOTE_ADDR="192.0.2.1")
    assert blocked.status_code == 429
    assert b"Too many failed attempts" in blocked.content
    assert "_auth_user_id" not in client.session


@pytest.mark.parametrize(("trusted", "expected"), [(False, "10.0.0.1"), (True, "192.0.2.9")])
def test_client_address_trusts_only_the_proxy_entry(rf, settings, trusted, expected):
    settings.TRUST_PROXY_HEADERS = trusted
    request = rf.get("/", REMOTE_ADDR="10.0.0.1", HTTP_X_FORWARDED_FOR="6.6.6.6, 192.0.2.9")
    assert client_address(request) == expected


def test_success_resets_failures(staff):
    client = APIClient()
    valid = {"username": "operator", "password": "test-only"}
    for _ in range(2):
        for _ in range(9):
            client.post(LOGIN, {**valid, "password": "wrong"})
        assert client.post(LOGIN, valid).status_code == 302
