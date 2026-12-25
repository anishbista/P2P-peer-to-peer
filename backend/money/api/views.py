from django.http import Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api.idempotency import idempotent
from los import services as los
from los.api.serializers import BorrowRequestSerializer
from market import services as market
from market.api.serializers import PledgeSerializer
from money import overview, services
from money.api import portfolio_serializers as s


class PayShareView(APIView):
    @extend_schema(request=None, responses=PledgeSerializer)
    @idempotent(required=True)
    def post(self, request, pk):
        """Send the lender's share from their bank (a mock) to escrow."""
        mine = market.pledges_of(request.user)
        services.pay_share(get_object_or_404(mine, pk=pk), actor=request.user)
        return Response(PledgeSerializer(mine.get(pk=pk)).data)


class PayFeeView(APIView):
    @extend_schema(request=None, responses=BorrowRequestSerializer)
    @idempotent(required=True)
    def post(self, request, pk):
        """Pay the platform fee from the borrower's bank account (a mock)."""
        mine = los.borrow_requests(request.user)
        services.pay_fee(get_object_or_404(mine, pk=pk), actor=request.user)
        return Response(BorrowRequestSerializer(mine.get(pk=pk)).data)


class PortfolioView(APIView):
    @extend_schema(responses=s.PortfolioSerializer)
    def get(self, request):
        """What this person has lent, what came back, and what is still to come."""
        return Response(s.PortfolioSerializer(overview.portfolio(request.user)).data)


class LentLoanView(APIView):
    @extend_schema(responses=s.LentSerializer, operation_id="lender_portfolio_loan")
    def get(self, request, pk):
        """One loan of the portfolio, by the id of the lender's pledge."""
        lent = overview.lent_loan(request.user, pk)
        if lent is None:
            raise Http404
        return Response(s.LentSerializer(lent).data)
