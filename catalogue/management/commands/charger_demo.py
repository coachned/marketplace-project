"""Charge des catégories et produits de démonstration, avec images générées.

Usage :
    python manage.py charger_demo           # crée ce qui manque
    python manage.py charger_demo --reset   # supprime puis recrée les données de démo

Les images sont dessinées avec Pillow (aucun téléchargement).
Uniquement pour le développement : ne pas lancer en production.
"""

import io
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw, ImageFont

from catalogue.models import Categorie, ImageProduit, Produit

DOSSIER_POLICES = Path("C:/Windows/Fonts")

CATEGORIES = [
    {
        "nom": "Électronique",
        "slug": "electronique",
        "couleur": (37, 99, 235),
        "description": "Téléphones, audio, accessoires et petits appareils du quotidien.",
    },
    {
        "nom": "Mode",
        "slug": "mode",
        "couleur": (219, 39, 119),
        "description": "Vêtements, chaussures et accessoires pour femmes et hommes.",
    },
    {
        "nom": "Maison & Cuisine",
        "slug": "maison-cuisine",
        "couleur": (5, 150, 105),
        "description": "Équipement de cuisine, électroménager et décoration pour la maison.",
    },
    {
        "nom": "Beauté & Bien-être",
        "slug": "beaute-bien-etre",
        "couleur": (217, 119, 6),
        "description": "Soins du corps, des cheveux et du visage, produits naturels.",
    },
]

