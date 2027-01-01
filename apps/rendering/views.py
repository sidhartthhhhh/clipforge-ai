from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.errors import Conflict
from apps.rendering import services
from apps.rendering.models import Clip
from apps.rendering.serializers import ClipSerializer
from packages.storage.media import media_storage


class ClipViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Clip.objects.select_related("source__permission", "captions")
    serializer_class = ClipSerializer

    def perform_create(self, serializer):
        serializer.instance = services.create_clip(self.request.user, **serializer.validated_data)

    def perform_destroy(self, instance):
        services.delete_clip(instance, self.request.user)

    @extend_schema(request=None, responses=ClipSerializer)
    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        return Response(ClipSerializer(services.retry_clip(self.get_object(), request.user)).data)

    @extend_schema(responses={(200, "video/mp4"): OpenApiTypes.BINARY})
    @action(detail=True)
    def video(self, request, pk=None):
        clip = self.get_object()
        return self._file(clip, clip.video_key, "video/mp4", f"clip-{clip.pk}.mp4")

    @extend_schema(responses={(200, "image/jpeg"): OpenApiTypes.BINARY})
    @action(detail=True)
    def thumbnail(self, request, pk=None):
        clip = self.get_object()
        return self._file(clip, clip.thumbnail_key, "image/jpeg")

    @staticmethod
    def _file(clip: Clip, key: str, content_type: str, download_name: str = ""):
        services.require_allowed(clip.source)
        if clip.status != Clip.Status.READY:
            raise Conflict("clip_not_ready")
        try:
            stream = media_storage().resolve(key).open("rb")
        except FileNotFoundError:
            raise Conflict("file_missing") from None
        return FileResponse(
            stream,
            content_type=content_type,
            as_attachment=bool(download_name),
            filename=download_name,
            headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
        )
