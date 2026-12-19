"""Tests du panier en session et des réponses HTMX (docs/04-panier-commande.md §2-3)."""

from django.test import TestCase
from django.urls import reverse

from catalogue.models import Categorie, Produit
from commandes.models import ParametresBoutique

HTMX = {"HTTP_HX_REQUEST": "true"}


class BasePanierTest(TestCase):
    def setUp(self):
        self.categorie = Categorie.objects.create(nom="Électronique", slug="electronique")
        self.telephone = Produit.objects.create(
            categorie=self.categorie, nom="Téléphone", slug="telephone", prix=50000, stock=3, est_publie=True
        )
        self.casque = Produit.objects.create(
            categorie=self.categorie, nom="Casque", slug="casque", prix=10000, stock=10, est_publie=True
        )

    def ajouter(self, produit, quantite=1, **extra):
        return self.client.post(reverse("panier:ajouter", args=[produit.pk]), {"quantite": quantite}, **extra)

    def session_panier(self):
        return self.client.session.get("panier", {})


class AjoutPanierTest(BasePanierTest):
    def test_ajout_htmx_renvoie_message_et_compteur_oob(self):
        reponse = self.ajouter(self.telephone, 2, **HTMX)
        self.assertEqual(reponse.status_code, 200)
        self.assertTemplateUsed(reponse, "panier/_retour_ajout.html")
        self.assertContains(reponse, "a été ajouté à votre panier")
        self.assertContains(reponse, 'id="compteur-panier"')
        self.assertContains(reponse, 'hx-swap-oob="true"')
        self.assertEqual(self.session_panier(), {str(self.telephone.pk): 2})

    def test_ajout_sans_javascript_redirige_vers_la_fiche(self):
        reponse = self.ajouter(self.telephone)
        self.assertRedirects(reponse, self.telephone.get_absolute_url())

    def test_ajouts_successifs_cumules(self):
        self.ajouter(self.casque, 2)
        self.ajouter(self.casque, 3)
        self.assertEqual(self.session_panier(), {str(self.casque.pk): 5})

    def test_quantite_plafonnee_au_stock(self):  # RG-04
        reponse = self.ajouter(self.telephone, 10, **HTMX)
        self.assertContains(reponse, "Stock limité")
        self.assertEqual(self.session_panier()[str(self.telephone.pk)], 3)

    def test_quantite_invalide_vaut_1(self):
        self.ajouter(self.casque, "abc")
        self.assertEqual(self.session_panier()[str(self.casque.pk)], 1)

    def test_produit_en_rupture_refuse(self):  # RG-03
        self.telephone.stock = 0
        self.telephone.save()
        reponse = self.ajouter(self.telephone, **HTMX)
        self.assertContains(reponse, "rupture de stock")
        self.assertEqual(self.session_panier(), {})

    def test_produit_non_visible_404(self):  # RG-01
        self.telephone.est_publie = False
        self.telephone.save()
        self.assertEqual(self.ajouter(self.telephone).status_code, 404)

    def test_get_refuse(self):
        self.assertEqual(self.client.get(reverse("panier:ajouter", args=[self.casque.pk])).status_code, 405)

    def test_compteur_dans_l_en_tete(self):
        self.ajouter(self.casque, 4)
        reponse = self.client.get(reverse("catalogue:accueil"))
        self.assertEqual(reponse.context["panier_nombre"], 4)


class PagePanierTest(BasePanierTest):
    def test_panier_vide(self):
        reponse = self.client.get(reverse("panier:detail"))
        self.assertContains(reponse, "Votre panier est vide")
        self.assertNotContains(reponse, reverse("commandes:commander"))

    def test_totaux_avec_frais_de_l_admin(self):  # RG-08, RG-14
        parametres = ParametresBoutique.charger()
        parametres.frais_livraison = 2000
        parametres.save()
        self.ajouter(self.telephone, 2)
        self.ajouter(self.casque, 1)
        contenu = self.client.get(reverse("panier:detail")).context["contenu"]
        self.assertEqual(contenu.sous_total, 110000)
        self.assertEqual(contenu.frais_livraison, 2000)
        self.assertEqual(contenu.total, 112000)
        self.assertEqual(contenu.nombre_articles, 3)

    def test_modifier_htmx(self):
        self.ajouter(self.casque, 1)
        reponse = self.client.post(reverse("panier:modifier", args=[self.casque.pk]), {"quantite": 4}, **HTMX)
        self.assertTemplateUsed(reponse, "panier/_contenu.html")
        self.assertContains(reponse, 'id="contenu-panier"')
        self.assertContains(reponse, 'hx-swap-oob="true"')
        self.assertEqual(self.session_panier()[str(self.casque.pk)], 4)

    def test_modifier_plafonne_et_zero_retire(self):
        self.ajouter(self.telephone, 1)
        self.client.post(reverse("panier:modifier", args=[self.telephone.pk]), {"quantite": 99})
        self.assertEqual(self.session_panier()[str(self.telephone.pk)], 3)
        self.client.post(reverse("panier:modifier", args=[self.telephone.pk]), {"quantite": 0})
        self.assertEqual(self.session_panier(), {})

    def test_retirer(self):
        self.ajouter(self.casque)
        self.ajouter(self.telephone)
        reponse = self.client.post(reverse("panier:retirer", args=[self.casque.pk]))
        self.assertRedirects(reponse, reverse("panier:detail"))
        self.assertEqual(list(self.session_panier()), [str(self.telephone.pk)])

    def test_nettoyage_produit_devenu_indisponible(self):
        self.ajouter(self.telephone, 3)
        self.ajouter(self.casque, 1)
        self.telephone.stock = 1
        self.telephone.save()
        self.casque.est_publie = False
        self.casque.save()
        reponse = self.client.get(reverse("panier:detail"))
        self.assertContains(reponse, "n&#x27;est plus disponible")
        self.assertContains(reponse, "ramenée à 1")
        self.assertEqual(self.session_panier(), {str(self.telephone.pk): 1})
