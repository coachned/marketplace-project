# 03 — Pages du site (côté visiteur)

Ce document précise les pages publiques décrites dans la section 3.2 de [01-presentation-projet.md](01-presentation-projet.md). Le panier et la commande sont décrits dans [04-panier-commande.md](04-panier-commande.md).

## 1. Plan du site

| Page | URL | Nom de route | Contenu |
|------|-----|--------------|---------|
| Accueil | `/` | `catalogue:accueil` | Produits en vedette (8 au maximum), puis les 8 produits les plus récents |
| Catalogue | `/catalogue/` | `catalogue:liste` | Tous les produits visibles, 12 par page, du plus récent au plus ancien |
| Catalogue d'une catégorie | `/catalogue/<slug-categorie>/` | `catalogue:categorie` | Même liste, limitée à une catégorie active |
| Recherche | `/recherche/?q=<mot-clé>` | `catalogue:recherche` | Produits visibles dont le **nom**, la **description** ou le **nom de la catégorie** contient le mot-clé, 12 par page |
| Fiche produit | `/produit/<slug-produit>/` | `catalogue:produit` | Galerie d'images, nom, catégorie, prix, ancien prix barré, disponibilité, description, bouton « Ajouter au panier » |

```mermaid
flowchart LR
    A[Accueil /] --> B[Catalogue /catalogue/]
    A --> D[Fiche produit /produit/slug/]
    B --> C[Catégorie /catalogue/slug/]
    B --> D
    C --> D
    H[En-tête : recherche] --> R[Recherche /recherche/?q=]
    R --> D
```

## 2. Gabarit commun

Toutes les pages partagent le gabarit `templates/base.html` :

- **En-tête** : nom de la boutique (lien vers l'accueil), champ de recherche, menu des catégories actives.
- **Contenu** de la page.
- **Pied de page** : nom de la boutique et rappel des modes de paiement.
- Mise en page **adaptée au mobile** (Tailwind CSS).
- **Lien vers le panier** dans l'en-tête, avec un **compteur** du nombre d'articles, mis à jour sans rechargement (HTMX).

## 3. Règles d'affichage

| Règle | Application |
|-------|-------------|
| **RG-01** — visibilité | Un produit n'apparaît (accueil, catalogue, recherche) que s'il est **publié** et que sa **catégorie est active**. Sinon, sa fiche renvoie une **page 404**. Une catégorie inactive renvoie aussi une 404. Règle centralisée dans `Produit.objects.visibles()`. |
| **RG-03** — rupture | Un produit avec un stock à 0 reste affiché avec la mention « Rupture de stock » ; le bouton « Ajouter au panier » est désactivé. |
| **RG-13** — prix | Les montants s'affichent sans décimales avec un espace pour les milliers : `145 000 FCFA` (filtre de template `fcfa`). |
| Ancien prix | Si `prix_barre` est renseigné, il s'affiche barré à côté du prix. |
| Image | On affiche l'image marquée **principale** ; à défaut, la première image (par ordre) ; à défaut, un visuel neutre. |
| Recherche vide | Si aucun mot-clé n'est saisi ou si rien ne correspond, un message l'indique et propose de revenir au catalogue. |

## 4. Bouton « Ajouter au panier »

Sur la fiche produit, un champ **quantité** et le bouton **« Ajouter au panier »** ajoutent le produit **sans rechargement** (HTMX). Voir [04-panier-commande.md](04-panier-commande.md).

Si le produit est en rupture (RG-03), le bouton reste **désactivé** avec la mention « Produit momentanément indisponible ».

## 5. Limites connues (V1)

- **Recherche et accents** : sur SQLite, la recherche n'ignore la casse que pour les lettres non accentuées. Taper « électronique » ne trouve donc pas « Électronique ». Le problème disparaîtra avec la recherche de PostgreSQL ; il est accepté en attendant.
- Pas de tri au choix du visiteur (prix, popularité) ni de filtre par prix.

## 6. Intégration de Tailwind CSS

- Compilateur : **CLI autonome** de Tailwind (un exécutable, sans Node.js), placé dans `bin/` et **non versionné**.
- Fichier source : `static/src/site.css`.
- Fichier compilé : `static/css/site.css`, **versionné**, pour que la production n'ait pas besoin du CLI.
- Commandes : voir le [README](../README.md).
