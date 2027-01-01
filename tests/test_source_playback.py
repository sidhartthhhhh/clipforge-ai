import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core import streaming
from apps.ingestion.models import SourceVideo
from packages.storage.media import media_storage

pytestmark = pytest.mark.django_db
DATA = bytes(range(100))


@pytest.fixture
def source(permission, media_root):
    stored = media_storage().put("raw/source.mov", DATA)
    return SourceVideo.objects.create(
        permission=permission,
        title="Match",
        storage_key="raw/source.mov",
        status="READY",
        duration=3,
        **stored,
    )


def play(client, source, header=None):
    extra = {"HTTP_RANGE": header} if header else {}
    return client.get(f"/api/v1/sources/{source.pk}/video/", **extra)


def test_whole_file_is_streamed_privately(api, source):
    response = play(api, source)
    assert response.status_code == 200
    assert b"".join(response.streaming_content) == DATA
    assert response["Content-Type"] == "video/quicktime"
    assert response["Accept-Ranges"] == "bytes"
    assert response["Cache-Control"] == "private, no-store"
    assert "attachment" not in response.get("Content-Disposition", "")


@pytest.mark.parametrize(
    ("header", "start", "end"),
    [
        ("bytes=0-9", 0, 9),
        ("bytes=90-", 90, 99),
        ("bytes=95-500", 95, 99),
        ("bytes=-10", 90, 99),
        ("bytes=-500", 0, 99),
        ("bytes=99-99", 99, 99),
    ],
)
def test_seeking_returns_the_requested_bytes(api, source, header, start, end):
    response = play(api, source, header)
    assert response.status_code == 206
    assert response.content == DATA[start : end + 1]
    assert response["Content-Range"] == f"bytes {start}-{end}/100"
    assert response["Content-Length"] == str(end - start + 1)


def test_open_ended_ranges_are_bounded(api, source, monkeypatch):
    monkeypatch.setattr(streaming, "MAX_RANGE_BYTES", 30)
    response = play(api, source, "bytes=20-")
    assert response.content == DATA[20:50]
    assert response["Content-Range"] == "bytes 20-49/100"


@pytest.mark.parametrize("header", ["bytes=100-", "bytes=500-600", "bytes=-0"])
def test_range_outside_the_file_is_refused(api, source, header):
    response = play(api, source, header)
    assert response.status_code == 416
    assert response["Content-Range"] == "bytes */100"


@pytest.mark.parametrize(
    "header", ["bytes=-", "bytes=9-2", "bytes=0-1,4-5", "items=0-5", "bytes=a-b", "bytes=-1-5"]
)
def test_unsupported_ranges_fall_back_to_the_whole_file(api, source, header):
    response = play(api, source, header)
    assert response.status_code == 200
    assert b"".join(response.streaming_content) == DATA


def test_playback_stops_when_permission_is_revoked(api, source, permission):
    assert play(api, source, "bytes=0-9").status_code == 206
    permission.revoked_at = timezone.now()
    permission.save()
    response = play(api, source, "bytes=10-19")
    assert (response.status_code, response.json()["error"]["code"]) == (409, "permission_revoked")


def test_unavailable_sources_are_refused(api, source):
    SourceVideo.objects.update(status="PENDING")
    assert play(api, source).json()["error"]["code"] == "source_not_ready"
    SourceVideo.objects.update(status="READY")
    media_storage().delete(source.storage_key)
    response = play(api, source)
    assert (response.status_code, response.json()["error"]["code"]) == (409, "file_missing")


def test_playback_requires_staff(source, django_user_model):
    assert play(APIClient(), source).status_code == 403
    client = APIClient()
    client.force_authenticate(django_user_model.objects.create_user("viewer"))
    assert play(client, source).status_code == 403
