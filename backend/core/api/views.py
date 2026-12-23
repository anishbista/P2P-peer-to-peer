from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core import services

from .serializers import HealthSerializer, SettingsSerializer


@extend_schema(responses=HealthSerializer, operation_id="health")
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response(HealthSerializer(services.get_health()).data)


@extend_schema(responses=SettingsSerializer, operation_id="settings")
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def platform_settings(request):
    """The limits in force now. Public: the app shows the scenario before sign-in."""
    return Response(SettingsSerializer(services.platform_settings()).data)
