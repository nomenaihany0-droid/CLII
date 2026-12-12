# Documentation technique de référence — SiteGenAI

**Version du document :** `1.0.0` · **Python requis :** `>= 3.10` · **Backends générés :** Django *(défaut)* / Flask

**SiteGenAI** est un générateur en ligne de commande (CLI) qui transforme un fichier descriptif structuré (`.kivy`, `.txt` ou `.json`) et un tableur de traductions optionnel (`.csv`) en une application web autonome prête pour la production (**Django** avec ORM + `/admin/` natif, ou **Flask**), dotée d'une interface publique **Tailwind CSS + CSS 3D + Vanilla JavaScript**, d'un éditeur client **façon Notion** (`/dashboard`), d'un moteur de calcul exact en `decimal.Decimal`, d'une couche **SEO/AEO** complète (`Schema.org`, `sitemap.xml`, `robots.txt`, `llms.txt`), d'un **Chatbot IA** double-mode et d'une configuration **Vercel** prête à déployer.

> **Nouveau sur SiteGenAI ?** Suivez d'abord le guide pratique progressif dans le **[Tutoriel officiel (`TUTORIAL.md`)](./TUTORIAL.md)**.

---

## Table des matières

1. [Architecture générale et cycle de vie](#1-architecture-générale-et-cycle-de-vie)
2. [Référence de l'interface CLI (`sitegenai`)](#2-référence-de-linterface-cli-sitegenai)
3. [Formats d'entrée et grammaire du langage `.kivy`](#3-formats-dentrée-et-grammaire-du-langage-kivy)
4. [Référence des sections racine (`ROOT_SECTIONS`)](#4-référence-des-sections-racine-root_sections)
5. [Référence des types de blocs (`BLOCK_TYPES`)](#5-référence-des-types-de-blocs-block_types)
6. [Système de styles, CSS 3D et animations 2D](#6-système-de-styles-css-3d-et-animations-2d)
7. [Moteur de formules exactes `Decimal` et variables](#7-moteur-de-formules-exactes-decimal-et-variables)
8. [Internationalisation (`i18n`), barre des langues et CSV](#8-internationalisation-i18n-barre-des-langues-et-csv)
9. [Administration client : Dashboard Notion & Django `/admin/`](#9-administration-client--dashboard-notion--django-admin)
10. [SEO, AEO, Chatbot IA, Monitoring et Référence API HTTP](#10-seo-aeo-chatbot-ia-monitoring-et-référence-api-http)
11. [Variables d'environnement et déploiement Vercel](#11-variables-denvironnement-et-déploiement-vercel)
12. [Catalogue des codes d'erreur (`SiteGenError`)](#12-catalogue-des-codes-derreur-sitegenerror)

---

## 1. Architecture générale et cycle de vie

### 1.1 Pipeline de traitement

```text
  Source (.kivy | .txt | .json) ──► parse_file() ──► validate_bundle()
                                                           │
  Traductions (.csv) ─────────────► parser_csv_traductions() ──► Bundle canonique JSON
                                                           │
                                                           ▼
                                            generer_projet_site(backend="django" | "flask")
                                                           │
                         ┌─────────────────────────────────┴─────────────────────────────────┐
                         ▼                                                                   ▼
              Projet Django autonome                                              Projet Flask autonome
   manage.py + site_project/ + core/ + site_engine/                           app.py + site_engine/ + sqlite3
```

### 1.2 Structure exacte d'un projet généré

#### Backend `django` *(défaut)*

| Chemin relatif | Rôle |
| --- | --- |
| `manage.py` | Point d'entrée CLI Django (`migrate`, `createsuperuser`, `runserver`). |
| `site_project/settings.py` | Configuration Django, `WhiteNoise`, SQLite local (`data/db.sqlite3`) ou PostgreSQL via `DATABASE_URL` (et `/tmp/db.sqlite3` en fallback Vercel). |
| `site_project/urls.py` | Routeur racine : monte `/admin/` puis `core.urls`. |
| `site_project/wsgi.py` | Application WSGI pour déploiement serveur et Vercel. |
| `core/models.py` | 10 modèles ORM : `SiteState`, `PageSite`, `Produit`, `Traduction`, `QuoteRecord`, `ContactMessage`, `VersionSnapshot`, `TrashItem`, `SocialPost`, `SettingSecret`. |
| `core/admin.py` | Enregistrement complet dans `/admin/` avec synchronisation automatique vers `SiteState` lors des modifications de `Produit`, `PageSite` et `Traduction`. |
| `core/views.py` | Rendu SSR public multi-pages, `_prepare_blocks_for_render()`, `sitemap.xml`, `robots.txt`, `llms.txt` et toutes les APIs JSON. |
| `core/migrations/0001_initial.py` | Migration initiale prête à appliquer sans `makemigrations`. |
| `site_engine/` | Copie autonome des modules `errors.py`, `models.py`, `formules.py`, `styles.py`, `seo_aeo.py`, `monitoring.py`, `chatbot.py`, `i18n.py`. |
| `templates/site_django.html` | Template public Django (Tailwind CSS + JSON-LD + `hreflang` + barre des langues + chatbot). |
| `templates/dashboard_django.html` | Interface propriétaire `/dashboard` façon Notion. |
| `static/css/animations3d.css` | Perspective 3D, keyframes 2D et accessibilité `prefers-reduced-motion`. |
| `static/js/site.js`, `dashboard.js` | Contrôleurs Vanilla JS uniquement (0 framework frontend externe). |
| `site_bundle.json`, `site.kivy` | État initial canonique et source DSL conservée. |
| `sitemap.xml`, `robots.txt`, `llms.txt` | Copies statiques de référence générées au build. |
| `api/index.py`, `vercel.json`, `.vercelignore` | Configuration Vercel `@vercel/python`. |
| `requirements.txt`, `.env.example`, `README.md` | Dépendances (`Django`, `whitenoise`, `psycopg2-binary`, `dj-database-url`, `python-dotenv`) et modèle d'environnement. |

#### Backend `flask` *(`--backend flask`)*

Remplace `manage.py`, `site_project/` et `core/` par :
* `app.py` : application Flask + persistance SQLite (`data/sitegenai.db` ou `/tmp/sitegenai_runtime.db` sous Vercel) ;
* `templates/site.html` et `templates/dashboard.html` : templates Jinja2 ;
* `api/index.py` et `vercel.json` : point d'entrée WSGI Flask pour Vercel ;
* `requirements.txt` : `Flask>=3.0.0`, `Werkzeug>=3.0.0`, `python-dotenv>=1.0.0`.

---

## 2. Référence de l'interface CLI (`sitegenai`)

Syntaxe générale :

```bash
sitegenai [--version] <commande> [arguments] [options]
```

### 2.1 `sitegenai init`

Crée un fichier `.kivy` complet prêt à personnaliser (`STARTER_KIVY`).

```bash
sitegenai init [fichier] [--force]
```

| Paramètre | Défaut | Description |
| --- | --- | --- |
| `fichier` | `mon_site.kivy` | Chemin du fichier à créer. |
| `--force` | `False` | Écrase le fichier cible s'il existe déjà. |

### 2.2 `sitegenai validate`

Analyse et valide la syntaxe, l'indentation, les propriétés autorisées, les références de composants et photos, les variables et formules `Decimal`, ainsi qu'un CSV optionnel. Retourne un résumé JSON sur `stdout` (code de sortie `0`) ou l'erreur structurée sur `stderr` (code `1`).

```bash
sitegenai validate <fichier> [--format {auto,kivy,texte,json}] [--csv CHEMIN_CSV]
```

### 2.3 `sitegenai generate`

Génère le projet complet prêt à exécuter et à déployer.

```bash
sitegenai generate <fichier> [-o DOSSIER] [--backend {django,flask}] [--format {auto,kivy,texte,json}] [--csv CHEMIN_CSV] [--zip] [--deploy] [--preview] [--name NOM]
```

| Option | Défaut | Description |
| --- | --- | --- |
| `-o`, `--output` | `./site_genere` | Dossier de destination du projet généré. |
| `--backend` | `django` | Framework Python généré (`django` ou `flask`). |
| `--format` | `auto` | Format d'entrée (`auto` détecte d'après l'extension ou le contenu). |
| `--csv` | `None` | Table CSV multilingue à fusionner dans le bundle. |
| `--zip` | `False` | Crée en plus `<output>.zip` sans `data/`, `.env`, `staticfiles/` ni `__pycache__/`. |
| `--deploy` | `False` | Lance immédiatement le déploiement Vercel après génération. |
| `--preview` | `False` | Combiné à `--deploy`, déploie en prévisualisation au lieu de `--prod`. |
| `--name` | `None` | Nom du projet sur Vercel. |

### 2.4 `sitegenai seo-audit`

Exécute l'analyseur SEO/AEO sans générer de fichiers et affiche le rapport JSON détaillé (`score_seo`, `score_aeo`, `score_global`, `mots_indexes`, `seo_checks`, `aeo_checks`, `recommandations`).

```bash
sitegenai seo-audit <fichier> [--format {auto,kivy,texte,json}]
```

### 2.5 `sitegenai export`

Convertit bidirectionnellement une source validée entre les trois formats supportés.

```bash
sitegenai export <fichier> [--to {kivy,texte,json}] [-o FICHIER_SORTIE]
```

### 2.6 `sitegenai i18n-extract`

Extrait tous les textes traduisibles (titres de pages, métadonnées, blocs, produits, questions FAQ, cartes, avis) vers un CSV prêt à traduire.

```bash
sitegenai i18n-extract <fichier> [-o FICHIER_CSV] [--langs LANG1 LANG2 ...]
```

| Option | Défaut | Description |
| --- | --- | --- |
| `-o`, `--output` | `stdout` | Chemin du fichier CSV généré. |
| `--langs` | `Anglais Français Espagnol Portugais` | Liste des colonnes de langues ajoutées après `ID`. |

### 2.7 `sitegenai dev`

Démarre un serveur local. Pour un projet Django (`manage.py`), exécute d'abord `migrate --noinput` puis `runserver 0.0.0.0:<port>`. Pour Flask (`app.py`), exécute directement `app.py` avec `PORT`.

```bash
sitegenai dev [dossier] [--port PORT]
```

*Défauts :* `dossier = ./site_genere`, `--port = 5000`.

### 2.8 `sitegenai deploy`

Déploie un projet généré sur Vercel via la CLI `vercel` (prioritaire) ou l'API REST Vercel (`VERCEL_TOKEN`).

```bash
sitegenai deploy [dossier] [--preview] [--name NOM] [--token JETON]
```

---

## 3. Formats d'entrée et grammaire du langage `.kivy`

### 3.1 Règles lexicales et syntaxiques de `.kivy`

1. **Indentation :** exactement **2 espaces** par niveau d'imbrication (`niveau = espaces // 2`). Toute tabulation ou indentation impaire lève `ParseError(code="INDENTATION_INVALIDE")`. Un saut supérieur à `+1` niveau par rapport à la ligne précédente est interdit.
2. **Commentaires :** `#` hors chaîne de caractères (`"..."` ou `'...'`).
3. **Déclaration de bloc ou section :**
   ```text
   <Type>[ <Nom>][@<Composant>]:
   ```
   Exemples : `Theme:`, `Page Accueil:`, `Composant CarteProduit@Produit:`, `Produit Pain@CarteProduit:`.
4. **Propriété clé/valeur :**
   ```text
   <cle>: <valeur>
   ```
   *Booléens reconnus :* `true`, `oui` $\rightarrow$ `True` ; `false`, `non` $\rightarrow$ `False`.
   *Listes inline :* `["a", "b"]` (JSON ou séparées par virgules).
   *Puces enfant :* `- <valeur>` sous un bloc `Liste`, `Carte`, `Galerie` (remplit `photos`), `BaseConnaissance` ou `Chatbot` (remplit `suggestions`).
   *Nombres décimaux :* toute chaîne correspondant à `-?\d+\.\d+` est **conservée en chaîne exacte** (jamais convertie en `float`) pour préserver la précision `Decimal`.
5. **Sous-bloc de style :** un enfant nommé `Style:` dans n'importe quel bloc permet de regrouper les propriétés visuelles (`STYLE_ALLOWED_PROPS`).

### 3.2 Règles d'imbrication strictes

| Enfant | Parent(s) autorisé(s) |
| --- | --- |
| `Variable` | `Variables` uniquement |
| `Produit` | `Produits` uniquement |
| `Champ` | `Devis` uniquement |
| `Question` | `FAQ` uniquement |
| `Carte` | `Cartes` ou `Grille` uniquement |
| `Page` | Racine (colonne 0) ou une autre `Page` (sous-page) |
| Tous les autres `BLOCK_TYPES` | `Page` |

### 3.3 Formats alternatifs `.txt` et `.json`

* **Format texte (`.txt`)** : supporte les en-têtes colonne 0 (`Site:`, `Description:`, `Email:`, `Domaine:`, `Accent:`/`Couleur_accent:`), les titres de pages (`Page <Titre>:` ou `# <Titre>`), les produits sur une ligne (`- Nom | Prix | Description`) et les puces simples (`- texte`).
* **Format JSON (`.json`)** : représente directement le dictionnaire canonique (clés `site`, `theme`, `composants`, `variables`, `catalogue_photos`, `base_connaissance`, `seo`, `analytics`, `reseaux_sociaux`, `chatbot`, `bulle_discussion`, `dashboard`, `i18n`, `pages`). Tout bundle JSON est soumis à `validate_bundle()`.

---

## 4. Référence des sections racine (`ROOT_SECTIONS`)

Les 15 identifiants racine autorisés à la colonne 0 sont :

| Section | Rôle et propriétés principales |
| --- | --- |
| `Site [Nom]:` | Identité globale : `nom`, `slogan`, `description`, `domaine`, `langue` (`fr`), `email`, `telephone`, `adresse`, `devise` (`EUR`), `symbole_devise` (`€`), `type_organisation` (`LocalBusiness`). |
| `Theme [Nom]:` | Charte globale : `nom`, `mode` (`clair`/`sombre`), `couleur_fond`, `couleur_surface`, `couleur_texte`, `couleur_accent`, `couleur_bordure`, `police_titre`, `police_texte`, `rayon`, `ombre`, `espacement`, `alignement`, `animation_globale`. |
| `Composant Nom@Type:` | Modèle de style réutilisable acceptant `STYLE_ALLOWED_PROPS` + `variante`, `badge`, `classe`. |
| `Variables:` | Contient des enfants `Variable <nom>:` avec `valeur`, `unite`, `description` (ou `nom: valeur` direct). |
| `CataloguePhotos:` | Contient des paires `id: url` ou des enfants `Photo <id>:` avec `url` et `alt`. Référencé par les propriétés `photo`/`image`/`photos` des blocs. |
| `BaseConnaissance:` | Fiches métiers indexées pour le Chatbot et `llms.txt` (`Entree <Nom>:` avec `categorie`, `contenu`, ou puces `- info`). |
| `Langues:` / `Traductions:` | Active l'i18n : `actif`, `defaut` (`langue_defaut`), `fichier_csv`, `langues` (liste), et sous-blocs d'entrées par ID. |
| `SEO:` | `auto_optimisation` (`True`), `generer_sitemap` (`True`), `generer_robots` (`True`), `generer_llms_txt` (`True`), `mots_cles_cibles`, `entites_aeo`, `ton_editorial`. |
| `Analytics:` | `ga4_measurement_id`, `ga4_property_id`, `gsc_site_url`, `suivi_evenements`, `rapport_frequence`. |
| `ReseauxSociaux:` | `plateformes` (défaut `["linkedin", "instagram", "facebook", "x"]`), `frequence_publication`, `utm_source`, `utm_medium`, `comptes`, `liens`. |
| `Chatbot:` | `actif` (`True`), `nom_assistant`, `modele` (`gemini-4-hydrogen`), `fournisseur`, `langue`, `lire_tout_le_site`, `optimiser_seo_aeo`, `surveiller_analytics`, `gerer_reseaux_sociaux`, `message_accueil`, `suggestions` (ou puces `- `). |
| `BulleDiscussion:` | Widget flottant : `active` (`True`), `position` (`bas-droite`), `couleur`, `label`. |
| `Dashboard:` | `titre` (`Espace Propriétaire`), `mode_edition` (`blocs_notion`), `sauvegarde_auto_sec` (`2`), `assistant_proprietaire` (`True`). |
| `Page [Nom]:` | Définit une page publique (voir Section 5). |

---

## 5. Référence des types de blocs (`BLOCK_TYPES`)

Toutes les propriétés autorisées ci-dessous sont vérifiées strictement par `validate_bundle()` ; toute propriété inconnue lève `PROPRIETE_INTERDITE`. Les propriétés de style (`style`, `animation`, `declencheur`) acceptées sur un bloc appliquent l'héritage `Bloc > Composant > Theme`.

| Bloc | Enfants requis | Propriétés autorisées (`BLOCK_ALLOWED_PROPS`) |
| --- | --- | --- |
| `Page` | Blocs & sous-`Page` | `slug`, `titre`, `description`, `mots_cles`, `icone`, `visible_menu`, `ordre`, `style`, `animation`, `declencheur` |
| `Hero` | — | `titre`, `sous_titre`, `texte`, `bouton_texte`, `bouton_lien`, `photo`, `image`, `badges`, `style`, `animation`, `declencheur` |
| `Titre` | — | `texte`, `niveau` (`1..4`), `sous_titre`, `style`, `animation`, `declencheur` |
| `Texte` | — | `contenu`, `texte`, `style`, `animation`, `declencheur` |
| `Image` | — | `photo`, `src`, `legende`, `alt`, `ratio`, `style`, `animation`, `declencheur` |
| `Liste` | Puces `- ` ou `Elements:` | `titre`, `elements`, `items`, `ordonnee`, `style`, `animation`, `declencheur` |
| `Bouton` | — | `texte`, `label`, `lien`, `variante`, `action`, `style`, `animation`, `declencheur` |
| `Produits` | `Produit` | `titre`, `description`, `colonnes`, `devise`, `style`, `animation`, `declencheur` |
| `Produit` | — *(sous `Produits`)* | `nom`, `description`, `prix`, `formule`, `photo`, `image`, `categorie`, `badge`, `disponible`, `unite`, `style`, `animation`, `declencheur` |
| `Devis` | `Champ` | `titre`, `description`, `formule`, `bouton_texte`, `devise`, `style`, `animation`, `declencheur` |
| `Champ` | — *(sous `Devis`)* | `nom`, `label`, `type` (`nombre`/`choix`), `defaut`, `min`, `max`, `pas`, `obligatoire`, `options`, `unite`, `placeholder` |
| `Galerie` | — *(ou `Image`)* | `titre`, `photos`, `colonnes` (`1..4`), `style`, `animation`, `declencheur` |
| `Avis` | — | `titre`, `auteur`, `role`, `entreprise`, `note`, `commentaire`, `texte`, `resultat`, `photo`, `style`, `animation`, `declencheur` |
| `Separateur` | — | `style`, `espace`, `label` |
| `Callout` | — | `titre`, `texte`, `contenu`, `variante`, `icone`, `style`, `animation`, `declencheur` |
| `Contact` | — | `titre`, `description`, `email`, `telephone`, `adresse`, `horaires`, `bouton_texte`, `champs`, `style`, `animation`, `declencheur` |
| `FAQ` | `Question` | `titre`, `description`, `style`, `animation`, `declencheur` |
| `Question` | — *(sous `FAQ`)* | `question`, `reponse`, `categorie` |
| `Cartes` / `Grille` | `Carte` | `titre`, `sous_titre`, `description`, `colonnes` (`1..4`), `variante`, `style`, `animation`, `declencheur` |
| `Carte` | Puces `- ` optionnelles | `titre`, `sous_titre`, `texte`, `description`, `contenu`, `badge`, `numero`, `icone`, `photo`, `image`, `bouton_texte`, `bouton_lien`, `lien`, `elements`, `items`, `points`, `style`, `animation`, `declencheur` |
| `SocialFeed` | — | `titre`, `plateformes`, `description`, `cta_texte`, `style`, `animation`, `declencheur` |

> **Notes de rendu :**
> - `Produits` et `Cartes`/`Grille`/`Galerie` prennent en charge 1 à 4 colonnes responsives (`colonnes: 1..4`).
> - Dans `Devis`, lorsque `type: choix`, `options` accepte aussi bien des chaînes simples (`["Standard", "Premium"]`) que des objets `{"valeur": "1.5", "label": "Urgent (+50%)"}`.

---

## 6. Système de styles, CSS 3D et animations 2D

### 6.1 Résolution hiérarchique (`resoudre_style_bloc`)

L'ordre de priorité d'application d'une propriété visuelle est :

$$\text{Bloc (props / Style:)} \;>\; \text{Composant (@Nom)} \;>\; \text{Theme}$$

### 6.2 Propriétés de style autorisées (`STYLE_ALLOWED_PROPS`)

`couleur_fond`, `couleur_texte`, `couleur_accent`, `couleur_surface`, `couleur_bordure`, `police_titre`, `police_texte`, `rayon`, `ombre`, `espacement`, `alignement`, `largeur_max`, `animation`, `declencheur`, `classe_tailwind`.

### 6.3 Les 6 effets CSS 3D (`ANIMATIONS_3D`)

Tout effet 3D ajoute automatiquement la classe `.sg-3d-stage` (`perspective: 1200px; transform-style: preserve-3d`) au conteneur et anime son enfant `.sg-3d-inner` :

| Valeur `animation` | Classe CSS générée | Transformation appliquée |
| --- | --- | --- |
| `inclinaison-souris` | `.sg-anim-inclinaison-souris` | `rotateX(var(--sg-rx)) rotateY(var(--sg-ry)) translateZ(var(--sg-tz))` piloté en `requestAnimationFrame` par Vanilla JS (`site.js`). |
| `retourne` | `.sg-anim-retourne` | `rotateY(12deg) rotateX(4deg) translateZ(10px)` (transition 520ms). |
| `bascule` | `.sg-anim-bascule` | `rotateX(-7deg) translateY(-4px)` depuis `transform-origin: center top`. |
| `tourne` | `.sg-anim-tourne` | Orbite 3D `@keyframes sgRotate3D` en mode `auto`, ou `rotateY(18deg) scale3d(1.02)` au survol/clic. |
| `zoom-3d` | `.sg-anim-zoom-3d` | `translate3d(0, -6px, 28px) scale3d(1.03, 1.03, 1.03)`. |
| `cube` | `.sg-anim-cube` | `rotateX(6deg) rotateY(-8deg) translate3d(4px, -6px, 20px)` avec ombre portée profonde. |

### 6.4 Les 10 animations 2D (`ANIMATIONS_2D`) et 3 déclencheurs

* **Animations 2D :** `aucune`, `fondu`, `glisse-haut`, `glisse-bas`, `glisse-gauche`, `glisse-droite`, `zoom`, `rebond`, `flotte`, `pulse`.
* **Déclencheurs (`declencheur`) :**
  - `survol` *(défaut)* : `.sg-trig-survol` (actif au `:hover` / toucher).
  - `clic` : `.sg-trig-clic` (bascule `.sg-is-active` au clic via `site.js`).
  - `auto` : `.sg-trig-auto` (lecture continue pour `tourne`, `flotte`, `pulse`).

---

## 7. Moteur de formules exactes `Decimal` et variables

Implémenté dans `site_engine/formules.py` via un évaluateur AST sécurisé (`ast.parse(..., mode="eval")`) sans aucun appel `eval()` arbitraire.

* **Précision :** toutes les valeurs numériques sont converties via `to_decimal()` (`decimal.Decimal`, virgule `,` normalisée en `.`), et le résultat final est arrondi à 2 décimales avec `ROUND_HALF_UP`.
* **Variables :** syntaxe `{nom_variable}` (expression régulière `[a-zA-Z_][a-zA-Z0-9_]*`). Résolues à partir de `Variables:` et, dans un bloc `Devis`, des valeurs soumises par les `Champ`.
* **Opérateurs autorisés :** `+`, `-`, `*`, `/`, `//`, `%`, `**` (exposant borné à `|e| <= 10`), signes unaires `+`/`-`.
* **Fonctions autorisées :** `min(...)`, `max(...)`, `abs(...)`, `round(val[, ndigits])`.
* **Sécurité :** toute division par zéro lève `FormulaError("ERREUR_FORMULE")`. Tout symbole inconnu lève `FormulaError("VARIABLE_INCONNUE")`.
* **Interpolation texte :** `interpoler_variables_texte()` remplace `{var}` dans `Hero`, `Titre`, `Texte`, `Liste`, `Produits`/`Produit`, `Cartes`/`Grille`/`Carte`, `Devis`, `FAQ`/`Question`, `Callout`, `Avis`, `Galerie` et `SocialFeed`.

---

## 8. Internationalisation (`i18n`), barre des langues et CSV

Implémentée dans `site_engine/i18n.py`.

### 8.1 Format du fichier CSV

* Séparateur auto-détecté : `,` ou `;` (UTF-8 avec ou sans BOM).
* En-tête : `ID` en première colonne, suivi d'un nombre illimité de colonnes de langues :

```csv
ID,Anglais,Français,Espagnol,Portugais
hero_titre,Welcome,Bienvenue,Bienvenido,Bem-vindo
```

### 8.2 Normalisation des colonnes (`normaliser_colonne_langue`)

Reconnaît nativement les variantes (casse insensible) : `Anglais`/`English`/`en` $\rightarrow$ `en`, `Français`/`Francais`/`French`/`fr` $\rightarrow$ `fr`, `Espagnol`/`Español`/`Spanish`/`es` $\rightarrow$ `es`, `Portugais`/`Português`/`Portuguese`/`pt` $\rightarrow$ `pt`, `Allemand`/`German`/`Deutsch`/`de` $\rightarrow$ `de`, `Italien`/`Italian`/`Italiano`/`it` $\rightarrow$ `it`, `Arabe`/`Arabic`/`ar` $\rightarrow$ `ar`, `Néerlandais`/`Dutch`/`nl` $\rightarrow$ `nl`. Toute autre langue (ex. `Japonais`) reçoit un code normalisé automatique.

### 8.3 Stratégie de résolution (`resoudre_texte_i18n`)

Pour chaque texte traduisible du bundle, l'ordre de recherche est :
1. Préfixe explicite `@t:<ID>`, `{{t:<ID>}}` ou `{t:<ID>}` ;
2. Correspondance directe si la valeur vaut exactement `<ID>` ;
3. **Correspondance inverse automatique** : si le texte correspond exactement à l'une des traductions présentes dans le CSV (dans n'importe quelle langue), la ligne `ID` associée est utilisée.
4. Repli automatique sur la langue par défaut (`langue_defaut`), puis sur la première traduction non vide.

Les libellés d'interface (`skip_to_content`, `owner_space`, `quote_estimate`, `rights`, `chat_placeholder`, `chat_send`, etc.) s'adaptent automatiquement à la langue active (`obtenir_libelles_ui()`).

---

## 9. Administration client : Dashboard Notion & Django `/admin/`

### 9.1 Fonctionnalités de `/dashboard`

* **Sécurité :** code secret défini au premier démarrage (`/api/auth/bootstrap`) ou via `DASHBOARD_ADMIN_PASSCODE`, haché en `scrypt` et vérifié par session signée HMAC-SHA256 (`cookie` `HttpOnly`, durée 12h).
* **Onglet 1 — Pages (Éditeur Notion) :** création/renommage/suppression de pages, configuration slug & méta SEO, ajout/suppression/duplication/déplacement (`↑`/`↓` ou glisser-déposer `⋮⋮`) de blocs, menu commande `/` dans les blocs vides, indentation (`Tab`/`Shift+Tab`), sélecteur d'animation 3D par bloc, historique Annuler/Rétablir, snapshots nommés (`VersionSnapshot`) et corbeille restaurable (`TrashItem`).
* **Onglet 2 — Produits & Catalogue :** ajout, modification (prix exact ou formule, unité, catégorie, page cible, URL photo, disponibilité, animation 3D) et suppression directe de produits.
* **Onglet 3 — Tarifs & Variables :** modification en direct des `Variables` globales `Decimal`.
* **Onglet 4 — Langues & CSV :** ajout de colonnes de langues, ajout/édition de lignes `ID`, import CSV par collage ou fichier, export/téléchargement CSV instantané.
* **Onglet 5 — SEO/AEO, Monitoring & Social :** affichage en direct de l'audit SEO/AEO, exécution assistée d'actions correctives (`ajouter_faq`, `optimiser_seo_page`, `mettre_a_jour_variable`), rapports réels **Google Analytics 4** & **Search Console**, publication sociale avec lien **UTM** automatique.
* **Onglet 6 — Devis, Contacts & Assistant Propriétaire :** boîte de réception des devis (`QuoteRecord`) et messages (`ContactMessage`), plus chatbot IA Assistant Propriétaire lisant site + statistiques réelles.

### 9.2 Modèles Django `/admin/` (`core/admin.py`)

Sous le backend Django, les modèles `Produit`, `PageSite`, `Traduction`, `QuoteRecord`, `ContactMessage`, `VersionSnapshot`, `TrashItem`, `SocialPost` et `SiteState` sont administrables dans `/admin/`. Toute sauvegarde sur `Produit`, `PageSite` ou `Traduction` reconstruit automatiquement le bundle canonique actif.

---

## 10. SEO, AEO, Chatbot IA, Monitoring et Référence API HTTP

### 10.1 Endpoints publics

| Méthode & Route | Description |
| --- | --- |
| `GET /` et `GET /<slug>` | Rendu HTML SSR avec JSON-LD (`Organization`/`LocalBusiness`, `WebSite`, `WebPage`, `Product`, `FAQPage`), balises OpenGraph et `<link rel="alternate" hreflang="...">`. Paramètre optionnel `?lang=<code>`. |
| `GET /sitemap.xml` | Plan du site dynamique incluant les variantes `?lang=`. |
| `GET /robots.txt` | Règles d'exploration autorisant `/` et les crawlers IA (`GPTBot`, `Google-Extended`, `ClaudeBot`, `PerplexityBot`) tout en bloquant `/dashboard` et `/api/`. |
| `GET /llms.txt` | Manifeste structuré au standard AEO pour les LLM (identité, variables tarifaires, produits, FAQ, fiches `BaseConnaissance`). |
| `POST /api/devis/calculer` | Calcule une formule de devis en `Decimal` exact sans enregistrement. Corps JSON : `{"formule": "...", "valeurs": {...}}`. |
| `POST /api/devis` | Calcule et enregistre un devis horodaté (`QuoteRecord`) avec snapshot JSON. |
| `POST /api/contact` | Valide et enregistre un message visiteur (`ContactMessage`) + événement GA4 optionnel. |
| `POST /api/chat` | Chatbot IA visiteur (`repondre_visiteur`). Lit tout le bundle dans la langue active (`GEMINI_API_KEY` requise côté serveur). |

### 10.2 Authentification et endpoints protégés du `/dashboard`

| Méthode & Route | Rôle |
| --- | --- |
| `GET /api/auth/status` | Indique `configured` et `authenticated`. |
| `POST /api/auth/bootstrap` | Enregistre le premier code secret si non encore configuré. |
| `POST /api/auth/login` | Vérifie le code secret et pose le cookie de session HMAC. |
| `GET / PUT /api/dashboard/bundle` | Lit ou sauvegarde l'intégralité du bundle JSON du site. |
| `GET / POST /api/dashboard/products` | Liste ou ajoute un produit dans la page cible. |
| `PUT / DELETE /api/dashboard/products/<idx>` | Met à jour ou supprime le produit d'index `<idx>`. |
| `GET / PUT /api/dashboard/i18n` | Lit ou met à jour la configuration et table `i18n`. |
| `GET / POST /api/dashboard/i18n/csv` | Exporte la table en CSV (`text/csv`) ou importe un CSV. |
| `GET / POST /api/dashboard/versions` et `POST .../versions/<id>/restore` | Liste, crée et restaure des snapshots complets du site. |
| `GET / POST /api/dashboard/trash` et `POST .../trash/<id>/restore` | Liste, dépose ou restaure des blocs depuis la corbeille. |
| `GET /api/dashboard/seo-audit` | Retourne l'audit déterministe SEO & AEO du site courant. |
| `GET /api/dashboard/monitoring` | Interroge GA4 Data API + Search Console API + stratégie croisée + historique social. |
| `POST /api/dashboard/social` | Génère un lien UTM et envoie vers `SOCIAL_WEBHOOK_URL` (ou enregistre en brouillon). |
| `POST /api/dashboard/actions` | Exécute des actions structurées (`ajouter_faq`, `optimiser_seo_page`, `mettre_a_jour_variable`). |
| `GET /api/dashboard/inbox` | Retourne les 30 derniers devis et messages de contact. |
| `POST /api/chat/dashboard` | Interroge l'Assistant IA Propriétaire avec le contexte SEO + GA4 + GSC. |

---

## 11. Variables d'environnement et déploiement Vercel

| Variable | Obligatoire | Usage |
| --- | --- | --- |
| `GEMINI_API_KEY` | Pour Chatbot IA | Clé Google Gemini utilisée uniquement côté serveur (`site_engine/chatbot.py`). |
| `DATABASE_URL` | Recommandée prod | URL PostgreSQL (ex. Neon, Supabase) pour persister Django `/admin/` et `/dashboard` sur Vercel. |
| `DJANGO_SECRET_KEY` | Recommandée prod | Clé secrète Django. |
| `SESSION_SECRET` | Recommandée prod | Clé de signature HMAC des cookies `/dashboard`. |
| `DASHBOARD_ADMIN_PASSCODE` | Optionnelle | Code d'accès initial à `/dashboard` (sinon défini dans l'UI au premier lancement). |
| `GA4_MEASUREMENT_ID`, `GA4_API_SECRET` | Optionnelles | Envoi d'événements réels via GA4 Measurement Protocol. |
| `GA4_PROPERTY_ID`, `GOOGLE_ACCESS_TOKEN` | Optionnelles | Lecture des rapports Google Analytics Data API v1beta. |
| `GSC_SITE_URL`, `GOOGLE_ACCESS_TOKEN` | Optionnelles | Lecture des requêtes Search Console API v3. |
| `SOCIAL_WEBHOOK_URL` | Optionnelle | URL Webhook (Make, Zapier, Buffer) pour publier les posts sociaux. |

---

## 12. Catalogue des codes d'erreur (`SiteGenError`)

Toutes les erreurs levées par `SiteGenAI` dérivent de `SiteGenError(code, message, champ=None, ligne=None)` et sérialisent en JSON via `.to_dict()`.

| Code | Classe | Cause et résolution |
| --- | --- | --- |
| `INDENTATION_INVALIDE` | `ParseError` | Tabulation détectée, nombre d'espaces impair ou saut supérieur à +1 niveau. Utilisez strictement des multiples de 2 espaces. |
| `STRUCTURE_INVALIDE` | `ParseError` | Fichier vide, section sans nom ou ligne mal formée à la colonne courante. |
| `TYPE_INCONNU` | `ParseError` | Section racine absente de `ROOT_SECTIONS` ou bloc absent de `BLOCK_TYPES`. |
| `PROPRIETE_INTERDITE` | `ParseError` | Propriété absente de `BLOCK_ALLOWED_PROPS` / `STYLE_ALLOWED_PROPS`, ou valeur d'animation/déclencheur invalide. |
| `NESTING_INVALIDE` | `ParseError` | Mauvaise imbrication (`Variable`, `Produit`, `Champ`, `Question`, `Carte` placés hors de leur conteneur parent). |
| `COMPOSANT_INCONNU` | `ParseError` | `@NomComposant` référencé sans section `Composant NomComposant@Type:` correspondante. |
| `VARIABLE_INCONNUE` | `ParseError` / `FormulaError` | `{var}` absente de `Variables:` (et des `Champ` dans le cas d'un `Devis`). |
| `PHOTO_INCONNU` | `ParseError` | Identifiant photo absent de `CataloguePhotos:` (utilisez une URL `https://...`, `/` ou déclarez la photo dans `CataloguePhotos:`). |
| `ERREUR_FORMULE` | `FormulaError` | Syntaxe non arithmétique, opérateur/fonction interdit, constante non numérique, exposant `> 10` ou division par zéro. |
| `DEPLOY_ERROR` | `DeployError` | Dossier invalide, CLI `vercel` absente sans `VERCEL_TOKEN`, ou échec de l'API Vercel. |
