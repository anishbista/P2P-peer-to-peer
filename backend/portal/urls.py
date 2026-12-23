from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.users, name="users"),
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
]
