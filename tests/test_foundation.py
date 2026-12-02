import hashlib
import logging
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from django.core.exceptions import ImproperlyConfigured
from rest_framework.test import APIClient

from apps.automation.tasks import demonstrate
from packages.ai.interfaces import MockTranscriptionProvider
from packages.configuration import required
from packages.logging.formatters import SafeJSONFormatter
from packages.storage.local import LocalStorage


def test_configuration(monkeypatch):
    monkeypatch.delenv("MISSING_SETTING", raising=False)
    with pytest.raises(ImproperlyConfigured):
        required("MISSING_SETTING")
    monkeypatch.setenv("MISSING_SETTING", "valid")
    assert required("MISSING_SETTING") == "valid"


def test_live_without_dependencies():
    with patch("apps.health.views.dependencies", side_effect=AssertionError):
        response = APIClient().get("/api/v1/health/live/")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}
    assert len(response["X-Request-ID"]) == 36


@pytest.mark.parametrize("healthy,code", [(True, 200), (False, 503)])
def test_ready(healthy, code):
    with patch(
        "apps.health.views.dependencies",
        return_value={"database": healthy, "redis": True},
    ):
        response = APIClient().get("/api/v1/health/ready/")
    assert response.status_code == code
    assert "database" not in response.json()


def test_system_access():
    client = APIClient()
    response = client.get("/api/v1/system/status/")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "http_403"

    client.force_authenticate(
        user=SimpleNamespace(
            is_staff=True,
            is_active=True,
            is_authenticated=True,
        )
    )

    with (
        patch(
            "apps.health.views.dependencies",
            return_value={"database": True, "redis": True},
        ),
        patch("apps.health.views.app.control.inspect") as inspect,
    ):
        inspect.return_value.ping.return_value = {"worker": {"ok": "pong"}}
        response = client.get("/api/v1/system/status/")

    assert response.status_code == 200
    assert response.json()["workers"] == "online"


def test_unknown_route_and_body_limit():
    client = APIClient()
    assert client.get("/missing/").json()["error"]["code"] == "http_404"
    assert (
        client.post(
            "/api/v1/health/live/",
            data="x",
            content_type="text/plain",
            CONTENT_LENGTH="1048577",
        ).status_code
        == 413
    )


def test_storage(tmp_path):
    store = LocalStorage(
        tmp_path / "media",
        max_bytes=1024,
        reserve_bytes=0,
    )
    data = b"synthetic"

    result = store.put("raw/test.bin", data)

    assert result == {
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }

    for key in ["../escape", "/etc/passwd", "raw/../../escape"]:
        with pytest.raises(ValueError):
            store.resolve(key)

    (store.root / "escape").symlink_to(tmp_path)

    with pytest.raises(ValueError):
        store.resolve("escape/file")

    with pytest.raises(OSError):
        store.put("raw/large", b"x" * 2048)

    with pytest.raises(FileNotFoundError):
        store.stat("raw/missing")

    with pytest.raises(RuntimeError), store.temporary() as temporary:
        (temporary / "file").write_text("test")
        raise RuntimeError()

    assert not temporary.exists()


def test_mock_ai(tmp_path):
    audio = tmp_path / "synthetic.wav"
    audio.write_bytes(b"fixture")

    assert MockTranscriptionProvider().transcribe(audio).provider == "mock"

    with pytest.raises(FileNotFoundError):
        MockTranscriptionProvider().transcribe(tmp_path / "missing")


def test_tasks():
    assert demonstrate.apply(kwargs={"value": "test"}).get()["value"] == "test"
    assert demonstrate.apply(kwargs={"fail": True}).failed()
    assert demonstrate.apply(kwargs={"retry_once": True}).get()["attempt"] == 2


def test_log_redaction():
    record = logging.LogRecord(
        "test",
        logging.ERROR,
        "",
        1,
        "password=secret",
        (),
        None,
    )
    assert "secret" not in SafeJSONFormatter().format(record)


