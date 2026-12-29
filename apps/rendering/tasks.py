from datetime import timedelta

from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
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
    video_key = f"clips/{clip.pk}-{clip.attempts}.mp4"
    thumbnail_key = f"thumbnails/{clip.pk}-{clip.attempts}.jpg"
    try:
        processor = VideoProcessor(storage, timeout=PROCESS_LIMIT_SECONDS)
        stored = processor.render(
            clip.source.storage_key,
            video_key,
            start=clip.start,
            duration=clip.duration,
            layout=clip.layout,
        )
        processor.render(video_key, thumbnail_key, thumbnail=True)
    except (MediaError, ValueError, KeyError):
        failure = "render_failed"
    except SoftTimeLimitExceeded:
        failure = "render_timeout"
    except OSError:
        failure = "storage_unavailable"
    else:
        return _finish(
            clip,
            status=Clip.Status.READY,
            video_key=video_key,
            thumbnail_key=thumbnail_key,
            **stored,
        )
    _discard(video_key, thumbnail_key)
    return _finish(clip, status=Clip.Status.FAILED, failure_reason=failure)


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


@shared_task(base=CorrelatedTask)
def recover_clips() -> int:
    """Requeue clips whose worker died or whose message was lost, with bounded attempts."""
    now = timezone.now()
    abandoned = Clip.objects.filter(
        status=Clip.Status.RENDERING, updated_at__lt=now - timedelta(seconds=HARD_LIMIT_SECONDS * 2)
    )
    abandoned.filter(attempts__gte=MAX_ATTEMPTS).update(
        status=Clip.Status.FAILED, failure_reason="worker_lost", updated_at=now
    )
    recovered = [str(pk) for pk in abandoned.values_list("pk", flat=True)[:100]]
    waiting = Clip.objects.filter(
        status=Clip.Status.QUEUED, updated_at__lt=now - timedelta(minutes=30)
    )
    lost = [str(pk) for pk in waiting.values_list("pk", flat=True)[:100]]
    abandoned.filter(pk__in=recovered).update(status=Clip.Status.QUEUED, updated_at=now)
    waiting.filter(pk__in=lost).update(updated_at=now)
    for identifier in recovered + lost:
        render_clip.delay(identifier)
    return len(recovered + lost)
