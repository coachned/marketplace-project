# 04 — Panier et formulaire de commande

Ce document précise le panier et la commande décrits dans la section 3.2 de [01-presentation-projet.md](01-presentation-projet.md). Le **paiement** (choix du mode, TekSafi Pay) et le **suivi des commandes** (statuts, baisse du stock, RG-11) seront traités dans des points à part.

## 1. Pages et actions

| Page / action | URL | Méthode | Nom de route | Rôle |
|---------------|-----|---------|--------------|------|
| Panier | `/panier/` | GET | `panier:detail` | Liste des articles, quantités, totaux, bouton « Commander » |
| Ajouter | `/panier/ajouter/<id_produit>/` | POST | `panier:ajouter` | Ajoute une quantité d'un produit |
| Modifier | `/panier/modifier/<id_produit>/` | POST | `panier:modifier` | Remplace la quantité d'un produit |
| Retirer | `/panier/retirer/<id_produit>/` | POST | `panier:retirer` | Retire un produit du panier |
| Formulaire de commande | `/commande/` | GET / POST | `commandes:commander` | Coordonnées et adresse de livraison, récapitulatif |
| Confirmation | `/commande/confirmation/` | GET | `commandes:confirmation` | Référence de la commande et récapitulatif |

Les actions qui modifient le panier sont toujours en **POST** (avec jeton CSRF).

## 2. Le panier en session

- Le panier est stocké dans la session Django (RG-12) : `request.session["panier"] = {"<id_produit>": <quantité>}`.
- **Aucun prix n'est stocké** dans la session : les prix sont relus en base à chaque affichage. Ils sont **copiés** seulement au moment de la commande (RG-07).
- Une classe `Panier` (application `panier`) centralise la lecture, l'ajout, la modification, le retrait et les calculs.

### Règles du panier

| Règle | Application |
|-------|-------------|
| RG-01 | Seul un produit **visible** (publié, catégorie active) peut être ajouté. |
| RG-03 | Un produit **en rupture** ne peut pas être ajouté. |
| RG-04 | La quantité est **plafonnée au stock disponible**. Si le visiteur demande plus, la quantité est ramenée au stock et un message l'indique. |
| Quantité | Entier ≥ 1. Une quantité à 0 dans « Modifier » retire le produit. |
| Nettoyage | À chaque affichage, un produit devenu invisible ou en rupture est **retiré** du panier, et une quantité supérieure au nouveau stock est **réduite**. Le visiteur est prévenu par un message. |
| Totaux | Sous-total ligne = prix × quantité ; sous-total = somme des lignes ; frais de livraison = valeur de PARAMETRES_BOUTIQUE (RG-14) ; total = sous-total + frais (RG-08). |
| Panier vide | Pas de frais de livraison affichés ; message et lien vers le catalogue ; pas d'accès au formulaire de commande. |

## 3. Interactions HTMX

HTMX est chargé depuis `static/js/htmx.min.js`. Le jeton CSRF est envoyé dans chaque requête HTMX grâce à `hx-headers` placé sur `<body>`.

| Action | Déclencheur | Réponse du serveur | Ce qui change à l'écran |
|--------|-------------|--------------------|-------------------------|
| Ajouter | Formulaire de la fiche produit | Message de confirmation + compteur (mise à jour *out-of-band*) | Message sous le bouton, compteur de l'en-tête |
| Modifier la quantité | Champ quantité de la page panier | Bloc du panier complet + compteur | Lignes, totaux, compteur |
| Retirer | Bouton « Retirer » de la page panier | Bloc du panier complet + compteur | Lignes, totaux, compteur |

**Sans JavaScript**, les mêmes formulaires fonctionnent : le serveur répond par une redirection (fiche produit ou page panier) et le message s'affiche après rechargement.

