from datetime import timedelta
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from apps.ingestion.models import SourceVideo
from apps.ingestion.tasks import recover_sources, validate_source
from apps.permissions.models import AuditEvent

pytestmark = pytest.mark.django_db
URL = "/api/v1/sources/"


def upload(api, permission, data, name="clip.mp4"):
    return api.post(
        URL,
        {
            "permission": str(permission.pk),
            "title": "Match",
            "file": SimpleUploadedFile(name, data),
        },
    )


@pytest.mark.media
def test_upload_is_stored_validated_and_audited(
    api, permission, media_root, video_bytes, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        response = upload(api, permission, video_bytes, "../../evil.MP4")
    assert response.status_code == 201
    source = SourceVideo.objects.get()
    assert source.storage_key == f"raw/{source.pk}.mp4"
    assert (media_root / source.storage_key).read_bytes() == video_bytes
    assert (source.status, source.width, source.height) == ("READY", 320, 240)
    assert source.duration == pytest.approx(3, abs=0.2)
    assert AuditEvent.objects.filter(action="source_ingested", object_id=source.pk).exists()
    assert validate_source(str(source.pk)) == "skipped"


def test_invalid_media_is_rejected(api, permission, media_root, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        assert upload(api, permission, b"not a video").status_code == 201
    source = SourceVideo.objects.get()
    assert (source.status, source.rejection_reason) == ("REJECTED", "invalid_media")


def test_denied_permission_stores_nothing(api, permission, media_root):
    permission.revoked_at = timezone.now()
    permission.save()
    response = upload(api, permission, b"x")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "permission_revoked"
    assert not media_root.exists()


def test_duplicate_content_is_refused_and_cleaned_up(api, permission, media_root):
    assert upload(api, permission, b"same").status_code == 201
    response = upload(api, permission, b"same")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "duplicate_source"
    assert len(list((media_root / "raw").iterdir())) == 1


def test_file_type_and_size_limits(api, permission, media_root, settings):
    assert upload(api, permission, b"x", "a.exe").status_code == 400
    settings.MAX_UPLOAD_BYTES = 3
    assert upload(api, permission, b"1234").status_code == 400
    settings.STORAGE_MAX_BYTES = 1
    response = upload(api, permission, b"12")
    assert response.json()["error"]["code"] == "storage_full"


def test_large_body_allowed_only_for_uploads(api, permission, media_root):
    data = b"x" * (2 * 1024 * 1024)
    assert upload(api, permission, data).status_code == 201
    response = api.post("/api/v1/creators/", {"name": "x" * len(data)}, format="json")
    assert response.status_code == 413


def test_delete_removes_file(api, permission, media_root, django_capture_on_commit_callbacks):
    identifier = upload(api, permission, b"x").json()["id"]
    with django_capture_on_commit_callbacks(execute=True):
        assert api.delete(f"{URL}{identifier}/").status_code == 204
    assert not list((media_root / "raw").iterdir())
    assert AuditEvent.objects.filter(action="source_deleted").count() == 1


def test_recovery_redispatches_only_stale_sources(api, permission, media_root):
    upload(api, permission, b"x")
    with patch("apps.ingestion.tasks.validate_source.delay") as delay:
        assert recover_sources() == 0
        SourceVideo.objects.update(updated_at=timezone.now() - timedelta(hours=1))
        assert recover_sources() == 1
        assert recover_sources() == 0
    delay.assert_called_once()


def test_upload_requires_staff(permission, media_root):
    assert upload(APIClient(), permission, b"x").status_code == 403
