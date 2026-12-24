from rest_framework import serializers

from notify import services
from notify.models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    code = serializers.CharField(help_text="Stable. The app translates it.")
    text = serializers.SerializerMethodField(help_text="The same thing in plain English.")
    data = serializers.DictField(
        child=serializers.CharField(), help_text="The amounts in the text."
    )
    about = serializers.CharField(
        help_text='What it opens: "borrow", "lend", "pledge", "loan", "lent" (the pledge of a '
        'lender whose loan runs), "complaint" or empty.'
    )
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ["id", "code", "text", "data", "about", "about_id", "sent_on", "is_read"]

    def get_text(self, message) -> str:
        return services.text_of(message)

    def get_is_read(self, message) -> bool:
        return message.read_at is not None


class NotificationListSerializer(serializers.Serializer):
    unread = serializers.IntegerField()
    results = NotificationSerializer(many=True)


class ReadInputSerializer(serializers.Serializer):
    up_to = serializers.IntegerField(min_value=1, help_text="The newest message the user saw.")
