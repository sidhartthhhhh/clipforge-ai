from functools import partial

from django.db import IntegrityError, transaction

from apps.core.errors import Conflict
from apps.ingestion.models import SourceVideo
from apps.permissions.services import record
from apps.rendering.models import Clip
from packages.storage.media import media_storage
from packages.video.processing import exceeds_source


def _dispatch(clip: Clip) -> None:
    from apps.rendering.tasks import render_clip

    transaction.on_commit(lambda: render_clip.delay(str(clip.pk)), robust=True)


def require_allowed(source: SourceVideo) -> None:
    if reason := source.permission.denial_reason():
        raise Conflict(reason)


def create_clip(actor, source: SourceVideo, **definition) -> Clip:
    require_allowed(source)
    if source.status != SourceVideo.Status.READY or source.duration is None:
        raise Conflict("source_not_ready")
    if exceeds_source(definition["start"], definition["duration"], source.duration):
        raise Conflict("clip_exceeds_source")
    try:
        with transaction.atomic():
            clip = Clip.objects.create(source=source, **definition)
            record("clip_requested", clip, actor, source=str(source.pk))
            _dispatch(clip)
    except IntegrityError:
        raise Conflict("duplicate_clip") from None
    return clip


@transaction.atomic
def retry_clip(clip: Clip, actor) -> Clip:
    clip = Clip.objects.select_for_update().get(pk=clip.pk)
    require_allowed(clip.source)
    if clip.status != Clip.Status.FAILED:
        raise Conflict("clip_not_failed")
    clip.status, clip.failure_reason = Clip.Status.QUEUED, ""
    clip.save(update_fields=["status", "failure_reason", "updated_at"])
    record("clip_retried", clip, actor)
    _dispatch(clip)
    return clip


def delete_clip(clip: Clip, actor) -> None:
    storage = media_storage()
    with transaction.atomic():
        # Read again under a lock: rendering may have just finished and saved its files.
        current = Clip.objects.select_for_update().filter(pk=clip.pk).first()
        if current is None:
            return
        clip = current
        keys = [key for key in (clip.video_key, clip.thumbnail_key) if key]
        record("clip_deleted", clip, actor, sha256=clip.sha256)
        clip.delete()
        for key in keys:
            transaction.on_commit(partial(storage.delete, key))
