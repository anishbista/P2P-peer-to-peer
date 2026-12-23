from django.urls import path

from . import views

app_name = "registration-api"

urlpatterns = [
    path("", views.StateView.as_view(), name="state"),
    path("otp/request/", views.OtpRequestView.as_view(), name="otp-request"),
    path("otp/verify/", views.OtpVerifyView.as_view(), name="otp-verify"),
    path("personal/", views.PersonalView.as_view(), name="personal"),
    path("nid/", views.NidUploadView.as_view(), name="nid"),
    path("nid/confirm/", views.NidConfirmView.as_view(), name="nid-confirm"),
    path("face/", views.FaceView.as_view(), name="face"),
    path("income/", views.IncomeView.as_view(), name="income"),
    path("tds/", views.TdsUploadView.as_view(), name="tds"),
    path("tds/confirm/", views.TdsConfirmView.as_view(), name="tds-confirm"),
    path("tds/skip/", views.TdsSkipView.as_view(), name="tds-skip"),
    path("submit/", views.SubmitView.as_view(), name="submit"),
    path("reopen/", views.ReopenView.as_view(), name="reopen"),
    path("biometric/", views.BiometricView.as_view(), name="biometric"),
]
