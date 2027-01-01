import json
import subprocess
import sys
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.captions.models import CaptionTrack
from apps.captions.tasks import recover_captions, transcribe_clip
from apps.ingestion.models import SourceVideo
from apps.permissions.models import AuditEvent
from apps.rendering.models import Clip
from packages.ai import isolated
from packages.ai.interfaces import MLXTranscriptionProvider, Transcript, Word
from packages.storage.media import media_storage
from packages.video.captions import group_words, unsupported_characters
from packages.video.processing import VideoProcessor

SPOKEN = Transcript("Hello there", "en", "test", (Word("Hello", 0, 0.4), Word("there", 0.4, 0.9)))
CUES = [{"start": 0.5, "end": 1.0, "text": "Hello there"}]


@pytest.fixture
def clip(permission, media_root, video_bytes, settings):
    settings.CAPTION_FONT = ""
    settings.TRANSCRIPTION_MODEL = "/models/test"
    stored = media_storage().put("raw/source.mp4", video_bytes)
    source = SourceVideo.objects.create(
        permission=permission,
        title="Match",
        storage_key="raw/source.mp4",
        status="READY",
        duration=3,
        width=320,
        height=240,
        **stored,
    )
    media_storage().put("clips/first.mp4", video_bytes)
    media_storage().put("thumbnails/first.jpg", b"image")
    return Clip.objects.create(
        source=source,
        title="Win",
        start=0,
        duration=2,
        status="READY",
        attempts=1,
        video_key="clips/first.mp4",
        thumbnail_key="thumbnails/first.jpg",
    )


@pytest.fixture
def track(clip):
    return CaptionTrack.objects.create(clip=clip, status="READY", cues=CUES)


def url(clip):
    return f"/api/v1/clips/{clip.pk}/captions/"


def code(response):
    return response.status_code, response.json()["error"]["code"]


def files(category):
    return sorted(path.name for path in media_storage().resolve(category).iterdir())


def test_words_are_grouped_into_readable_captions():
    words = [
        Word(text, start, start + 0.3)
        for text, start in [("Go", 0.1), ("left.", 0.4), ("Now", 0.8), ("wait", 3.0), ("late", 9.0)]
    ]
    cues = group_words(words, 4)
    assert [cue["text"] for cue in cues] == ["Go left.", "Now", "wait"]
    assert cues[0] == {"start": 0.1, "end": 0.8, "text": "Go left."}
    assert cues[1]["end"] == 1.3
    assert all(a["end"] <= b["start"] for a, b in zip(cues, cues[1:], strict=False))
    long = group_words([Word("extraordinary", n / 10, n / 10 + 0.1) for n in range(9)], 4)
    assert all(len(cue["text"]) <= 28 for cue in long)
    assert group_words([], 4) == []


def test_overlapping_word_times_never_produce_overlapping_captions():
    words = [Word("One.", 0, 2.0), Word("Two.", 1.0, 1.2), Word("Three.", 1.1, 3.0)]
    cues = group_words(words, 3)
    assert all(a["end"] <= b["start"] for a, b in zip(cues, cues[1:], strict=False))
    assert all(cue["end"] > cue["start"] for cue in cues)


def test_characters_missing_from_the_font_are_reported():
    assert unsupported_characters("Hello, world! 100%", "") == ""
    assert unsupported_characters("Café ok", "") == "é"
    assert set("नमस्ते") <= set(unsupported_characters("नमस्ते ok", ""))


def test_scripts_that_cannot_be_shaped_are_reported():
    with (
        patch("packages.video.captions.features.check", return_value=False),
        patch("packages.video.captions.load_font") as load_font,
    ):
        load_font.return_value.getmask.side_effect = lambda c: c.encode()
        assert unsupported_characters("ok नम", "") == "नम"


@pytest.mark.media
@pytest.mark.django_db
def test_draft_edit_and_remove_captions(api, clip, django_capture_on_commit_callbacks):
    with (
        patch("apps.captions.tasks.transcribe", return_value=SPOKEN) as transcribe,
        django_capture_on_commit_callbacks(execute=True),
    ):
        assert api.post(url(clip)).status_code == 200
    audio = transcribe.call_args.args[0]
    assert audio.suffix == ".wav" and not audio.exists()
    body = api.get(f"/api/v1/clips/{clip.pk}/").json()
    assert body["captions"]["status"] == "READY"
    assert body["captions"]["cues"] == [{"start": 0.0, "end": 1.05, "text": "Hello there"}]
    assert (body["captioned"], body["status"]) == (False, "READY")
    assert code(api.post(url(clip))) == (409, "captions_exist")

    with django_capture_on_commit_callbacks(execute=True):
        assert api.put(url(clip), {"cues": CUES}, format="json").status_code == 200
    body = api.get(f"/api/v1/clips/{clip.pk}/").json()
    assert (body["captioned"], body["status"], body["attempts"]) == (True, "READY", 2)
    # The new files replace the old ones instead of piling up.
    assert files("clips") == [f"{clip.pk}-2.mp4"]
    assert files("thumbnails") == [f"{clip.pk}-2.jpg"]

    with django_capture_on_commit_callbacks(execute=True):
        body = api.delete(url(clip)).json()
    assert body["captions"] is None
    clip.refresh_from_db()
    assert (clip.captioned, clip.status) == (False, "READY")
    assert files("clips") == [f"{clip.pk}-3.mp4"]
    actions = AuditEvent.objects.filter(object_type="clip").values_list("action", flat=True)
    assert {"captions_requested", "captions_ready", "captions_applied", "captions_removed"} <= set(
        actions
    )


