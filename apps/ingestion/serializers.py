from pathlib import Path

from django.conf import settings
from rest_framework import serializers

from apps.ingestion.models import SourceVideo
from apps.ingestion.services import ALLOWED_SUFFIXES
from apps.permissions.models import ReusePermission


class SourceVideoSerializer(serializers.ModelSerializer):
    creator_name = serializers.CharField(source="permission.creator.name", read_only=True)
    attribution = serializers.CharField(source="permission.attribution", read_only=True)
    denial_reason = serializers.CharField(source="permission.denial_reason", read_only=True)

    class Meta:
        model = SourceVideo
        fields = [
            "id",
            "permission",
            "creator_name",
            "attribution",
            "denial_reason",
            "title",
            "size",
            "sha256",
            "status",
            "rejection_reason",
            "duration",
            "width",
            "height",
            "created_at",
        ]
        read_only_fields = fields


class SourceUploadSerializer(serializers.Serializer):
    permission = serializers.PrimaryKeyRelatedField(queryset=ReusePermission.objects.all())
    title = serializers.CharField(max_length=200)
    file = serializers.FileField()

    def validate_file(self, upload):
        if Path(upload.name).suffix.lower() not in ALLOWED_SUFFIXES:
            raise serializers.ValidationError("Unsupported file type.")
        if upload.size > settings.MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("File is too large.")
        return upload
