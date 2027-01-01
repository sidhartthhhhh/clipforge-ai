from django.db import models

from apps.rendering.models import Clip


class CaptionTrack(models.Model):
    """Editable captions for one clip. Times are seconds from the start of the clip."""

    class Status(models.TextChoices):
        QUEUED = "QUEUED"
        TRANSCRIBING = "TRANSCRIBING"
        READY = "READY"
        FAILED = "FAILED"

    clip = models.OneToOneField(Clip, on_delete=models.CASCADE, related_name="captions")
    status = models.CharField(max_length=12, choices=Status, default=Status.QUEUED)
    cues = models.JSONField(default=list)
    language = models.CharField(max_length=20, blank=True)
    # Incremented on every claim; also fences off results from an abandoned attempt.
    attempts = models.PositiveSmallIntegerField(default=0)
    failure_reason = models.CharField(max_length=60, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["status", "updated_at"])]

    def __str__(self):
        return f"Captions for {self.clip_id}"
