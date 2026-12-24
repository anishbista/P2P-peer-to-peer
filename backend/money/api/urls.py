from django.urls import path

from . import views

app_name = "money-api"

urlpatterns = [
    path("pledges/<uuid:pk>/pay/", views.PayShareView.as_view(), name="pay-share"),
    path("borrow-requests/<uuid:pk>/pay-fee/", views.PayFeeView.as_view(), name="pay-fee"),
]
