from pathlib import Path

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from apps.core.errors import Conflict
from apps.core.streaming import stream_file
from apps.ingestion import services
from apps.ingestion.models import SourceVideo
from apps.ingestion.serializers import SourceUploadSerializer, SourceVideoSerializer
from packages.storage.media import media_storage


class SourceVideoViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = SourceVideo.objects.select_related("permission__creator")
    serializer_class = SourceVideoSerializer
    parser_classes = [MultiPartParser]

    @extend_schema(request=SourceUploadSerializer, responses={201: SourceVideoSerializer})
    def create(self, request):
        body = SourceUploadSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        source = services.ingest(data["permission"], data["title"], data["file"], request.user)
        return Response(SourceVideoSerializer(source).data, status=201)

    @extend_schema(responses={(200, "video/*"): OpenApiTypes.BINARY})
    @action(detail=True)
    def video(self, request, pk=None):
        source = self.get_object()
        # Checked for every piece, so revoking a permission also stops playback.
        if reason := source.permission.denial_reason():
            raise Conflict(reason)
        if source.status != SourceVideo.Status.READY:
            raise Conflict("source_not_ready")
        content_type = services.CONTENT_TYPES[Path(source.storage_key).suffix]
        try:
            path = media_storage().resolve(source.storage_key)
            return stream_file(path, content_type, request.headers.get("Range", ""))
        except FileNotFoundError:
            raise Conflict("file_missing") from None

    def perform_destroy(self, instance):
        services.delete_source(instance, self.request.user)
