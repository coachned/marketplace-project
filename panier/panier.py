"""Panier stocké en session (RG-12). Référence : docs/04-panier-commande.md §2."""

from dataclasses import dataclass, field
from decimal import Decimal

from catalogue.models import Produit
from commandes.models import ParametresBoutique

CLE_SESSION = "panier"


@dataclass
class LignePanier:
    produit: Produit
    quantite: int

    @property
    def nom(self):
        return self.produit.nom

    @property
    def sous_total(self):
        return self.produit.prix * self.quantite


@dataclass
class ContenuPanier:
    lignes: list
    frais_livraison: Decimal
    avertissements: list = field(default_factory=list)

    @property
    def sous_total(self):
        return sum((ligne.sous_total for ligne in self.lignes), Decimal(0))

    @property
    def total(self):
        return self.sous_total + self.frais_livraison

    @property
    def nombre_articles(self):
        return sum(ligne.quantite for ligne in self.lignes)

    @property
    def est_vide(self):
        return not self.lignes


class Panier:
    """Lecture et écriture de request.session["panier"] = {"<id produit>": quantité}."""

    def __init__(self, request):
        self.session = request.session
        self.donnees = dict(self.session.get(CLE_SESSION, {}))

    def _sauver(self):
        self.session[CLE_SESSION] = self.donnees
        self.session.modified = True

    @property
    def nombre_articles(self):
        return sum(self.donnees.values())

    def quantite(self, produit_id):
        return self.donnees.get(str(produit_id), 0)

    def ajouter(self, produit, quantite):
        """Ajoute une quantité (RG-04 : plafonnée au stock). Renvoie un message."""
        voulue = self.quantite(produit.pk) + max(quantite, 1)
        finale = min(voulue, produit.stock)
        self.donnees[str(produit.pk)] = finale
        self._sauver()
        if finale < voulue:
            return f"Stock limité : {finale} « {produit.nom} » au maximum dans votre panier."
        return f"« {produit.nom} » a été ajouté à votre panier."

    def modifier(self, produit, quantite):
        """Remplace la quantité ; 0 retire le produit (RG-04 : plafonnée au stock)."""
        if quantite <= 0 or produit.stock <= 0:
            self.retirer(produit.pk)
            return f"« {produit.nom} » a été retiré de votre panier."
        finale = min(quantite, produit.stock)
        self.donnees[str(produit.pk)] = finale
        self._sauver()
        if finale < quantite:
            return f"Stock limité : {finale} « {produit.nom} » au maximum."
        return None

    def retirer(self, produit_id):
        if self.donnees.pop(str(produit_id), None) is not None:
            self._sauver()

    def vider(self):
        self.donnees = {}
        self._sauver()

    def contenu(self):
        """Lignes à jour avec la base. Retire ou réduit ce qui n'est plus disponible."""
        produits = (
            Produit.objects.visibles()
            .filter(pk__in=[int(pk) for pk in self.donnees])
            .select_related("categorie")
            .prefetch_related("images")
        )
        produits = {str(p.pk): p for p in produits}
        lignes, avertissements, modifie = [], [], False

        for pk, quantite in list(self.donnees.items()):
            produit = produits.get(pk)
            if produit is None or produit.stock <= 0:
                del self.donnees[pk]
                modifie = True
                nom = f"« {produit.nom} »" if produit else "Un produit"
                avertissements.append(f"{nom} n'est plus disponible et a été retiré de votre panier.")
                continue
            if quantite > produit.stock:
                self.donnees[pk] = quantite = produit.stock
                modifie = True
                avertissements.append(f"Stock limité : quantité de « {produit.nom} » ramenée à {quantite}.")
            lignes.append(LignePanier(produit, quantite))

        if modifie:
            self._sauver()
        frais = ParametresBoutique.charger().frais_livraison if lignes else Decimal(0)
        return ContenuPanier(lignes, frais, avertissements)
