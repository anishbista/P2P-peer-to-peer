from django.urls import path

from . import views

app_name = "market-api"

urlpatterns = [
    path("listings/", views.ListingListView.as_view(), name="listings"),
    path("listings/<uuid:pk>/", views.ListingDetailView.as_view(), name="listing"),
    path("listings/<uuid:pk>/pledges/", views.PledgeView.as_view(), name="pledge"),
    path("lend-requests/<uuid:pk>/matches/", views.MatchesView.as_view(), name="matches"),
    path("pledges/", views.PledgeListView.as_view(), name="pledges"),
    path("pledges/<uuid:pk>/", views.PledgeDetailView.as_view(), name="pledge-detail"),
    path("pledges/<uuid:pk>/cancel/", views.PledgeCancelView.as_view(), name="pledge-cancel"),
]
