# 01 — Présentation du projet

## 1. Idée générale

Le projet est une **marketplace (plateforme e-commerce)** développée avec **Django**.

- L'**administrateur** publie et gère les articles (produits) du catalogue.
- Les **visiteurs** consultent le catalogue et les fiches produit, font des recherches, puis **passent commande sans créer de compte**.
- Pour commander, le visiteur remplit un **formulaire** (coordonnées et adresse de livraison) puis choisit son mode de paiement :
  - **Mobile Money**, via l'agrégateur **TekSafi Pay** (paiement en ligne immédiat) ;
  - **Paiement à la livraison** (le client paie quand il reçoit sa commande).
- Tous les montants sont en **francs CFA (XAF)**.

## 2. Acteurs

| Acteur | Description | Authentification |
|--------|-------------|------------------|
| **Administrateur** | Gère les catégories, les produits, les images, les stocks, et suit les commandes et paiements. | Oui : compte Django (`is_staff`) via l'interface d'administration |
| **Visiteur / Client** | Parcourt le catalogue, cherche des produits, remplit son panier et passe commande. | **Non** : aucun compte. Il est identifié par les informations du formulaire de commande. |
| **TekSafi Pay** *(agrégateur de paiement, système externe)* | Reçoit la demande de paiement, la transmet à l'opérateur Mobile Money du client et renvoie le résultat (succès / échec). | Clé API / webhook |

## 3. Périmètre fonctionnel (V1)

### 3.1 Côté administrateur
- Créer, modifier, publier ou dépublier des **catégories**.
- Créer, modifier, publier ou dépublier des **produits** (nom, description, prix, stock, catégorie).
- Ajouter plusieurs **images** par produit et choisir l'image principale.
- Consulter la **liste des commandes**, filtrer par statut et changer le statut (confirmée, expédiée, livrée…).
- Consulter les **paiements** associés à chaque commande.
- Modifier les **frais de livraison** dans « Paramètres de la boutique » (RG-14).
- Outil : l'**admin Django standard** (`/admin/`), sans thème ni page sur mesure pour l'instant. On se limite à la configuration de base des `ModelAdmin` :
  - `list_display`, `list_filter`, `search_fields` pour les listes ;
  - `prepopulated_fields` pour générer les slugs ;
  - des **inlines** : images dans la fiche produit, lignes de commande et paiements dans la fiche commande ;
  - `list_editable` pour modifier le stock et la publication directement dans la liste.

### 3.2 Côté visiteur
- **Page d'accueil** : produits récents ou mis en avant.
- **Catalogue** : liste paginée des produits publiés, avec filtre par catégorie.
- **Recherche** : par mot-clé (nom, description, catégorie).
- **Fiche produit** : images, description, prix, disponibilité, bouton « Ajouter au panier ».
- **Panier** : ajouter, modifier la quantité, retirer un produit, **sans rechargement de page** (HTMX). Le panier est stocké **en session**, pas en base.
- **Commande (checkout)** : formulaire de coordonnées, choix du mode de paiement, récapitulatif avec les frais de livraison fixes.
- **Paiement** : Mobile Money via TekSafi Pay, ou confirmation directe pour le paiement à la livraison.
  - L'**intégration de TekSafi Pay est reportée** à une phase ultérieure. D'ici là, les modèles et l'interface sont prêts, mais l'option Mobile Money reste **désactivée** (réglage `MOBILE_MONEY_ACTIF = False`) : seul le paiement à la livraison est proposé.
- **Page de confirmation** : numéro de commande (référence) à conserver.

