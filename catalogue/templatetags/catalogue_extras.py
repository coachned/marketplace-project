from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()

# Espace insécable : le montant et « FCFA » ne sont jamais coupés en fin de ligne
ESPACE = " "


@register.filter
def fcfa(valeur):
    """RG-13 : 145000 -> « 145 000 FCFA » (sans décimales, espace pour les milliers)."""
    if valeur in (None, ""):
        return ""
    try:
        montant = int(Decimal(valeur))
    except (InvalidOperation, TypeError, ValueError):
        return valeur
    return f"{montant:,}".replace(",", ESPACE) + f"{ESPACE}FCFA"
