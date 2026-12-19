import re

from django import forms

from .models import Commande

CLASSES_CHAMP = (
    "w-full rounded-lg border border-stone-300 px-4 py-2.5 "
    "focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
)


class CommandeForm(forms.ModelForm):
    """Coordonnées et adresse de livraison (RG-05, docs/04-panier-commande.md §4)."""

    class Meta:
        model = Commande
        fields = ["nom_complet", "telephone", "email", "adresse", "ville", "note_client"]
        widgets = {
            "adresse": forms.Textarea(attrs={"rows": 3, "placeholder": "Quartier, rue, point de repère…"}),
            "note_client": forms.Textarea(attrs={"rows": 2, "placeholder": "Ex. : appeler avant de passer, livrer après 17 h…"}),
            "telephone": forms.TextInput(attrs={"type": "tel", "placeholder": "+237 6 99 99 99 99", "autocomplete": "tel"}),
            "nom_complet": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }
        labels = {"email": "E-mail (facultatif)", "note_client": "Instructions de livraison (facultatif)"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            champ.widget.attrs["class"] = CLASSES_CHAMP

    def clean_telephone(self):
        telephone = " ".join(self.cleaned_data["telephone"].split())
        if not re.fullmatch(r"\+?[\d ]+", telephone):
            raise forms.ValidationError("Utilisez uniquement des chiffres, des espaces et éventuellement + au début.")
        chiffres = re.sub(r"\D", "", telephone)
        if not 8 <= len(chiffres) <= 15:
            raise forms.ValidationError("Le numéro doit contenir entre 8 et 15 chiffres.")
        return telephone
