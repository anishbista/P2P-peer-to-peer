from django.http import Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api.idempotency import idempotent
from los import services as los
from market import services
from market.models import Listing

from . import serializers as s

MOST = 100


class ListingListView(APIView):
    @extend_schema(
        parameters=[s.FilterSerializer],
        responses=s.ListingListSerializer,
        operation_id="listings_list",
    )
    def get(self, request):
        """The first 100 loans that lenders can pledge to. Those that end first come first."""
        filters = s.FilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        found = services.listings(request.user, **filters.validated_data)[:MOST]
        mine = services.open_lend_requests(request.user)
        data = {"has_lend_request": bool(mine), "results": found}
        return Response(s.ListingListSerializer(data, context={"mine": mine}).data)


class MatchesView(APIView):
    @extend_schema(responses=s.MatchesSerializer)
    def get(self, request, pk):
        """Loans that fit this lend request. Only a suggestion: nothing is ever pledged by itself."""
        lend_request = get_object_or_404(los.lend_requests(request.user), pk=pk)
        found = services.matches(lend_request)[:MOST]
        context = {"mine": [lend_request]}
        return Response(s.MatchesSerializer({"results": found}, context=context).data)


class ListingDetailView(APIView):
    @extend_schema(responses=s.ListingDetailSerializer)
    def get(self, request, pk):
        listing = services.find_listing(request.user, pk)
        if listing is None:
            raise Http404
        context = {"offer": services.offer_for(request.user, listing)}
        return Response(s.ListingDetailSerializer(listing, context=context).data)


class PledgeView(APIView):
    @extend_schema(request=s.PledgeInputSerializer, responses={201: s.PledgeSerializer})
    @idempotent(required=True)
    def post(self, request, pk):
        """A promise, not a payment: no money moves."""
        serializer = s.PledgeInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Also a loan that just closed, so the lender hears why.
        listing = get_object_or_404(Listing, pk=pk)
        made = services.pledge(request.user, listing, **serializer.validated_data)
        return Response(s.PledgeSerializer(made).data, status=201)


class PledgeListView(APIView):
    @extend_schema(responses=s.PledgeListSerializer, operation_id="pledges_list")
    def get(self, request):
        """Only the user's own pledges, newest first."""
        mine = services.pledges_of(request.user).prefetch_related("listing__pledges")
        return Response(s.PledgeListSerializer({"results": mine}).data)


class PledgeDetailView(APIView):
    @extend_schema(responses=s.PledgeSerializer)
    def get(self, request, pk):
        return Response(
            s.PledgeSerializer(get_object_or_404(services.pledges_of(request.user), pk=pk)).data
        )


class PledgeCancelView(APIView):
    @extend_schema(request=None, responses=s.PledgeSerializer)
    def post(self, request, pk):
        """Only while the loan still looks for lenders."""
        found = get_object_or_404(services.pledges_of(request.user), pk=pk)
        return Response(s.PledgeSerializer(services.cancel_pledge(found)).data)