PRODUITS = [
    # --- Électronique ---------------------------------------------------------
    {
        "categorie": "electronique",
        "nom": "Smartphone Horizon X5 128 Go",
        "slug": "smartphone-horizon-x5-128go",
        "prix": 145000,
        "prix_barre": 165000,
        "stock": 18,
        "est_publie": True,
        "est_en_vedette": True,
        "description": """Le Horizon X5 est un smartphone polyvalent pensé pour durer toute la journée, même loin d'une prise électrique.

Écran et performances
- Écran 6,6 pouces HD+ à 90 Hz, lisible en plein soleil
- Processeur 8 cœurs et 6 Go de mémoire vive pour passer d'une application à l'autre sans ralentissement
- 128 Go de stockage, extensible jusqu'à 1 To par carte microSD

Batterie
- Batterie de 6 000 mAh : jusqu'à deux jours d'utilisation normale
- Charge rapide 33 W : 50 % en 30 minutes environ

Photo
- Capteur principal 50 Mpx avec mode nuit
- Caméra avant 16 Mpx pour les appels vidéo et les selfies

Connectivité
- Double SIM 4G, Wi-Fi, Bluetooth 5.2, radio FM sans écouteurs
- Lecteur d'empreinte digitale sur le côté

Contenu de la boîte : téléphone, chargeur 33 W, câble USB-C, coque de protection transparente, film d'écran déjà posé.

Garantie : 12 mois.""",
    },
    {
        "categorie": "electronique",
        "nom": "Écouteurs sans fil BassPods Pro",
        "slug": "ecouteurs-sans-fil-basspods-pro",
        "prix": 18500,
        "prix_barre": None,
        "stock": 42,
        "est_publie": True,
        "est_en_vedette": False,
        "description": """Des écouteurs Bluetooth compacts au son riche en basses, idéals pour la musique, les appels et le sport.

Son
- Haut-parleurs de 10 mm, basses profondes et voix claires
- Réduction du bruit pendant les appels grâce à deux micros par écouteur

Autonomie
- 6 heures d'écoute par charge
- 24 heures au total avec le boîtier de recharge
- Recharge du boîtier en USB-C en 1 h 30

Confort et usage
- Trois tailles d'embouts en silicone fournies
- Résistants à la sueur et aux éclaboussures (IPX5)
- Commandes tactiles : lecture, pause, décrocher, assistant vocal
- Connexion automatique au téléphone dès l'ouverture du boîtier

Compatibilité : Android et iPhone, Bluetooth 5.3.

Contenu : 2 écouteurs, boîtier de recharge, câble USB-C, embouts S/M/L.

Garantie : 6 mois.""",
    },
    {
        "categorie": "electronique",
        "nom": "Batterie externe PowerMax 20 000 mAh",
        "slug": "batterie-externe-powermax-20000",
        "prix": 15000,
        "prix_barre": 19000,
        "stock": 0,
        "est_publie": True,
        "est_en_vedette": False,
        "description": """Une batterie de secours de grande capacité pour ne plus jamais tomber en panne, pendant les coupures de courant comme en voyage.

Capacité
- 20 000 mAh : jusqu'à 4 recharges complètes d'un smartphone classique
- Écran numérique qui affiche le pourcentage de charge restant

Recharge
- 2 sorties USB-A et 1 sortie USB-C : jusqu'à 3 appareils en même temps
- Charge rapide 22,5 W compatible avec la plupart des téléphones récents
- Rechargement de la batterie elle-même en USB-C ou micro-USB

Sécurité
- Protection contre la surchauffe, les courts-circuits et la surcharge
- Coque en plastique résistant au toucher antidérapant

Dimensions : 14 × 7 × 2,8 cm, 380 g.

Contenu : batterie, câble USB-C, notice en français.

Garantie : 6 mois.""",
    },
    # --- Mode -----------------------------------------------------------------
    {
        "categorie": "mode",
        "nom": "Chemise en pagne wax homme",
        "slug": "chemise-pagne-wax-homme",
        "prix": 22000,
        "prix_barre": None,
        "stock": 25,
        "est_publie": True,
        "est_en_vedette": True,
        "description": """Une chemise élégante à manches courtes, taillée dans un pagne wax 100 % coton aux motifs colorés. Parfaite pour les cérémonies, le bureau le vendredi ou les sorties.

Matière et finitions
- Tissu wax 100 % coton, respirant et agréable par temps chaud
- Coutures doubles renforcées, boutons nacrés
- Col classique, poche poitrine

Coupe
- Coupe droite, légèrement ajustée
- Tailles disponibles : S, M, L, XL, XXL (précisez la taille dans les instructions de commande)

Entretien
- Lavage à 30 °C, à l'envers, pour préserver les couleurs
- Séchage à l'ombre, repassage à température moyenne

Chaque chemise est confectionnée par des couturiers locaux : les motifs peuvent légèrement varier d'une pièce à l'autre, ce qui rend chaque modèle unique.""",
    },
    {
        "categorie": "mode",
        "nom": "Sac à main cuir Élégance",
        "slug": "sac-a-main-cuir-elegance",
        "prix": 35000,
        "prix_barre": 42000,
        "stock": 9,
        "est_publie": True,
        "est_en_vedette": False,
        "description": """Un sac à main au style intemporel, assez grand pour le quotidien et assez chic pour les grandes occasions.

Matière
- Cuir de vachette véritable, grainé, qui se patine joliment avec le temps
- Doublure intérieure en tissu, fermeture éclair principale

Rangements
- Un grand compartiment central (format A4 accepté)
- Une poche intérieure zippée et deux poches plaquées pour le téléphone et les clés
- Une poche extérieure à l'arrière

Portés
- Deux anses pour un porté main ou épaule
- Bandoulière amovible et réglable pour un porté croisé

Dimensions : 32 × 25 × 13 cm.

Coloris : camel.

Conseil d'entretien : nourrir le cuir avec une crème incolore tous les deux à trois mois, éviter l'exposition prolongée au soleil.""",
    },
    {
        "categorie": "mode",
        "nom": "Baskets urbaines Street Run",
        "slug": "baskets-urbaines-street-run",
        "prix": 27500,
        "prix_barre": None,
        "stock": 14,
        "est_publie": False,
        "est_en_vedette": False,
        "description": """Des baskets légères et confortables pour la marche en ville, les trajets quotidiens et le sport léger.

Confort
- Semelle intermédiaire en mousse amortissante
- Semelle intérieure amovible et respirante
- Poids : environ 280 g par chaussure (pointure 42)

Matière
- Dessus en mesh respirant avec renforts synthétiques
- Semelle extérieure en caoutchouc antidérapant

Pointures disponibles : du 39 au 45. Elles taillent normalement : prenez votre pointure habituelle.

Entretien : nettoyer avec un chiffon humide et un savon doux, ne pas passer en machine.

Ce produit n'est pas encore publié : il sert à vérifier qu'un produit non publié n'apparaît pas sur le site.""",
    },
    # --- Maison & Cuisine -----------------------------------------------------
    {
        "categorie": "maison-cuisine",
        "nom": "Blender multifonction 1,5 L",
        "slug": "blender-multifonction-1-5l",
        "prix": 32000,
        "prix_barre": 38000,
        "stock": 11,
        "est_publie": True,
        "est_en_vedette": True,
        "description": """Un blender puissant pour préparer jus de fruits frais, smoothies, sauces, purées et piment écrasé en quelques secondes.

Puissance
- Moteur de 600 W
- Lames en acier inoxydable à 6 branches, capables de piler la glace
- 3 vitesses + fonction impulsion

Contenance
- Bol en verre épais de 1,5 L, gradué, résistant aux chocs thermiques
- Couvercle avec bouchon doseur pour ajouter des ingrédients en marche

Accessoires inclus
- Un moulin à sec pour moudre les épices, l'arachide ou le café
- Un filtre pour les jus sans pulpe

Sécurité : le moteur ne démarre que si le bol est bien verrouillé ; pieds ventouses antidérapants.

Entretien : bol, lames et couvercle lavables à l'eau savonneuse ; ne jamais plonger le bloc moteur dans l'eau.

Garantie : 12 mois.""",
    },
    {
        "categorie": "maison-cuisine",
        "nom": "Marmite en fonte émaillée 6 L",
        "slug": "marmite-fonte-emaillee-6l",
        "prix": 48000,
        "prix_barre": None,
        "stock": 6,
        "est_publie": True,
        "est_en_vedette": False,
        "description": """Une marmite robuste qui diffuse la chaleur doucement et uniformément : idéale pour les sauces, les ragoûts, le ndolé, le poulet DG ou le riz.

Matière
- Fonte épaisse recouverte d'un émail résistant, sans revêtement antiadhésif chimique
- Couvercle lourd qui garde la vapeur et l'humidité dans la marmite

Usage
- Compatible avec tous les feux : gaz, électrique, vitrocéramique, induction et charbon
- Passe au four jusqu'à 250 °C

Capacité : 6 litres, soit des repas pour 6 à 8 personnes.

Dimensions : diamètre 28 cm, poids 5,2 kg.

Entretien
- Laisser refroidir avant de laver
- Laver à l'eau chaude savonneuse avec une éponge non abrasive
- Bien sécher avant de ranger

Garantie : 2 ans sur l'émail.""",
    },
    {
        "categorie": "maison-cuisine",
        "nom": "Ventilateur sur pied silencieux 45 cm",
        "slug": "ventilateur-pied-silencieux-45cm",
        "prix": 26000,
        "prix_barre": 29900,
        "stock": 20,
        "est_publie": True,
        "est_en_vedette": False,
        "description": """Un ventilateur puissant et discret pour rafraîchir le salon ou la chambre, même la nuit.

Performances
- Hélice de 45 cm à 5 pales
- 3 vitesses et 3 modes : normal, nature (souffle variable), nuit (souffle doux)
- Oscillation horizontale sur 90° pour répartir l'air dans toute la pièce

Confort
- Fonctionnement silencieux en vitesse basse
- Télécommande fournie (piles non incluses)
- Minuterie de 1 à 7 heures : il s'arrête tout seul

Réglages
- Hauteur réglable de 1,10 m à 1,35 m
- Tête inclinable vers le haut ou le bas

Consommation : 55 W.

Montage simple en 10 minutes, notice illustrée en français fournie.

Garantie : 12 mois.""",
    },
    # --- Beauté & Bien-être ---------------------------------------------------
    {
        "categorie": "beaute-bien-etre",
        "nom": "Beurre de karité pur 500 g",
        "slug": "beurre-karite-pur-500g",
        "prix": 6500,
        "prix_barre": None,
        "stock": 60,
        "est_publie": True,
        "est_en_vedette": True,
        "description": """Un beurre de karité 100 % naturel, non raffiné, extrait de façon traditionnelle par des coopératives de femmes.

Bienfaits
- Nourrit et adoucit les peaux sèches, y compris les coudes, genoux et talons
- Protège les cheveux crépus et bouclés et limite la casse
- Apaise la peau après le soleil ou le rasage
- Convient aussi aux peaux des bébés

Utilisation
- Peau : chauffer une petite noisette entre les mains et masser jusqu'à pénétration
- Cheveux : appliquer sur les longueurs et les pointes, en bain d'huile ou en soin du quotidien

Composition : 100 % beurre de karité (Butyrospermum parkii), sans parfum, sans conservateur, sans colorant.

Conservation : à l'abri de la chaleur et de la lumière. La texture peut devenir liquide par forte chaleur : c'est normal et sans effet sur la qualité.

Pot de 500 g avec couvercle hermétique.""",
    },
    {
        "categorie": "beaute-bien-etre",
        "nom": "Coffret soins naturels visage",
        "slug": "coffret-soins-naturels-visage",
        "prix": 21000,
        "prix_barre": 25000,
        "stock": 8,
        "est_publie": True,
        "est_en_vedette": False,
        "description": """Un coffret complet pour une routine visage simple, à base d'ingrédients naturels. Une belle idée cadeau.

Contenu du coffret
- Savon noir exfoliant 100 g : nettoie en profondeur et élimine les cellules mortes
- Huile de baobab 30 ml : hydrate, assouplit et redonne de l'éclat
- Masque à l'argile 100 g : purifie les pores et matifie les peaux mixtes à grasses
- Eau florale d'hibiscus 100 ml : tonifie et rafraîchit le teint

Routine conseillée
1. Matin et soir : nettoyer avec le savon noir, puis rincer à l'eau tiède
2. Vaporiser l'eau florale sur le visage
3. Appliquer 2 à 3 gouttes d'huile de baobab
4. Une à deux fois par semaine : poser le masque à l'argile 10 minutes, puis rincer

Pour tous types de peau. Faire un test sur une petite zone avant la première utilisation.

Présenté dans une boîte cadeau en carton recyclé.""",
    },
    {
        "categorie": "beaute-bien-etre",
        "nom": "Huile de coco vierge 250 ml",
        "slug": "huile-coco-vierge-250ml",
        "prix": 4500,
        "prix_barre": None,
        "stock": 35,
        "est_publie": True,
        "est_en_vedette": False,
        "description": """Une huile de coco vierge pressée à froid, multi-usage : cheveux, peau et cuisine.

Pour les cheveux
- Bain d'huile avant le shampoing pour nourrir et faire briller
- Quelques gouttes sur les pointes pour limiter les fourches

Pour la peau
- Hydratant naturel pour le corps après la douche
- Démaquillant doux pour le visage et les yeux

En cuisine
- Huile alimentaire de qualité, idéale pour les cuissons douces et les pâtisseries

Composition : 100 % huile de noix de coco vierge, pressée à froid, non raffinée, non désodorisée.

Conservation : en dessous de 24 °C, l'huile devient solide et blanche ; elle redevient liquide à la chaleur. Cela n'altère pas sa qualité.

Flacon en verre de 250 ml.""",
    },
]


