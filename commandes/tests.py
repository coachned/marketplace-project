"""Tests du formulaire de commande et de la confirmation (docs/04-panier-commande.md §4-5)."""

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogue.models import Categorie, Produit

from .forms import CommandeForm
from .models import Commande, LigneCommande, ParametresBoutique

DONNEES_CLIENT = {
    "nom_complet": "Awa Nguema",
    "telephone": "+237 6 99  12 34 56",
    "email": "",
    "adresse": "Quartier Bastos, rue 1.234, portail bleu",
    "ville": "Yaoundé",
    "note_client": "",
}


class BaseCommandeTest(TestCase):
    def setUp(self):
        self.categorie = Categorie.objects.create(nom="Maison", slug="maison")
        self.blender = Produit.objects.create(
            categorie=self.categorie, nom="Blender", slug="blender", prix=32000, stock=5, est_publie=True
        )
        self.marmite = Produit.objects.create(
            categorie=self.categorie, nom="Marmite", slug="marmite", prix=48000, stock=2, est_publie=True
        )
        parametres = ParametresBoutique.charger()
        parametres.frais_livraison = 1500
        parametres.save()

    def remplir_panier(self):
        self.client.post(reverse("panier:ajouter", args=[self.blender.pk]), {"quantite": 2})
        self.client.post(reverse("panier:ajouter", args=[self.marmite.pk]), {"quantite": 1})

    def commander(self, **modifs):
        return self.client.post(reverse("commandes:commander"), {**DONNEES_CLIENT, **modifs})


class FormulaireTest(TestCase):
    def test_champs_obligatoires(self):  # RG-05
        form = CommandeForm(data={})
        self.assertFalse(form.is_valid())
        for champ in ("nom_complet", "telephone", "adresse", "ville"):
            self.assertIn(champ, form.errors)
        for champ in ("email", "note_client"):
            self.assertNotIn(champ, form.errors)

    def test_telephone(self):
        for valeur, valide in [
            ("+237 699 12 34 56", True),
            ("699123456", True),
            ("06 99 12", False),  # trop court
            ("6991-23456", False),  # tiret interdit
            ("12345678901234567", False),  # trop long
        ]:
            with self.subTest(valeur=valeur):
                form = CommandeForm(data={**DONNEES_CLIENT, "telephone": valeur})
                self.assertEqual(form.is_valid(), valide, form.errors)

    def test_telephone_espaces_normalises(self):
        form = CommandeForm(data=DONNEES_CLIENT)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["telephone"], "+237 6 99 12 34 56")


