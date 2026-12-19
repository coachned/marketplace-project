from .panier import Panier


def panier(request):
    """Nombre d'articles pour le compteur de l'en-tête."""
    return {"panier_nombre": Panier(request).nombre_articles}
