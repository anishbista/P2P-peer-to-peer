from rest_framework import serializers

from complaints.models import Complaint
from complaints.services import TEXT_LENGTH


class ComplaintSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = ["id", "topic", "text", "status", "sent_on", "due_on", "answer", "answered_on"]
        read_only_fields = fields


class ComplaintListSerializer(serializers.Serializer):
    results = ComplaintSerializer(many=True)


class ComplaintInputSerializer(serializers.Serializer):
    topic = serializers.ChoiceField(choices=Complaint.Topic.choices)
    text = serializers.CharField(max_length=TEXT_LENGTH)
