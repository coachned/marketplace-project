"""Admin du catalogue : configuration standard (docs/01-presentation-projet.md, §3.1)."""

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.forms.models import BaseInlineFormSet

from .models import Categorie, ImageProduit, Produit


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ["nom", "est_active", "nombre_produits", "date_creation"]
    list_editable = ["est_active"]
    list_filter = ["est_active"]
    search_fields = ["nom"]
    prepopulated_fields = {"slug": ["nom"]}

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_nombre_produits=Count("produits"))

    @admin.display(description="produits", ordering="_nombre_produits")
    def nombre_produits(self, obj):
        return obj._nombre_produits


class ImageProduitFormSet(BaseInlineFormSet):
    """Refuse plusieurs images principales envoyées dans le même formulaire.

    La contrainte en base ne voit que les images déjà enregistrées : sans ce contrôle,
    deux nouvelles images cochées « principale » provoqueraient une erreur serveur.
    """

    def clean(self):
        super().clean()
        principales = [
            form
            for form in self.forms
            if form.cleaned_data
            and not form.cleaned_data.get("DELETE")
            and form.cleaned_data.get("est_principale")
        ]
        if len(principales) > 1:
            raise ValidationError("Un produit ne peut avoir qu'une seule image principale.")


class ImageProduitInline(admin.TabularInline):
    model = ImageProduit
    formset = ImageProduitFormSet
    extra = 1
    fields = ["image", "texte_alternatif", "ordre", "est_principale"]


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = [
        "nom",
        "categorie",
        "prix",
        "stock",
        "est_publie",
        "est_en_vedette",
        "date_modification",
    ]
    list_editable = ["stock", "est_publie"]
    list_filter = ["est_publie", "est_en_vedette", "categorie"]
    list_select_related = ["categorie"]
    search_fields = ["nom", "description"]
    prepopulated_fields = {"slug": ["nom"]}
    inlines = [ImageProduitInline]
    fieldsets = [
        (None, {"fields": ["categorie", "nom", "slug", "description"]}),
        ("Prix et stock", {"fields": ["prix", "prix_barre", "stock"]}),
        ("Publication", {"fields": ["est_publie", "est_en_vedette"]}),
    ]