def police(taille, gras=False):
    nom = "arialbd.ttf" if gras else "arial.ttf"
    try:
        return ImageFont.truetype(str(DOSSIER_POLICES / nom), taille)
    except OSError:
        return ImageFont.load_default(size=taille)


def eclaircir(couleur, facteur):
    return tuple(int(c + (255 - c) * facteur) for c in couleur)


def texte_centre(dessin, y, texte, fonte, couleur, largeur=800):
    boite = dessin.textbbox((0, 0), texte, font=fonte)
    dessin.text(((largeur - (boite[2] - boite[0])) / 2, y), texte, font=fonte, fill=couleur)


def decouper(texte, fonte, dessin, largeur_max):
    """Coupe le texte en lignes qui tiennent dans largeur_max pixels."""
    lignes, ligne = [], ""
    for mot in texte.split():
        essai = f"{ligne} {mot}".strip()
        if dessin.textlength(essai, font=fonte) <= largeur_max:
            ligne = essai
        else:
            lignes.append(ligne)
            ligne = mot
    lignes.append(ligne)
    return lignes


def generer_image(produit, couleur, numero):
    """Visuel 800 x 800 : dégradé aux couleurs de la catégorie, nom et prix du produit."""
    taille = 800
    haut = couleur if numero == 1 else eclaircir(couleur, 0.35)
    bas = eclaircir(couleur, 0.55) if numero == 1 else eclaircir(couleur, 0.8)
    image = Image.new("RGB", (taille, taille))
    dessin = ImageDraw.Draw(image)
    for y in range(taille):
        t = y / taille
        dessin.line(
            [(0, y), (taille, y)],
            fill=tuple(int(haut[i] + (bas[i] - haut[i]) * t) for i in range(3)),
        )

    # Pastille avec l'initiale du produit
    dessin.ellipse([300, 90, 500, 290], fill=(255, 255, 255))
    texte_centre(dessin, 140, produit["nom"][0].upper(), police(110, gras=True), couleur)

    blanc, sombre = (255, 255, 255), (31, 41, 55)
    couleur_texte = blanc if numero == 1 else sombre
    fonte_nom = police(46, gras=True)
    y = 340
    for ligne in decouper(produit["nom"], fonte_nom, dessin, 680):
        texte_centre(dessin, y, ligne, fonte_nom, couleur_texte)
        y += 60

    if numero == 1:
        prix = f"{produit['prix']:,}".replace(",", " ") + " FCFA"
        texte_centre(dessin, y + 40, prix, police(52, gras=True), blanc)
    else:
        texte_centre(dessin, y + 40, "Vue détaillée", police(36), sombre)

    texte_centre(dessin, 730, "Image de démonstration", police(24), couleur_texte)

    tampon = io.BytesIO()
    image.save(tampon, format="JPEG", quality=88)
    return ContentFile(tampon.getvalue(), name=f"{produit['slug']}-{numero}.jpg")


