"""Pages et actions du panier (docs/04-panier-commande.md §1 et §3).

Avec HTMX (en-tête HX-Request), les actions renvoient un fragment HTML.
Sans JavaScript, elles redirigent et le message passe par le framework messages.
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalogue.models import Produit

from .panier import Panier


def est_htmx(request):
    return request.headers.get("HX-Request") == "true"


def lire_quantite(request, defaut=1):
    try:
        return int(request.POST.get("quantite", defaut))
    except (TypeError, ValueError):
        return defaut


def detail(request):
    panier = Panier(request)
    return render(request, "panier/detail.html", {"contenu": panier.contenu()})


@require_POST
def ajouter(request, produit_id):
    produit = get_object_or_404(Produit.objects.visibles(), pk=produit_id)  # RG-01
    panier = Panier(request)
    if not produit.en_stock:  # RG-03
        message, succes = "Ce produit est en rupture de stock.", False
    else:
        message, succes = panier.ajouter(produit, lire_quantite(request)), True

    if est_htmx(request):
        return render(
            request,
            "panier/_retour_ajout.html",
            {"message": message, "succes": succes, "panier_nombre": panier.nombre_articles},
        )
    (messages.success if succes else messages.error)(request, message)
    return redirect(produit)


def reponse_panier(request, panier, message=None):
    """Après modification : fragment du panier (HTMX) ou redirection vers la page panier."""
    if est_htmx(request):
        contenu = panier.contenu()
        return render(
            request,
            "panier/_contenu.html",
            {"contenu": contenu, "message": message, "panier_nombre": panier.nombre_articles, "oob": True},
        )
    if message:
        messages.info(request, message)
    return redirect("panier:detail")


@require_POST
def modifier(request, produit_id):
    panier = Panier(request)
    produit = Produit.objects.visibles().filter(pk=produit_id).first()
    if produit is None:
        panier.retirer(produit_id)
        return reponse_panier(request, panier, "Ce produit n'est plus disponible.")
    message = panier.modifier(produit, lire_quantite(request, defaut=panier.quantite(produit_id)))
    return reponse_panier(request, panier, message)


@require_POST
def retirer(request, produit_id):
    panier = Panier(request)
    panier.retirer(produit_id)
    return reponse_panier(request, panier)
