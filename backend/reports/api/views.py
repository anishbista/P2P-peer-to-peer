from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.services import platform_settings
from reports import figures, services

from . import serializers as s

LATEST = 24


class PlatformFiguresView(APIView):
    # Public, as in India: anyone can see how the loans do before they sign up.
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses=s.PlatformFiguresSerializer, auth=[])
    def get(self, request):
        """Late loans and losses of the whole platform. No person and no single loan."""
        shown = {
            "now": figures.public_figures(),
            "default_after_days": platform_settings()["default_after_days_late"],
            "months": services.months()[:LATEST],
        }
        return Response(s.PlatformFiguresSerializer(shown).data)
