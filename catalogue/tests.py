"""Tests du catalogue : contraintes du MCD (docs/02-mcd.md §3.4) et pages d'admin."""

import shutil
import tempfile
from decimal import Decimal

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


class FiltreFcfaTest(TestCase):
    def test_format_fcfa(self):
        from .templatetags.catalogue_extras import fcfa

        nbsp = " "
        self.assertEqual(fcfa(145000), f"145{nbsp}000{nbsp}FCFA")
        self.assertEqual(fcfa(Decimal("4500")), f"4{nbsp}500{nbsp}FCFA")
        self.assertEqual(fcfa(0), f"0{nbsp}FCFA")
        self.assertEqual(fcfa(None), "")


class PagesVisiteurTest(BaseCatalogueTest):
    """Pages publiques : docs/03-pages-visiteur.md."""

    def setUp(self):
        super().setUp()
        self.visible = self.creer_produit(
            nom="Téléphone Horizon", slug="telephone-horizon", est_publie=True,
            est_en_vedette=True, stock=5, prix=145000, prix_barre=165000,
            description="Grande batterie de 6000 mAh",
        )
        self.non_publie = self.creer_produit(nom="Brouillon caché", slug="brouillon", est_publie=False)
        self.inactive = Categorie.objects.create(nom="Archives", slug="archives", est_active=False)
        self.cat_inactive = self.creer_produit(
            categorie=self.inactive, nom="Produit archivé", slug="archive", est_publie=True
        )

    # --- RG-01 -----------------------------------------------------------------
    def test_queryset_visibles(self):
        self.assertQuerySetEqual(Produit.objects.visibles(), [self.visible])

    def test_produits_non_visibles_absents_des_listes(self):
        urls = [
            reverse("catalogue:accueil"),
            reverse("catalogue:liste"),
            reverse("catalogue:recherche") + "?q=produit",
        ]
        for url in urls:
            with self.subTest(url=url):
                reponse = self.client.get(url)
                self.assertEqual(reponse.status_code, 200)
                self.assertNotContains(reponse, "Brouillon caché")
                self.assertNotContains(reponse, "Produit archivé")

    def test_fiche_produit_non_visible_404(self):
        for produit in (self.non_publie, self.cat_inactive):
            with self.subTest(produit=produit.slug):
                self.assertEqual(self.client.get(produit.get_absolute_url()).status_code, 404)

    def test_categorie_inactive_404_et_absente_du_menu(self):
        self.assertEqual(self.client.get(self.inactive.get_absolute_url()).status_code, 404)
        reponse = self.client.get(reverse("catalogue:accueil"))
        self.assertContains(reponse, "Électronique")
        self.assertNotContains(reponse, "Archives")

    # --- Pages -----------------------------------------------------------------
    def test_accueil_vedette(self):
        reponse = self.client.get(reverse("catalogue:accueil"))
        self.assertEqual(list(reponse.context["produits_vedette"]), [self.visible])

    def test_fiche_produit(self):
        reponse = self.client.get(self.visible.get_absolute_url())
        self.assertContains(reponse, "Téléphone Horizon")
        self.assertContains(reponse, "145 000 FCFA")  # RG-13
        self.assertContains(reponse, "165 000 FCFA")  # ancien prix
        self.assertContains(reponse, "En stock")
        self.assertContains(reponse, "Grande batterie")

    def test_rupture_de_stock(self):  # RG-03
        self.visible.stock = 0
        self.visible.save()
        self.assertContains(self.client.get(self.visible.get_absolute_url()), "Rupture de stock")
        self.assertContains(self.client.get(reverse("catalogue:liste")), "Rupture de stock")

    def test_filtre_par_categorie(self):
        autre = Categorie.objects.create(nom="Mode", slug="mode")
        self.creer_produit(categorie=autre, nom="Chemise wax", slug="chemise", est_publie=True)
        reponse = self.client.get(autre.get_absolute_url())
        self.assertContains(reponse, "Chemise wax")
        self.assertNotContains(reponse, "Téléphone Horizon")

    def test_pagination_12_par_page(self):
        for i in range(13):
            self.creer_produit(nom=f"Article {i}", slug=f"article-{i}", est_publie=True)
        page1 = self.client.get(reverse("catalogue:liste"))
        self.assertEqual(len(page1.context["produits"]), 12)
        self.assertTrue(page1.context["is_paginated"])
        page2 = self.client.get(reverse("catalogue:liste") + "?page=2")
        self.assertEqual(len(page2.context["produits"]), 2)  # 14 visibles au total

    # --- Recherche -------------------------------------------------------------
    def test_recherche_nom_description_categorie(self):
        for q in ("horizon", "BATTERIE", "lectronique"):
            with self.subTest(q=q):
                reponse = self.client.get(reverse("catalogue:recherche"), {"q": q})
                self.assertEqual(list(reponse.context["produits"]), [self.visible])

    def test_recherche_vide_ou_sans_resultat(self):
        reponse = self.client.get(reverse("catalogue:recherche"))
        self.assertContains(reponse, "Saisissez un mot-clé")
        reponse = self.client.get(reverse("catalogue:recherche"), {"q": "introuvable"})
        self.assertContains(reponse, "Aucun produit ne correspond")

    # --- Image principale ------------------------------------------------------
    def test_image_principale_ou_premiere_ou_aucune(self):
        self.assertIsNone(self.visible.image_principale)
        premiere = ImageProduit.objects.create(produit=self.visible, image=image_test(), ordre=0)
        ImageProduit.objects.create(produit=self.visible, image=image_test(), ordre=1)
        self.assertEqual(self.visible.image_principale, premiere)
        principale = ImageProduit.objects.create(
            produit=self.visible, image=image_test(), ordre=2, est_principale=True
        )
        self.assertEqual(self.visible.image_principale, principale)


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
