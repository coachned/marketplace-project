from django.urls import path

from . import views

app_name = "catalogue"

urlpatterns = [
    path("", views.AccueilView.as_view(), name="accueil"),
    path("catalogue/", views.CatalogueView.as_view(), name="liste"),
    path("catalogue/<slug:slug>/", views.CatalogueView.as_view(), name="categorie"),
    path("recherche/", views.RechercheView.as_view(), name="recherche"),
    path("produit/<slug:slug>/", views.ProduitView.as_view(), name="produit"),
]
