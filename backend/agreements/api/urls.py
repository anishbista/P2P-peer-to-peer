from django.urls import path

from . import views

app_name = "agreements-api"

urlpatterns = [
    path("agreements/<uuid:pk>/", views.AgreementView.as_view(), name="agreement"),
    path("agreements/<uuid:pk>/file/", views.AgreementFileView.as_view(), name="file"),
    path("agreements/<uuid:pk>/code/", views.SigningCodeView.as_view(), name="code"),
    path("agreements/<uuid:pk>/sign/", views.SignView.as_view(), name="sign"),
]