def brightest(path, second, top, height):
    """Return the brightest grey level in a horizontal band of one frame."""
    args = ["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(path), "-frames:v", "1"]
    args += ["-vf", f"crop=iw:{height}:0:{top},format=gray", "-f", "rawvideo", "-"]
    return max(subprocess.run(args, capture_output=True, check=True, timeout=30).stdout)


@pytest.mark.media
@pytest.mark.parametrize(
    ("layout", "band", "size"),
    [("crop", (1250, 200), (1080, 1920)), ("original", (140, 90), (320, 240))],
)
def test_captions_appear_only_at_their_time(media_root, tmp_path, layout, band, size):
    source = tmp_path / "black.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:size=320x240:rate=15"]
        + ["-t", "3", "-pix_fmt", "yuv420p", str(source)],
        check=True,
        timeout=30,
    )
    storage = media_storage()
    storage.put("raw/black.mp4", source.read_bytes())
    processor = VideoProcessor(storage)
    cues = [{"start": 1.0, "end": 2.0, "text": "Watch this"}]
    processor.render("raw/black.mp4", "clips/out.mp4", duration=3, layout=layout, captions=cues)
    path = storage.resolve("clips/out.mp4")
    assert [brightest(path, t, *band) > 200 for t in (0.5, 1.5, 2.5)] == [False, True, False]
    assert brightest(path, 1.5, 0, 60) < 60
    data = processor.metadata("clips/out.mp4")
    assert (data["streams"][0]["width"], data["streams"][0]["height"]) == size
    assert float(data["format"]["duration"]) == pytest.approx(3, abs=0.15)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "cues",
    [
        [],
        [{"start": 0, "end": 1, "text": " "}],
        [{"start": 0, "end": 1, "text": "x" * 121}],
        [{"start": 1, "end": 1, "text": "a"}],
        [{"start": 0, "end": 1, "text": "a"}, {"start": 0.5, "end": 1.5, "text": "b"}],
        [{"start": 0, "end": 2.5, "text": "a"}],
        [{"start": 0, "end": "NaN", "text": "a"}],
        [{"start": 0, "end": 1, "text": "नमस्ते"}],
        [{"start": n / 200, "end": (n + 1) / 200, "text": "a"} for n in range(201)],
    ],
)
def test_invalid_captions_are_refused(api, clip, track, cues):
    assert api.put(url(clip), {"cues": cues}, format="json").status_code == 400
    clip.refresh_from_db()
    assert (clip.status, clip.captioned) == ("READY", False)


@pytest.mark.django_db
def test_requests_that_the_current_state_forbids(api, clip, permission, settings):
    assert code(api.put(url(clip), {"cues": CUES}, format="json")) == (409, "captions_not_ready")
    settings.TRANSCRIPTION_MODEL = ""
    assert code(api.post(url(clip))) == (409, "captions_unavailable")
    settings.TRANSCRIPTION_MODEL = "/models/test"
    Clip.objects.update(status="RENDERING")
    assert code(api.post(url(clip))) == (409, "clip_not_ready")
    Clip.objects.update(status="READY", captioned=True)
    CaptionTrack.objects.create(clip=clip, status="READY", cues=CUES)
    Clip.objects.update(status="RENDERING")
    assert code(api.put(url(clip), {"cues": CUES}, format="json")) == (409, "clip_not_ready")
    assert code(api.delete(url(clip))) == (409, "clip_not_ready")
    permission.revoked_at = timezone.now()
    permission.save()
    Clip.objects.update(status="READY")
    for method in (api.post, api.put, api.delete):
        response = method(url(clip), {"cues": CUES}, format="json")
        assert code(response) == (409, "permission_revoked")


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (isolated.TranscriptionError("x"), "transcription_failed"),
        (isolated.TranscriptionTimeout("x"), "transcription_timeout"),
        (OSError("x"), "storage_unavailable"),
    ],
)
def test_failures_are_recorded_and_can_be_retried(api, clip, error, reason):
    api.post(url(clip))
    track = CaptionTrack.objects.get()
    with patch("apps.captions.tasks.transcribe", side_effect=error):
        assert transcribe_clip(track.pk) == "FAILED"
    body = api.get(f"/api/v1/clips/{clip.pk}/").json()
    assert body["captions"]["failure_reason"] == reason
    assert body["status"] == "READY"
    assert api.post(url(clip)).json()["captions"]["status"] == "QUEUED"


