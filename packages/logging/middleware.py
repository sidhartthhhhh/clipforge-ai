from uuid import UUID, uuid4

from django.conf import settings
from django.http import JsonResponse

from packages.logging.formatters import correlation_id


class CorrelationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    @staticmethod
    def body_limit(request) -> int:
        # Only the staff upload endpoint accepts large bodies; the margin covers form fields.
        if request.method == "POST" and request.path == "/api/v1/sources/":
            return settings.MAX_UPLOAD_BYTES + 1048576
        return 1048576

    def __call__(self, request):
        try:
            value = str(UUID(request.headers.get("X-Request-ID", "")))
        except ValueError:
            value = str(uuid4())
        token = correlation_id.set(value)
        request.correlation_id = value
        try:
            size = request.META.get("CONTENT_LENGTH", "0") or "0"
            if not size.isdigit() or int(size) > self.body_limit(request):
                response = JsonResponse(
                    {
                        "error": {
                            "code": "request_too_large",
                            "message": "Request rejected",
                            "request_id": value,
                        }
                    },
                    status=413,
                )
            else:
                response = self.get_response(request)
            response["X-Request-ID"] = value
            return response
        finally:
            correlation_id.reset(token)
