from rest_framework import serializers

from apps.permissions.models import AuditEvent, Creator, ReusePermission


class CreatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Creator
        fields = ["id", "name", "channel_url", "created_at"]


class ReusePermissionSerializer(serializers.ModelSerializer):
    creator_name = serializers.CharField(source="creator.name", read_only=True)
    denial_reason = serializers.CharField(read_only=True)

    class Meta:
        model = ReusePermission
        fields = [
            "id",
            "creator",
            "creator_name",
            "rights_holder",
            "evidence",
            "attribution",
            "allows_derivatives",
            "allows_commercial_use",
            "valid_from",
            "expires_at",
            "revoked_at",
            "revocation_reason",
            "denial_reason",
            "created_at",
        ]
        read_only_fields = ["revoked_at", "revocation_reason"]

    def validate(self, attrs):
        from django.utils import timezone

        start = attrs.get("valid_from") or timezone.now()
        if attrs.get("expires_at") and attrs["expires_at"] <= start:
            raise serializers.ValidationError({"expires_at": ["Must be after the start date."]})
        return attrs


class RevokeSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class AuditEventSerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.username", default=None, read_only=True)

    class Meta:
        model = AuditEvent
        fields = ["id", "actor", "action", "object_type", "object_id", "details", "created_at"]
