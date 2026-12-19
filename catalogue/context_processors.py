from .models import Categorie


def categories_menu(request):
    """Catégories actives, pour le menu de l'en-tête (docs/03-pages-visiteur.md §2)."""
    return {"categories_menu": Categorie.objects.filter(est_active=True)}
