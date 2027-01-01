import uuid

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.ingestion.models import SourceVideo


class Clip(models.Model):
    class Status(models.TextChoices):
        QUEUED = "QUEUED"
        RENDERING = "RENDERING"
        READY = "READY"
        FAILED = "FAILED"

    class Layout(models.TextChoices):
        CROP = "crop"
        PAD = "pad"
        ORIGINAL = "original"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(SourceVideo, on_delete=models.PROTECT, related_name="clips")
    title = models.CharField(max_length=200)
    start = models.FloatField(validators=[MinValueValidator(0)])
    duration = models.FloatField(validators=[MinValueValidator(1), MaxValueValidator(60)])
    layout = models.CharField(max_length=10, choices=Layout, default=Layout.CROP)
    status = models.CharField(max_length=10, choices=Status, default=Status.QUEUED)
    # Incremented on every claim; also fences off results from an abandoned attempt.
    attempts = models.PositiveSmallIntegerField(default=0)
    # Whether the finished video shows the saved captions.
    captioned = models.BooleanField(default=False)
    failure_reason = models.CharField(max_length=60, blank=True)
    video_key = models.CharField(max_length=200, blank=True)
    thumbnail_key = models.CharField(max_length=200, blank=True)
    size = models.PositiveBigIntegerField(null=True)
    sha256 = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "updated_at"])]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "start", "duration", "layout"], name="unique_clip_definition"
            )
        ]

    def __str__(self):
        return self.title