### 3.3 Hors périmètre V1 (évolutions possibles)
- Comptes clients, historique des commandes, favoris.
- Vendeurs multiples (marketplace multi-vendeurs).
- Avis et notes produits.
- Codes promo.
- Suivi de commande en ligne avec la référence et le téléphone.
- Back-office sur mesure (tableau de bord, statistiques, thème de l'admin).
- **Notifications** : e-mail ou SMS de confirmation au client, alerte à l'admin pour chaque nouvelle commande. L'e-mail du client est quand même collecté (facultatif) pour les activer plus tard.
- **Sous-catégories** : la V1 n'a qu'un seul niveau de catégories.
- Frais de livraison variables (par ville ou par zone).

## 4. Parcours utilisateur

### 4.1 Parcours d'achat du visiteur

```mermaid
flowchart TD
    A[Accueil] --> B[Catalogue / Recherche]
    B --> C[Fiche produit]
    C -->|Ajouter au panier| D[Panier en session]
    D -->|Continuer mes achats| B
    D -->|Commander| E[Formulaire de commande<br/>nom, téléphone, adresse...]
    E --> F{Mode de paiement ?}
    F -->|Mobile Money| G[Saisie du numéro Mobile Money]
    G --> H[Requête à TekSafi Pay]
    H --> I{Paiement réussi ?}
    I -->|Oui| J[Commande PAYÉE<br/>Page de confirmation]
    I -->|Non| K[Paiement ÉCHOUÉ<br/>Réessayer ou changer de mode]
    K --> F
    F -->|Paiement à la livraison| L[Commande EN ATTENTE<br/>Page de confirmation]
    J --> M[Traitement par l'admin]
    L --> M
```

### 4.2 Cycle de vie d'une commande

```mermaid
stateDiagram-v2
    [*] --> EN_ATTENTE : commande créée
    EN_ATTENTE --> PAYEE : paiement Mobile Money réussi
    EN_ATTENTE --> CONFIRMEE : admin confirme (paiement à la livraison)
    PAYEE --> CONFIRMEE : admin valide
    CONFIRMEE --> EXPEDIEE : colis remis au livreur
    EXPEDIEE --> LIVREE : client livré (et paiement encaissé si à la livraison)
    EN_ATTENTE --> ANNULEE
    CONFIRMEE --> ANNULEE
    LIVREE --> [*]
    ANNULEE --> [*]
```

### 4.3 Séquence du paiement Mobile Money (TekSafi Pay)

> Schéma de principe. Les échanges exacts (endpoints, champs, signature des webhooks) seront précisés avec la documentation de TekSafi Pay au moment de l'intégration.

```mermaid
sequenceDiagram
    actor V as Visiteur
    participant S as Site Django
    participant DB as Base de données
    participant TP as TekSafi Pay
    participant OP as Opérateur Mobile Money

    V->>S: Valide le formulaire (mode = Mobile Money)
    S->>DB: Crée COMMANDE (EN_ATTENTE) + LIGNES
    S->>DB: Crée PAIEMENT (EN_ATTENTE)
    S->>TP: Demande de paiement (montant XAF, numéro, référence)
    TP->>OP: Transmet la demande
    OP-->>V: Demande de validation sur le téléphone (code PIN)
    V->>OP: Valide le paiement
    OP-->>TP: Résultat
    TP->>S: Webhook (résultat + id de transaction)
    S->>DB: PAIEMENT → REUSSI, COMMANDE → PAYEE
    S-->>V: Page de confirmation
```

## 5. Règles métier

| Code | Règle |
|------|-------|
| RG-01 | Seuls les produits **publiés** et appartenant à une catégorie **active** apparaissent dans le catalogue et la recherche. |
| RG-02 | Un produit appartient à **une seule** catégorie. |
| RG-03 | Un produit avec un stock à 0 reste visible mais porte la mention « Rupture de stock » et ne peut pas être ajouté au panier. |
| RG-04 | Le visiteur ne peut pas commander plus que le stock disponible. |
| RG-05 | Aucun compte n'est demandé. Champs obligatoires du formulaire : **nom complet, téléphone, adresse, ville**. L'e-mail est facultatif. |
| RG-06 | Chaque commande reçoit une **référence unique** lisible (ex. `CMD-20261208-0001`). |
| RG-07 | Le **prix unitaire** et le **nom du produit** sont **copiés** dans la ligne de commande au moment de l'achat. Une modification ultérieure du produit ne change pas les commandes passées. |
| RG-08 | Total commande = somme des lignes (prix unitaire × quantité) + frais de livraison. |
| RG-09 | Une commande a **un seul mode de paiement** choisi : `MOBILE_MONEY` ou `A_LA_LIVRAISON`. |
| RG-10 | Une commande peut avoir **plusieurs tentatives de paiement**, par exemple après un échec Mobile Money. Une seule peut être `REUSSI`. |
| RG-11 | Le stock est décrémenté à la **confirmation** de la commande (paiement réussi ou confirmation admin pour le paiement à la livraison) et ré-incrémenté en cas d'annulation. |
| RG-12 | Le panier est stocké en **session** et n'est pas persisté en base. |
| RG-13 | Tous les montants sont en **francs CFA (XAF)**, **sans décimales**. Ils s'affichent avec un séparateur de milliers, par exemple `15 000 FCFA`. |
| RG-14 | Les **frais de livraison** sont un **montant fixe**, **modifiable par l'administrateur dans l'admin** (« Paramètres de la boutique », entité PARAMETRES_BOUTIQUE). Ce montant est **copié** dans la commande à sa création : le changer plus tard ne modifie pas les commandes passées. |
| RG-15 | Les catégories n'ont **qu'un seul niveau** : pas de sous-catégories. |
| RG-16 | Aucune notification (e-mail, SMS) n'est envoyée en V1. Le visiteur garde la référence affichée sur la page de confirmation, et l'admin consulte les nouvelles commandes dans l'admin Django. |

## 6. Stack technique

| Élément | Choix |
|---------|-------|
| Langage | Python 3.14 |
| Framework | Django 6.1 |
| Base de données (dév.) | **SQLite 3** |
| Base de données (prod.) | **PostgreSQL** (migration prévue) |
| Front | Templates Django + **Tailwind CSS**, compilé avec le **CLI autonome** de Tailwind (sans Node.js) |
| Interactions | **HTMX**, fichier `htmx.min.js` copié dans `static/js/` (pas de CDN, pas de Node.js) |
| Images | `ImageField` + Pillow, stockage dans `MEDIA_ROOT` |
| Back-office | Admin Django standard (configuration simple, voir 3.1) |
| Paiement | Agrégateur **TekSafi Pay** (intégration reportée) + paiement à la livraison |
| Devise | **XAF (franc CFA)**, montants entiers |

### Portabilité SQLite → PostgreSQL
Pour que le passage à PostgreSQL se fasse sans surprise :
- utiliser uniquement l'**ORM Django**, sans SQL brut spécifique à SQLite ;
- stocker les montants avec `DecimalField`, jamais `FloatField` ;
- lire la configuration de la base depuis des **variables d'environnement** (ex. `DATABASE_URL` avec `dj-database-url`) ;
- prévoir une recherche simple en V1 (`icontains`), puis la recherche plein texte (`django.contrib.postgres.search`) une fois sur PostgreSQL ;
- garder les migrations versionnées et les tester sur les deux moteurs avant la mise en production.

## 7. Organisation prévue des applications Django

| App | Responsabilité |
|-----|----------------|
| `catalogue` | Catégories, produits, images, catalogue, fiche produit, recherche |
| `panier` | Panier en session (pas de modèle en base) |
| `commandes` | Formulaire de commande, commandes, lignes de commande, paramètres de la boutique (frais de livraison) |
| `paiements` | Paiements, intégration TekSafi Pay (plus tard), webhooks |

### Réglages du projet (`settings.py`)

| Réglage | Valeur V1 | Rôle |
|---------|-----------|------|
| `DEVISE` | `"XAF"` | Devise unique de la boutique |
| `MOBILE_MONEY_ACTIF` | `False` | Affiche ou masque l'option Mobile Money tant que TekSafi Pay n'est pas intégré |

Les **frais de livraison** ne sont pas un réglage de `settings.py` : ils se modifient dans l'admin (RG-14).

## 8. Décisions et points ouverts

### Décisions prises

| Sujet | Décision |
|-------|----------|
| Front | Templates Django + Tailwind CSS (CLI autonome, sans Node.js) |
| Interactions panier | HTMX (ajout, modification, retrait sans rechargement) |
| Back-office | Admin Django standard, configuration simple |
| Devise | XAF (franc CFA), sans décimales |
| Paiement Mobile Money | Via l'agrégateur **TekSafi Pay**, intégration dans une phase ultérieure |
| Frais de livraison | Montant fixe, modifiable depuis l'admin |
| Notifications | Aucune en V1 |
| Mode de paiement à la commande | Tant que `MOBILE_MONEY_ACTIF = False`, la commande est enregistrée en paiement à la livraison sans choix proposé ; le choix arrivera avec l'étape paiement |
| Catégories | Un seul niveau |

### Points ouverts

- [ ] **TekSafi Pay** : documentation de l'API (endpoints, authentification, format des webhooks) à récupérer avant l'intégration.