@pytest.mark.django_db
def test_silent_clips_and_revoked_rights_are_not_transcribed(api, clip, permission):
    api.post(url(clip))
    track = CaptionTrack.objects.get()
    with patch("apps.captions.tasks.transcribe") as transcribe:
        with patch.object(VideoProcessor, "extract_audio", return_value=False):
            transcribe_clip(track.pk)
        track.refresh_from_db()
        assert track.failure_reason == "no_speech"
        CaptionTrack.objects.update(status="QUEUED")
        permission.revoked_at = timezone.now()
        permission.save()
        transcribe_clip(track.pk)
        track.refresh_from_db()
        assert track.failure_reason == "permission_revoked"
    transcribe.assert_not_called()


@pytest.mark.django_db
def test_removing_captions_discards_a_running_transcription(api, clip):
    api.post(url(clip))
    track = CaptionTrack.objects.get()

    def remove_meanwhile(*args):
        assert api.delete(url(clip)).status_code == 200
        return SPOKEN

    with patch("apps.captions.tasks.transcribe", side_effect=remove_meanwhile):
        assert transcribe_clip(track.pk) == "superseded"
    assert not CaptionTrack.objects.exists()
    clip.refresh_from_db()
    assert clip.status == "READY"


@pytest.mark.django_db
def test_recovery_is_bounded(clip):
    old = timezone.now() - timedelta(hours=2)
    track = CaptionTrack.objects.create(clip=clip, status="TRANSCRIBING", attempts=1)
    CaptionTrack.objects.update(updated_at=old)
    with patch("apps.captions.tasks.transcribe_clip.delay") as delay:
        assert recover_captions() == 1
        assert recover_captions() == 0
        delay.assert_called_once_with(track.pk)
        CaptionTrack.objects.update(updated_at=old)
        assert recover_captions() == 1
        CaptionTrack.objects.update(status="TRANSCRIBING", attempts=3, updated_at=old)
        assert recover_captions() == 0
    track.refresh_from_db()
    assert (track.status, track.failure_reason) == ("FAILED", "worker_lost")


@pytest.mark.django_db
def test_captions_require_staff(clip):
    assert APIClient().post(url(clip)).status_code == 403


def test_isolated_process_result_and_errors(tmp_path, monkeypatch):
    real = subprocess.run

    def child(source):
        monkeypatch.setattr(
            isolated.subprocess,
            "run",
            lambda args, **options: real([sys.executable, "-c", source], **options),
        )

    data = {"text": "Hi", "language": "en", "provider": "mlx"}
    data["words"] = [{"text": "Hi", "start": 0.0, "end": 0.5}]
    child(f"import os; assert os.environ['HF_HUB_OFFLINE'] == '1'; print({json.dumps(data)!r})")
    assert isolated.transcribe(tmp_path, tmp_path, 20).words == (Word("Hi", 0.0, 0.5),)
    for broken in ("raise SystemExit(1)", "print('not json')", "pass", "print('[]')"):
        child(broken)
        with pytest.raises(isolated.TranscriptionError):
            isolated.transcribe(tmp_path, tmp_path, 20)
    child("import time; time.sleep(10)")
    with pytest.raises(isolated.TranscriptionTimeout):
        isolated.transcribe(tmp_path, tmp_path, 1)


def test_phrases_invented_from_noise_are_dropped(tmp_path, monkeypatch):
    def segment(*words):
        return {
            "words": [
                {"word": f" {text}", "start": i, "end": i + 1, "probability": confidence}
                for i, (text, confidence) in enumerate(words)
            ]
        }

    segments = [
        segment(("Thank", 0.11), ("you.", 1.0)),
        segment((".", 0.9)),
        segment(("Push!", 0.66)),
        # One mumbled word must not remove a real sentence.
        segment(("we", 0.9), ("can", 0.1), ("still", 0.9), ("win", 0.9), ("this", 0.9)),
    ]
    options = {}

    def fake(audio, **given):
        options.update(given)
        return {"text": "x", "language": "en", "segments": segments}

    monkeypatch.setitem(sys.modules, "mlx_whisper", SimpleNamespace(transcribe=fake))
    audio = tmp_path / "speech.wav"
    audio.write_bytes(b"x")
    words = MLXTranscriptionProvider(tmp_path).transcribe(audio).words
    assert [w.text for w in words] == ["Push!", "we", "can", "still", "win", "this"]
    assert options["word_timestamps"] is True
