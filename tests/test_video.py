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


@pytest.mark.media
def test_busy_footage_respects_the_bitrate_ceiling(tmp_path):
    store = LocalStorage(tmp_path, reserve_bytes=0)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi"]
        + ["-i", "testsrc2=size=640x360:rate=60,noise=alls=60:allf=t"]
        + ["-t", "3", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]
        + [str(store.resolve("raw/busy.mp4"))],
        check=True,
        timeout=30,
    )
    result = VideoProcessor(store).render(
        "raw/busy.mp4", "clips/busy.mp4", duration=3, layout="crop"
    )
    # Three seconds plus one buffer at 12 Mbit/s, with a small container allowance.
    assert result["size"] < 4 * 12_000_000 / 8 * 1.05


def make_video(path, size, pixel_format="yuv420p"):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={size}:rate=15"]
        + ["-t", "2", "-c:v", "libx264", "-pix_fmt", pixel_format, str(path)],
        check=True,
        timeout=30,
    )


def dimensions(data):
    return data["streams"][0]["width"], data["streams"][0]["height"]


@pytest.mark.media
def test_original_layout_accepts_odd_dimensions(tmp_path):
    store = LocalStorage(tmp_path, reserve_bytes=0)
    make_video(store.resolve("raw/odd.mp4"), "321x241", "yuv444p")
    processor = VideoProcessor(store)
    processor.render("raw/odd.mp4", "clips/odd.mp4", duration=1, layout="original")
    assert dimensions(processor.validate("clips/odd.mp4")) == (320, 240)


@pytest.mark.media
def test_rotated_video_reports_its_displayed_size(tmp_path):
    store = LocalStorage(tmp_path, reserve_bytes=0)
    make_video(tmp_path / "landscape.mp4", "320x240")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-display_rotation", "90", "-i", str(tmp_path / "landscape.mp4")]
        + ["-c", "copy", str(store.resolve("raw/phone.mp4"))],
        check=True,
        timeout=30,
    )
    processor = VideoProcessor(store)
    assert dimensions(processor.validate("raw/phone.mp4")) == (240, 320)
    processor.render("raw/phone.mp4", "clips/phone.mp4", duration=1)
    assert dimensions(processor.validate("clips/phone.mp4")) == (240, 320)
