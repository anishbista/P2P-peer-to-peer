from django.urls import path

from . import views

app_name = "loans-api"

urlpatterns = [
    path("loans/", views.LoanListView.as_view(), name="loans"),
    path("loans/<uuid:pk>/", views.LoanDetailView.as_view(), name="loan"),
    path("loans/<uuid:pk>/pay/", views.LoanPayView.as_view(), name="pay"),
    path("loans/<uuid:pk>/payoff/", views.PayoffView.as_view(), name="payoff"),
]
