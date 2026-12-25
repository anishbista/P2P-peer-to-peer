from django.urls import path

from . import views

app_name = "payment-accounts-api"

urlpatterns = [
    path("payment-account/", views.PaymentAccountView.as_view(), name="payment-account"),
]
