import math

from rest_framework import serializers

from apps.captions.serializers import CaptionTrackSerializer
from apps.ingestion.models import SourceVideo
from apps.rendering.models import Clip


class ClipSerializer(serializers.ModelSerializer):
    source = serializers.PrimaryKeyRelatedField(  # type: ignore[assignment]
        queryset=SourceVideo.objects.select_related("permission")
    )
    source_title = serializers.CharField(source="source.title", read_only=True)
    attribution = serializers.CharField(source="source.permission.attribution", read_only=True)
    denial_reason = serializers.CharField(source="source.permission.denial_reason", read_only=True)

    captions = CaptionTrackSerializer(read_only=True, allow_null=True)

    class Meta:
        model = Clip
        fields = [
            "id",
            "source",
            "source_title",
            "attribution",
            "denial_reason",
            "title",
            "start",
            "duration",
            "layout",
            "status",
            "attempts",
            "failure_reason",
            "captioned",
            "captions",
            "size",
            "sha256",
            "created_at",
        ]
        read_only_fields = ["status", "attempts", "failure_reason", "captioned", "size", "sha256"]
        # Duplicates are reported as a conflict by the service, backed by the constraint.
        validators: list = []

    def validate(self, attrs):
        if not all(math.isfinite(attrs[name]) for name in ("start", "duration")):
            raise serializers.ValidationError("Times must be finite numbers.")
        return attrs
