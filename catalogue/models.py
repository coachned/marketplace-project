"""Modèles du catalogue : CATEGORIE, PRODUIT, IMAGE_PRODUIT.

Référence : docs/02-mcd.md (dictionnaire de données, §3.4 contraintes, §4 correspondance Django).
"""

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse


class Categorie(models.Model):
    """Regroupe les produits. Un seul niveau, pas de sous-catégories (RG-15)."""

    nom = models.CharField("nom", max_length=100, unique=True)
    slug = models.SlugField("identifiant d'URL", max_length=120, unique=True)
    description = models.TextField("description", blank=True)
    image = models.ImageField("visuel", upload_to="categories/", blank=True)
    est_active = models.BooleanField("active", default=True)
    date_creation = models.DateTimeField("date de création", auto_now_add=True)

    class Meta:
        verbose_name = "catégorie"
        verbose_name_plural = "catégories"
        ordering = ["nom"]

    def __str__(self):
        return self.nom

    def get_absolute_url(self):
        return reverse("catalogue:categorie", args=[self.slug])


class ProduitQuerySet(models.QuerySet):
    def visibles(self):
        """RG-01 : produits publiés dont la catégorie est active."""
        return self.filter(est_publie=True, categorie__est_active=True)


class Produit(models.Model):
    """Article publié par l'administrateur. Montants en XAF, sans décimales (RG-13)."""

    objects = ProduitQuerySet.as_manager()

    categorie = models.ForeignKey(
        Categorie,
        on_delete=models.PROTECT,
        related_name="produits",
        verbose_name="catégorie",
    )
    nom = models.CharField("nom", max_length=200)
    slug = models.SlugField("identifiant d'URL", max_length=220, unique=True)
    description = models.TextField("description", blank=True)
    prix = models.DecimalField(
        "prix (XAF)",
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(0)],
    )
    prix_barre = models.DecimalField(
        "ancien prix (XAF)",
        max_digits=12,
        decimal_places=0,
        null=True,
        blank=True,
        help_text="Facultatif. Doit être supérieur au prix pour afficher une promotion.",
    )
    stock = models.PositiveIntegerField("stock", default=0)
    est_publie = models.BooleanField("publié", default=False)
    est_en_vedette = models.BooleanField("en vedette", default=False)
    date_creation = models.DateTimeField("date de création", auto_now_add=True)
    date_modification = models.DateTimeField("dernière modification", auto_now=True)

    class Meta:
        verbose_name = "produit"
        verbose_name_plural = "produits"
        ordering = ["-date_creation"]
        constraints = [
            models.CheckConstraint(
                condition=Q(prix__gte=0),
                name="produit_prix_positif",
            ),
            models.CheckConstraint(
                condition=Q(prix_barre__isnull=True) | Q(prix_barre__gt=F("prix")),
                name="produit_prix_barre_superieur_au_prix",
                violation_error_message="L'ancien prix doit être supérieur au prix.",
            ),
        ]
        indexes = [
            models.Index(fields=["est_publie", "categorie"], name="produit_publie_categorie_idx"),
            models.Index(fields=["nom"], name="produit_nom_idx"),
        ]

    def __str__(self):
        return self.nom

    def get_absolute_url(self):
        return reverse("catalogue:produit", args=[self.slug])

    @property
    def en_stock(self):
        """RG-03 : un produit à stock nul est en rupture."""
        return self.stock > 0

    @property
    def image_principale(self):
        """Image marquée principale, sinon la première par ordre, sinon None.

        Passe par images.all() pour profiter d'un prefetch_related("images").
        """
        images = list(self.images.all())
        for image in images:
            if image.est_principale:
                return image
        return images[0] if images else None


def chemin_image_produit(instance, filename):
    """Range les images dans media/produits/<id du produit>/."""
    return f"produits/{instance.produit_id}/{filename}"


class ImageProduit(models.Model):
    """Photo d'un produit. Une seule image principale par produit."""

    produit = models.ForeignKey(
        Produit,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name="produit",
    )
    image = models.ImageField("image", upload_to=chemin_image_produit)
    texte_alternatif = models.CharField("texte alternatif", max_length=200, blank=True)
    ordre = models.PositiveIntegerField("ordre d'affichage", default=0)
    est_principale = models.BooleanField("image principale", default=False)

    class Meta:
        verbose_name = "image du produit"
        verbose_name_plural = "images du produit"
        ordering = ["ordre", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["produit"],
                condition=Q(est_principale=True),
                name="une_image_principale_par_produit",
                violation_error_message="Ce produit a déjà une image principale.",
            ),
        ]

    def __str__(self):
        return f"Image {self.ordre} — {self.produit}"
