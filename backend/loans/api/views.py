from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api.idempotency import idempotent
from money import overview, services

from . import serializers as s


def _mine(request, pk):
    return get_object_or_404(overview.loans_of(request.user), pk=pk)


def _answer(loan) -> Response:
    loan.refresh_from_db()
    return Response(s.LoanSerializer(overview.loan_view(loan)).data)


class LoanListView(APIView):
    @extend_schema(responses=s.LoanListSerializer, operation_id="loans_list")
    def get(self, request):
        """The loans this person has borrowed, newest first."""
        found = [overview.loan_view(loan) for loan in overview.loans_of(request.user)]
        return Response(s.LoanListSerializer({"results": found}).data)


class LoanDetailView(APIView):
    @extend_schema(responses=s.LoanSerializer)
    def get(self, request, pk):
        return _answer(_mine(request, pk))


class LoanPayView(APIView):
    @extend_schema(request=s.PayInputSerializer, responses=s.LoanSerializer)
    @idempotent(required=True)
    def post(self, request, pk):
        """Pay the next instalment from the borrower's bank account (a mock)."""
        serializer = s.PayInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        loan = _mine(request, pk)
        services.pay_instalment(loan, **serializer.validated_data, actor=request.user)
        return _answer(loan)


class PayoffView(APIView):
    @extend_schema(responses=s.PayoffSerializer)
    def get(self, request, pk):
        """What it costs to pay everything back today."""
        return Response(s.PayoffSerializer(services.payoff_of(_mine(request, pk))).data)

    @extend_schema(request=s.PayoffInputSerializer, responses=s.LoanSerializer)
    @idempotent(required=True)
    def post(self, request, pk):
        """Pay everything back today."""
        serializer = s.PayoffInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        loan = _mine(request, pk)
        services.pay_off(loan, **serializer.validated_data, actor=request.user)
        return _answer(loan)
