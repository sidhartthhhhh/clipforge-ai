from datetime import timedelta
from unittest.mock import patch

import pytest
from django.db import OperationalError
from django.utils import timezone
from rest_framework.test import APIClient

from apps.ingestion.models import SourceVideo
from apps.permissions.models import AuditEvent
from apps.rendering import services
from apps.rendering.models import Clip
from apps.rendering.tasks import recover_clips, render_clip
from packages.storage.media import media_storage
from packages.video.processing import VideoProcessor

pytestmark = pytest.mark.django_db
URL = "/api/v1/clips/"


@pytest.fixture
def source(permission, media_root, video_bytes):
    stored = media_storage().put("raw/source.mp4", video_bytes)
    return SourceVideo.objects.create(
        permission=permission,
        title="Match",
        storage_key="raw/source.mp4",
        status="READY",
        duration=3,
        width=320,
        height=240,
        **stored,
    )


def request_clip(api, source, **changes):
    body = {"source": str(source.pk), "title": "Win", "start": 0, "duration": 1, **changes}
    return api.post(URL, body, format="json")


@pytest.mark.media
def test_clip_is_rendered_and_downloadable(api, source, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        created = request_clip(api, source)
    assert created.status_code == 201
    clip = Clip.objects.get()
    assert (clip.status, clip.attempts) == ("READY", 1)
    stream = VideoProcessor(media_storage()).metadata(clip.video_key)["streams"][0]
    assert (stream["width"], stream["height"]) == (1080, 1920)

    video = api.get(f"{URL}{clip.pk}/video/")
    assert video["Content-Type"] == "video/mp4"
    assert "attachment" in video["Content-Disposition"]
    assert len(b"".join(video.streaming_content)) == clip.size
    assert api.get(f"{URL}{clip.pk}/thumbnail/")["Content-Type"] == "image/jpeg"
    assert render_clip(str(clip.pk)) == "skipped"

    assert api.delete(f"/api/v1/sources/{source.pk}/").status_code == 409
    with django_capture_on_commit_callbacks(execute=True):
        assert api.delete(f"{URL}{clip.pk}/").status_code == 204
    assert not list(media_storage().resolve("clips").iterdir())
    assert not list(media_storage().resolve("thumbnails").iterdir())


@pytest.mark.parametrize(
    ("changes", "status", "code"),
    [
        ({"start": 2.5}, 409, "clip_exceeds_source"),
        ({"duration": 61}, 400, "http_400"),
        ({"start": -1}, 400, "http_400"),
        ({"layout": "wide"}, 400, "http_400"),
        ({"start": "NaN"}, 400, "http_400"),
    ],
)
def test_invalid_definitions(api, source, changes, status, code):
    response = request_clip(api, source, **changes)
    assert (response.status_code, response.json()["error"]["code"]) == (status, code)


def test_clip_may_end_exactly_with_the_source(api, source):
    SourceVideo.objects.update(duration=3.3)
    assert request_clip(api, source, start=1.1, duration=2.2).status_code == 201
    response = request_clip(api, source, start=1.11, duration=2.2)
    assert response.json()["error"]["code"] == "clip_exceeds_source"


def test_delete_removes_files_saved_after_the_clip_was_loaded(
    api, staff, source, django_capture_on_commit_callbacks
):
    clip = Clip.objects.get(pk=request_clip(api, source).json()["id"])
    media_storage().put("clips/late.mp4", b"late")
    Clip.objects.update(status="READY", video_key="clips/late.mp4")
    with django_capture_on_commit_callbacks(execute=True):
        services.delete_clip(clip, staff)
        services.delete_clip(clip, staff)
    assert not list(media_storage().resolve("clips").iterdir())
    assert AuditEvent.objects.filter(action="clip_deleted").count() == 1


def test_duplicate_and_unready_sources_conflict(api, source):
    assert request_clip(api, source).status_code == 201
    assert request_clip(api, source).json()["error"]["code"] == "duplicate_clip"
    SourceVideo.objects.update(status="PENDING")
    assert request_clip(api, source, start=1).json()["error"]["code"] == "source_not_ready"


@pytest.mark.media
def test_revocation_blocks_requests_queued_work_and_downloads(
    api, source, permission, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        ready = request_clip(api, source).json()["id"]
    queued = request_clip(api, source, start=1).json()["id"]
    api.post(f"/api/v1/permissions/{permission.pk}/revoke/", {"reason": "x"}, format="json")

    assert render_clip(queued) == "FAILED"
    assert Clip.objects.get(pk=queued).failure_reason == "permission_revoked"
    for path in ("video", "thumbnail"):
        response = api.get(f"{URL}{ready}/{path}/")
        assert (response.status_code, response.json()["error"]["code"]) == (
            409,
            "permission_revoked",
        )
    assert api.post(f"{URL}{queued}/retry/").status_code == 409
    assert request_clip(api, source, start=2).status_code == 409


def test_failure_is_recorded_and_can_be_retried(api, source):
    identifier = request_clip(api, source).json()["id"]
    assert api.post(f"{URL}{identifier}/retry/").json()["error"]["code"] == "clip_not_failed"
    media_storage().put("raw/source.mp4", b"corrupt")
    assert render_clip(identifier) == "FAILED"
    assert api.get(f"{URL}{identifier}/").json()["failure_reason"] == "render_failed"
    assert api.get(f"{URL}{identifier}/video/").json()["error"]["code"] == "clip_not_ready"
    assert api.post(f"{URL}{identifier}/retry/").json()["status"] == "QUEUED"
    assert AuditEvent.objects.filter(action="clip_failed").count() == 1


def test_superseded_attempt_discards_its_output(api, source):
    identifier = request_clip(api, source).json()["id"]

    def render(self, source_key, destination, **options):
        Clip.objects.filter(pk=identifier).update(attempts=2)
        return self.storage.put(destination, b"late")

    with patch.object(VideoProcessor, "render", render):
        assert render_clip(identifier) == "superseded"
    assert not list(media_storage().resolve("clips").iterdir())
    assert Clip.objects.get().status == "RENDERING"


def test_recovery_is_bounded(api, source):
    ids = [request_clip(api, source, start=n).json()["id"] for n in (0, 1, 2)]
    old = timezone.now() - timedelta(hours=2)
    Clip.objects.filter(pk=ids[0]).update(status="RENDERING", attempts=1, updated_at=old)
    Clip.objects.filter(pk=ids[1]).update(status="RENDERING", attempts=3, updated_at=old)
    with patch("apps.rendering.tasks.render_clip.delay") as delay:
        assert recover_clips() == 1
        assert recover_clips() == 0
    delay.assert_called_once_with(ids[0])
    assert list(Clip.objects.order_by("start").values_list("status", flat=True)) == [
        "QUEUED",
        "FAILED",
        "QUEUED",
    ]


@pytest.mark.parametrize(("attempts", "status", "failures"), [(1, "QUEUED", 0), (3, "FAILED", 1)])
def test_recovery_cleans_up_after_a_lost_worker(api, source, attempts, status, failures):
    identifier = request_clip(api, source).json()["id"]
    keys = [f"clips/{identifier}-{attempts}.mp4", f"thumbnails/{identifier}-{attempts}.jpg"]
    for key in keys:
        media_storage().put(key, b"partial")
    old = timezone.now() - timedelta(hours=2)
    Clip.objects.update(status="RENDERING", attempts=attempts, updated_at=old)
    with patch("apps.rendering.tasks.render_clip.delay"):
        recover_clips()
    assert Clip.objects.get().status == status
    assert not any(media_storage().resolve(key).exists() for key in keys)
    events = AuditEvent.objects.filter(action="clip_failed", details__reason="worker_lost")
    assert events.count() == failures


def test_broker_outage_does_not_lose_the_request(api, source, django_capture_on_commit_callbacks):
    with (
        patch("apps.rendering.tasks.render_clip.delay", side_effect=OperationalError),
        django_capture_on_commit_callbacks(execute=True),
    ):
        assert request_clip(api, source).status_code == 201
    assert Clip.objects.get().status == "QUEUED"


def test_staff_only(source):
    assert request_clip(APIClient(), source).status_code == 403
    assert APIClient().get(URL).status_code == 403
