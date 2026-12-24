from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from money import services as money
from notify import services
from recovery import services as recovery

from . import serializers as s

LATEST = 100


def _list(user) -> Response:
    messages = {
        "unread": services.unread_count(user),
        "results": services.messages_of(user)[:LATEST],
    }
    return Response(s.NotificationListSerializer(messages).data)


class NotificationsView(APIView):
    @extend_schema(responses=s.NotificationListSerializer, operation_id="notifications_list")
    def get(self, request):
        """The latest messages, newest first."""
        money.daily_work()  # a reminder or a message from the bank can be due
        recovery.daily_work()
        return _list(request.user)


class NotificationsReadView(APIView):
    @extend_schema(request=s.ReadInputSerializer, responses=s.NotificationListSerializer)
    def post(self, request):
        serializer = s.ReadInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.mark_read(request.user, **serializer.validated_data)
        return _list(request.user)
