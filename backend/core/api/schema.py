"""Adds what every endpoint shares to the API reference, so no view repeats it."""

from drf_spectacular.openapi import AutoSchema
from drf_spectacular.utils import OpenApiParameter

from .idempotency import HEADER

ERROR = {
    "type": "object",
    "required": ["code", "detail", "field"],
    "properties": {
        "code": {"type": "string", "description": "Stable. The app translates it."},
        "detail": {"type": "string", "description": "The same thing in plain English."},
        "field": {"type": "string", "nullable": True, "description": "The input to correct."},
    },
}


class ApiSchema(AutoSchema):
    def get_override_parameters(self):
        handler = getattr(self.view, self.method.lower(), None)
        required = getattr(handler, "idempotency_required", None)
        if required is None:
            return []
        return [
            OpenApiParameter(
                HEADER,
                str,
                OpenApiParameter.HEADER,
                required=required,
                description="A random key. Repeat the request with the same key to be sure "
                "it happens only once.",
            )
        ]


def add_error_format(result, generator, request, public):
    result["components"].setdefault("schemas", {})["Error"] = ERROR
    answer = {
        "description": "Any error",
        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
    }
    for path in result["paths"].values():
        for operation in path.values():
            operation["responses"]["default"] = answer
    return result
