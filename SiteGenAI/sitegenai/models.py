"""Modèles canoniques et règles de validation SiteGenAI."""

from __future__ import annotations

from typing import Any

# Types de sections racine autorisés
ROOT_SECTIONS = {
    "Theme",
    "Composant",
    "Site",
    "Variables",
    "BaseConnaissance",
    "SEO",
    "Analytics",
    "ReseauxSociaux",
    "Chatbot",
    "BulleDiscussion",
    "Dashboard",
    "CataloguePhotos",
    "Langues",
    "Traductions",
    "Legales",
    "Securite",
    "Integrations",
    "Page",
}

# Types de blocs autorisés dans une Page
BLOCK_TYPES = {
    "Page",
    "Hero",
    "Titre",
    "Texte",
    "Image",
    "Liste",
    "Bouton",
    "Produits",
    "Produit",
    "Devis",
    "Champ",
    "Galerie",
    "Avis",
    "Temoignages",
    "Separateur",
    "Callout",
    "Contact",
    "FAQ",
    "Question",
    "Cartes",
    "Grille",
    "Carte",
    "SocialFeed",
    "Partenaires",
    "Partenaire",
    "Statistiques",
    "Metrique",
    "Tarifs",
    "Plan",
    "Comparatif",
    "Critere",
    "Equipe",
    "Membre",
    "Legales",
}

# Types d'animations 2D + 3D autorisés
ANIMATIONS_2D = {
    "aucune",
    "fondu",
    "glisse-haut",
    "glisse-bas",
    "glisse-gauche",
    "glisse-droite",
    "zoom",
    "rebond",
    "flotte",
    "pulse",
    "cascade",
    "apparition",
}

ANIMATIONS_3D = {
    "retourne",
    "bascule",
    "tourne",
    "zoom-3d",
    "inclinaison-souris",
    "cube",
}

ANIMATIONS_AUTORISEES = ANIMATIONS_2D | ANIMATIONS_3D
DECLENCHEURS_AUTORISES = {"survol", "clic", "auto"}

