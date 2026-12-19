"""Modèles des commandes : COMMANDE, LIGNE_COMMANDE, PARAMETRES_BOUTIQUE.

Référence : docs/02-mcd.md et docs/04-panier-commande.md.
"""

from django.core.validators import MinValueValidator
from django.db import IntegrityError, models, transaction
from django.db.models import F, Q
from django.utils import timezone


class ParametresBoutique(models.Model):
    """Réglages modifiables dans l'admin. Une seule ligne (pk = 1)."""

    frais_livraison = models.DecimalField(
        "frais de livraison (XAF)",
        max_digits=12,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Montant fixe ajouté à chaque commande (RG-14).",
    )
    date_modification = models.DateTimeField("dernière modification", auto_now=True)

    class Meta:
        verbose_name = "paramètres de la boutique"
        verbose_name_plural = "paramètres de la boutique"
        constraints = [
            models.CheckConstraint(
                condition=Q(frais_livraison__gte=0), name="parametres_frais_positifs"
            ),
        ]

    def __str__(self):
        return "Paramètres de la boutique"

    def save(self, *args, **kwargs):
        self.pk = 1  # toujours la même ligne
        super().save(*args, **kwargs)

    @classmethod
    def charger(cls):
        parametres, _ = cls.objects.get_or_create(pk=1)
        return parametres


class Commande(models.Model):
    class ModePaiement(models.TextChoices):
        MOBILE_MONEY = "MOBILE_MONEY", "Mobile Money"
        A_LA_LIVRAISON = "A_LA_LIVRAISON", "Paiement à la livraison"

    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente"
        PAYEE = "PAYEE", "Payée"
        CONFIRMEE = "CONFIRMEE", "Confirmée"
        EXPEDIEE = "EXPEDIEE", "Expédiée"
        LIVREE = "LIVREE", "Livrée"
        ANNULEE = "ANNULEE", "Annulée"

    reference = models.CharField("référence", max_length=30, unique=True, editable=False)
    nom_complet = models.CharField("nom complet", max_length=150)
    telephone = models.CharField("téléphone", max_length=20)
    email = models.EmailField("e-mail", blank=True)
    adresse = models.TextField("adresse de livraison")
    ville = models.CharField("ville", max_length=100)
    note_client = models.TextField("instructions de livraison", blank=True)
    mode_paiement = models.CharField(
        "mode de paiement", max_length=20, choices=ModePaiement.choices, default=ModePaiement.A_LA_LIVRAISON
    )
    statut = models.CharField("statut", max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    sous_total = models.DecimalField("sous-total (XAF)", max_digits=12, decimal_places=0)
    frais_livraison = models.DecimalField("frais de livraison (XAF)", max_digits=12, decimal_places=0)
    total = models.DecimalField("total (XAF)", max_digits=12, decimal_places=0)
    date_creation = models.DateTimeField("date de la commande", auto_now_add=True)
    date_modification = models.DateTimeField("dernière modification", auto_now=True)

    class Meta:
        verbose_name = "commande"
        verbose_name_plural = "commandes"
        ordering = ["-date_creation"]
        constraints = [
            models.CheckConstraint(condition=Q(sous_total__gte=0), name="commande_sous_total_positif"),
            models.CheckConstraint(condition=Q(frais_livraison__gte=0), name="commande_frais_positifs"),
            models.CheckConstraint(
                condition=Q(total=F("sous_total") + F("frais_livraison")),
                name="commande_total_coherent",
            ),
        ]
        indexes = [
            models.Index(fields=["statut", "date_creation"], name="commande_statut_date_idx"),
        ]

    def __str__(self):
        return self.reference

    @staticmethod
    def prochaine_reference():
        """RG-06 : CMD-AAAAMMJJ-NNNN, numéro remis à 0001 chaque jour."""
        prefixe = f"CMD-{timezone.localdate():%Y%m%d}-"
        derniere = (
            Commande.objects.filter(reference__startswith=prefixe)
            .order_by("-reference")
            .values_list("reference", flat=True)
            .first()
        )
        numero = int(derniere.rsplit("-", 1)[1]) + 1 if derniere else 1
        return f"{prefixe}{numero:04d}"

    def save(self, *args, **kwargs):
        if self.reference:
            return super().save(*args, **kwargs)
        # Deux commandes simultanées peuvent calculer la même référence :
        # la contrainte d'unicité le détecte et on recommence.
        for tentative in range(5):
            self.reference = self.prochaine_reference()
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                self.reference = ""
                if tentative == 4:
                    raise


class LigneCommande(models.Model):
    commande = models.ForeignKey(
        Commande, on_delete=models.CASCADE, related_name="lignes", verbose_name="commande"
    )
    produit = models.ForeignKey(
        "catalogue.Produit",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lignes_commande",
        verbose_name="produit",
    )
    nom_produit = models.CharField("produit (au moment de l'achat)", max_length=200)
    prix_unitaire = models.DecimalField("prix unitaire (XAF)", max_digits=12, decimal_places=0)
    quantite = models.PositiveIntegerField("quantité", validators=[MinValueValidator(1)])
    sous_total = models.DecimalField("sous-total (XAF)", max_digits=12, decimal_places=0)

    class Meta:
        verbose_name = "ligne de commande"
        verbose_name_plural = "lignes de commande"
        constraints = [
            models.CheckConstraint(condition=Q(quantite__gte=1), name="ligne_quantite_minimum_1"),
            models.CheckConstraint(condition=Q(prix_unitaire__gte=0), name="ligne_prix_positif"),
        ]

    def __str__(self):
        return f"{self.quantite} × {self.nom_produit}"

    @property
    def nom(self):
        return self.nom_produit

    def save(self, *args, **kwargs):
        self.sous_total = self.prix_unitaire * self.quantite
        super().save(*args, **kwargs)
