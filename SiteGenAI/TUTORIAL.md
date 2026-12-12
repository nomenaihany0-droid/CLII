# Tutoriel officiel SiteGenAI

*De zéro à un site web client complet (Django ou Flask), multilingue, animé en 3D, administrable façon Notion et déployé en production.*

> Ce tutoriel suit une progression pas à pas : chaque chapitre s'appuie sur le précédent et ne contient que des commandes et syntaxes vérifiées dans le code source de **SiteGenAI**. Pour la spécification exhaustive de chaque option, propriété et route API, consultez la [Référence technique complète (`docs.md`)](./docs.md).

---

## Sommaire du tutoriel

1. [Chapitre 1 — Avant de commencer : principe de fonctionnement](#chapitre-1--avant-de-commencer--principe-de-fonctionnement)
2. [Chapitre 2 — Installation et vérification de l'environnement](#chapitre-2--installation-et-vérification-de-lenvironnement)
3. [Chapitre 3 — Créer et lancer votre premier site en 5 minutes](#chapitre-3--créer-et-lancer-votre-premier-site-en-5-minutes)
4. [Chapitre 4 — Maîtriser la syntaxe imbriquée (`.kivy`) et les formats `.txt` / `.json`](#chapitre-4--maîtriser-la-syntaxe-imbriquée-kivy-et-les-formats-txt--json)
5. [Chapitre 5 — Construire une vitrine client complète pas à pas](#chapitre-5--construire-une-vitrine-client-complète-pas-à-pas)
6. [Chapitre 6 — Mettre en scène vos pages avec les effets CSS 3D et les animations](#chapitre-6--mettre-en-scène-vos-pages-avec-les-effets-css-3d-et-les-animations)
7. [Chapitre 7 — Calculs exacts `Decimal`, variables et simulateur de devis](#chapitre-7--calculs-exacts-decimal-variables-et-simulateur-de-devis)
8. [Chapitre 8 — Traduire le site avec la barre des langues et un fichier CSV](#chapitre-8--traduire-le-site-avec-la-barre-des-langues-et-un-fichier-csv)
9. [Chapitre 9 — Modifier le site côté client : Dashboard Notion (`/dashboard`) et Django `/admin/`](#chapitre-9--modifier-le-site-côté-client--dashboard-notion-dashboard-et-django-admin)
10. [Chapitre 10 — Audit SEO/AEO, Chatbot IA, Monitoring et Déploiement Vercel](#chapitre-10--audit-seoaeo-chatbot-ia-monitoring-et-déploiement-vercel)

---

## Chapitre 1 — Avant de commencer : principe de fonctionnement

**SiteGenAI** fonctionne comme un compilateur de projet web complet :

1. Vous décrivez le site de votre client dans un fichier structuré lisible :
   - **Syntaxe imbriquée `.kivy`** *(recommandée — la plus complète)* ;
   - **Texte simple indenté `.txt`** *(pour prototyper rapidement)* ;
   - **JSON canonique `.json`** *(idéal si le fichier est produit par un autre programme)*.
2. La CLI `sitegenai` **valide strictement** l'indentation, les propriétés, les variables et les formules mathématiques avant de générer quoi que ce soit.
3. Elle génère un **projet web autonome** (aucune dépendance vers l'outil de build une fois généré) :
   - **Backend Django** *(par défaut)* : `manage.py`, ORM complet, interface `/admin/`, migrations initiales, WhiteNoise et point d'entrée Vercel.
   - **Backend Flask** *(option `--backend flask`)* : application légère `app.py` avec base SQLite locale.
   - **Frontend** : Tailwind CSS + feuille CSS 3D dédiée (`animations3d.css`) + **Vanilla JavaScript uniquement** (`site.js` et `dashboard.js`).
   - **Administration client intégrée** : éditeur visuel **page par page et bloc par bloc façon Notion** sur `/dashboard`, gestionnaire de produits et table de traductions CSV modifiable en ligne.

---

## Chapitre 2 — Installation et vérification de l'environnement

### 2.1 Prérequis

* **Python 3.10 ou supérieur** (`python3 --version`).
* Optionnel pour le déploiement : un compte Vercel (CLI `vercel` ou variable `VERCEL_TOKEN`).
* Optionnel pour l'IA en production : une clé API Gemini (`GEMINI_API_KEY`) placée côté serveur uniquement dans `.env`.

### 2.2 Installer SiteGenAI

Depuis la racine du dossier `SiteGenAI` :

```bash
python3 -m venv .venv
source .venv/bin/activate        # Sous Windows PowerShell : .venv\Scripts\Activate.ps1
pip install -e .
```

Vérifiez que la commande `sitegenai` est active :

```bash
sitegenai --version
```

Résultat attendu :

```text
SiteGenAI 1.0.0
```

Pour afficher l'aide générale ou l'aide d'une sous-commande précise :

```bash
sitegenai --help
sitegenai generate --help
```

---

## Chapitre 3 — Créer et lancer votre premier site en 5 minutes

### Étape 1 : Générer un fichier de départ `.kivy`

```bash
mkdir atelier_demo && cd atelier_demo
sitegenai init mon_client.kivy
```

La CLI crée `mon_client.kivy` contenant une configuration complète prête à l'emploi (page d'accueil, variables tarifaires, produits, simulateur de devis, FAQ, base de connaissance chatbot et formulaire de contact).

### Étape 2 : Valider le fichier source

Avant toute génération, contrôlez la cohérence du fichier :

```bash
sitegenai validate mon_client.kivy
```

Sortie JSON attendue :

```json
{
  "valide": true,
  "site": "Mon Entreprise",
  "pages": 1,
  "variables": 2,
  "langues": [],
  "traductions": 0,
  "score_seo": 70,
  "score_aeo": 90
}
```

### Étape 3 : Générer le projet web (Django par défaut)

```bash
sitegenai generate mon_client.kivy -o ./site_django
```

> **Note :** Pour obtenir une version Flask plus légère à la place de Django, ajoutez simplement `--backend flask` :
> ```bash
> sitegenai generate mon_client.kivy -o ./site_flask --backend flask
> ```

Inspectez l'arborescence créée dans `./site_django/` :

```text
site_django/
├── api/index.py                 # Point d'entrée WSGI pour Vercel
├── core/
│   ├── admin.py                 # Modèles exposés dans Django /admin/
│   ├── migrations/0001_initial.py
│   ├── models.py                # Produit, PageSite, Traduction, QuoteRecord...
│   ├── urls.py                  # Routes publiques, APIs et /dashboard
│   └── views.py                 # Rendu SSR SEO/AEO + APIs
├── site_engine/                 # Moteur autonome copié (formules, SEO, i18n, styles, chatbot)
├── site_project/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── static/
│   ├── css/animations3d.css
│   └── js/{site.js, dashboard.js}
├── templates/
│   ├── site_django.html
│   └── dashboard_django.html
├── .env.example
├── manage.py
├── requirements.txt
├── site.kivy
├── site_bundle.json
├── sitemap.xml
├── robots.txt
├── llms.txt
└── vercel.json
```

### Étape 4 : Lancer le site en local

Installez les dépendances du projet généré (si ce n'est pas déjà fait dans votre environnement virtuel), puis lancez :

```bash
pip install -r ./site_django/requirements.txt
cp ./site_django/.env.example ./site_django/.env
sitegenai dev ./site_django --port 8000
```

La commande `sitegenai dev` détecte automatiquement `manage.py`, exécute `python manage.py migrate --noinput` et démarre le serveur Django sur le port `8000`.

Ouvrez ensuite dans votre navigateur :

* `http://localhost:8000/` — Le site public responsive avec effets 3D, devis et bulle chatbot.
* `http://localhost:8000/dashboard` — L'éditeur visuel propriétaire façon Notion.
* `http://localhost:8000/admin/` — L'administration native Django (après avoir créé un superutilisateur via `python site_django/manage.py createsuperuser`).
* `http://localhost:8000/sitemap.xml`, `/robots.txt`, `/llms.txt` — Les fichiers d'indexation Search & IA.

---

## Chapitre 4 — Maîtriser la syntaxe imbriquée (`.kivy`) et les formats `.txt` / `.json`

### 4.1 Les 4 règles d'or du format `.kivy`

1. **Indentation stricte de 2 espaces par niveau** (`niveau 0`, `2 espaces`, `4 espaces`, `6 espaces`…).
   * Les tabulations (`\t`) et les indentations impaires (1, 3, 5 espaces…) lèvent immédiatement une erreur `INDENTATION_INVALIDE` avec le numéro de ligne exact.
2. **Commentaires** : tout ce qui suit `#` en dehors des guillemets est ignoré.
3. **Déclarations d'en-têtes** :
   - Simple : `Hero:` ou `Page Accueil:`
   - Avec référence de composant réutilisable : `Produit PainMaison@CarteProduit:`
4. **Valeurs scalaires** :
   - Chaînes avec `:` ou espaces : placez-les entre guillemets (`"Bonjour : bienvenue"`).
   - Booléens : `true` / `oui` ou `false` / `non`.
   - Listes inline : `["un", "deux", "trois"]` ou en puces `- élément` sous un bloc.
   - Nombres décimaux : conservés sous forme exacte pour `decimal.Decimal` (pas de perte binaire `float`).

### 4.2 Hiérarchie des sections et imbrication

À la **colonne 0**, vous déclarez les métadonnées globales (`Site:`, `Theme:`, `Composant:`, `Variables:`, `CataloguePhotos:`, `BaseConnaissance:`, `Langues:`, `SEO:`, `Analytics:`, `ReseauxSociaux:`, `Chatbot:`, `BulleDiscussion:`, `Dashboard:`) puis vos `Page NomPage:`.

À l'intérieur d'une `Page`, vous pouvez imbriquer :

* Des **blocs autonomes** : `Hero`, `Titre`, `Texte`, `Image`, `Liste`, `Bouton`, `Galerie`, `Avis`, `Separateur`, `Callout`, `Contact`, `SocialFeed`.
* Des **conteneurs typés** exigeant des enfants précis :
  - `Produits:` contient uniquement des `Produit ...:`
  - `Cartes:` ou `Grille:` contient uniquement des `Carte ...:`
  - `Devis:` contient uniquement des `Champ ...:`
  - `FAQ:` contient uniquement des `Question ...:`
* Des **sous-pages** (`Page SousPage:` imbriquée dans une `Page`), qui créent leurs propres routes `/slug` !

### 4.3 Héritage des styles (`Bloc > Composant > Theme`)

Au lieu de répéter couleurs, polices et animations sur dix cartes, factorisez un `Composant` :

```kivy
Theme:
  couleur_accent: "#0F766E"
  animation_globale: glisse-haut

Composant CartePremium@Carte:
  animation: inclinaison-souris
  declencheur: survol
  rayon: 16px

Page Services:
  Cartes:
    colonnes: 3
    Carte Conseil@CartePremium:
      titre: "Audit complet"
      description: "Hérite automatiquement de CartePremium."
    Carte Urgence@CartePremium:
      titre: "Intervention 24h"
      animation: cube            # Surcharge uniquement l'effet 3D sur cette carte
      description: "Animation 'cube' à la place de 'inclinaison-souris'."
```

### 4.4 Alternatives `.txt` et `.json`

Vous pouvez également écrire un brief ultra-rapide en `.txt` (voir `examples/agence_digitale.txt`) et le convertir vers `.kivy` ou `.json` à tout moment :

```bash
sitegenai export examples/agence_digitale.txt --to kivy -o agence.kivy
sitegenai export agence.kivy --to json -o agence.json
```

---

## Chapitre 5 — Construire une vitrine client complète pas à pas

Créons maintenant un nouveau fichier `studio.kivy` illustrant **tous les blocs clés** : catalogue photos centralisé, grille de cartes, galerie, avis, callout, réseaux sociaux et sous-page.

Créez `studio.kivy` avec le contenu suivant :

```kivy
Site: Studio Architecture Nord
  slogan: "Rénovation énergétique et architecture d'intérieur à Lille"
  description: "Conception de plans 3D, suivi de chantier et estimation budgétaire en ligne dans les Hauts-de-France."
  domaine: https://studio-nord.vercel.app
  langue: fr
  email: bonjour@studio-nord.fr
  telephone: "+33 3 20 00 11 22"
  adresse: "14 Rue Nationale, 59000 Lille"
  devise: EUR
  symbole_devise: €

Theme:
  nom: Minéral & Bois
  mode: clair
  couleur_fond: "#F8FAFC"
  couleur_surface: "#FFFFFF"
  couleur_texte: "#0F172A"
  couleur_accent: "#1D4ED8"
  police_titre: Plus Jakarta Sans
  police_texte: DM Sans
  animation_globale: glisse-haut

CataloguePhotos:
  Photo salon_lille:
    url: https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?w=1200
    alt: "Salon lumineux rénové avec parquet chêne"
  Photo cuisine_bois:
    url: https://images.unsplash.com/photo-1556911220-bff31c812dba?w=1200
    alt: "Cuisine ouverte sur mesure en bois et pierre"

Composant CarteService@Carte:
  animation: inclinaison-souris
  declencheur: survol

Page Accueil:
  slug: accueil
  description: "Architecte d'intérieur à Lille : plans 3D, rénovation clé en main et simulateur de budget."

  Hero:
    titre: "Transformez votre habitat avec des plans précis et un budget maîtrisé"
    sous_titre: "De l'esquisse 3D jusqu'à la remise des clés dans toute la métropole lilloise."
    bouton_texte: Simuler mon budget
    bouton_lien: "#devis"
    photo: salon_lille
    animation: inclinaison-souris

  Cartes:
    titre: Notre méthode en 3 étapes
    sous_titre: Processus transparent
    colonnes: 3
    Carte Etape1@CarteService:
      numero: "01"
      titre: Visite & relevé
      badge: Jour 1
      description: "Prise de cotes complète et analyse thermique sur place."
      - Relevé laser complet
      - Étude de faisabilité
    Carte Etape2@CarteService:
      numero: "02"
      titre: Avant-projet 3D
      badge: Semaine 2
      animation: zoom-3d
      description: "Vues réalistes, planches matériaux et chiffrage détaillé."
      - 2 variantes d'aménagement
      - Budget poste par poste
    Carte Etape3@CarteService:
      numero: "03"
      titre: Suivi de chantier
      badge: Clé en main
      animation: bascule
      bouton_texte: Prendre rendez-vous
      bouton_lien: "#contact"
      description: "Coordination des artisans jusqu'à la réception finale."

  Galerie:
    titre: Réalisations récentes
    colonnes: 2
    photos: ["salon_lille", "cuisine_bois"]
    animation: zoom

  Avis:
    auteur: Claire & Thomas D.
    role: Propriétaires à Marcq-en-Barœul
    commentaire: "Délais respectés au jour près et aucune mauvaise surprise sur la facture finale."
    resultat: "-38% sur la facture énergétique"
    animation: retourne
    declencheur: clic

  Callout:
    titre: Visite conseil offerte
    texte: "Premier échange sur site de 45 minutes sans engagement dans un rayon de 30 km."
    animation: bascule

  SocialFeed:
    titre: Nos chantiers en images
    description: "Suivez l'avancement hebdomadaire de nos rénovations."
    plateformes: ["Instagram", "LinkedIn"]
    cta_texte: "Liens suivis automatiquement avec balises UTM."

  Contact:
    titre: Parlez-nous de votre projet
    bouton_texte: Envoyer ma demande

  Page Realisations:
    slug: realisations
    titre: Réalisations
    description: "Découvrez nos rénovations d'appartements et maisons à Lille."
    Titre:
      texte: "Études de cas détaillées"
      sous_titre: "Avant / après et performances énergétiques obtenues."
    Image:
      photo: cuisine_bois
      legende: "Cuisine ouverte sur séjour — Quartier Vauban, Lille."
```

Validez immédiatement ce fichier :

```bash
sitegenai validate studio.kivy
```

> **Point clé :** Remarquez que `photo: salon_lille` et `photos: ["salon_lille", "cuisine_bois"]` référencent directement les identifiants déclarés dans `CataloguePhotos:`. Si vous écrivez un identifiant inexistant, `validate` le détecte aussitôt avec l'erreur `PHOTO_INCONNU`.

---

## Chapitre 6 — Mettre en scène vos pages avec les effets CSS 3D et les animations

Chaque bloc généré est encapsulé dans Tailwind CSS avec un conteneur de perspective (`perspective: 1200px`) et une couche interne `.sg-3d-inner` pilotée en CSS GPU + Vanilla JavaScript.

### 6.1 Choisir son effet 3D

| Valeur `animation:` | Effet produit | Meilleur usage |
| --- | --- | --- |
| `inclinaison-souris` | Suit le pointeur en 3D en temps réel (`rotateX`/`rotateY` + `translateZ`). | Cartes produits, `Hero`, `Carte` |
| `zoom-3d` | Avance le bloc vers le visiteur (`translate3d(0, -6px, 28px)`). | Cartes de méthode, galeries |
| `cube` | Extrusion angulaire avec ombre profonde. | Offres phares, mises en avant |
| `retourne` | Rotation 3D marquée (`rotateY(12deg)`). | Témoignages `Avis`, cartes cliquables |
| `bascule` | Bascule en perspective par le haut (`rotateX(-7deg)`). | `Callout`, cartes étapes |
| `tourne` | Rotation continue douce (si `declencheur: auto`) ou au survol. | Badges ou visuels isolés |

### 6.2 Choisir quand l'effet se déclenche (`declencheur:`)

* `survol` *(défaut)* : au passage de la souris (et au toucher mobile).
* `clic` : au clic de l'utilisateur (bascule l'état actif `.sg-is-active`).
* `auto` : tourne en boucle continue (recommandé pour `tourne`, `flotte`, `pulse`).

### 6.3 Utiliser un sous-bloc `Style:` dédié

Lorsque vous voulez combiner couleur, espacement et animation sur un seul bloc sans créer de `Composant` :

```kivy
  Callout:
    titre: Offre de lancement
    texte: "Audit thermique inclus ce mois-ci."
    Style:
      animation: bascule
      declencheur: survol
      couleur_accent: "#059669"
      rayon: 18px
```

> Les utilisateurs ayant activé `prefers-reduced-motion: reduce` dans leur système bénéficient automatiquement d'un rendu statique accessible sans mouvement brusque.

---

## Chapitre 7 — Calculs exacts `Decimal`, variables et simulateur de devis

En Python, les flottants (`float`) provoquent des imprécisions d'arrondi (`0.1 + 0.2 = 0.30000000000000004`). **SiteGenAI** évalue **toutes les variables et formules** en `decimal.Decimal` exact côté serveur.

### 7.1 Déclarer des variables globales et les interpoler partout

Ajoutez dans `studio.kivy` :

```kivy
Variables:
  Variable prix_etude_m2:
    valeur: 45.00
    unite: €
    description: Tarif conception au m²
  Variable forfait_dossier:
    valeur: 350.00
    unite: €
    description: Frais administratifs et plans
```

Vous pouvez maintenant écrire `{prix_etude_m2}` ou `{forfait_dossier}` dans :
* les formules de `Produit` (`formule: "{prix_etude_m2} * 80"`) ;
* les formules de `Devis` ;
* les textes de `Hero`, `Titre`, `Texte`, `Liste`, `Produit.description`, `Cartes`/`Carte`, `FAQ`/`Question`, `Callout` et `Avis`.

Si vous modifiez plus tard `prix_etude_m2` dans `/dashboard`, **tout le site, le devis et le chatbot se mettent à jour instantanément**.

### 7.2 Ajouter un simulateur de devis avec champs numériques et liste déroulante

Dans `Page Accueil:`, ajoutez ce bloc `Devis:` :

```kivy
  Devis:
    titre: Estimer mon projet
    description: "Calcul instantané avec base {prix_etude_m2} €/m² et dossier fixe {forfait_dossier} €."
    formule: "{surface} * {prix_etude_m2} * {coefficient_niveau} + {forfait_dossier}"
    bouton_texte: Calculer & enregistrer mon devis
    Champ surface:
      label: Surface à rénover
      type: nombre
      defaut: 65
      min: 10
      max: 500
      unite: m²
    Champ coefficient_niveau:
      label: Niveau d'accompagnement
      type: choix
      options: [{"valeur": "1.0", "label": "Esquisse & Plans 3D (x1.0)"}, {"valeur": "1.6", "label": "Mission complète + Chantier (x1.6)"}]
```

Côté visiteur :
1. Chaque changement de valeur appelle `POST /api/devis/calculer` et affiche le résultat exact en temps réel.
2. À l'envoi du formulaire, `POST /api/devis` enregistre un `QuoteRecord` en base de données avec la formule figée et toutes les valeurs d'entrée (`snapshot_json`) pour traçabilité commerciale.

---

## Chapitre 8 — Traduire le site avec la barre des langues et un fichier CSV

**SiteGenAI** génère automatiquement la barre des langues (`?lang=en`, `?lang=fr`, `?lang=es`, etc.), les balises SEO `<link rel="alternate" hreflang="...">` et les réponses multilingues du chatbot à partir d'un simple tableur CSV.

### 8.1 Extraire automatiquement un CSV modèle depuis votre `.kivy`

```bash
sitegenai i18n-extract studio.kivy -o studio_traductions.csv
```

La commande inspecte toutes vos pages, titres, boutons, produits, FAQ et avis, et crée `studio_traductions.csv` avec les colonnes par défaut :

```csv
ID,Anglais,Français,Espagnol,Portugais
```

Vous pouvez aussi spécifier vos propres colonnes :

```bash
sitegenai i18n-extract studio.kivy --langs Anglais Français Allemand Italien -o studio_traductions.csv
```

### 8.2 Remplir et matcher le CSV

Exemple de contenu CSV (`studio_traductions.csv`) :

```csv
ID,Anglais,Français,Espagnol,Portugais
accueil_titre,Home,Accueil,Inicio,Início
hero_cta,Estimate my budget,Simuler mon budget,Simular mi presupuesto,Simular o meu orçamento
callout_offre,Free consultation visit,Visite conseil offerte,Visita de asesoramiento gratuita,Visita de consultoria gratuita
```

Deux modes de correspondance fonctionnent simultanément :
1. **Matching automatique par texte source** : dès que `"Simuler mon budget"` (dans votre `.kivy`) correspond exactement à une cellule d'une ligne du CSV, SiteGenAI le traduit automatiquement dans toutes les autres colonnes !
2. **Matching explicite par identifiant** : vous pouvez aussi écrire `bouton_texte: "@t:hero_cta"` (ou `"{t:hero_cta}"`) directement dans votre `.kivy`.

### 8.3 Générer et tester le site multilingue

Liez le CSV soit via la ligne de commande :

```bash
sitegenai validate studio.kivy --csv studio_traductions.csv
sitegenai generate studio.kivy --csv studio_traductions.csv -o ./site_studio
```

Soit directement dans le `.kivy` :

```kivy
Langues:
  actif: true
  defaut: fr
  fichier_csv: ./studio_traductions.csv
```

Lancez le serveur puis testez les sélecteurs de langues dans la barre d'en-tête (`?lang=en`, `?lang=fr`, `?lang=es`, `?lang=pt`). Les balises `<html lang="...">`, les liens `<a href="/?lang=...">`, la page publique et le chatbot basculent ensemble.

---

## Chapitre 9 — Modifier le site côté client : Dashboard Notion (`/dashboard`) et Django `/admin/`

Une fois le site livré à votre client, il n'a **plus besoin de toucher au fichier `.kivy` ni au code** pour administrer son site au quotidien.

### 9.1 Première connexion au `/dashboard`

1. Rendez-vous sur `http://localhost:8000/dashboard`.
2. Si la variable d'environnement `DASHBOARD_ADMIN_PASSCODE` n'a pas été pré-remplie, le dashboard vous invite au premier lancement à **définir le code secret propriétaire** (chiffré par `scrypt` en base de données, session signée HMAC-SHA256 en cookie `HttpOnly`).
3. Connectez-vous pour accéder aux 6 onglets de gestion.

### 9.2 Éditer le site façon Notion (page par page & bloc par bloc)

Dans l'onglet **Pages (Notion)** :
* **Barre latérale gauche** : sélectionnez n'importe quelle page, créez une **+ Nouvelle page**, modifiez son **titre**, son **slug** d'URL et sa **méta description SEO**, ou masquez-la du menu.
* **Édition bloc par bloc** :
  - Cliquez directement sur le titre ou le texte de n'importe quel bloc pour le modifier en direct.
  - Utilisez les boutons `+ Hero`, `+ Titre`, `+ Texte`, `+ Cartes`, `+ Produits`, `+ Callout`, `+ FAQ`, `+ Devis`, `+ Avis`, `+ Contact` ou tapez **`/`** (ex. `/cartes`, `/produits`, `/faq`) dans un bloc texte vide pour afficher le menu slash.
  - Réorganisez les blocs par glisser-déposer (`⋮⋮`) ou avec `↑` / `↓`, dupliquez-les, changez l'**animation 3D** bloc par bloc via le sélecteur dédié.
  - Raccourcis clavier disponibles : `Entrée` (nouveau bloc), `Tab` / `Shift+Tab` (indenter), `Ctrl+Z` / `Ctrl+Shift+Z` (annuler / rétablir).
  - Chaque suppression va dans la **Corbeille** (restaurable) et vous pouvez enregistrer des **Versions** nommées pour revenir en arrière à tout moment.

### 9.3 Ajouter et modifier des produits directement

Deux options synchronisées avec le même stockage :
* **Dans `/dashboard` -> onglet « Produits & Catalogue »** : formulaire rapide pour ajouter un produit (nom, prix ou formule `Decimal`, unité, catégorie, page cible, URL photo, description, animation 3D) ou éditer/supprimer un produit existant.
* **Dans Django `/admin/` (`Produit`)** : interface d'administration Django standard permettant d'éditer en liste prix, disponibilité, badge et ordre d'affichage. Toute sauvegarde dans `/admin/` met instantanément à jour le site public !

### 9.4 Modifier les langues et le CSV en ligne

* **Dans `/dashboard` -> onglet « Langues & CSV »** :
  - Modifiez chaque cellule directement dans le tableau, ajoutez une nouvelle clé `ID` ou une nouvelle colonne de langue (ex. `Allemand`).
  - Importez un nouveau fichier `.csv` ou téléchargez le CSV à jour en 1 clic.
* **Dans Django `/admin/` (`Traduction`)** : éditez ou ajoutez directement les entrées de traduction multilingues.

---

## Chapitre 10 — Audit SEO/AEO, Chatbot IA, Monitoring et Déploiement Vercel

### 10.1 Auditer le SEO et l'AEO avant déploiement

```bash
sitegenai seo-audit studio.kivy
```

La CLI calcule deux scores déterministes sur 100 (`score_seo` et `score_aeo`) et liste les recommandations concrètes (par exemple : ajouter au moins 3 questions FAQ, enrichir un résumé à plus de 250 mots, renseigner les `mots_cles_cibles`). Ces mêmes recommandations s'affichent dans `/dashboard` -> **SEO / AEO & Monitoring**, avec bouton d'exécution assistée en 1 clic.

### 10.2 Activer le Chatbot IA et les intégrations Analytics / Réseaux Sociaux

Éditez le fichier `.env` du projet généré (ou les *Environment Variables* sur Vercel) :

```env
GEMINI_API_KEY=votre_cle_gemini
DATABASE_URL=postgres://utilisateur:motdepasse@hote:5432/base  # Recommandé en production Vercel
DJANGO_SECRET_KEY=une_longue_chaine_aleatoire_unique
SESSION_SECRET=une_autre_chaine_aleatoire_unique

# Optionnels — Monitoring réel (zéro donnée simulée si non configuré)
GA4_MEASUREMENT_ID=G-XXXXXXXXXX
GA4_API_SECRET=...
GA4_PROPERTY_ID=123456789
GSC_SITE_URL=https://votre-domaine.fr/
GOOGLE_ACCESS_TOKEN=...
SOCIAL_WEBHOOK_URL=https://hook.eu1.make.com/...
```

> **Important :** Sur Vercel, le système de fichiers est éphémère hors `/tmp`. Pour conserver durablement les modifications effectuées depuis `/dashboard`, `/admin/`, les devis et messages clients, configurez `DATABASE_URL` vers une base PostgreSQL (Neon, Supabase, etc.).

### 10.3 Déployer en production sur Vercel

Vous pouvez déployer soit dès la génération :

```bash
sitegenai generate studio.kivy --csv studio_traductions.csv -o ./site_studio --zip --deploy --name studio-nord
```

Soit après coup depuis le dossier généré :

```bash
sitegenai deploy ./site_studio --prod --name studio-nord
```

*(Ajoutez `--preview` pour créer une URL de prévisualisation avant la mise en production.)*

---

## Pour aller plus loin

* Consultez [`docs.md`](./docs.md) pour la **Référence technique complète** : signature de toutes les commandes CLI, liste exhaustive des 15 sections racine et des 22 types de blocs, règles exactes du moteur `Decimal`, et référence de toutes les routes HTTP/JSON.
* Parcourez les fichiers prêts à tester dans `examples/` : `boulangerie.kivy`, `agence_digitale.txt` et `traductions.csv`.