# Propriétés autorisées par type de bloc
BLOCK_ALLOWED_PROPS: dict[str, set[str]] = {
    "Page": {"slug", "titre", "description", "mots_cles", "icone", "visible_menu", "ordre", "est_legale", "style", "animation", "declencheur"},
    "Hero": {"titre", "sous_titre", "texte", "bouton_texte", "bouton_lien", "bouton_secondaire_texte", "bouton_secondaire_lien", "photo", "image", "badges", "metriques", "style", "animation", "declencheur"},
    "Titre": {"texte", "niveau", "sous_titre", "badge", "style", "animation", "declencheur"},
    "Texte": {"contenu", "texte", "titre", "style", "animation", "declencheur"},
    "Image": {"photo", "src", "legende", "alt", "ratio", "style", "animation", "declencheur"},
    "Liste": {"titre", "elements", "items", "ordonnee", "style", "animation", "declencheur"},
    "Bouton": {"texte", "label", "lien", "variante", "action", "style", "animation", "declencheur"},
    "Produits": {"titre", "sous_titre", "description", "colonnes", "devise", "style", "animation", "declencheur"},
    "Produit": {"nom", "description", "prix", "formule", "photo", "image", "categorie", "badge", "disponible", "unite", "bouton_texte", "bouton_lien", "style", "animation", "declencheur"},
    "Devis": {"titre", "description", "formule", "bouton_texte", "devise", "style", "animation", "declencheur"},
    "Champ": {"nom", "label", "type", "defaut", "min", "max", "pas", "obligatoire", "options", "unite", "placeholder"},
    "Galerie": {"titre", "photos", "colonnes", "style", "animation", "declencheur"},
    "Avis": {"titre", "auteur", "role", "entreprise", "note", "commentaire", "texte", "resultat", "photo", "style", "animation", "declencheur"},
    "Temoignages": {"titre", "sous_titre", "description", "colonnes", "style", "animation", "declencheur"},
    "Separateur": {"style", "espace", "label"},
    "Callout": {"titre", "texte", "contenu", "variante", "icone", "bouton_texte", "bouton_lien", "style", "animation", "declencheur"},
    "Contact": {"titre", "sous_titre", "description", "email", "telephone", "adresse", "horaires", "bouton_texte", "champs", "style", "animation", "declencheur"},
    "FAQ": {"titre", "sous_titre", "description", "style", "animation", "declencheur"},
    "Question": {"question", "reponse", "categorie"},
    "Cartes": {"titre", "sous_titre", "description", "colonnes", "variante", "style", "animation", "declencheur"},
    "Grille": {"titre", "sous_titre", "description", "colonnes", "variante", "style", "animation", "declencheur"},
    "Carte": {"titre", "sous_titre", "texte", "description", "contenu", "badge", "numero", "icone", "photo", "image", "bouton_texte", "bouton_lien", "lien", "elements", "items", "points", "style", "animation", "declencheur"},
    "SocialFeed": {"titre", "plateformes", "description", "cta_texte", "style", "animation", "declencheur"},
    "Partenaires": {"titre", "sous_titre", "logos", "style", "animation", "declencheur"},
    "Partenaire": {"nom", "secteur", "logo", "url", "citation"},
    "Statistiques": {"titre", "sous_titre", "description", "colonnes", "style", "animation", "declencheur"},
    "Metrique": {"valeur", "unite", "label", "detail", "badge", "style", "animation", "declencheur"},
    "Tarifs": {"titre", "sous_titre", "description", "remise_annuelle", "label_mensuel", "label_annuel", "devise", "colonnes", "style", "animation", "declencheur"},
    "Plan": {"nom", "cible", "description", "prix_mensuel", "prix_annuel", "prix", "unite", "badge", "recommande", "bouton_texte", "bouton_lien", "elements", "items", "style", "animation", "declencheur"},
    "Comparatif": {"titre", "sous_titre", "description", "colonne_nous", "colonne_autre", "style", "animation", "declencheur"},
    "Critere": {"nom", "nous", "autre", "detail"},
    "Equipe": {"titre", "sous_titre", "description", "colonnes", "style", "animation", "declencheur"},
    "Membre": {"nom", "role", "bio", "photo", "linkedin", "specialite", "style", "animation", "declencheur"},
    "Legales": {"titre", "categorie", "editeur", "siret", "hebergeur", "dpo_email", "contenu", "style", "animation", "declencheur"},
}

# Propriétés de style autorisées (Bloc > Composant > Theme)
STYLE_ALLOWED_PROPS = {
    "couleur_fond",
    "couleur_texte",
    "couleur_accent",
    "couleur_surface",
    "couleur_bordure",
    "police_titre",
    "police_texte",
    "rayon",
    "ombre",
    "espacement",
    "alignement",
    "largeur_max",
    "animation",
    "declencheur",
    "delai",
    "duree",
    "classe_tailwind",
}

DEFAULT_THEME: dict[str, Any] = {
    "nom": "Éditorial Moderne",
    "mode": "clair",
    "couleur_fond": "#F8FAFC",
    "couleur_surface": "#FFFFFF",
    "couleur_texte": "#0F172A",
    "couleur_accent": "#1E40AF",
    "couleur_bordure": "#E2E8F0",
    "police_titre": "Plus Jakarta Sans",
    "police_texte": "DM Sans",
    "rayon": "14px",
    "ombre": "legere",
    "espacement": "aere",
    "alignement": "gauche",
    "animation_globale": "glisse-haut",
}

DEFAULT_SITE_CONFIG: dict[str, Any] = {
    "nom": "Mon Entreprise",
    "slogan": "Solutions professionnelles sur mesure",
    "description": "Site web généré avec SiteGenAI — optimisé SEO & AEO.",
    "domaine": "https://example.com",
    "langue": "fr",
    "email": "contact@example.com",
    "telephone": "",
    "adresse": "",
    "devise": "EUR",
    "symbole_devise": "€",
    "type_organisation": "LocalBusiness",
    "raison_sociale": "",
    "siret": "",
    "hebergeur": "Vercel Inc. — 440 N Barranca Ave, Covina, CA 91723, USA",
    "dpo_email": "",
}

