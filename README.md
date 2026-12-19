# Marketplace Django

Plateforme e-commerce : catalogue, recherche, commande sans compte, paiement Mobile Money (TekSafi Pay) ou à la livraison.

La documentation du projet se trouve dans [docs/](docs/README.md).

## Structure

```
config/       Réglages et routes du projet (settings.py, urls.py)
catalogue/    Catégories, produits, images, catalogue, recherche
panier/       Panier en session (pas de modèle en base)
commandes/    Formulaire de commande, commandes, lignes de commande
paiements/    Paiements, intégration TekSafi Pay
templates/    Templates communs (base, mise en page)
static/       Fichiers statiques communs (CSS Tailwind compilé, JS, images)
media/        Fichiers envoyés (créé au premier envoi, non versionné)
docs/         Documentation
```

## Installation (Windows)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

- Site : http://127.0.0.1:8000/ (accueil, `/catalogue/`, `/recherche/?q=…`, `/produit/<slug>/`, `/panier/`, `/commande/`)
- Admin : http://127.0.0.1:8000/admin/

## Tailwind CSS

Le CSS est compilé par le **CLI autonome** de Tailwind (sans Node.js). Le fichier compilé `static/css/site.css` est versionné : il n'est nécessaire de recompiler que si on modifie les templates.

**Installation du CLI** (une fois, dans `bin/`, dossier non versionné) :

```powershell
mkdir bin
curl.exe -L -o bin\tailwindcss.exe https://github.com/tailwindlabs/tailwindcss/releases/latest/download/tailwindcss-windows-x64.exe
```

**Pendant le développement** (recompile à chaque modification d'un template, à laisser tourner dans un second terminal) :

```powershell
bin\tailwindcss.exe -i static\src\site.css -o static\css\site.css --watch
```

**Avant un commit** (version minifiée) :

```powershell
bin\tailwindcss.exe -i static\src\site.css -o static\css\site.css --minify
```

## Données de démonstration

```powershell
python manage.py charger_demo           # crée 4 catégories et 12 produits avec images
python manage.py charger_demo --reset   # supprime puis recrée les données de démo
```

Les images sont générées en local (Pillow). La commande peut être relancée sans créer de doublons. À utiliser en développement uniquement.

## Réglages métier

Dans [config/settings.py](config/settings.py), en fin de fichier :

| Réglage | Valeur | Rôle |
|---------|--------|------|
| `DEVISE` | `'XAF'` | Devise unique (franc CFA, sans décimales) |
| `MOBILE_MONEY_ACTIF` | `False` | Active l'option Mobile Money quand TekSafi Pay sera intégré |

Les **frais de livraison** se règlent dans l'admin : **Commandes → Paramètres de la boutique**.
