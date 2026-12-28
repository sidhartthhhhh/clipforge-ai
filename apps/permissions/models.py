import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Creator(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, unique=True)
    channel_url = models.URLField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ReusePermission(models.Model):
    """Reviewed evidence that a creator's footage may be edited. Absence means denied."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creator = models.ForeignKey(Creator, on_delete=models.PROTECT, related_name="permissions")
    rights_holder = models.CharField(max_length=200)
    evidence = models.TextField(max_length=4000)
    attribution = models.CharField(max_length=500, blank=True)
    allows_derivatives = models.BooleanField(default=False)
    allows_commercial_use = models.BooleanField(default=False)
    valid_from = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True, editable=False)
    revocation_reason = models.CharField(max_length=500, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(expires_at__isnull=True) | Q(expires_at__gt=models.F("valid_from")),
                name="permission_expires_after_start",
            )
        ]

    def denial_reason(self) -> str:
        """Return why editing is denied, or an empty string when it is allowed."""
        now = timezone.now()
        if self.revoked_at:
            return "permission_revoked"
        if self.valid_from > now:
            return "permission_not_started"
        if self.expires_at and self.expires_at <= now:
            return "permission_expired"
        if not self.allows_derivatives:
            return "derivatives_not_allowed"
        return ""


class AuditEvent(models.Model):
    """Append-only history of operator and system decisions."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+"
    )
    action = models.CharField(max_length=60)
    object_type = models.CharField(max_length=60)
    object_id = models.UUIDField()
    details = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["object_type", "object_id"])]

    def save(self, *args, **kwargs):
        if self.pk:
            raise TypeError("Audit events are append-only")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("Audit events are append-only")