DEFAULT_SEO_CONFIG: dict[str, Any] = {
    "auto_optimisation": True,
    "generer_sitemap": True,
    "generer_robots": True,
    "generer_llms_txt": True,
    "mots_cles_cibles": [],
    "entites_aeo": [],
    "ton_editorial": "clair, factuel, conversationnel",
}

DEFAULT_ANALYTICS_CONFIG: dict[str, Any] = {
    "ga4_measurement_id": "",
    "ga4_property_id": "",
    "gsc_site_url": "",
    "suivi_evenements": True,
    "rapport_frequence": "quotidien",
}

DEFAULT_SOCIAL_CONFIG: dict[str, Any] = {
    "plateformes": ["linkedin", "instagram", "facebook", "x"],
    "frequence_publication": "3/semaine",
    "utm_source": "social",
    "utm_medium": "organic",
    "comptes": {},
}

DEFAULT_CHATBOT_CONFIG: dict[str, Any] = {
    "actif": True,
    "nom_assistant": "Assistant Site",
    "modele": "gemini-4-hydrogen",
    "fournisseur": "gemini",
    "langue": "fr",
    "lire_tout_le_site": True,
    "optimiser_seo_aeo": True,
    "surveiller_analytics": True,
    "gerer_reseaux_sociaux": True,
    "message_accueil": "Bonjour ! Je connais l'ensemble de nos pages, tarifs et services. Comment puis-je vous aider ?",
    "suggestions": [
        "Quels sont vos tarifs et services ?",
        "Comment obtenir un devis personnalisé ?",
        "Quels sont vos délais et horaires ?",
    ],
}

DEFAULT_DASHBOARD_CONFIG: dict[str, Any] = {
    "titre": "Espace Propriétaire",
    "mode_edition": "blocs_notion",
    "sauvegarde_auto_sec": 2,
    "assistant_proprietaire": True,
}

DEFAULT_LEGAL_CONFIG: dict[str, Any] = {
    "editeur": "",
    "directeur_publication": "",
    "siret": "",
    "tva_intra": "",
    "hebergeur": "Vercel Inc. — 440 N Barranca Ave #4133, Covina, CA 91723, USA",
    "dpo_email": "",
    "duree_conservation_donnees": "3 ans à compter du dernier contact",
    "cookies_note": "Mesure d'audience interne respectueuse du RGPD sans revente de données.",
}

DEFAULT_SECURITY_CONFIG: dict[str, Any] = {
    "two_factor_enabled": False,
    "rate_limit_max_attempts": 5,
    "rate_limit_window_sec": 300,
    "backup_auto_quotidien": True,
    "csrf_protection": True,
}

DEFAULT_INTEGRATIONS_CONFIG: dict[str, Any] = {
    "emailing_provider": "webhook",
    "emailing_from": "",
    "meta_pixel_id": "",
    "linkedin_insight_tag": "",
    "webhook_leads_url": "",
}


def make_empty_bundle() -> dict[str, Any]:
    """Retourne un bundle canonique complet avec valeurs par défaut."""
    return {
        "version": "1.0",
        "theme": dict(DEFAULT_THEME),
        "composants": {},
        "site": dict(DEFAULT_SITE_CONFIG),
        "variables": {},
        "catalogue_photos": {},
        "base_connaissance": [],
        "seo": dict(DEFAULT_SEO_CONFIG),
        "analytics": dict(DEFAULT_ANALYTICS_CONFIG),
        "reseaux_sociaux": dict(DEFAULT_SOCIAL_CONFIG),
        "chatbot": dict(DEFAULT_CHATBOT_CONFIG),
        "bulle_discussion": {
            "active": True,
            "position": "bas-droite",
            "couleur": "",
            "label": "Poser une question",
        },
        "dashboard": dict(DEFAULT_DASHBOARD_CONFIG),
        "legales": dict(DEFAULT_LEGAL_CONFIG),
        "securite": dict(DEFAULT_SECURITY_CONFIG),
        "integrations": dict(DEFAULT_INTEGRATIONS_CONFIG),
        "i18n": {
            "actif": False,
            "langue_defaut": "fr",
            "langues": [],
            "entrees": {},
        },
        "pages": [],
    }