```mermaid
sequenceDiagram
    actor V as Visiteur
    participant P as Fiche produit (HTMX)
    participant S as Django
    participant SE as Session

    V->>P: Choisit la quantité, clique « Ajouter au panier »
    P->>S: POST /panier/ajouter/12/ (HX-Request, CSRF)
    S->>S: Vérifie RG-01, RG-03, RG-04
    S->>SE: panier["12"] = quantité
    S-->>P: Fragment HTML : message + compteur (oob)
    P-->>V: « Ajouté au panier » et compteur mis à jour, sans rechargement
```

## 4. Formulaire de commande

### Champs (RG-05)

| Champ | Obligatoire | Contrôle |
|-------|-------------|----------|
| Nom complet | Oui | 150 caractères max. |
| Téléphone | Oui | Chiffres, espaces et `+` ; entre 8 et 15 chiffres |
| E-mail | Non | Format e-mail |
| Adresse de livraison | Oui | Texte libre (quartier, rue, repère…) |
| Ville | Oui | 100 caractères max. |
| Instructions de livraison | Non | Texte libre |

### Mode de paiement
Tant que `MOBILE_MONEY_ACTIF = False`, **aucun choix n'est proposé** : la commande est enregistrée avec `mode_paiement = A_LA_LIVRAISON`, et le récapitulatif l'indique (« Paiement à la livraison »). Le choix du mode arrivera avec l'étape paiement.

### Traitement à l'envoi
1. Le panier ne doit pas être vide.
2. Le formulaire est validé ; en cas d'erreur, il est réaffiché avec les messages.
3. Si le panier a **changé depuis l'affichage du formulaire** (produit devenu indisponible, quantité réduite), la commande n'est pas créée : le visiteur est renvoyé au panier avec un message, pour qu'il ne commande pas à son insu un panier différent.
4. Le **stock est revérifié** (RG-04). Si un produit n'est plus disponible en quantité suffisante, la commande n'est pas créée : le visiteur est renvoyé au panier avec un message.
5. Dans **une seule transaction** :
   - création de la COMMANDE au statut `EN_ATTENTE`, avec les frais de livraison **copiés** depuis PARAMETRES_BOUTIQUE (RG-14) ;
   - création d'une LIGNE_COMMANDE par article, avec **nom et prix copiés** (RG-07) ;
   - calcul du sous-total et du total (RG-08) ;
   - attribution de la **référence** `CMD-AAAAMMJJ-NNNN` (RG-06), le numéro repartant à 0001 chaque jour.
6. Le panier est **vidé**.
7. La référence est gardée en session, puis le visiteur est redirigé vers la page de confirmation.

Le **stock n'est pas diminué** à cette étape : il le sera à la confirmation de la commande (RG-11), dans un point ultérieur.

### Page de confirmation
- Affiche la **référence** à conserver, le récapitulatif (articles, frais, total), l'adresse de livraison et le mode de paiement.
- Elle n'est visible que **dans la session qui a passé la commande** (la référence est lue dans la session, pas dans l'URL) : impossible de consulter la commande d'un autre en devinant une référence.

```mermaid
flowchart TD
    A[Page panier] -->|Commander| B[Formulaire /commande/]
    B -->|Erreurs| B
    B -->|Valide| C{Stock suffisant ?}
    C -->|Non| A
    C -->|Oui| D[Transaction : COMMANDE EN_ATTENTE + LIGNES + référence]
    D --> E[Panier vidé]
    E --> F[Confirmation : référence à conserver]
```

## 5. Admin

- **Paramètres de la boutique** : une seule fiche, pour modifier les frais de livraison. Pas d'ajout ni de suppression.
- **Commandes** : liste (référence, client, téléphone, ville, total, statut, date), filtres (statut, date), recherche (référence, nom, téléphone). Fiche en **lecture seule** avec les lignes de commande en *inline*.
  - Le **changement de statut** n'est pas encore ouvert : il doit s'accompagner de la baisse du stock (RG-11) et sera traité avec le suivi des commandes.
