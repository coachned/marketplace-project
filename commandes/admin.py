"""Admin des commandes (docs/04-panier-commande.md §5)."""

from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse

from .models import Commande, LigneCommande, ParametresBoutique


@admin.register(ParametresBoutique)
class ParametresBoutiqueAdmin(admin.ModelAdmin):
    """Une seule fiche : la liste redirige directement vers elle."""

    fields = ["frais_livraison", "date_modification"]
    readonly_fields = ["date_modification"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        parametres = ParametresBoutique.charger()
        return redirect(reverse("admin:commandes_parametresboutique_change", args=[parametres.pk]))


class LigneCommandeInline(admin.TabularInline):
    model = LigneCommande
    extra = 0
    can_delete = False
    fields = ["nom_produit", "produit", "prix_unitaire", "quantite", "sous_total"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    """Lecture seule : le changement de statut viendra avec RG-11 (baisse du stock)."""

    list_display = ["reference", "nom_complet", "telephone", "ville", "total", "statut", "date_creation"]
    list_filter = ["statut", "mode_paiement", "date_creation"]
    search_fields = ["reference", "nom_complet", "telephone"]
    date_hierarchy = "date_creation"
    inlines = [LigneCommandeInline]
    fieldsets = [
        (None, {"fields": ["reference", "statut", "mode_paiement", "date_creation"]}),
        ("Client et livraison", {"fields": ["nom_complet", "telephone", "email", "adresse", "ville", "note_client"]}),
        ("Montants", {"fields": ["sous_total", "frais_livraison", "total"]}),
    ]

    def get_readonly_fields(self, request, obj=None):
        return [champ.name for champ in Commande._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
