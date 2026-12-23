"""Every API error has the same shape: {"code", "detail", "field"}."""

from django.http import JsonResponse
from django.views import defaults
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback

from core.exceptions import DomainError


def _first_error(detail, path=()):
    """The first message in DRF's nested error lists, and the field it belongs to."""
    if isinstance(detail, dict):
        key, value = next(iter(detail.items()))
        return _first_error(value, path if key == "non_field_errors" else (*path, str(key)))
    if isinstance(detail, list):
        index = next((i for i, item in enumerate(detail) if item), 0)
        inside = (*path, str(index)) if isinstance(detail[index], (dict, list)) else path
        return _first_error(detail[index], inside)
    return str(detail), ".".join(path) or None


def api_exception_handler(exc, context):
    if isinstance(exc, DomainError):
        set_rollback()
        data = {"code": exc.code, "detail": exc.message, "field": exc.field}
        return Response(data, status=exc.status_code)
    response = exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, exceptions.ValidationError):
        detail, field = _first_error(exc.detail)
        code = "invalid_input"
    else:
        detail, field = str(response.data["detail"]), None
        code = getattr(response.data["detail"], "code", "error")
    response.data = {"code": code, "detail": detail, "field": field}
    return response


def not_found(request, exception):
    if request.path.startswith("/api/"):
        data = {"code": "not_found", "detail": "Not found.", "field": None}
        return JsonResponse(data, status=404)
    return defaults.page_not_found(request, exception)


def server_error(request):
    if request.path.startswith("/api/"):
        data = {"code": "server_error", "detail": "Something went wrong.", "field": None}
        return JsonResponse(data, status=500)
    return defaults.server_error(request)
