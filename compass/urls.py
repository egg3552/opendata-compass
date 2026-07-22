from django.urls import path

from compass import views

app_name = "compass"
urlpatterns = [
    path("", views.home, name="home"),
    path("search/", views.search, name="search"),
    path("results/<uuid:session_id>/", views.results, name="results"),
    path("results/<uuid:session_id>/save/", views.save_brief, name="save_brief"),
    path("status/", views.integration_status, name="integration_status"),
]
