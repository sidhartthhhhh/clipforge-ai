from datetime import timedelta

from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.automation.tasks import CorrelatedTask
from apps.permissions.services import record
from apps.rendering.models import Clip
from packages.storage.media import media_storage
from packages.video.processing import MediaError, VideoProcessor

SOFT_LIMIT_SECONDS = 900
HARD_LIMIT_SECONDS = 930
PROCESS_LIMIT_SECONDS = 840
MAX_ATTEMPTS = 3


@shared_task(base=CorrelatedTask, soft_time_limit=SOFT_LIMIT_SECONDS, time_limit=HARD_LIMIT_SECONDS)
def render_clip(clip_id: str) -> str:
    claimed = Clip.objects.filter(pk=clip_id, status=Clip.Status.QUEUED).update(
        status=Clip.Status.RENDERING, attempts=F("attempts") + 1, updated_at=timezone.now()
    )
    if not claimed:
        return "skipped"
    clip = Clip.objects.select_related("source__permission").get(pk=clip_id)
    # Rights can change while a job waits in the queue.
    if reason := clip.source.permission.denial_reason():
        return _finish(clip, status=Clip.Status.FAILED, failure_reason=reason)

    storage = media_storage()
    video_key, thumbnail_key = _attempt_keys(clip)
    previous = (clip.video_key, clip.thumbnail_key)
    try:
        processor = VideoProcessor(storage, timeout=PROCESS_LIMIT_SECONDS)
        stored = processor.render(
            clip.source.storage_key,
            video_key,
            start=clip.start,
            duration=clip.duration,
            layout=clip.layout,
            captions=clip.captions.cues if clip.captioned else (),
            caption_font=settings.CAPTION_FONT,
        )
        processor.render(video_key, thumbnail_key, thumbnail=True)
    except (MediaError, ValueError, KeyError):
        failure = "render_failed"
    except SoftTimeLimitExceeded:
        failure = "render_timeout"
    except OSError:
        failure = "storage_unavailable"
    else:
        outcome = _finish(
            clip,
            status=Clip.Status.READY,
            video_key=video_key,
            thumbnail_key=thumbnail_key,
            **stored,
        )
        if outcome == Clip.Status.READY:
            # A clip rendered again, for example to add captions, replaces its old files.
            _discard(*previous)
        return outcome
    _discard(video_key, thumbnail_key)
    return _finish(clip, status=Clip.Status.FAILED, failure_reason=failure)


def _attempt_keys(clip: Clip) -> tuple[str, str]:
    name = f"{clip.pk}-{clip.attempts}"
    return f"clips/{name}.mp4", f"thumbnails/{name}.jpg"


def _finish(clip: Clip, **changes) -> str:
    updated = Clip.objects.filter(
        pk=clip.pk, status=Clip.Status.RENDERING, attempts=clip.attempts
    ).update(updated_at=timezone.now(), **changes)
    if not updated:
        # The clip was deleted or taken over by another attempt.
        _discard(changes.get("video_key"), changes.get("thumbnail_key"))
        return "superseded"
    record(f"clip_{changes['status'].lower()}", clip, reason=changes.get("failure_reason", ""))
    return str(changes["status"])


def _discard(*keys) -> None:
    for key in filter(None, keys):
        media_storage().delete(key)


def _recover(clip: Clip) -> bool:
    """Requeue or fail one abandoned attempt. Return whether it should run again."""
    exhausted = clip.attempts >= MAX_ATTEMPTS
    changes = (
        {"status": Clip.Status.FAILED, "failure_reason": "worker_lost"}
        if exhausted
        else {"status": Clip.Status.QUEUED}
    )
    with transaction.atomic():
        updated = Clip.objects.filter(
            pk=clip.pk, status=Clip.Status.RENDERING, attempts=clip.attempts
        ).update(updated_at=timezone.now(), **changes)
        if not updated:
            return False
        if exhausted:
            record("clip_failed", clip, reason="worker_lost")
    # A killed worker cannot clean up, and the next attempt writes to different names.
    _discard(*_attempt_keys(clip))
    return not exhausted


@shared_task(base=CorrelatedTask)
def recover_clips() -> int:
    """Requeue clips whose worker died or whose message was lost, with bounded attempts."""
    now = timezone.now()
    abandoned = Clip.objects.filter(
        status=Clip.Status.RENDERING, updated_at__lt=now - timedelta(seconds=HARD_LIMIT_SECONDS * 2)
    )
    recovered = [str(clip.pk) for clip in abandoned[:100] if _recover(clip)]
    waiting = Clip.objects.filter(
        status=Clip.Status.QUEUED, updated_at__lt=now - timedelta(minutes=30)
    )
    lost = [str(pk) for pk in waiting.values_list("pk", flat=True)[:100]]
    waiting.filter(pk__in=lost).update(updated_at=now)
    for identifier in recovered + lost:
        render_clip.delay(identifier)
    return len(recovered + lost)
