from django.contrib.auth.views import LogoutView
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import SimpleRouter

from apps.captions.views import ClipCaptionsView
from apps.core.views import ThrottledLoginView, session
from apps.health.views import live, ready, system_status
from apps.ingestion.views import SourceVideoViewSet
from apps.permissions.views import AuditEventViewSet, CreatorViewSet, ReusePermissionViewSet
from apps.rendering.views import ClipViewSet

router = SimpleRouter()
router.register("creators", CreatorViewSet)
router.register("permissions", ReusePermissionViewSet)
router.register("sources", SourceVideoViewSet)
router.register("clips", ClipViewSet)
router.register("audit", AuditEventViewSet)

urlpatterns = [
    path("api/v1/", include(router.urls)),
    path("api/v1/clips/<uuid:pk>/captions/", ClipCaptionsView.as_view()),
    path("accounts/login/", ThrottledLoginView.as_view(), name="login"),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
    path("api/v1/health/live/", live),
    path("api/v1/health/ready/", ready),
    path("api/v1/session/", session),
    path("api/v1/system/status/", system_status),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
]

handler404 = "apps.core.errors.not_found"
handler500 = "apps.core.errors.server_error"
