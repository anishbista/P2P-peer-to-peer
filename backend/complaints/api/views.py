from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from complaints import services
from core.api.idempotency import idempotent

from . import serializers as s


class ComplaintListView(APIView):
    @extend_schema(responses=s.ComplaintListSerializer, operation_id="complaints_list")
    def get(self, request):
        """What this person complained about, newest first."""
        found = services.of(request.user)
        return Response(s.ComplaintListSerializer({"results": found}).data)

    @extend_schema(request=s.ComplaintInputSerializer, responses={201: s.ComplaintSerializer})
    @idempotent(required=True)
    def post(self, request):
        serializer = s.ComplaintInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        complaint = services.send(request.user, **serializer.validated_data)
        return Response(s.ComplaintSerializer(complaint).data, status=status.HTTP_201_CREATED)


class ComplaintDetailView(APIView):
    @extend_schema(responses=s.ComplaintSerializer)
    def get(self, request, pk):
        complaint = get_object_or_404(services.of(request.user), pk=pk)
        return Response(s.ComplaintSerializer(complaint).data)
