from datetime import timedelta
from pathlib import Path

from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.db.models import F
from django.utils import timezone

from apps.automation.tasks import CorrelatedTask
from apps.captions.models import CaptionTrack
from apps.permissions.services import record
from packages.ai.isolated import TranscriptionError, TranscriptionTimeout, transcribe
from packages.storage.media import media_storage
from packages.video.captions import group_words
from packages.video.processing import MediaError, VideoProcessor

PROCESS_LIMIT_SECONDS = 600
SOFT_LIMIT_SECONDS = 690
HARD_LIMIT_SECONDS = 720
MAX_ATTEMPTS = 3


@shared_task(base=CorrelatedTask, soft_time_limit=SOFT_LIMIT_SECONDS, time_limit=HARD_LIMIT_SECONDS)
def transcribe_clip(track_id: int) -> str:
    claimed = CaptionTrack.objects.filter(pk=track_id, status=CaptionTrack.Status.QUEUED).update(
        status=CaptionTrack.Status.TRANSCRIBING,
        attempts=F("attempts") + 1,
        updated_at=timezone.now(),
    )
    if not claimed:
        return "skipped"
    track = CaptionTrack.objects.select_related("clip__source__permission").get(pk=track_id)
    clip = track.clip
    # Rights can change while a job waits in the queue.
    if reason := clip.source.permission.denial_reason():
        return _fail(track, reason)
    if not settings.TRANSCRIPTION_MODEL:
        return _fail(track, "captions_unavailable")
    storage = media_storage()
    try:
        with storage.temporary() as directory:
            audio = directory / "speech.wav"
            if not VideoProcessor(storage).extract_audio(clip.video_key, audio):
                return _fail(track, "no_speech")
            model = Path(settings.TRANSCRIPTION_MODEL).expanduser()
            transcript = transcribe(audio, model, PROCESS_LIMIT_SECONDS)
    except (TranscriptionTimeout, SoftTimeLimitExceeded):
        return _fail(track, "transcription_timeout")
    except (TranscriptionError, MediaError, ValueError, KeyError):
        return _fail(track, "transcription_failed")
    except OSError:
        return _fail(track, "storage_unavailable")
    cues = group_words(transcript.words, clip.duration)
    if not cues:
        return _fail(track, "no_speech")
    return _finish(track, CaptionTrack.Status.READY, cues=cues, language=transcript.language[:20])


def _fail(track: CaptionTrack, reason: str) -> str:
    return _finish(track, CaptionTrack.Status.FAILED, failure_reason=reason)


def _finish(track: CaptionTrack, status: CaptionTrack.Status, **changes) -> str:
    updated = CaptionTrack.objects.filter(
        pk=track.pk, status=CaptionTrack.Status.TRANSCRIBING, attempts=track.attempts
    ).update(status=status, updated_at=timezone.now(), **changes)
    if not updated:
        return "superseded"
    reason = changes.get("failure_reason", "")
    record(f"captions_{status.value.lower()}", track.clip, reason=reason)
    return status.value


@shared_task(base=CorrelatedTask)
def recover_captions() -> int:
    """Requeue captions whose worker died or whose message was lost, with bounded attempts."""
    now = timezone.now()
    abandoned = CaptionTrack.objects.select_related("clip").filter(
        status=CaptionTrack.Status.TRANSCRIBING,
        updated_at__lt=now - timedelta(seconds=HARD_LIMIT_SECONDS * 2),
    )
    recovered = []
    for track in abandoned[:100]:
        if track.attempts >= MAX_ATTEMPTS:
            _fail(track, "worker_lost")
        elif CaptionTrack.objects.filter(
            pk=track.pk, status=track.status, attempts=track.attempts
        ).update(status=CaptionTrack.Status.QUEUED, updated_at=now):
            recovered.append(track.pk)
    waiting = CaptionTrack.objects.filter(
        status=CaptionTrack.Status.QUEUED, updated_at__lt=now - timedelta(minutes=30)
    )
    lost = list(waiting.values_list("pk", flat=True)[:100])
    waiting.filter(pk__in=lost).update(updated_at=now)
    for identifier in recovered + lost:
        transcribe_clip.delay(identifier)
    return len(recovered + lost)
