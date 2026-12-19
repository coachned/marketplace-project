from django.urls import path

from . import views

app_name = "commandes"

urlpatterns = [
    path("", views.commander, name="commander"),
    path("confirmation/", views.confirmation, name="confirmation"),
]
