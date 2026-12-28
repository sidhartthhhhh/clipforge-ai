import subprocess

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.permissions.models import Creator, ReusePermission


@pytest.fixture(autouse=True)
def clean_cache():
    cache.clear()


@pytest.fixture
def staff(django_user_model):
    return django_user_model.objects.create_user("operator", password="test-only", is_staff=True)


@pytest.fixture
def api(staff):
    client = APIClient()
    client.force_authenticate(staff)
    return client


@pytest.fixture
def permission(db):
    return ReusePermission.objects.create(
        creator=Creator.objects.create(name="Synthetic Creator"),
        rights_holder="Synthetic Creator",
        evidence="Synthetic licence used only by tests",
        allows_derivatives=True,
    )


@pytest.fixture
def media_root(settings, tmp_path):
    settings.STORAGE_ROOT = tmp_path / "media"
    return settings.STORAGE_ROOT


@pytest.fixture(scope="session")
def video_bytes(tmp_path_factory):
    path = tmp_path_factory.mktemp("video") / "synthetic.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=15"]
        + ["-f", "lavfi", "-i", "sine=frequency=440", "-t", "3", "-c:v", "libx264"]
        + ["-pix_fmt", "yuv420p", "-c:a", "aac", str(path)],
        check=True,
        timeout=30,
    )
    return path.read_bytes()
