from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api.idempotency import idempotent
from los import services

from . import serializers as s


class LosView(APIView):
    def validated(self, serializer_class):
        serializer = serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class BorrowView(LosView):
    def find(self, pk):
        """Only the person's own requests exist for them."""
        return get_object_or_404(services.borrow_requests(self.request.user), pk=pk)

    def answer(self, request, status=200):
        return Response(s.BorrowRequestSerializer(request).data, status=status)


class BorrowLimitsView(BorrowView):
    @extend_schema(responses=s.BorrowLimitsSerializer)
    def get(self, request):
        return Response(s.BorrowLimitsSerializer(services.borrow_limits(request.user)).data)


class MyLimitView(BorrowView):
    def shown(self, limit, status=200):
        return Response(s.MyLimitAnswerSerializer({"limit": limit}).data, status=status)

    @extend_schema(responses=s.MyLimitAnswerSerializer)
    def get(self, request):
        """The last check of this borrower, with what they owe here today. Asks no service."""
        return self.shown(services.my_limit(request.user))

    # No Idempotency-Key: its transaction would undo the record of the checks when a service
    # does not answer. Repeating it is harmless, no loan is asked for.
    @extend_schema(request=s.MyLimitInputSerializer, responses={201: s.MyLimitAnswerSerializer})
    def post(self, request):
        """Check how much this borrower can borrow. This is not a loan request."""
        data = self.validated(s.MyLimitInputSerializer)
        return self.shown(services.check_my_limit(request.user, **data), status=201)


class BorrowPreviewView(BorrowView):
    @extend_schema(request=s.PreviewInputSerializer, responses=s.PreviewSerializer)
    def post(self, request):
        """What the loan would cost. Nothing is saved and nobody is checked."""
        data = self.validated(s.PreviewInputSerializer)
        return Response(s.PreviewSerializer(services.preview_borrow(request.user, **data)).data)


class BorrowListView(BorrowView):
    @extend_schema(responses=s.BorrowRequestListSerializer, operation_id="borrow_requests_list")
    def get(self, request):
        mine = services.borrow_requests(request.user)
        return Response(s.BorrowRequestListSerializer({"results": mine}).data)

    @extend_schema(request=s.BorrowInputSerializer, responses={201: s.BorrowRequestSerializer})
    @idempotent(required=True)
    def post(self, request):
        data = self.validated(s.BorrowInputSerializer)
        return self.answer(services.ask_to_borrow(request.user, **data), status=201)


class BorrowDetailView(BorrowView):
    @extend_schema(responses=s.BorrowRequestSerializer)
    def get(self, request, pk):
        return self.answer(self.find(pk))


class BorrowCancelView(BorrowView):
    @extend_schema(request=None, responses=s.BorrowRequestSerializer)
    def post(self, request, pk):
        return self.answer(services.cancel(self.find(pk)))


class BorrowAnswerView(BorrowView):
    @extend_schema(
        request={"multipart/form-data": s.AnswerInputSerializer},
        responses=s.BorrowRequestSerializer,
    )
    @idempotent(required=True)
    def post(self, request, pk):
        """Answer the open question of staff. The request goes back to them."""
        data = self.validated(s.AnswerInputSerializer)
        services.answer(self.find(pk), **data)
        return self.answer(self.find(pk))


class BorrowRetryView(BorrowView):
    @extend_schema(request=None, responses=s.BorrowRequestSerializer)
    @idempotent(required=True)
    def post(self, request, pk):
        """Finish the checks of a SUBMITTED request, after a service did not answer."""
        return self.answer(services.finish_checks(self.find(pk)))


class LendView(LosView):
    def find(self, pk):
        return get_object_or_404(services.lend_requests(self.request.user), pk=pk)

    def answer(self, request, status=200):
        return Response(s.LendRequestSerializer(request).data, status=status)


class LendLimitsView(LendView):
    @extend_schema(responses=s.LendLimitsSerializer)
    def get(self, request):
        return Response(s.LendLimitsSerializer(services.lend_limits(request.user)).data)


class LendListView(LendView):
    @extend_schema(responses=s.LendRequestListSerializer, operation_id="lend_requests_list")
    def get(self, request):
        mine = services.lend_requests(request.user)
        return Response(s.LendRequestListSerializer({"results": mine}).data)

    @extend_schema(request=s.LendInputSerializer, responses={201: s.LendRequestSerializer})
    @idempotent(required=True)
    def post(self, request):
        """A plan, not a payment: no money moves."""
        data = self.validated(s.LendInputSerializer)
        return self.answer(services.ask_to_lend(request.user, **data), status=201)


class LendDetailView(LendView):
    @extend_schema(responses=s.LendRequestSerializer)
    def get(self, request, pk):
        return self.answer(self.find(pk))


class LendCancelView(LendView):
    @extend_schema(request=None, responses=s.LendRequestSerializer)
    def post(self, request, pk):
        return self.answer(services.cancel(self.find(pk)))


class LendAnswerView(LendView):
    @extend_schema(
        request={"multipart/form-data": s.AnswerInputSerializer},
        responses=s.LendRequestSerializer,
    )
    @idempotent(required=True)
    def post(self, request, pk):
        """Answer the open question of staff. The request goes back to them."""
        data = self.validated(s.AnswerInputSerializer)
        services.answer(self.find(pk), **data)
        return self.answer(self.find(pk))


class LendRetryView(LendView):
    @extend_schema(request=None, responses=s.LendRequestSerializer)
    @idempotent(required=True)
    def post(self, request, pk):
        """Finish the checks of a SUBMITTED request, after a service did not answer."""
        return self.answer(services.finish_checks(self.find(pk)))
