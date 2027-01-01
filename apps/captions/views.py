from drf_spectacular.utils import extend_schema
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.captions import services
from apps.captions.serializers import CaptionEditSerializer
from apps.rendering.models import Clip
from apps.rendering.serializers import ClipSerializer


class ClipCaptionsView(APIView):
    """Draft, edit and remove the captions of one clip. Every action returns the clip."""

    def _respond(self, pk) -> Response:
        clip = Clip.objects.select_related("source__permission", "captions").get(pk=pk)
        return Response(ClipSerializer(clip).data)

    @extend_schema(request=None, responses=ClipSerializer)
    def post(self, request, pk):
        services.request_captions(get_object_or_404(Clip, pk=pk), request.user)
        return self._respond(pk)

    @extend_schema(request=CaptionEditSerializer, responses=ClipSerializer)
    def put(self, request, pk):
        clip = get_object_or_404(Clip, pk=pk)
        body = CaptionEditSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        services.apply_captions(clip, body.validated_data["cues"], request.user)
        return self._respond(pk)

    @extend_schema(request=None, responses=ClipSerializer)
    def delete(self, request, pk):
        services.remove_captions(get_object_or_404(Clip, pk=pk), request.user)
        return self._respond(pk)
