from django.urls import path

from . import views

app_name = "los-api"

urlpatterns = [
    path("borrow-requests/", views.BorrowListView.as_view(), name="borrow"),
    path("borrow-requests/limits/", views.BorrowLimitsView.as_view(), name="borrow-limits"),
    path("borrow-requests/my-limit/", views.MyLimitView.as_view(), name="my-limit"),
    path("borrow-requests/preview/", views.BorrowPreviewView.as_view(), name="borrow-preview"),
    path("borrow-requests/<uuid:pk>/", views.BorrowDetailView.as_view(), name="borrow-detail"),
    path(
        "borrow-requests/<uuid:pk>/cancel/", views.BorrowCancelView.as_view(), name="borrow-cancel"
    ),
    path(
        "borrow-requests/<uuid:pk>/answer/", views.BorrowAnswerView.as_view(), name="borrow-answer"
    ),
    path("borrow-requests/<uuid:pk>/retry/", views.BorrowRetryView.as_view(), name="borrow-retry"),
    path("lend-requests/", views.LendListView.as_view(), name="lend"),
    path("lend-requests/limits/", views.LendLimitsView.as_view(), name="lend-limits"),
    path("lend-requests/<uuid:pk>/", views.LendDetailView.as_view(), name="lend-detail"),
    path("lend-requests/<uuid:pk>/cancel/", views.LendCancelView.as_view(), name="lend-cancel"),
    path("lend-requests/<uuid:pk>/answer/", views.LendAnswerView.as_view(), name="lend-answer"),
    path("lend-requests/<uuid:pk>/retry/", views.LendRetryView.as_view(), name="lend-retry"),
]
