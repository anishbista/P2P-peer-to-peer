from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.users, name="users"),
    path("home/", views.home, name="home"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(next_page="portal:login"), name="logout"),
    path("users/add/", views.user_create, name="user-create"),
    path("users/<int:pk>/", views.user_detail, name="user"),
    path("users/<int:pk>/edit/<slug:section>/", views.user_edit, name="user-edit"),
    path("users/<int:pk>/photo/<slug:kind>/", views.photo, name="photo"),
    path("users/<int:pk>/approve/", views.user_approve, name="user-approve"),
    path("users/<int:pk>/reject/", views.user_reject, name="user-reject"),
    path("users/<int:pk>/active/", views.user_set_active, name="user-active"),
    path("users/<int:pk>/delete/", views.user_delete, name="user-delete"),
    path("users/<int:pk>/roles/", views.user_roles, name="user-roles"),
    path("requests/", views.requests_waiting, name="requests"),
    path("requests/files/<int:pk>/", views.request_file, name="request-file"),
    path("requests/<slug:kind>/<uuid:pk>/", views.request_detail, name="request"),
    path("requests/<slug:kind>/<uuid:pk>/approve/", views.request_approve, name="request-approve"),
    path("requests/<slug:kind>/<uuid:pk>/ask/", views.request_ask, name="request-ask"),
    path("requests/<slug:kind>/<uuid:pk>/decline/", views.request_decline, name="request-decline"),
    path("requests/<slug:kind>/<uuid:pk>/again/", views.request_again, name="request-again"),
    path("agreements/<uuid:pk>/", views.agreement_file, name="request-agreement"),
    path("staff/", views.staff, name="staff"),
    path("staff/add/", views.staff_create, name="staff-create"),
    path("staff/<int:pk>/roles/", views.staff_roles, name="staff-roles"),
    path("rules/", views.rules, name="rules"),
    path("rules/try/", views.rules_try, name="rules-try"),
    path("rules/change/<slug:code>/", views.rules_change, name="rules-change"),
    path("rules/requests/<int:pk>/", views.rules_request, name="rules-request"),
    path("rules/requests/<int:pk>/approve/", views.rules_approve, name="rules-approve"),
    path("rules/requests/<int:pk>/reject/", views.rules_reject, name="rules-reject"),
    path("rules/versions/<int:version>/", views.rules_version, name="rules-version"),
    path("settings/", views.settings, name="settings"),
    path("settings/scenario/", views.scenario, name="scenario"),
    path("mifos/", views.mifos, name="mifos"),
    path("mifos/outbox/<int:pk>/retry/", views.outbox_retry, name="outbox-retry"),
    path("demo/", views.demo, name="demo"),
    path("demo/clock/", views.demo_clock, name="demo-clock"),
    path("demo/failures/", views.demo_failures, name="demo-failures"),
    path("demo/reset/", views.demo_reset, name="demo-reset"),
    path("audit/", views.audit, name="audit"),
]
