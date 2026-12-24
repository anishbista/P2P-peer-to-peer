from django.http import Http404, HttpResponse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_control
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from agreements import services
from core.exceptions import Conflict

from . import serializers as s


class AgreementBase(APIView):
    def find(self, pk):
        """An agreement exists only for those who sign it."""
        found = services.find_agreement(self.request.user, pk)
        if found is None:
            raise Http404
        return found

    def answer(self, view):
        return Response(s.AgreementSerializer(view).data)


class AgreementView(AgreementBase):
    @extend_schema(responses=s.AgreementSerializer)
    def get(self, request, pk):
        return self.answer(services.view_for(request.user, self.find(pk)))


@method_decorator(cache_control(private=True, no_store=True), name="dispatch")
class AgreementFileView(AgreementBase):
    @extend_schema(
        responses={(200, "application/pdf"): OpenApiResponse(OpenApiTypes.BINARY, "The PDF")}
    )
    def get(self, request, pk):
        """The exact file that everyone signs. Checked against its fingerprint every time."""
        content = services.read_file(self.find(pk))
        if content is None:
            raise Conflict("agreement_not_ready", "The agreement cannot be opened now.")
        return HttpResponse(content, content_type="application/pdf")


class SigningCodeView(AgreementBase):
    @extend_schema(request=None, responses=s.CodeSentSerializer)
    def post(self, request, pk):
        """Sends a code to the user's phone. It works for this agreement only."""
        services.ask_code(request.user, self.find(pk))
        return Response({"sent": True})


class SignView(AgreementBase):
    @extend_schema(request=s.SignInputSerializer, responses=s.AgreementSerializer)
    def post(self, request, pk):
        """Sign once. Repeating it changes nothing, so it needs no Idempotency-Key, which would
        also forget wrong codes."""
        serializer = s.SignInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.answer(services.sign(request.user, self.find(pk), **serializer.validated_data))
