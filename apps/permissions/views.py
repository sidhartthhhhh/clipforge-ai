from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.permissions import services
from apps.permissions.models import AuditEvent, Creator, ReusePermission
from apps.permissions.serializers import (
    AuditEventSerializer,
    CreatorSerializer,
    ReusePermissionSerializer,
    RevokeSerializer,
)


class AuditedViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    @transaction.atomic
    def perform_create(self, serializer):
        instance = serializer.save()
        services.record(f"{instance._meta.model_name}_created", instance, self.request.user)


class CreatorViewSet(AuditedViewSet):
    queryset = Creator.objects.all()
    serializer_class = CreatorSerializer


class ReusePermissionViewSet(AuditedViewSet):
    """Permissions are immutable apart from revocation; record a new one to change terms."""

    queryset = ReusePermission.objects.select_related("creator")
    serializer_class = ReusePermissionSerializer

    @extend_schema(request=RevokeSerializer, responses=ReusePermissionSerializer)
    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        permission = get_object_or_404(ReusePermission, pk=pk)
        body = RevokeSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        permission = services.revoke(permission.pk, body.validated_data["reason"], request.user)
        return Response(ReusePermissionSerializer(permission).data)


class AuditEventViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = AuditEvent.objects.select_related("actor")
    serializer_class = AuditEventSerializer
