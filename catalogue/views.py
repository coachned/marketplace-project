"""Pages visiteur du catalogue (docs/03-pages-visiteur.md)."""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.views.generic import DetailView, ListView, TemplateView

from .models import Categorie, Produit

PRODUITS_PAR_PAGE = 12
PRODUITS_ACCUEIL = 8


def produits_visibles():
    """RG-01, avec les jointures utiles à l'affichage des cartes produit."""
    return Produit.objects.visibles().select_related("categorie").prefetch_related("images")


class AccueilView(TemplateView):
    template_name = "catalogue/accueil.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["produits_vedette"] = produits_visibles().filter(est_en_vedette=True)[:PRODUITS_ACCUEIL]
        context["produits_recents"] = produits_visibles()[:PRODUITS_ACCUEIL]
        return context


class CatalogueView(ListView):
    """Catalogue complet, ou limité à une catégorie active si un slug est fourni."""

    template_name = "catalogue/liste.html"
    context_object_name = "produits"
    paginate_by = PRODUITS_PAR_PAGE

    def get_queryset(self):
        self.categorie = None
        produits = produits_visibles()
        if "slug" in self.kwargs:
            self.categorie = get_object_or_404(Categorie, slug=self.kwargs["slug"], est_active=True)
            produits = produits.filter(categorie=self.categorie)
        return produits

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categorie"] = self.categorie
        return context


class RechercheView(ListView):
    template_name = "catalogue/recherche.html"
    context_object_name = "produits"
    paginate_by = PRODUITS_PAR_PAGE

    def get_queryset(self):
        self.q = self.request.GET.get("q", "").strip()
        if not self.q:
            return Produit.objects.none()
        return produits_visibles().filter(
            Q(nom__icontains=self.q)
            | Q(description__icontains=self.q)
            | Q(categorie__nom__icontains=self.q)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["q"] = self.q
        return context


class ProduitView(DetailView):
    template_name = "catalogue/produit.html"
    context_object_name = "produit"

    def get_queryset(self):
        # Un produit non visible (RG-01) donne une page 404
        return produits_visibles()
