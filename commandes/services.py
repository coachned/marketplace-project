"""Création d'une commande à partir du panier (docs/04-panier-commande.md §4)."""

from django.db import transaction

from catalogue.models import Produit

from .models import Commande, LigneCommande, ParametresBoutique


class StockInsuffisant(Exception):
    """Un produit du panier n'est plus disponible en quantité suffisante (RG-04)."""


def creer_commande(form, contenu_panier):
    """Crée la commande EN_ATTENTE et ses lignes dans une seule transaction.

    Le stock est revérifié mais pas diminué : il le sera à la confirmation (RG-11).
    """
    with transaction.atomic():
        quantites = {ligne.produit.pk: ligne.quantite for ligne in contenu_panier.lignes}
        # select_for_update verrouille les produits sur PostgreSQL (sans effet sur SQLite)
        produits = Produit.objects.visibles().select_for_update().filter(pk__in=quantites).in_bulk()

        indisponibles = [
            ligne.produit.nom
            for ligne in contenu_panier.lignes
            if ligne.produit.pk not in produits or produits[ligne.produit.pk].stock < ligne.quantite
        ]
        if indisponibles:
            raise StockInsuffisant(", ".join(indisponibles))

        lignes = [
            LigneCommande(
                produit=produits[pk],
                nom_produit=produits[pk].nom,  # RG-07 : copie
                prix_unitaire=produits[pk].prix,  # RG-07 : copie
                quantite=quantite,
                sous_total=produits[pk].prix * quantite,
            )
            for pk, quantite in quantites.items()
        ]
        sous_total = sum(ligne.sous_total for ligne in lignes)
        frais = ParametresBoutique.charger().frais_livraison  # RG-14 : copie

        commande = form.save(commit=False)
        commande.mode_paiement = Commande.ModePaiement.A_LA_LIVRAISON
        commande.statut = Commande.Statut.EN_ATTENTE
        commande.sous_total = sous_total
        commande.frais_livraison = frais
        commande.total = sous_total + frais  # RG-08
        commande.save()  # attribue la référence (RG-06)

        for ligne in lignes:
            ligne.commande = commande
        LigneCommande.objects.bulk_create(lignes)
        return commande
