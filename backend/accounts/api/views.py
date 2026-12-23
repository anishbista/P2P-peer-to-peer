from drf_spectacular.utils import extend_schema
from rest_framework.response import Response

from accounts import services
from core.api.idempotency import idempotent
from registration.api.serializers import OtpSentSerializer, SessionSerializer
from registration.api.views import PublicRegistrationView, RegistrationView

from . import serializers as s


def session_response(result):
    token, application = result
    return Response(SessionSerializer({"token": token.key, "registration": application}).data)


class LoginView(PublicRegistrationView):
    @extend_schema(request=s.LoginSerializer, responses=SessionSerializer)
    def post(self, request):
        return session_response(services.login(**self.validated(s.LoginSerializer)))


class SetPasswordView(RegistrationView):
    @extend_schema(request=s.SetPasswordSerializer, responses=SessionSerializer)
    def post(self, request):
        data = self.validated(s.SetPasswordSerializer)
        return session_response(services.set_password(request.user, **data))


class ForgotPasswordView(PublicRegistrationView):
    @extend_schema(request=s.ForgotPasswordSerializer, responses=OtpSentSerializer)
    @idempotent(required=False)
    def post(self, request):
        otp = services.forgot_password(**self.validated(s.ForgotPasswordSerializer))
        return Response(OtpSentSerializer(otp).data)


class ResetPasswordView(PublicRegistrationView):
    @extend_schema(request=s.ResetPasswordSerializer, responses=SessionSerializer)
    def post(self, request):
        data = self.validated(s.ResetPasswordSerializer)
        return session_response(services.reset_password(**data))
