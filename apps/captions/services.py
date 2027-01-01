from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.captions.models import CaptionTrack
from apps.core.errors import Conflict
from apps.permissions.services import record
from apps.rendering.models import Clip
from apps.rendering.services import dispatch as render_again
from apps.rendering.services import require_allowed
from packages.video.captions import Cue, unsupported_characters
from packages.video.processing import TIME_TOLERANCE_SECONDS

WORKING = (CaptionTrack.Status.QUEUED, CaptionTrack.Status.TRANSCRIBING)


def _dispatch(track: CaptionTrack) -> None:
    from apps.captions.tasks import transcribe_clip

    transaction.on_commit(lambda: transcribe_clip.delay(track.pk), robust=True)


def _locked(clip: Clip) -> tuple[Clip, CaptionTrack | None]:
    """Lock the clip, which also serializes every change to its captions."""
    locked = Clip.objects.select_for_update().get(pk=clip.pk)
    require_allowed(locked.source)
    return locked, CaptionTrack.objects.filter(clip=locked).first()


def _render(clip: Clip, captioned: bool) -> None:
    clip.captioned, clip.status, clip.failure_reason = captioned, Clip.Status.QUEUED, ""
    clip.save(update_fields=["captioned", "status", "failure_reason", "updated_at"])
    render_again(clip)


@transaction.atomic
def request_captions(clip: Clip, actor) -> None:
    """Draft captions from the clip's speech."""
    if not settings.TRANSCRIPTION_MODEL:
        raise Conflict("captions_unavailable")
    clip, track = _locked(clip)
    if clip.status != Clip.Status.READY:
        raise Conflict("clip_not_ready")
    if track and track.status != CaptionTrack.Status.FAILED:
        raise Conflict("captions_exist")
    track = track or CaptionTrack(clip=clip)
    track.status, track.failure_reason = CaptionTrack.Status.QUEUED, ""
    track.save()
    record("captions_requested", clip, actor)
    _dispatch(track)


@transaction.atomic
def apply_captions(clip: Clip, cues: list[Cue], actor) -> None:
    """Save the operator's text and render the clip again with it."""
    clip, track = _locked(clip)
    if track is None or track.status != CaptionTrack.Status.READY:
        raise Conflict("captions_not_ready")
    if clip.status not in (Clip.Status.READY, Clip.Status.FAILED):
        raise Conflict("clip_not_ready")
    if cues[-1]["end"] > clip.duration + TIME_TOLERANCE_SECONDS:
        raise ValidationError({"cues": ["Captions must end before the clip does."]})
    text = "".join(cue["text"] for cue in cues)
    if missing := unsupported_characters(text, settings.CAPTION_FONT):
        raise ValidationError({"cues": [f"The caption font cannot show: {missing[:20]}"]})
    track.cues = [dict(cue) for cue in cues]
    track.save(update_fields=["cues", "updated_at"])
    record("captions_applied", clip, actor, count=len(cues))
    _render(clip, captioned=True)


@transaction.atomic
def remove_captions(clip: Clip, actor) -> None:
    clip, track = _locked(clip)
    if track is None:
        return
    if clip.captioned and clip.status not in (Clip.Status.READY, Clip.Status.FAILED):
        raise Conflict("clip_not_ready")
    track.delete()
    record("captions_removed", clip, actor)
    if clip.captioned:
        _render(clip, captioned=False)
