from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from apps.ingestion import services
from apps.ingestion.models import SourceVideo
from apps.ingestion.serializers import SourceUploadSerializer, SourceVideoSerializer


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

    def perform_destroy(self, instance):
        services.delete_source(instance, self.request.user)
