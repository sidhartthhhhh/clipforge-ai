from django.conf import settings
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.middleware.csrf import get_token
from django.shortcuts import render
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

MAX_ADDRESS_FAILURES = 10
# Higher, so a stranger cannot cheaply lock a known operator out.
MAX_USERNAME_FAILURES = 50
LOGIN_WINDOW_SECONDS = 900


@extend_schema(responses={200: dict})
@api_view(["GET"])
@permission_classes([AllowAny])
def session(request):
    """Tell the dashboard who is signed in and give it a CSRF token for writes."""
    user = request.user
    return Response(
        {
            "username": user.get_username() if user.is_authenticated else None,
            "is_staff": bool(user.is_authenticated and user.is_staff),
            "csrf_token": get_token(request),
        },
        headers={"Cache-Control": "no-store"},
    )


def client_address(request) -> str:
    if settings.TRUST_PROXY_HEADERS:
        # The trusted proxy appends the address it saw; earlier entries are client-supplied.
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
        if forwarded:
            return forwarded
    return request.META.get("REMOTE_ADDR", "")


class ThrottledLoginView(LoginView):
    """Limit password guessing per client address and per username."""

    def _limits(self) -> dict[str, int]:
        username = self.request.POST.get("username", "").lower()[:150]
        return {
            f"login:address:{client_address(self.request)}": MAX_ADDRESS_FAILURES,
            f"login:username:{username.encode().hex()}": MAX_USERNAME_FAILURES,
        }

    def post(self, request, *args, **kwargs):
        limits = self._limits()
        failures = cache.get_many(limits)
        if any(failures.get(key, 0) >= limit for key, limit in limits.items()):
            context = {"throttled": True, "form": self.get_form_class()(request)}
            response = render(request, "registration/login.html", context, status=429)
            response["Retry-After"] = str(LOGIN_WINDOW_SECONDS)
            return response
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        for key in self._limits():
            cache.add(key, 0, LOGIN_WINDOW_SECONDS)
            cache.incr(key)
        return super().form_invalid(form)

    def form_valid(self, form):
        cache.delete_many(self._limits())
        return super().form_valid(form)
