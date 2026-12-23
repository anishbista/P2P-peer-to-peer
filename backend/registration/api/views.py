from drf_spectacular.utils import extend_schema
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from registration import services
from registration.exceptions import RegistrationError

from . import serializers as s


class RegistrationView(APIView):
    """Validates input, calls one service, and turns domain errors into {code, detail}."""

    def handle_exception(self, exc):
        if isinstance(exc, RegistrationError):
            return Response({"code": exc.code, "detail": exc.message}, status=exc.status_code)
        return super().handle_exception(exc)

    def validated(self, serializer_class):
        serializer = serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def state(self, application):
        return Response(s.ApplicationSerializer(application).data)


class PublicRegistrationView(RegistrationView):
    authentication_classes = []
    permission_classes = [AllowAny]


class OtpRequestView(PublicRegistrationView):
    @extend_schema(request=s.OtpRequestSerializer, responses=s.OtpSentSerializer)
    def post(self, request):
        otp = services.request_otp(**self.validated(s.OtpRequestSerializer))
        return Response(s.OtpSentSerializer(otp).data)


class OtpVerifyView(PublicRegistrationView):
    @extend_schema(request=s.OtpVerifySerializer, responses=s.SessionSerializer)
    def post(self, request):
        token, application = services.verify_otp(**self.validated(s.OtpVerifySerializer))
        session = {"token": token.key, "registration": application}
        return Response(s.SessionSerializer(session).data)


class StateView(RegistrationView):
    @extend_schema(responses=s.ApplicationSerializer)
    def get(self, request):
        return self.state(services.get_application(request.user))


class PersonalView(RegistrationView):
    @extend_schema(request=s.PersonalSerializer, responses=s.ApplicationSerializer)
    def put(self, request):
        data = self.validated(s.PersonalSerializer)
        return self.state(services.save_personal(request.user, **data))


class NidUploadView(RegistrationView):
    parser_classes = [MultiPartParser]

    @extend_schema(request=s.NidUploadSerializer, responses=s.ApplicationSerializer)
    def post(self, request):
        data = self.validated(s.NidUploadSerializer)
        return self.state(services.upload_nid(request.user, **data))


class NidConfirmView(RegistrationView):
    @extend_schema(request=s.NidSerializer, responses=s.ApplicationSerializer)
    def put(self, request):
        data = self.validated(s.NidSerializer)
        return self.state(services.confirm_nid(request.user, **data))


class FaceView(RegistrationView):
    parser_classes = [MultiPartParser]

    @extend_schema(request=s.FaceSerializer, responses=s.ApplicationSerializer)
    def post(self, request):
        data = self.validated(s.FaceSerializer)
        return self.state(services.verify_face(request.user, **data))


class IncomeView(RegistrationView):
    @extend_schema(request=s.IncomeSerializer, responses=s.ApplicationSerializer)
    def put(self, request):
        data = self.validated(s.IncomeSerializer)
        return self.state(services.save_income(request.user, **data))


class TdsUploadView(RegistrationView):
    parser_classes = [MultiPartParser]

    @extend_schema(request=s.TdsUploadSerializer, responses=s.ApplicationSerializer)
    def post(self, request):
        data = self.validated(s.TdsUploadSerializer)
        return self.state(services.upload_tds(request.user, **data))


class TdsConfirmView(RegistrationView):
    @extend_schema(request=s.TdsSerializer, responses=s.ApplicationSerializer)
    def put(self, request):
        data = self.validated(s.TdsSerializer)
        return self.state(services.confirm_tds(request.user, **data))


class TdsSkipView(RegistrationView):
    @extend_schema(request=None, responses=s.ApplicationSerializer)
    def post(self, request):
        return self.state(services.skip_tds(request.user))


class SubmitView(RegistrationView):
    @extend_schema(request=s.SubmitSerializer, responses=s.ApplicationSerializer)
    def post(self, request):
        data = self.validated(s.SubmitSerializer)
        return self.state(services.submit(request.user, **data))


class ReopenView(RegistrationView):
    @extend_schema(request=None, responses=s.ApplicationSerializer)
    def post(self, request):
        return self.state(services.reopen(request.user))


class BiometricView(RegistrationView):
    @extend_schema(request=s.BiometricSerializer, responses=s.ApplicationSerializer)
    def put(self, request):
        data = self.validated(s.BiometricSerializer)
        return self.state(services.set_biometric(request.user, **data))
