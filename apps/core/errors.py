from django.http import JsonResponse
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler as drf_handler

from packages.logging.formatters import correlation_id


class Conflict(APIException):
    """A valid request that current state forbids; the code is safe to show to operators."""

    status_code = 409

    def __init__(self, code: str):
        self.reason = code
        super().__init__(code)


def exception_handler(exc, context):
    response = drf_handler(exc, context)
    if response is None:
        # Let Django log the traceback, roll back and answer through handler500.
        return None
    error = {
        "code": f"http_{response.status_code}",
        "message": "Request failed",
        "request_id": correlation_id.get(),
    }
    if isinstance(exc, Conflict):
        error["code"] = exc.reason
    if isinstance(exc, ValidationError):
        error["details"] = response.data
    response.data = {"error": error}
    return response


def not_found(request, exception):
    return JsonResponse(
        {"error": {"code": "http_404", "message": "Not found", "request_id": correlation_id.get()}},
        status=404,
    )


def server_error(request):
    return JsonResponse(
        {
            "error": {
                "code": "http_500",
                "message": "Internal error",
                "request_id": correlation_id.get(),
            }
        },
        status=500,
    )
