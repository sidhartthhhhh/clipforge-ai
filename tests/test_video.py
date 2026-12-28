import subprocess

import pytest
from django.conf import settings

from packages.storage.local import LocalStorage
from packages.video.processing import DEFAULT_TIMEOUT_SECONDS, VideoProcessor


@pytest.mark.media
def test_synthetic_media(tmp_path):
    store = LocalStorage(tmp_path, reserve_bytes=0)
    processor = VideoProcessor(store)
    assert all(processor.available().values())
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=320x240:rate=15",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440",
            "-t",
            "3",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(store.resolve("raw/test.mp4")),
        ],
        check=True,
        timeout=30,
    )
    metadata = processor.validate("raw/test.mp4")
    assert any(s["codec_type"] == "audio" for s in metadata["streams"])
    processor.render("raw/test.mp4", "clips/trim.mp4", duration=1)
    assert float(processor.metadata("clips/trim.mp4")["format"]["duration"]) < 1.2
    for layout in ("crop", "pad"):
        key = f"exports/{layout}.mp4"
        processor.render("raw/test.mp4", key, duration=1, layout=layout)
        stream = processor.metadata(key)["streams"][0]
        assert (stream["width"], stream["height"]) == (1080, 1920)
    with pytest.raises(ValueError, match="layout"):
        processor.render("raw/test.mp4", "clips/bad.mp4", layout="unknown")
    assert processor.render("raw/test.mp4", "thumbnails/test.jpg", thumbnail=True)["size"] > 0
    with pytest.raises(ValueError):
        processor.render("raw/test.mp4", "clips/bad.mp4", start=-1)
    assert not list(store.resolve("temporary").iterdir())


def test_media_timeout_is_below_task_limits():
    assert (
        DEFAULT_TIMEOUT_SECONDS
        < settings.CELERY_TASK_SOFT_TIME_LIMIT
        < settings.CELERY_TASK_TIME_LIMIT
    )
