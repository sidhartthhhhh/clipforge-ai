import math
import re

from rest_framework import serializers

from apps.captions.models import CaptionTrack

MAX_CUES = 200


class CueSerializer(serializers.Serializer):
    start = serializers.FloatField(min_value=0)
    end = serializers.FloatField(min_value=0)
    text = serializers.CharField(max_length=120)

    def validate_text(self, value):
        value = " ".join(value.split())
        if re.search(r"[\x00-\x1f\x7f-\x9f]", value):
            raise serializers.ValidationError("Remove control characters.")
        return value


class CaptionTrackSerializer(serializers.ModelSerializer):
    cues = CueSerializer(many=True, read_only=True)

    class Meta:
        model = CaptionTrack
        fields = ["status", "failure_reason", "language", "cues"]
        read_only_fields = fields


class CaptionEditSerializer(serializers.Serializer):
    cues = CueSerializer(many=True, allow_empty=False)

    def validate_cues(self, cues):
        if len(cues) > MAX_CUES:
            raise serializers.ValidationError("Too many captions.")
        previous = 0.0
        for cue in cues:
            if not all(math.isfinite(cue[name]) for name in ("start", "end")):
                raise serializers.ValidationError("Times must be finite numbers.")
            if cue["start"] < previous or cue["end"] <= cue["start"]:
                raise serializers.ValidationError("Captions must be in order and not overlap.")
            previous = cue["end"]
        return cues
