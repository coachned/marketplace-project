"""Tests du catalogue : contraintes du MCD (docs/02-mcd.md §3.4) et pages d'admin."""

import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Categorie, ImageProduit, Produit

# Plus petit GIF valide (1 x 1 pixel), accepté par Pillow
GIF_1PX = (
    b"GIF87a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff,"
    b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
)

MEDIA_TEST = tempfile.mkdtemp()


def image_test(nom="test.gif"):
    return SimpleUploadedFile(nom, GIF_1PX, content_type="image/gif")


@override_settings(MEDIA_ROOT=MEDIA_TEST)
class BaseCatalogueTest(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEST, ignore_errors=True)

    def setUp(self):
        self.categorie = Categorie.objects.create(nom="Électronique", slug="electronique")

    def creer_produit(self, **kwargs):
        valeurs = {"categorie": self.categorie, "nom": "Téléphone", "slug": "telephone", "prix": 50000}
        valeurs.update(kwargs)
        return Produit.objects.create(**valeurs)


class ContraintesProduitTest(BaseCatalogueTest):
    def test_valeurs_par_defaut(self):
        produit = self.creer_produit()
        self.assertEqual(produit.stock, 0)
        self.assertFalse(produit.est_publie)
        self.assertFalse(produit.est_en_vedette)

    def test_prix_negatif_refuse_en_base(self):
        with self.assertRaises(IntegrityError):
            self.creer_produit(prix=-1)

    def test_stock_negatif_refuse_en_base(self):
        with self.assertRaises(IntegrityError):
            self.creer_produit(stock=-1)

    def test_prix_barre_inferieur_ou_egal_refuse(self):
        for prix_barre in (50000, 40000):
            with self.subTest(prix_barre=prix_barre), transaction.atomic():
                with self.assertRaises(IntegrityError):
                    self.creer_produit(slug=f"p-{prix_barre}", prix_barre=prix_barre)

    def test_prix_barre_superieur_accepte(self):
        produit = self.creer_produit(prix_barre=60000)
        self.assertEqual(produit.prix_barre, 60000)

    def test_prix_barre_message_de_validation(self):
        produit = Produit(categorie=self.categorie, nom="X", slug="x", prix=100, prix_barre=50)
        with self.assertRaises(ValidationError) as ctx:
            produit.full_clean()
        self.assertIn("L'ancien prix doit être supérieur au prix.", str(ctx.exception))

    def test_categorie_avec_produits_non_supprimable(self):
        self.creer_produit()
        with self.assertRaises(ProtectedError):
            self.categorie.delete()


class ContraintesImageTest(BaseCatalogueTest):
    def test_une_seule_image_principale(self):
        produit = self.creer_produit()
        ImageProduit.objects.create(produit=produit, image=image_test(), est_principale=True)
        with self.assertRaises(IntegrityError):
            ImageProduit.objects.create(produit=produit, image=image_test(), est_principale=True)

    def test_plusieurs_images_secondaires_acceptees(self):
        produit = self.creer_produit()
        ImageProduit.objects.create(produit=produit, image=image_test(), est_principale=True)
        ImageProduit.objects.create(produit=produit, image=image_test(), ordre=1)
        ImageProduit.objects.create(produit=produit, image=image_test(), ordre=2)
        self.assertEqual(produit.images.count(), 3)

    def test_images_supprimees_avec_le_produit(self):
        produit = self.creer_produit()
        ImageProduit.objects.create(produit=produit, image=image_test())
        produit.delete()
        self.assertEqual(ImageProduit.objects.count(), 0)


class AdminCatalogueTest(BaseCatalogueTest):
    def setUp(self):
        super().setUp()
        admin = get_user_model().objects.create_superuser("admin", "", "motdepasse")
        self.client.force_login(admin)

    def donnees_produit(self, images):
        """Données POST du formulaire d'ajout de produit avec son inline d'images."""
        donnees = {
            "categorie": self.categorie.pk,
            "nom": "Casque audio",
            "slug": "casque-audio",
            "description": "",
            "prix": "25000",
            "prix_barre": "",
            "stock": "10",
            "est_publie": "on",
            "images-TOTAL_FORMS": str(len(images)),
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        }
        for i, principale in enumerate(images):
            donnees[f"images-{i}-image"] = image_test(f"img{i}.gif")
            donnees[f"images-{i}-ordre"] = str(i)
            donnees[f"images-{i}-texte_alternatif"] = ""
            if principale:
                donnees[f"images-{i}-est_principale"] = "on"
        return donnees

    def test_pages_admin_accessibles(self):
        produit = self.creer_produit()
        urls = [
            reverse("admin:catalogue_categorie_changelist"),
            reverse("admin:catalogue_categorie_add"),
            reverse("admin:catalogue_produit_changelist"),
            reverse("admin:catalogue_produit_add"),
            reverse("admin:catalogue_produit_change", args=[produit.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_publier_produit_avec_images_prix_stock(self):
        reponse = self.client.post(
            reverse("admin:catalogue_produit_add"), self.donnees_produit([True, False])
        )
        self.assertRedirects(reponse, reverse("admin:catalogue_produit_changelist"))
        produit = Produit.objects.get(slug="casque-audio")
        self.assertEqual(produit.prix, 25000)
        self.assertEqual(produit.stock, 10)
        self.assertTrue(produit.est_publie)
        self.assertEqual(produit.images.count(), 2)
        self.assertEqual(produit.images.filter(est_principale=True).count(), 1)

    def test_deux_images_principales_dans_le_formulaire_refusees(self):
        reponse = self.client.post(
            reverse("admin:catalogue_produit_add"), self.donnees_produit([True, True])
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Un produit ne peut avoir qu&#x27;une seule image principale.")
        self.assertFalse(Produit.objects.filter(slug="casque-audio").exists())

    def test_modifier_stock_et_publication_depuis_la_liste(self):
        produit = self.creer_produit()
        reponse = self.client.post(
            reverse("admin:catalogue_produit_changelist"),
            {
                "form-TOTAL_FORMS": "1",
                "form-INITIAL_FORMS": "1",
                "form-MIN_NUM_FORMS": "0",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-id": str(produit.pk),
                "form-0-stock": "7",
                "form-0-est_publie": "on",
                "_save": "Enregistrer",
            },
        )
        self.assertEqual(reponse.status_code, 302)
        produit.refresh_from_db()
        self.assertEqual(produit.stock, 7)
        self.assertTrue(produit.est_publie)