def test_login_page():
    response = APIClient().get("/accounts/login/")
    assert response.status_code == 200
    assert b"csrfmiddlewaretoken" in response.content


@pytest.mark.django_db
def test_staff_session(django_user_model):
    django_user_model.objects.create_user(
        username="test_staff",
        password="test-password-only",
        is_staff=True,
    )

    client = APIClient()

    assert client.login(
        username="test_staff",
        password="test-password-only",
    )

    with (
        patch(
            "apps.health.views.dependencies",
            return_value={"database": True, "redis": True},
        ),
        patch("apps.health.views.app.control.inspect") as inspect,
    ):
        inspect.return_value.ping.return_value = {"worker": {"ok": "pong"}}

        response = client.get("/api/v1/system/status/")

    assert response.status_code == 200
    assert response.json()["workers"] == "online"

    client.logout()

    assert client.get("/api/v1/system/status/").status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize("is_staff, expected", [(True, 200), (False, 403)])
def test_login_form_csrf_and_logout(django_user_model, is_staff, expected):
    django_user_model.objects.create_user(
        username="form-user", password="test-form-only", is_staff=is_staff
    )
    client = APIClient(enforce_csrf_checks=True)
    login_url = "/accounts/login/"
    assert client.get(login_url).status_code == 200
    credentials = {"username": "form-user", "password": "test-form-only"}
    assert client.post(login_url, credentials).status_code == 403
    token = client.cookies["csrftoken"].value
    assert (
        client.post(
            login_url,
            {**credentials, "csrfmiddlewaretoken": token},
            HTTP_ORIGIN="https://untrusted.invalid",
        ).status_code
        == 403
    )
    rejected = client.post(
        login_url, {**credentials, "password": "wrong", "csrfmiddlewaretoken": token}
    )
    assert rejected.status_code == 200
    assert b"Invalid username or password" in rejected.content
    assert "_auth_user_id" not in client.session
    response = client.post(login_url, {**credentials, "csrfmiddlewaretoken": token})
    assert response.status_code == 302
    assert "_auth_user_id" in client.session
    with (
        patch("apps.health.views.dependencies", return_value={"database": True, "redis": True}),
        patch("apps.health.views.app.control.inspect") as inspect,
    ):
        inspect.return_value.ping.return_value = {"worker": {"ok": "pong"}}
        for endpoint in ("/api/v1/system/status/", "/api/schema/", "/api/docs/"):
            assert client.get(endpoint).status_code == expected
    assert client.get("/accounts/logout/").status_code == 405
    assert client.post("/accounts/logout/").status_code == 403
    assert (
        client.post(
            "/accounts/logout/", {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        ).status_code
        == 302
    )
    assert "_auth_user_id" not in client.session
    assert client.get("/api/v1/system/status/").status_code == 403


def test_credentialed_cors():
    client = APIClient()
    allowed = client.get("/api/v1/health/live/", HTTP_ORIGIN="http://localhost:3000")
    assert allowed["Access-Control-Allow-Origin"] == "http://localhost:3000"
    assert allowed["Access-Control-Allow-Credentials"] == "true"
    denied = client.get("/api/v1/health/live/", HTTP_ORIGIN="https://untrusted.invalid")
    assert "Access-Control-Allow-Origin" not in denied


def test_native_provider_errors(tmp_path, monkeypatch):
    import sys

    from packages.ai.interfaces import MLXTranscriptionProvider

    with pytest.raises(ValueError, match="local model"):
        MLXTranscriptionProvider(tmp_path / "absent")
    provider = MLXTranscriptionProvider(tmp_path)
    with pytest.raises(FileNotFoundError):
        provider.transcribe(tmp_path / "absent.wav")
    audio = tmp_path / "synthetic.wav"
    audio.write_bytes(b"test")
    monkeypatch.setitem(sys.modules, "mlx_whisper", None)
    with pytest.raises(ModuleNotFoundError):
        provider.transcribe(audio)
    assert APIClient().get("/api/v1/health/live/").status_code == 200
