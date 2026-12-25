from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from payment_accounts import services
from payment_accounts.banks import BANKS

from . import serializers as s


class PaymentAccountView(APIView):
    def _mine(self, request) -> Response:
        shown = {
            "account": services.account_of(request.user),
            "holder": services.holder_name(request.user),
            "banks": [{"code": code, "name": name} for code, name in BANKS.items()],
        }
        return Response(s.MyPaymentAccountSerializer(shown).data)

    @extend_schema(responses=s.MyPaymentAccountSerializer)
    def get(self, request):
        """The account that money comes from and goes to, and the banks to choose from."""
        return self._mine(request)

    # No Idempotency-Key: repeating it changes nothing, and the key would undo the record of the
    # check when the bank says no.
    @extend_schema(request=s.PaymentAccountInputSerializer, responses=s.MyPaymentAccountSerializer)
    def post(self, request):
        """Add the account, or put a new one in place of the old one."""
        serializer = s.PaymentAccountInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.add(request.user, **serializer.validated_data)
        return self._mine(request)
