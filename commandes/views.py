"""Formulaire de commande et confirmation (docs/04-panier-commande.md §4)."""

from django.contrib import messages
from django.shortcuts import redirect, render

from panier.panier import Panier

from .forms import CommandeForm
from .models import Commande
from .services import StockInsuffisant, creer_commande

CLE_DERNIERE_COMMANDE = "derniere_commande"


def commander(request):
    panier = Panier(request)
    contenu = panier.contenu()
    if contenu.est_vide:
        messages.info(request, "Votre panier est vide.")
        return redirect("panier:detail")
    for avertissement in contenu.avertissements:
        messages.warning(request, avertissement)
    if request.method == "POST" and contenu.avertissements:
        # Le panier a changé depuis l'affichage du formulaire (produit retiré ou
        # quantité réduite) : on ne commande pas à l'insu du visiteur.
        messages.error(request, "Votre panier a été modifié. Vérifiez-le avant de valider la commande.")
        return redirect("panier:detail")

    form = CommandeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            commande = creer_commande(form, contenu)
        except StockInsuffisant as erreur:
            messages.error(
                request,
                f"Stock insuffisant pour : {erreur}. Vérifiez votre panier avant de commander.",
            )
            return redirect("panier:detail")
        panier.vider()
        request.session[CLE_DERNIERE_COMMANDE] = commande.reference
        return redirect("commandes:confirmation")

    return render(request, "commandes/commander.html", {"form": form, "contenu": contenu})


def confirmation(request):
    """Visible uniquement dans la session qui a passé la commande."""
    reference = request.session.get(CLE_DERNIERE_COMMANDE)
    commande = (
        Commande.objects.prefetch_related("lignes").filter(reference=reference).first() if reference else None
    )
    if commande is None:
        return redirect("catalogue:accueil")
    return render(request, "commandes/confirmation.html", {"commande": commande})
