from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.automation.tasks import CorrelatedTask
from apps.ingestion.models import SourceVideo
from packages.storage.media import media_storage
from packages.video.processing import MediaError, VideoProcessor


@shared_task(base=CorrelatedTask)
def validate_source(source_id: str) -> str:
    pending = SourceVideo.objects.filter(pk=source_id, status=SourceVideo.Status.PENDING)
    source = pending.first()
    if source is None:
        return "skipped"
    now = timezone.now()
    try:
        data = VideoProcessor(media_storage()).validate(source.storage_key)
        video = next(s for s in data["streams"] if s["codec_type"] == "video")
        changes = {
            "status": SourceVideo.Status.READY,
            "duration": float(data["format"]["duration"]),
            "width": video["width"],
            "height": video["height"],
        }
    except FileNotFoundError:
        changes = {"status": SourceVideo.Status.REJECTED, "rejection_reason": "file_missing"}
    except (MediaError, ValueError, KeyError, TypeError):
        changes = {"status": SourceVideo.Status.REJECTED, "rejection_reason": "invalid_media"}
    # Conditional update keeps duplicate deliveries harmless.
    pending.update(updated_at=now, **changes)
    return str(changes["status"])


@shared_task(base=CorrelatedTask)
def recover_sources() -> int:
    """Re-dispatch sources whose validation message was lost."""
    now = timezone.now()
    stale = SourceVideo.objects.filter(
        status=SourceVideo.Status.PENDING, updated_at__lt=now - timedelta(minutes=10)
    )
    identifiers = [str(pk) for pk in stale.values_list("pk", flat=True)[:100]]
    SourceVideo.objects.filter(pk__in=identifiers).update(updated_at=now)
    for identifier in identifiers:
        validate_source.delay(identifier)
    media_storage().purge_temporary(older_than_seconds=24 * 3600)
    return len(identifiers)
