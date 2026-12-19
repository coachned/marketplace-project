# Documentation — Marketplace Django

> Règle du projet : **on ne code rien qui n'est pas documenté d'abord.**
> Toute nouvelle fonctionnalité passe par une mise à jour de ces documents avant le code.

## Sommaire

| # | Document | Contenu |
|---|----------|---------|
| 01 | [Présentation du projet](01-presentation-projet.md) | Vision, acteurs, périmètre, parcours utilisateur, règles métier, stack technique |
| 02 | [Modèle conceptuel de données (MCD)](02-mcd.md) | Dictionnaire de données, entités, associations, cardinalités, schémas MCD / MLD, correspondance Django |
| 03 | [Pages du site (visiteur)](03-pages-visiteur.md) | Plan du site, URLs, gabarit commun, règles d'affichage, intégration de Tailwind |
| 04 | [Panier et commande](04-panier-commande.md) | Panier en session, interactions HTMX, formulaire de commande, confirmation, admin des commandes |

## Comment lire les schémas

Les schémas sont écrits en **Mermaid** (blocs ` ```mermaid `). Ils s'affichent :
- dans VS Code avec l'extension *Markdown Preview Mermaid Support* ;
- directement sur GitHub / GitLab.

## Historique

| Date | Version | Changement |
|------|---------|------------|
| 2026-12-08 | 0.1 | Première version : présentation du projet + MCD |
| 2026-12-08 | 0.2 | Choix du front : Tailwind CSS |
| 2026-12-08 | 0.3 | Back-office : admin Django standard, configuration simple |
| 2026-12-08 | 0.4 | Devise XAF sans décimales, TekSafi Pay (intégration reportée), frais de livraison fixes, pas de notifications, catégories sur un seul niveau |
| 2026-12-08 | 0.5 | Création du projet Django (`config`) et des applications `catalogue`, `panier`, `commandes`, `paiements`. Versions : Python 3.14, Django 6.1 |
| 2026-12-19 | 0.6 | Publication depuis l'admin : modèles `Categorie`, `Produit`, `ImageProduit` et leur admin. Contraintes `prix_barre > prix` et « une seule image principale » ajoutées au MCD (§3.4) |
| 2026-12-19 | 0.7 | Tailwind CSS intégré avec le CLI autonome (sans Node.js). Ajout de la doc 03 : pages du site côté visiteur |
| 2026-12-19 | 0.8 | Panier avec HTMX et formulaire de commande (doc 04). Frais de livraison modifiables dans l'admin : nouvelle entité PARAMETRES_BOUTIQUE. Contraintes de montants sur COMMANDE et LIGNE_COMMANDE |