class Command(BaseCommand):
    help = "Charge des catégories et produits de démonstration avec images (développement uniquement)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Supprime d'abord les produits et catégories de démo, puis les recrée.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        slugs_produits = [p["slug"] for p in PRODUITS]
        slugs_categories = [c["slug"] for c in CATEGORIES]

        if options["reset"]:
            for image in ImageProduit.objects.filter(produit__slug__in=slugs_produits):
                image.image.delete(save=False)
            Produit.objects.filter(slug__in=slugs_produits).delete()
            Categorie.objects.filter(slug__in=slugs_categories).delete()
            self.stdout.write("Anciennes données de démo supprimées.")

        couleurs = {}
        for donnees in CATEGORIES:
            donnees = dict(donnees)
            couleurs[donnees["slug"]] = donnees.pop("couleur")
            Categorie.objects.update_or_create(slug=donnees["slug"], defaults=donnees)

        crees = 0
        for donnees in PRODUITS:
            donnees = dict(donnees)
            categorie = Categorie.objects.get(slug=donnees.pop("categorie"))
            produit, cree = Produit.objects.get_or_create(
                slug=donnees["slug"], defaults={**donnees, "categorie": categorie}
            )
            if not cree:
                continue
            crees += 1
            couleur = couleurs[categorie.slug]
            for numero in (1, 2):
                ImageProduit.objects.create(
                    produit=produit,
                    image=generer_image(donnees, couleur, numero),
                    texte_alternatif=f"{produit.nom} — vue {numero}",
                    ordre=numero - 1,
                    est_principale=numero == 1,
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"{len(CATEGORIES)} catégories et {crees} nouveaux produits créés "
                f"({len(PRODUITS) - crees} déjà présents)."
            )
        )
