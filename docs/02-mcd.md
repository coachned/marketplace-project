# 02 — Modèle Conceptuel de Données (MCD)

Ce document décrit les données manipulées par la marketplace, selon la démarche **Merise** :

1. **Dictionnaire de données** : liste de toutes les informations ;
2. **MCD** : entités, associations et cardinalités ;
3. **MLD** : traduction en tables, clés primaires et clés étrangères ;
4. **Correspondance Django** : traduction en modèles et en types de champs.

> Rappel des choix structurants (voir [01-presentation-projet.md](01-presentation-projet.md)) :
> - **pas de compte client** : les coordonnées du client sont enregistrées **dans la commande** ;
> - le **panier** est en **session** : il n'a pas d'entité en base ;
> - l'**administrateur** est un utilisateur Django standard (`auth_user`), fourni par Django ;
> - les **montants** sont en **XAF (franc CFA), sans décimales** : `Décimal 12,0` (jusqu'à 999 milliards de FCFA) ;
> - les **catégories** n'ont **qu'un seul niveau** : pas d'auto-référence `parent` ;
> - le **paiement Mobile Money** passe par l'agrégateur **TekSafi Pay** ;
> - les **frais de livraison** sont stockés dans **PARAMETRES_BOUTIQUE**, une entité à **une seule ligne** modifiable dans l'admin.

---

## 1. Dictionnaire de données

### CATEGORIE
| Code | Libellé | Type | Taille | Contraintes |
|------|---------|------|--------|-------------|
| id_categorie | Identifiant | Entier | — | Identifiant, auto-incrémenté |
| nom | Nom de la catégorie | Texte | 100 | Obligatoire, unique |
| slug | Identifiant d'URL | Texte | 120 | Obligatoire, unique |
| description | Description | Texte long | — | Facultatif |
| image | Visuel de la catégorie | Fichier image | — | Facultatif |
| est_active | Visible sur le site | Booléen | — | Défaut : vrai |
| date_creation | Date de création | Date-heure | — | Automatique |

### PRODUIT
| Code | Libellé | Type | Taille | Contraintes |
|------|---------|------|--------|-------------|
| id_produit | Identifiant | Entier | — | Identifiant, auto-incrémenté |
| nom | Nom du produit | Texte | 200 | Obligatoire |
| slug | Identifiant d'URL | Texte | 220 | Obligatoire, unique |
| description | Description détaillée | Texte long | — | Facultatif |
| prix | Prix de vente | Décimal | 12,0 | Obligatoire, ≥ 0 |
| prix_barre | Ancien prix (promotion) | Décimal | 12,0 | Facultatif, > prix |
| stock | Quantité disponible | Entier | — | ≥ 0, défaut 0 |
| est_publie | Visible sur le site | Booléen | — | Défaut : faux |
| est_en_vedette | Mis en avant sur l'accueil | Booléen | — | Défaut : faux |
| date_creation | Date de création | Date-heure | — | Automatique |
| date_modification | Dernière modification | Date-heure | — | Automatique |

### IMAGE_PRODUIT
| Code | Libellé | Type | Taille | Contraintes |
|------|---------|------|--------|-------------|
| id_image | Identifiant | Entier | — | Identifiant |
| image | Fichier image | Fichier image | — | Obligatoire |
| texte_alternatif | Texte alternatif (accessibilité, SEO) | Texte | 200 | Facultatif |
| ordre | Ordre d'affichage | Entier | — | Défaut 0 |
| est_principale | Image principale | Booléen | — | Une seule par produit |

### COMMANDE
| Code | Libellé | Type | Taille | Contraintes |
|------|---------|------|--------|-------------|
| id_commande | Identifiant | Entier | — | Identifiant |
| reference | Référence lisible | Texte | 30 | Obligatoire, unique (ex. `CMD-20261208-0001`) |
| nom_complet | Nom et prénom du client | Texte | 150 | Obligatoire |
| telephone | Téléphone du client | Texte | 20 | Obligatoire |
| email | E-mail du client | E-mail | 254 | Facultatif |
| adresse | Adresse de livraison | Texte long | — | Obligatoire |
| ville | Ville | Texte | 100 | Obligatoire |
| note_client | Instructions de livraison | Texte long | — | Facultatif |
| mode_paiement | Mode de paiement choisi | Liste | 20 | `MOBILE_MONEY` / `A_LA_LIVRAISON` |
| statut | Statut de la commande | Liste | 20 | `EN_ATTENTE` / `PAYEE` / `CONFIRMEE` / `EXPEDIEE` / `LIVREE` / `ANNULEE` |
| sous_total | Somme des lignes | Décimal | 12,0 | Calculé à la création |
| frais_livraison | Frais de livraison | Décimal | 12,0 | Montant copié depuis PARAMETRES_BOUTIQUE.frais_livraison à la création (RG-14) |
| total | Montant total à payer | Décimal | 12,0 | = sous_total + frais_livraison |
| date_creation | Date de la commande | Date-heure | — | Automatique |
| date_modification | Dernière modification | Date-heure | — | Automatique |

### LIGNE_COMMANDE
| Code | Libellé | Type | Taille | Contraintes |
|------|---------|------|--------|-------------|
| id_ligne | Identifiant | Entier | — | Identifiant |
| nom_produit | Nom du produit au moment de l'achat | Texte | 200 | Copie (RG-07) |
| prix_unitaire | Prix au moment de l'achat | Décimal | 12,0 | Copie (RG-07) |
| quantite | Quantité commandée | Entier | — | ≥ 1 |
| sous_total | prix_unitaire × quantite | Décimal | 12,0 | Calculé |

### PAIEMENT
| Code | Libellé | Type | Taille | Contraintes |
|------|---------|------|--------|-------------|
| id_paiement | Identifiant | Entier | — | Identifiant |
| methode | Méthode | Liste | 20 | `MOBILE_MONEY` / `A_LA_LIVRAISON` |
| fournisseur | Service de paiement | Texte | 30 | `TEKSAFI_PAY` si Mobile Money, vide si paiement à la livraison |
| operateur | Opérateur Mobile Money utilisé | Texte | 30 | Facultatif, valeur renvoyée par TekSafi Pay (ex. MTN MoMo, Orange Money) |
| numero_payeur | Numéro débité | Texte | 20 | Facultatif (obligatoire si Mobile Money) |
| montant | Montant | Décimal | 12,0 | Obligatoire |
| statut | Statut du paiement | Liste | 20 | `EN_ATTENTE` / `REUSSI` / `ECHOUE` / `ANNULE` |
| reference_transaction | Identifiant de transaction TekSafi Pay | Texte | 100 | Facultatif, unique si renseigné |
| reponse_brute | Réponse technique de TekSafi Pay | JSON | — | Facultatif (traçabilité) |
| date_creation | Date de la tentative | Date-heure | — | Automatique |
| date_paiement | Date de confirmation | Date-heure | — | Facultatif |

### PARAMETRES_BOUTIQUE
Entité **à une seule ligne** (singleton) : elle n'est reliée à aucune autre entité.

| Code | Libellé | Type | Taille | Contraintes |
|------|---------|------|--------|-------------|
| id_parametres | Identifiant | Entier | — | Toujours 1 |
| frais_livraison | Frais de livraison fixes | Décimal | 12,0 | Obligatoire, ≥ 0, défaut 0 (RG-14) |
| date_modification | Dernière modification | Date-heure | — | Automatique |

---

## 2. Entités et associations

### 2.1 Entités

| Entité | Rôle |
|--------|------|
| **CATEGORIE** | Regroupe les produits (ex. Électronique, Mode, Maison). |
| **PRODUIT** | Article publié par l'administrateur. |
| **IMAGE_PRODUIT** | Photos d'un produit (galerie de la fiche produit). |
| **COMMANDE** | Achat d'un visiteur, avec ses coordonnées de livraison. |
| **LIGNE_COMMANDE** | Un produit commandé et sa quantité dans une commande. |
| **PAIEMENT** | Une tentative de paiement liée à une commande. |
| **PARAMETRES_BOUTIQUE** | Réglages modifiables par l'administrateur (frais de livraison). Une seule ligne, aucune association : la valeur est **copiée** dans la commande (RG-14), pas référencée. |

### 2.2 Associations et cardinalités

| Association | Entité A | Card. A | Card. B | Entité B | Lecture |
|-------------|----------|---------|---------|----------|---------|
| **APPARTENIR** | PRODUIT | 1,1 | 0,n | CATEGORIE | Un produit appartient à une et une seule catégorie ; une catégorie contient zéro ou plusieurs produits. |
| **ILLUSTRER** | IMAGE_PRODUIT | 1,1 | 0,n | PRODUIT | Une image illustre un seul produit ; un produit a zéro ou plusieurs images. |
| **CONTENIR** | LIGNE_COMMANDE | 1,1 | 1,n | COMMANDE | Une ligne appartient à une seule commande ; une commande contient au moins une ligne. |
| **CONCERNER** | LIGNE_COMMANDE | 1,1 | 0,n | PRODUIT | Une ligne concerne un seul produit ; un produit peut figurer dans zéro ou plusieurs lignes. |
| **REGLER** | PAIEMENT | 1,1 | 0,n | COMMANDE | Un paiement règle une seule commande ; une commande a zéro ou plusieurs tentatives de paiement. |

> **Pourquoi une entité LIGNE_COMMANDE plutôt qu'une association porteuse ?**
> En Merise pur, COMMANDE ↔ PRODUIT est une association *(0,n)–(1,n)* qui porte `quantite` et `prix_unitaire`.
> On la transforme ici en entité, car elle porte aussi `nom_produit` (copie, RG-07). Le produit pourra ainsi être supprimé plus tard sans perdre l'historique (`produit` nullable dans le MLD).

### 2.3 Schéma MCD (notation Merise)

```
 ┌──────────────────┐                         ┌──────────────────┐
 │    CATEGORIE     │                         │  IMAGE_PRODUIT   │
 ├──────────────────┤                         ├──────────────────┤
 │ #id_categorie    │                         │ #id_image        │
 │ nom              │                         │ image            │
 │ slug             │                         │ texte_alternatif │
 │ description      │                         │ ordre            │
 │ image            │                         │ est_principale   │
 │ est_active       │                         └────────┬─────────┘
 │ date_creation    │                                  │ 1,1
 └────────┬─────────┘                                  │
          │ 0,n                                  ( ILLUSTRER )
          │                                            │ 0,n
    ( APPARTENIR )                                     │
          │ 1,1                                        │
 ┌────────┴─────────────────────────────────────────────┴───┐
 │                         PRODUIT                          │
 ├──────────────────────────────────────────────────────────┤
 │ #id_produit, nom, slug, description, prix, prix_barre,   │
 │ stock, est_publie, est_en_vedette,                       │
 │ date_creation, date_modification                         │
 └────────────────────────────┬─────────────────────────────┘
                              │ 0,n
                        ( CONCERNER )
                              │ 1,1
                   ┌──────────┴──────────┐
                   │   LIGNE_COMMANDE    │
                   ├─────────────────────┤
                   │ #id_ligne           │
                   │ nom_produit         │
                   │ prix_unitaire       │
                   │ quantite            │
                   │ sous_total          │
                   └──────────┬──────────┘
                              │ 1,1
                        ( CONTENIR )
                              │ 1,n
 ┌────────────────────────────┴─────────────────────────────┐
 │                         COMMANDE                         │
 ├──────────────────────────────────────────────────────────┤
 │ #id_commande, reference, nom_complet, telephone, email,  │
 │ adresse, ville, note_client, mode_paiement, statut,      │
 │ sous_total, frais_livraison, total,                      │
 │ date_creation, date_modification                         │
 └────────────────────────────┬─────────────────────────────┘
                              │ 0,n
                         ( REGLER )
                              │ 1,1
                   ┌──────────┴──────────────┐
                   │        PAIEMENT         │
                   ├─────────────────────────┤
                   │ #id_paiement            │
                   │ methode, fournisseur    │
                   │ operateur               │
                   │ numero_payeur, montant  │
                   │ statut                  │
                   │ reference_transaction   │
                   │ reponse_brute           │
                   │ date_creation           │
                   │ date_paiement           │
                   └─────────────────────────┘
```

---

## 3. Modèle Logique de Données (MLD)

### 3.1 Règles de passage appliquées
- Chaque **entité** devient une **table**, et son identifiant devient la **clé primaire**.
- Pour une association **(1,1)–(0,n)** ou **(1,1)–(1,n)**, la clé primaire du côté *n* migre comme **clé étrangère** dans la table du côté *1,1*.

### 3.2 Schéma relationnel (notation textuelle)

> Clé primaire **soulignée** (ici en gras), clé étrangère préfixée par `#`.

- **categorie** (**id**, nom, slug, description, image, est_active, date_creation)
- **produit** (**id**, nom, slug, description, prix, prix_barre, stock, est_publie, est_en_vedette, date_creation, date_modification, `#categorie_id`)
- **image_produit** (**id**, image, texte_alternatif, ordre, est_principale, `#produit_id`)
- **commande** (**id**, reference, nom_complet, telephone, email, adresse, ville, note_client, mode_paiement, statut, sous_total, frais_livraison, total, date_creation, date_modification)
- **ligne_commande** (**id**, nom_produit, prix_unitaire, quantite, sous_total, `#commande_id`, `#produit_id`)
- **paiement** (**id**, methode, fournisseur, operateur, numero_payeur, montant, statut, reference_transaction, reponse_brute, date_creation, date_paiement, `#commande_id`)
- **parametres_boutique** (**id**, frais_livraison, date_modification)

### 3.3 Diagramme entité-relation (MLD)

```mermaid
erDiagram
    CATEGORIE ||--o{ PRODUIT : "contient"
    PRODUIT ||--o{ IMAGE_PRODUIT : "illustré par"
    PRODUIT |o--o{ LIGNE_COMMANDE : "concerné par"
    COMMANDE ||--|{ LIGNE_COMMANDE : "contient"
    COMMANDE ||--o{ PAIEMENT : "réglée par"

    CATEGORIE {
        int id PK
        varchar nom UK
        varchar slug UK
        text description
        varchar image
        bool est_active
        datetime date_creation
    }

    PRODUIT {
        int id PK
        int categorie_id FK
        varchar nom
        varchar slug UK
        text description
        decimal prix
        decimal prix_barre
        int stock
        bool est_publie
        bool est_en_vedette
        datetime date_creation
        datetime date_modification
    }

    IMAGE_PRODUIT {
        int id PK
        int produit_id FK
        varchar image
        varchar texte_alternatif
        int ordre
        bool est_principale
    }

    COMMANDE {
        int id PK
        varchar reference UK
        varchar nom_complet
        varchar telephone
        varchar email
        text adresse
        varchar ville
        text note_client
        varchar mode_paiement
        varchar statut
        decimal sous_total
        decimal frais_livraison
        decimal total
        datetime date_creation
        datetime date_modification
    }

    LIGNE_COMMANDE {
        int id PK
        int commande_id FK
        int produit_id FK "nullable"
        varchar nom_produit
        decimal prix_unitaire
        int quantite
        decimal sous_total
    }

    PAIEMENT {
        int id PK
        int commande_id FK
        varchar methode
        varchar fournisseur
        varchar operateur
        varchar numero_payeur
        decimal montant
        varchar statut
        varchar reference_transaction UK
        json reponse_brute
        datetime date_creation
        datetime date_paiement
    }

    PARAMETRES_BOUTIQUE {
        int id PK "toujours 1"
        decimal frais_livraison
        datetime date_modification
    }
```

### 3.4 Contraintes d'intégrité

| Table | Contrainte | Comportement à la suppression du parent |
|-------|-----------|------------------------------------------|
| produit.categorie_id | FK → categorie | **PROTECT** : on ne supprime pas une catégorie qui contient des produits (on la désactive). |
| image_produit.produit_id | FK → produit | **CASCADE** : les images sont supprimées avec le produit. |
| ligne_commande.commande_id | FK → commande | **CASCADE** |
| ligne_commande.produit_id | FK → produit, nullable | **SET NULL** : l'historique est conservé grâce à `nom_produit` et `prix_unitaire`. |
| paiement.commande_id | FK → commande | **PROTECT** : une commande payée ne peut pas être supprimée. |
| produit | CHECK `prix >= 0`, `stock >= 0` | — |
| produit | CHECK `prix_barre IS NULL OR prix_barre > prix` | — |
| image_produit | UNIQUE partiel : une seule image `est_principale = vrai` par produit | — |
| ligne_commande | CHECK `quantite >= 1` | — |
| paiement | UNIQUE partiel : un seul paiement `REUSSI` par commande | — |
| parametres_boutique | CHECK `frais_livraison >= 0` ; une seule ligne (id = 1), sans ajout ni suppression dans l'admin | — |
| commande | CHECK `sous_total >= 0`, `frais_livraison >= 0`, `total = sous_total + frais_livraison` | — |
| ligne_commande | CHECK `prix_unitaire >= 0` | — |

### 3.5 Index prévus
- `produit (slug)`, `categorie (slug)` : URL des fiches.
- `produit (est_publie, categorie_id)` : affichage du catalogue.
- `produit (nom)` : recherche (index plein texte GIN sur PostgreSQL plus tard).
- `commande (reference)`, `commande (statut, date_creation)` : back-office.
- `paiement (reference_transaction)` : réception des webhooks.

---

## 4. Correspondance avec les modèles Django

| Entité | App | Modèle Django | Points d'attention |
|--------|-----|---------------|--------------------|
| CATEGORIE | `catalogue` | `Categorie` | `SlugField(unique=True)`, `ImageField(blank=True)` |
| PRODUIT | `catalogue` | `Produit` | `ForeignKey(Categorie, on_delete=PROTECT, related_name="produits")`, `DecimalField(max_digits=12, decimal_places=0)`, `PositiveIntegerField` pour le stock, `CheckConstraint` sur `prix` et `prix_barre` |
| IMAGE_PRODUIT | `catalogue` | `ImageProduit` | `ForeignKey(Produit, on_delete=CASCADE, related_name="images")`, `Meta.ordering = ["ordre"]`, `UniqueConstraint(fields=["produit"], condition=Q(est_principale=True))`, fichiers dans `media/produits/` |
| COMMANDE | `commandes` | `Commande` | `TextChoices` pour `statut` et `mode_paiement`, `reference` générée dans `save()` |
| LIGNE_COMMANDE | `commandes` | `LigneCommande` | `ForeignKey(Produit, on_delete=SET_NULL, null=True)`, `PositiveIntegerField` + `MinValueValidator(1)` |
| PAIEMENT | `paiements` | `Paiement` | `ForeignKey(Commande, on_delete=PROTECT, related_name="paiements")`, `JSONField` (géré par SQLite et PostgreSQL), `UniqueConstraint(fields=["commande"], condition=Q(statut="REUSSI"))` |
| PARAMETRES_BOUTIQUE | `commandes` | `ParametresBoutique` | Singleton : `pk` forcé à 1, méthode `ParametresBoutique.charger()` qui crée la ligne si besoin ; admin sans ajout ni suppression |
| *(Administrateur)* | `django.contrib.auth` | `User` | Fourni par Django, aucun modèle à créer |
| *(Panier)* | `panier` | — | Classe Python qui lit et écrit `request.session["panier"]` |

> **Compatibilité SQLite / PostgreSQL** : tous les types ci-dessus (`DecimalField`, `JSONField`, `CheckConstraint`, `UniqueConstraint` conditionnelle) sont gérés par les deux moteurs avec Django 6.x. La migration vers PostgreSQL ne demandera donc aucune modification du modèle.
