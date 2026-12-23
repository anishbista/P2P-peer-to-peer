"""The Idempotency-Key header: repeating a POST with the same key does the work once.

The app sends the same key when it repeats a request it got no answer to. The repeat gets
the first answer again, marked with the header `Idempotency-Replayed: true`.
"""

import functools
import hashlib
import json
import re
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from rest_framework.response import Response
from rest_framework.utils.encoders import JSONEncoder

from core.exceptions import Conflict, DomainError
from core.models import IdempotencyRecord

HEADER = "Idempotency-Key"
KEEP_ANSWER = timedelta(days=1)


def _digest(file) -> str:
    digest = hashlib.sha256()
    for chunk in file.chunks():
        digest.update(chunk)
    file.seek(0)
    return digest.hexdigest()


def _fingerprint(request) -> str:
    """A keyed hash of the whole request, so a key cannot be reused for something else."""
    parts = {}
    data = request.data if hasattr(request.data, "items") else {"": request.data}
    # A form can hold several files under one name, and items() gives only the last one.
    fields = data.lists() if hasattr(data, "lists") else ((k, [v]) for k, v in data.items())
    for name, values in fields:
        values = [_digest(value) if hasattr(value, "chunks") else value for value in values]
        parts[name] = values[0] if len(values) == 1 else values
    text = json.dumps(parts, sort_keys=True, default=str)
    return salted_hmac(HEADER, text, algorithm="sha256").hexdigest()


def idempotent(*, required: bool):
    """Decorate an API view's `post`. The key and the work are saved together: if the work
    fails, the key is forgotten too and the same key may be tried again."""

    def decorate(post):
        @functools.wraps(post)
        def wrapper(view, request, *args, **kwargs):
            key = request.headers.get(HEADER, "")
            if not key and not required:
                return post(view, request, *args, **kwargs)
            if not re.fullmatch(r"[A-Za-z0-9_-]{16,64}", key):
                raise DomainError(
                    "idempotency_key_required",
                    f"Send a {HEADER} header of 16 to 64 letters, digits, - or _.",
                )
            user = request.user if request.user.is_authenticated else None
            with transaction.atomic():
                # A second request with this key waits here until the first one is saved.
                record, is_new = IdempotencyRecord.objects.get_or_create(
                    scope=f"user:{user.pk}" if user else "public",
                    key=key,
                    defaults={
                        "user": user,
                        "path": request.path[:200],
                        "fingerprint": _fingerprint(request),
                    },
                )
                if not is_new:
                    return _replay(record, request)
                response = post(view, request, *args, **kwargs)
                record.status_code = response.status_code
                record.body = json.loads(json.dumps(response.data, cls=JSONEncoder))
                record.save(update_fields=["status_code", "body"])
                _forget_old_answers()
                return response

        wrapper.idempotency_required = required
        return wrapper

    return decorate


def _replay(record: IdempotencyRecord, request) -> Response:
    if record.path != request.path or record.fingerprint != _fingerprint(request):
        raise Conflict("idempotency_key_reused", "This key was used for a different request.")
    if record.body is None:
        raise Conflict("already_done", "This request was already handled.")
    return Response(
        record.body, status=record.status_code, headers={"Idempotency-Replayed": "true"}
    )


def _forget_old_answers():
    """Old keys stay, so they can never run again. Only the saved answer goes."""
    IdempotencyRecord.objects.filter(
        created_at__lt=timezone.now() - KEEP_ANSWER, body__isnull=False
    ).update(body=None)
