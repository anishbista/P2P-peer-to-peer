from django.urls import path

from . import views

app_name = "accounts-api"

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("password/", views.SetPasswordView.as_view(), name="password"),
    path("password/forgot/", views.ForgotPasswordView.as_view(), name="password-forgot"),
    path("password/reset/", views.ResetPasswordView.as_view(), name="password-reset"),
]
