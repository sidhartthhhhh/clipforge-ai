from django.db import transaction
from django.utils import timezone

from apps.permissions.models import AuditEvent, ReusePermission


def record(action: str, instance, actor=None, **details) -> AuditEvent:
    return AuditEvent.objects.create(
        actor=actor,
        action=action,
        object_type=instance._meta.model_name,
        object_id=instance.pk,
        details=details,
    )


@transaction.atomic
def revoke(permission_id, reason: str, actor) -> ReusePermission:
    permission = ReusePermission.objects.select_for_update().get(pk=permission_id)
    if permission.revoked_at is None:
        permission.revoked_at = timezone.now()
        permission.revocation_reason = reason
        permission.save(update_fields=["revoked_at", "revocation_reason"])
        record("permission_revoked", permission, actor, reason=reason)
    return permission
