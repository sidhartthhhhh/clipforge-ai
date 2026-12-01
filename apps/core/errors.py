from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_handler

from packages.logging.formatters import correlation_id


def exception_handler(exc, context):
    response = drf_handler(exc, context)
    status = response.status_code if response is not None else 500
    return Response(
        {
            "error": {
                "code": f"http_{status}",
                "message": "Request failed",
                "request_id": correlation_id.get(),
            }
        },
        status=status,
    )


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