class PassageCommandeTest(BaseCommandeTest):
    def test_panier_vide_redirige_vers_le_panier(self):
        self.assertRedirects(self.client.get(reverse("commandes:commander")), reverse("panier:detail"))

    def test_formulaire_affiche_le_recapitulatif(self):
        self.remplir_panier()
        reponse = self.client.get(reverse("commandes:commander"))
        self.assertContains(reponse, "Blender")
        self.assertContains(reponse, "113 500 FCFA")  # 2×32000 + 48000 + 1500
        self.assertContains(reponse, "à la livraison")

    def test_commande_creee(self):
        self.remplir_panier()
        reponse = self.commander()
        self.assertRedirects(reponse, reverse("commandes:confirmation"))

        commande = Commande.objects.get()
        self.assertEqual(commande.statut, Commande.Statut.EN_ATTENTE)
        self.assertEqual(commande.mode_paiement, Commande.ModePaiement.A_LA_LIVRAISON)
        self.assertEqual(commande.sous_total, 112000)
        self.assertEqual(commande.frais_livraison, 1500)  # RG-14
        self.assertEqual(commande.total, 113500)  # RG-08
        self.assertRegex(commande.reference, rf"^CMD-{timezone.localdate():%Y%m%d}-0001$")  # RG-06

        lignes = {ligne.nom_produit: ligne for ligne in commande.lignes.all()}
        self.assertEqual(lignes["Blender"].prix_unitaire, 32000)
        self.assertEqual(lignes["Blender"].quantite, 2)
        self.assertEqual(lignes["Blender"].sous_total, 64000)

        self.assertEqual(self.client.session["panier"], {})  # panier vidé
        self.blender.refresh_from_db()
        self.assertEqual(self.blender.stock, 5)  # RG-11 : stock non diminué ici

    def test_prix_copies(self):  # RG-07
        self.remplir_panier()
        self.commander()
        self.blender.prix = 99000
        self.blender.nom = "Blender renommé"
        self.blender.save()
        ligne = LigneCommande.objects.get(produit=self.blender)
        self.assertEqual((ligne.nom_produit, ligne.prix_unitaire), ("Blender", 32000))

    def test_frais_copies(self):  # RG-14
        self.remplir_panier()
        self.commander()
        parametres = ParametresBoutique.charger()
        parametres.frais_livraison = 5000
        parametres.save()
        self.assertEqual(Commande.objects.get().frais_livraison, 1500)

    def test_references_successives(self):
        for _ in range(2):
            self.remplir_panier()
            self.commander()
        references = sorted(Commande.objects.values_list("reference", flat=True))
        self.assertTrue(references[0].endswith("-0001"))
        self.assertTrue(references[1].endswith("-0002"))

    def test_stock_reverifie_a_l_envoi(self):  # RG-04
        self.remplir_panier()
        Produit.objects.filter(pk=self.marmite.pk).update(stock=0)
        reponse = self.commander()
        self.assertRedirects(reponse, reverse("panier:detail"), fetch_redirect_response=False)
        self.assertEqual(Commande.objects.count(), 0)

    def test_stock_baisse_entre_affichage_et_envoi(self):
        """Le service refuse même si le panier a été lu avant la baisse du stock."""
        from panier.panier import ContenuPanier, LignePanier

        from .services import StockInsuffisant, creer_commande

        contenu = ContenuPanier([LignePanier(self.marmite, 2)], 1500)
        Produit.objects.filter(pk=self.marmite.pk).update(stock=1)
        form = CommandeForm(data=DONNEES_CLIENT)
        self.assertTrue(form.is_valid())
        with self.assertRaises(StockInsuffisant):
            creer_commande(form, contenu)
        self.assertEqual(Commande.objects.count(), 0)

    def test_erreurs_reaffichees(self):
        self.remplir_panier()
        reponse = self.commander(telephone="abc", ville="")
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Utilisez uniquement des chiffres")
        self.assertEqual(Commande.objects.count(), 0)


class ConfirmationTest(BaseCommandeTest):
    def test_confirmation_affiche_la_reference(self):
        self.remplir_panier()
        self.commander()
        reponse = self.client.get(reverse("commandes:confirmation"))
        commande = Commande.objects.get()
        self.assertContains(reponse, commande.reference)
        self.assertContains(reponse, "Bastos")

    def test_confirmation_invisible_pour_une_autre_session(self):
        self.remplir_panier()
        self.commander()
        self.client.logout()  # nouvelle session
        self.assertRedirects(self.client.get(reverse("commandes:confirmation")), reverse("catalogue:accueil"))


class ModelesTest(BaseCommandeTest):
    def test_parametres_une_seule_ligne(self):
        ParametresBoutique(frais_livraison=10).save()
        self.assertEqual(ParametresBoutique.objects.count(), 1)
        self.assertEqual(ParametresBoutique.charger().frais_livraison, 10)

    def test_total_incoherent_refuse_en_base(self):
        with self.assertRaises(IntegrityError):
            Commande.objects.create(
                nom_complet="X", telephone="699123456", adresse="A", ville="V",
                sous_total=1000, frais_livraison=500, total=999,
            )


class AdminCommandesTest(BaseCommandeTest):
    def setUp(self):
        super().setUp()
        admin = get_user_model().objects.create_superuser("admin", "", "motdepasse")
        self.remplir_panier()
        self.commander()
        self.client.force_login(admin)

    def test_liste_et_fiche_commande_en_lecture_seule(self):
        commande = Commande.objects.get()
        self.assertContains(self.client.get(reverse("admin:commandes_commande_changelist")), commande.reference)
        fiche = self.client.get(reverse("admin:commandes_commande_change", args=[commande.pk]))
        self.assertContains(fiche, "Blender")
        self.assertNotContains(fiche, 'name="_save"')  # pas de bouton Enregistrer

    def test_parametres_modifiables(self):
        liste = self.client.get(reverse("admin:commandes_parametresboutique_changelist"))
        self.assertRedirects(liste, reverse("admin:commandes_parametresboutique_change", args=[1]))
        self.client.post(
            reverse("admin:commandes_parametresboutique_change", args=[1]), {"frais_livraison": "2500"}
        )
        self.assertEqual(ParametresBoutique.charger().frais_livraison, 2500)
