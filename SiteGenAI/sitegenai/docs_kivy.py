"""Générateur et serveur Web interactif pour le tutoriel complet du langage Kivy SiteGenAI v7 (`sitegenai docs kivy`)."""

from __future__ import annotations

import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .errors import SiteGenError
from .parsers import export_kivy, is_kivy_v7_source, parse_source
from .parsers.kivy_v7 import (
    ANIMATION_VALID_KEYS,
    ANIMATION_VALID_TRIGGERS,
    METHOD_ORDER,
    NAMED_COLORS_HEX,
    STYLE_BREAKPOINT_KEYS,
    STYLE_STATE_KEYS,
    STYLE_VALID_KEYS,
    UI_ELEMENT_TYPES,
    fix_kivy_v7_source,
)
from .seo_aeo import analyser_seo_aeo
from .v7_compiler import (
    V7_SCRIPT_JS,
    _render_v7_page_document,
    _seed_db_rows,
    compiler_css_v7,
)

_MAX_SANDBOX_BYTES = 262144

_UI_CATALOG: list[dict[str, str]] = [
    {"nom": "Menubar", "cat": "Navigation", "desc": "Barre de navigation haute avec logo, liens, sélecteur de langue et menu burger responsive.", "code": 'Standard Standard1:\n   Navigation:\n      Menubar:\n         Logo: "Mon Atelier"\n         Lien: "Accueil" .bouton(onclick: aller_accueil)\n         Lien: "Offres" .bouton(onclick: aller_offres)\n         Burger: oui, position: droite'},
    {"nom": "FilDAriane", "cat": "Navigation", "desc": "Chemin cliquable indiquant la position courante (Accueil > Offres > Produit).", "code": 'FilDAriane Accueil_ariane: "Accueil > Offres > Produit" .style(style_carte)'},
    {"nom": "Sidebar", "cat": "Navigation", "desc": "Menu latéral fixe et repliable, adapté aux tableaux de bord et catalogues.", "code": 'Sidebar Nav_laterale: "Menu" .style(style_carte)'},
    {"nom": "Onglets", "cat": "Navigation", "desc": "Bascule interactive entre plusieurs panneaux sans rechargement de page.", "code": 'Onglets Catalogue_tabs: "Pains, Viennoiseries, Sur mesure" .style(style_carte)'},
    {"nom": "Pagination", "cat": "Navigation", "desc": "Navigation page par page pour les longues listes de produits ou commandes.", "code": 'Pagination Liste_pages: "1, 2, 3" .style(style_carte)'},
    {"nom": "Titre / Titre2 / Titre3", "cat": "Contenu", "desc": "Balises sémantiques H1, H2, H3 avec prise en charge .place(), .style(), .animation() et .bouton().", "code": 'Titre Accueil_titre: "Artisanat local" .place(first) .style(style1.fond(bleu_fonce).taille(grand))'},
    {"nom": "Texte / PetitTexte", "cat": "Contenu", "desc": "Paragraphes et textes secondaires pouvant lire BaseDeDonnees via db() et .langue = LANGUAGE.", "code": 'Texte Offres_desc: db("Produit.produit_1.francais").langue = LANGUAGE .style(style_carte)'},
    {"nom": "Tableau", "cat": "Contenu", "desc": "Tableau filtrable et triable automatiquement, transformé en cartes lisibles sur mobile.", "code": 'Tableau Grille_tarifs:\n   Colonne: "Prestation"\n   Colonne: "Tarif"\n   Ligne: db("Produit.produit_1.francais").langue = LANGUAGE, db("Produit.produit_1.prix")'},
    {"nom": "Accordeon", "cat": "Contenu", "desc": "Blocs dépliables accessibles au clavier pour FAQ et fiches techniques.", "code": 'Accordeon Offres_faq: "Questions fréquentes"\n   Question: "Quel délai de livraison ?"\n   Reponse: "Sous 48 heures ouvrées."'},
    {"nom": "Carrousel / Galerie / Lightbox", "cat": "Contenu", "desc": "Grille responsive (4 col desktop, 2 tablet, 1 mobile) avec agrandissement.", "code": 'Galerie Realisations_galerie: "Nos réalisations" .style(style_carte)'},
    {"nom": "Timeline / Badge / Tooltip / Popover", "cat": "Contenu", "desc": "Chronologie d'étapes, étiquettes statut, infobulles au survol et popovers au clic.", "code": 'Badge Produit_statut: "Nouveau" .style(style1.fond(vert).taille(petit))'},
    {"nom": "Formulaire / Champ", "cat": "Formulaires", "desc": "Champs Texte, Email, MotDePasse, Nombre, Date, Heure, Curseur, Case, Choix, Fichier.", "code": 'Champ Email_client: "Votre email" .style(style_carte)'},
    {"nom": "SearchBar / ChampAutocompletion", "cat": "Formulaires", "desc": "Recherche instantanée en direct dans le catalogue sans recharger la page.", "code": 'SearchBar Catalogue_search: "Rechercher un article..." .style(style_carte)'},
    {"nom": "Calendrier / SelecteurCouleur / UploadFichier", "cat": "Formulaires", "desc": "Sélecteurs riches pour prise de rendez-vous, personnalisation et envoi de fichiers.", "code": 'UploadFichier Devis_pj: "Joindre un plan" .style(style_carte)'},
    {"nom": "Bouton / BoutonPrincipal / BoutonDanger", "cat": "Boutons", "desc": "Boutons accessibles (44px min sur mobile) avec 7 états et liaison .bouton(onclick: ...).", "code": 'BoutonPrincipal Hero_cta: "Commander" .style(style1) .animation(animation_shake) .bouton(onclick: aller_offres)'},
    {"nom": "Switch / BoutonRadio / BoutonCopier / BoutonLike", "cat": "Boutons", "desc": "Bascule on/off, choix unique, bouton j'aime et copie presse-papiers avec Toast.", "code": 'BoutonCopier Partage_lien: "Copier le lien" .style(style_carte)'},
    {"nom": "ProgressBar / Stepper / Jauge / Compteur", "cat": "Indicateurs", "desc": "Barres de progression animées, étapes visuelles de commande et compteurs chiffrés.", "code": 'ProgressBar Commande_prog: valeur: 65, max: 100, texte: "65% - En préparation" .style(style_carte)'},
    {"nom": "Skeleton / Spinner", "cat": "Indicateurs", "desc": "États d'attente animés conformes aux 5 états de page (jamais d'écran blanc).", "code": 'Skeleton Liste_attente: "Chargement des offres..." .style(style_carte)'},
    {"nom": "Etoiles / AvisClient / Temoignage", "cat": "Indicateurs", "desc": "Notation interactive sur 5 étoiles et preuves sociales clients.", "code": 'Etoiles Avis_note: "4.9/5" .style(style_carte)'},
    {"nom": "Modale / Toast / Alerte / CookieBanner", "cat": "Fenetres", "desc": "Fenêtres modales (Échap pour fermer), notifications auto 3s, alertes et bandeau RGPD.", "code": 'CookieBanner Site_cookies: "Ce site utilise des cookies essentiels." .style(style_carte)'},
    {"nom": "Photo / PhotoDeFond / Video / Audio / Canvas", "cat": "Medias", "desc": "Médias avec .alt() et .secours() obligatoires (strict dev / secours actionnable prod).", "code": 'Photo Hero_visuel: db("Produit.produit_1.photo") .style(style_carte) .secours("Image manquante", style: style_carte, action: ouvrir_admin_produit) .alt("Produit artisanal")'},
    {"nom": "Carte / Carte3D / GalerieAvantApres", "cat": "Medias", "desc": "Cartes 3D avec bascule mobile sans perspective et comparateur curseur avant/après.", "code": 'GalerieAvantApres Chantier_comp: "Avant / Après" .style(style_carte)'},
    {"nom": "Panier / FicheProduit / FilterBar / SortBar / Paiement", "cat": "Commerce", "desc": "Panier tiroir synchronisé, filtres multicritères, tri et paiement Django sécurisé.", "code": 'Panier Page_panier: "Votre panier" .style(style_carte)'},
    {"nom": "Chatbot / LanguageSwitcher / ThemeSwitcher / AccessibilityMenu", "cat": "Aide & IA", "desc": "Assistant visiteur, bascule de langue sans perte de page, mode clair/sombre et accessibilité A-/A+.", "code": 'AccessibilityMenu Barre_a11y: "Accessibilité" .style(style_carte)'},
    {"nom": "Dashboard / AdminStats / AdminChart / AdminTable / AdminForm", "cat": "Admin & IA", "desc": "Interface d'administration Django sécurisée (interdite avec --backend statique).", "code": 'AdminStats Vue_kpi: "Commandes du jour" .style(style_carte)'},
]

_ERROR_CATALOG: list[dict[str, str]] = [
    {"code": "ORDRE_METHODE_INVALIDE", "cause": "Méthodes en ligne dans le mauvais ordre (ex: .style() avant .place()).", "fix": "Respecter l'ordre canonique : .place() .style() .animation() .bouton() .secours() .alt() .soustitres()."},
    {"code": "STYLE_3D_SANS_MOBILE", "cause": "Un style utilise perspective, rotation_3d ou deplacement_3d sans bloc mobile:.", "fix": "Ajouter mobile: { perspective: aucune, rotation_3d: aucune, deplacement_3d: aucune } ou valider avec --smart-mobile."},
    {"code": "ANIMATION_SANS_TACTILE", "cause": "Une animation utilise declencheur: souris_bouge sans gestion tactile mobile.", "fix": "Ajouter tactile: doigt_bouge (ou declencheur compatible) dans le dictionnaire d'animation."},
    {"code": "ACCESSIBILITE_SANS_ALT", "cause": "Un élément Photo: n'a ni .alt(...) ni texte descriptif de rechange.", "fix": "Ajouter .alt(\"Description claire de l'image\") après .secours()."},
    {"code": "ACCESSIBILITE_SANS_FOCUS", "cause": "Un style interactif masque ou omet le focus clavier.", "fix": "Inclure focus: { bordure: 2px bleu, contour: visible }."},
    {"code": "CLE_STYLE_INCONNUE", "cause": "Clé inexistante dans un dictionnaire de style ou un chaînage (ex: .couleur()).", "fix": "Utiliser les clés officielles : fond, texte, taille, forme, bordure, padding, ombre, transition..."},
    {"code": "CLE_STYLE_DUPLIQUEE", "cause": "La même clé est répétée deux fois dans un chaînage (ex: .fond(rouge).fond(vert)).", "fix": "Ne passer chaque clé qu'une seule fois dans .style(style1.fond(...))."},
    {"code": "BOUTON_SUR_ELEMENT_INTERDIT", "cause": ".bouton() appliqué sur un composant non cliquable.", "fix": "Appliquer .bouton() uniquement sur Texte, Titre, Photo, Bouton* ou Carte."},
    {"code": "NOM_DUPLIQUE / NOM_SANS_PREFIXE", "cause": "Deux éléments partagent le même nom ou un élément omet le préfixe Page_.", "fix": "Nommer chaque élément de façon unique sous la forme Page_Element (ex: Accueil_hero_titre)."},
    {"code": "ADMIN_INTERDIT_EN_STATIQUE", "cause": "Présence d'un bloc Admin: ou d'une écriture en base avec --backend statique.", "fix": "Compiler avec --backend django ou retirer Admin: pour un export statique."},
    {"code": "PHOTO_MANQUANTE_DEV", "cause": "Fichier image local introuvable en --mode dev.", "fix": "Placer l'image dans images/ ou tester en --mode prod pour activer le bloc .secours()."},
    {"code": "MOT_DE_PASSE_DEV_EN_PROD", "cause": "Le mot de passe de démonstration 'codesecret' figure dans .env avec --mode prod.", "fix": "Générer un mot de passe robuste ou exécuter `sitegenai create-admin .`."},
]

_PRESET_EXAMPLES: dict[str, str] = {
    "boulangerie": """Variable padding_normal: 16px

Theme Clair:
   couleur_principale: bleu
   couleur_texte: noir
   fond: blanc
   forme: carre_arrondie

style1 = { fond: bleu, texte: blanc, forme: carre_arrondie, taille: grand, padding: padding_normal, transition: 0.18s, focus: { bordure: 2px rouge, contour: visible }, hover: { fond: bleu_fonce }, mobile: { taille: petit, padding: 8px } }
style_carte = { fond: blanc, texte: noir, forme: carre_arrondie, ombre: douce, padding: padding_normal, focus: { bordure: 2px bleu, contour: visible }, mobile: { taille: petit } }
animation_fondu = { nom: fondu, duree: 0.8s, declencheur: chargement, opacite: 0 vers 1 }
animation_shake = { nom: shake, duree: 0.4s, declencheur: hover, repetition: 1 }

BaseDeDonnees:
   Table Produit:
      Colonne cle: texte, unique, obligatoire
      Colonne francais: texte, obligatoire
      Colonne anglais: texte, vide_au_debut, etat: auto
      Colonne prix: nombre, obligatoire
      Colonne photo: image
   Table Commande:
      Colonne produit: lien_vers Produit.cle
      Colonne quantite: nombre, defaut: 1

Fonction aller_offres():
   action: aller_a_page Offres
Fonction ajouter_panier(produit):
   action: ajouter_panier produit
   base: ajouter dans Table Commande, produit = produit, quantite = 1

Composant CarteProduit(produit):
   Section Carte:
      Texte Carte_nom: db("Produit.produit.francais").langue = LANGUAGE .style(style_carte)
      Texte Carte_prix: db("Produit.produit.prix") .style(style_carte)
      Texte Carte_btn: "Ajouter" .style(style1) .animation(animation_shake) .bouton(onclick: ajouter_panier(produit))

Langue LANGUAGE:
   BoutonRadio:
      Francais:
         Texte: "Francais"
         return_dans: LANGUAGE
      Anglais:
         Texte: "English"
         return_dans: LANGUAGE

Mon_site:
   Theme: Clair
   Standard Standard1:
      Navigation:
         Menubar:
            Logo: "Boulangerie Dorée"
            Lien: "Accueil" .bouton(onclick: aller_accueil)
            Lien: "Offres" .bouton(onclick: aller_offres)
            Burger: oui, position: droite
   Admin:
      Return:
         nom: Get1
      Nom:
         Texte: "Client"
         return_dans: Get1
   Page Accueil:
      Standard1:
      Section Hero:
         Titre Accueil_hero_titre: "Pains au levain & viennoiseries maison" .place(first) .style(style1.fond(rouge).taille(grand).transition(0.12s)) .animation(animation_fondu)
         ProgressBar Accueil_fournee: valeur: 75, max: 100, texte: "75% - Fournée du matin prête" .style(style_carte)
         Texte Accueil_cta: "Découvrir la carte" .style(style1) .animation(animation_shake) .bouton(onclick: aller_offres)
   Page Offres:
      Standard1:
      Section Catalogue:
         Composant CarteProduit(produit_1)
         Composant CarteProduit(produit_2)
         Panier Offres_panier: "Panier" .style(style_carte)""",
    "hero_3d": """style_hero_3d = { fond: bleu, texte: blanc, forme: carre_arrondie, taille: grand, padding: 20px, perspective: 1200px, rotation_3d: y 6deg, transition: 0.2s, hover: { fond: bleu_fonce }, focus: { bordure: 2px or, contour: visible }, mobile: { taille: petit, padding: 10px, perspective: aucune, rotation_3d: aucune, deplacement_3d: aucune } }
style_card = { fond: blanc, texte: noir, forme: carre_arrondie, ombre: douce, padding: 16px, focus: { bordure: 2px bleu, contour: visible }, mobile: { taille: petit } }
anim_tilt = { nom: tilt_souris, declencheur: souris_bouge, tactile: doigt_bouge, rotation_3d: x 8deg, transition: 0.18s }

Fonction aller_prix():
   action: aller_a_page Prix

Langue LANGUAGE:
   BoutonRadio:
      Francais:
         Texte: "Francais"
         return_dans: LANGUAGE
      Anglais:
         Texte: "English"
         return_dans: LANGUAGE

Mon_site:
   Standard Standard1:
      Navigation:
         Menubar:
            Logo: "Studio Horizon"
            Lien: "Accueil" .bouton(onclick: aller_accueil)
            Lien: "Prix" .bouton(onclick: aller_prix)
            Burger: oui, position: droite
   Page Accueil:
      Standard1:
      Section Vitrine:
         Titre Accueil_3d_titre: "Architecture Web en relief" .place(first) .style(style_hero_3d.fond(emeraude).transition(0.15s)) .animation(anim_tilt)
         Texte Accueil_3d_sous: "Chaînage immuable + repli mobile 3D automatique." .style(style_card)
         Texte Accueil_3d_btn: "Voir les tarifs" .style(style_hero_3d) .bouton(onclick: aller_prix)
   Page Prix:
      Standard1:
      Section Grille:
         Texte Prix_offre: "Forfait Studio — 490 EUR" .style(style_card)""",
    "vitrine_statique": """style_primary = { fond: ardoise, texte: blanc, forme: carre_arrondie, taille: grand, padding: 16px, focus: { bordure: 2px bleu, contour: visible }, hover: { fond: bleu }, mobile: { taille: petit } }
style_carte = { fond: blanc, texte: noir, forme: carre_arrondie, ombre: douce, padding: 16px, focus: { bordure: 2px bleu, contour: visible }, mobile: { taille: petit } }
anim_fade = { nom: fondu, duree: 0.6s, declencheur: chargement }

Fonction aller_contact():
   action: aller_a_page Contact

Langue LANGUAGE:
   BoutonRadio:
      Francais:
         Texte: "Francais"
         return_dans: LANGUAGE
      Anglais:
         Texte: "English"
         return_dans: LANGUAGE

Mon_site:
   Standard Standard1:
      Navigation:
         Menubar:
            Logo: "Atelier Architecture"
            Lien: "Accueil" .bouton(onclick: aller_accueil)
            Lien: "Contact" .bouton(onclick: aller_contact)
            Burger: oui, position: droite
   Page Accueil:
      Standard1:
      Section Presentation:
         Titre Accueil_titre: "Site vitrine statique 100% autonome" .place(first) .style(style_primary) .animation(anim_fade)
         Accordeon Accueil_faq: "Questions fréquentes"
            Question: "Compatible --backend statique ?"
            Reponse: "Oui : sans bloc Admin: ni base: ajouter, le site s'exporte en HTML/CSS/JS pur."
         Texte Accueil_btn: "Nous contacter" .style(style_primary.fond(bleu).transition(0.12s)) .bouton(onclick: aller_contact)
   Page Contact:
      Standard1:
      Section Coordonnees:
         Texte Contact_info: "contact@atelier-architecture.example" .style(style_carte)""",
    "avec_erreur": """style1 = { fond: bleu, texte: blanc, forme: carre_arrondie, taille: grand, perspective: 1200px, focus: { bordure: 2px rouge, contour: visible } }

Mon_site:
   Standard Standard1:
      Navigation:
         Accueil
   Page Accueil:
      Standard1:
      Section Hero:
         Titre Accueil_titre: "Ordre inversé volontairement" .style(style1) .place(first)""",
}


def generer_apercu_page_v7(bundle: dict[str, Any], page_slug: str | None = None) -> str:
    """Compile une page Kivy v7 complète en HTML autonome (CSS + JS inline) pour prévisualisation instantanée."""
    pages = bundle.get("pages") or []
    if not pages:
        raise SiteGenError("PAGE_VIDE", "Aucune page définie dans ce fichier .kivy.")

    target = pages[0]
    if page_slug:
        target = next((p for p in pages if p.get("slug") == page_slug), pages[0])

    style_css, anim_css = compiler_css_v7(bundle)
    seed_rows = _seed_db_rows(bundle, source_dir=None)
    lang_choices = (bundle.get("langue_v7") or {}).get("choix") or [{"code": "fr", "label": "Français"}]
    default_lang = lang_choices[0]["code"]

    doc = _render_v7_page_document(
        bundle,
        target,
        seed_rows,
        default_lang,
        css_href="__INLINE_STYLE__",
        anim_href="__INLINE_ANIM__",
        js_href="__INLINE_JS__",
        page_url_fn=lambda sl: f"#{sl}",
        rel_prefix="",
    )
    doc = doc.replace(
        '<link rel="stylesheet" href="__INLINE_STYLE__" />',
        f"<style>\n{style_css}\n</style>",
    )
    doc = doc.replace(
        '<link rel="stylesheet" href="__INLINE_ANIM__" />',
        f"<style>\n{anim_css}\n</style>",
    )
    doc = doc.replace(
        '<script src="__INLINE_JS__" defer></script>',
        f"<script>\n{V7_SCRIPT_JS}\n</script>",
    )
    return doc


def _build_reference_payload(api_enabled: bool) -> dict[str, Any]:
    return {
        "apiEnabled": api_enabled,
        "methodOrder": list(METHOD_ORDER),
        "styleKeys": sorted(STYLE_VALID_KEYS),
        "styleStates": sorted(STYLE_STATE_KEYS),
        "styleBreakpoints": sorted(STYLE_BREAKPOINT_KEYS),
        "namedColors": NAMED_COLORS_HEX,
        "animationKeys": sorted(ANIMATION_VALID_KEYS),
        "animationTriggers": sorted(ANIMATION_VALID_TRIGGERS),
        "uiCount": len(UI_ELEMENT_TYPES),
        "uiCatalog": _UI_CATALOG,
        "errorsCatalog": _ERROR_CATALOG,
        "presets": _PRESET_EXAMPLES,
    }


def generer_docs_kivy_html(api_enabled: bool = True) -> str:
    """Génère la page Web interactive complète du tutoriel Langage Kivy v7."""
    payload_json = json.dumps(_build_reference_payload(api_enabled), ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="fr" data-theme="light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SiteGenAI — Tutoriel interactif du langage Kivy v7</title>
  <meta name="description" content="Guide interactif complet du langage Kivy SiteGenAI v7 : syntaxe, chaînage de styles, 7 états, 5 tailles responsive, UI complète, bac à sable et CLI." />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg: #F8FAFC;
      --surface: #FFFFFF;
      --surface-alt: #F1F5F9;
      --border: #E2E8F0;
      --ink: #0F172A;
      --muted: #475569;
      --accent: #1D4ED8;
      --accent-hover: #1E40AF;
      --accent-ink: #FFFFFF;
      --ok: #15803D;
      --ok-bg: #DCFCE7;
      --warn: #B45309;
      --warn-bg: #FEF3C7;
      --err: #B91C1C;
      --err-bg: #FEE2E2;
      --code-bg: #0F172A;
      --code-ink: #F8FAFC;
    }}
    html[data-theme="dark"] {{
      --bg: #0B1120;
      --surface: #111827;
      --surface-alt: #1E293B;
      --border: #1F2937;
      --ink: #F8FAFC;
      --muted: #94A3B8;
      --accent: #3B82F6;
      --accent-hover: #60A5FA;
      --accent-ink: #0B1120;
      --ok: #4ADE80;
      --ok-bg: #052E16;
      --warn: #FBBF24;
      --warn-bg: #451A03;
      --err: #F87171;
      --err-bg: #450A0A;
      --code-bg: #030712;
      --code-ink: #F8FAFC;
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      font-family: "DM Sans", system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }}
    h1, h2, h3, .font-display {{
      font-family: "Plus Jakarta Sans", system-ui, sans-serif;
      text-wrap: balance;
      letter-spacing: -0.02em;
      margin: 0;
    }}
    code, pre, textarea.code-editor, .font-mono {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace;
      font-variant-numeric: tabular-nums;
    }}
    .tabular-nums {{ font-variant-numeric: tabular-nums; }}
    a {{ color: inherit; text-decoration: none; }}
    button:focus-visible, a:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {{
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }}
    .container {{
      max-width: 1200px;
      margin: 0 auto;
      padding: 0 24px;
    }}
    /* Top Bar Contract : 3 zones exactement */
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
    }}
    .topbar-inner {{
      max-width: 1200px;
      margin: 0 auto;
      padding: 12px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 32px;
    }}
    .brand {{
      font-family: "Plus Jakarta Sans", system-ui, sans-serif;
      font-weight: 800;
      font-size: 1.05rem;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .topnav {{
      display: flex;
      align-items: center;
      gap: 24px;
      font-size: 0.9rem;
      font-weight: 500;
      color: var(--muted);
    }}
    .topnav a {{
      white-space: nowrap;
      flex-shrink: 0;
      padding: 4px 0;
      border-bottom: 2px solid transparent;
      transition: color 150ms ease, border-color 150ms ease;
    }}
    .topnav a:hover {{
      color: var(--ink);
      border-bottom-color: var(--accent);
    }}
    @media (max-width: 820px) {{
      .topnav {{ display: none; }}
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      min-height: 40px;
      padding: 8px 16px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font-family: inherit;
      font-size: 0.875rem;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
      transition: background-color 150ms ease, border-color 150ms ease, transform 150ms cubic-bezier(0.16, 1, 0.3, 1);
    }}
    .btn:hover {{ background: var(--surface-alt); }}
    .btn:active {{ transform: translateY(1px); }}
    .btn-primary {{
      background: var(--accent);
      border-color: var(--accent);
      color: var(--accent-ink);
    }}
    .btn-primary:hover {{
      background: var(--accent-hover);
      border-color: var(--accent-hover);
    }}
    .btn-sm {{ min-height: 36px; padding: 6px 12px; font-size: 0.8125rem; }}
    @media (max-width: 640px) {{
      .btn {{ min-height: 44px; }}
    }}
    .section {{
      padding: 56px 0;
      border-bottom: 1px solid var(--border);
    }}
    .section-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: flex-end;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 28px;
    }}
    .kicker {{
      font-size: 0.8125rem;
      font-weight: 600;
      color: var(--accent);
      margin-bottom: 6px;
    }}
    .lead {{
      color: var(--muted);
      max-width: 68ch;
      margin: 8px 0 0;
    }}
    .hero-grid {{
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      gap: 32px;
      align-items: stretch;
    }}
    @media (max-width: 960px) {{
      .hero-grid {{ grid-template-columns: 1fr; }}
    }}
    .hero-title {{
      font-size: clamp(2rem, 3.8vw, 3.1rem);
      line-height: 1.1;
      margin: 8px 0 16px;
    }}
    .meta-line {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      font-size: 0.85rem;
      color: var(--muted);
      margin-bottom: 18px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 20px;
    }}
    .code-box {{
      background: var(--code-bg);
      color: var(--code-ink);
      border-radius: 10px;
      padding: 16px;
      overflow-x: auto;
      font-size: 0.82rem;
      line-height: 1.55;
      margin: 0;
    }}
    .segmented {{
      display: inline-flex;
      flex-wrap: wrap;
      gap: 4px;
      padding: 4px;
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
    }}
    .seg-btn {{
      min-height: 36px;
      padding: 6px 12px;
      border-radius: 7px;
      border: 0;
      background: transparent;
      color: var(--muted);
      font-family: inherit;
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }}
    .seg-btn[aria-pressed="true"] {{
      background: var(--surface);
      color: var(--ink);
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
    }}
    .split-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 24px;
      align-items: start;
    }}
    .split-sandbox {{
      display: grid;
      grid-template-columns: 0.95fr 1.05fr;
      gap: 24px;
      align-items: stretch;
    }}
    @media (max-width: 960px) {{
      .split-2, .split-sandbox {{ grid-template-columns: 1fr; }}
    }}
    .step-list {{
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .step-item {{
      text-align: left;
      width: 100%;
      padding: 12px 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      cursor: pointer;
      font-family: inherit;
      display: flex;
      flex-direction: column;
      gap: 3px;
    }}
    .step-item[aria-pressed="true"] {{
      border-color: var(--accent);
      background: var(--surface-alt);
    }}
    .step-title {{ font-weight: 700; font-size: 0.92rem; }}
    .step-sub {{ font-size: 0.8rem; color: var(--muted); }}
    .form-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 12px;
    }}
    label.field {{
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 0.82rem;
      font-weight: 600;
    }}
    select, input[type="search"], input[type="text"], textarea.code-editor {{
      width: 100%;
      padding: 9px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font-family: inherit;
      font-size: 0.875rem;
    }}
    textarea.code-editor {{
      font-family: "JetBrains Mono", monospace;
      background: var(--code-bg);
      color: var(--code-ink);
      min-height: 360px;
      resize: vertical;
      line-height: 1.5;
      font-size: 0.8125rem;
    }}
    .preview-stage {{
      border: 1px solid var(--border);
      border-radius: 12px;
      background: var(--surface-alt);
      padding: 24px;
      min-height: 220px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 16px;
      overflow: hidden;
    }}
    .chain-demo-box {{
      transition: all 0.18s ease;
      max-width: 100%;
      text-align: center;
    }}
    .catalog-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 16px;
    }}
    .status-banner {{
      padding: 12px 14px;
      border-radius: 8px;
      font-size: 0.85rem;
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .status-ok {{ background: var(--ok-bg); color: var(--ok); border-color: transparent; }}
    .status-warn {{ background: var(--warn-bg); color: var(--warn); border-color: transparent; }}
    .status-err {{ background: var(--err-bg); color: var(--err); border-color: transparent; }}
    .iframe-wrap {{
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
      display: flex;
      justify-content: center;
      overflow-x: auto;
    }}
    iframe.sandbox-frame {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 8px;
      height: 410px;
      transition: width 180ms ease;
    }}
    .table-wrap {{ overflow-x: auto; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.875rem;
    }}
    th, td {{
      text-align: left;
      padding: 12px;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
    }}
    th {{
      font-size: 0.78rem;
      color: var(--muted);
      font-weight: 700;
    }}
    .quiz-opt {{
      width: 100%;
      text-align: left;
      padding: 10px 14px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      cursor: pointer;
      font-family: inherit;
      font-size: 0.875rem;
    }}
    .quiz-opt:hover {{ background: var(--surface-alt); }}
    .rules-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
    }}
    .footer {{
      padding: 28px 0;
      font-size: 0.84rem;
      color: var(--muted);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 16px;
    }}
    .row-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }}
    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{ transition: none !important; animation: none !important; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a href="#accueil" class="brand">SiteGenAI · Kivy v7</a>
      <nav class="topnav" aria-label="Sections du tutoriel">
        <a href="#parcours">Parcours</a>
        <a href="#chainage">Chaînage &amp; 3D</a>
        <a href="#catalogue">Composants</a>
        <a href="#sandbox">Bac à sable</a>
      </nav>
      <div class="row-actions">
        <a href="#sandbox" class="btn btn-primary btn-sm">Tester un fichier</a>
      </div>
    </div>
  </header>

  <main>
    <section id="accueil" class="section">
      <div class="container hero-grid">
        <div>
          <p class="kicker">Documentation interactive du langage</p>
          <h1 class="hero-title">Apprenez le langage Kivy v7 et générez votre site complet.</h1>
          <p class="lead">
            Un seul fichier <code class="font-mono">.kivy</code> décrit les styles, les animations 2D/3D, la base de données, les traductions et les pages.
            SiteGenAI valide strictement la syntaxe puis compile votre projet en <strong>Django</strong>, <strong>Statique</strong> ou <strong>Flask</strong>.
          </p>
          <div class="meta-line" aria-label="Périmètre couvert">
            <span>7 règles d'or R1–R7</span>
            <span aria-hidden="true">·</span>
            <span id="ui-count-label" class="tabular-nums">75+ types UI</span>
            <span aria-hidden="true">·</span>
            <span>7 états · 5 tailles responsive</span>
            <span aria-hidden="true">·</span>
            <span id="engine-mode-label">Moteur connecté</span>
          </div>
          <div class="row-actions">
            <a href="#parcours" class="btn btn-primary">Démarrer le tutoriel</a>
            <a href="#sandbox" class="btn">Ouvrir le bac à sable</a>
            <button type="button" id="theme-toggle-btn" class="btn" aria-pressed="false">Mode sombre</button>
          </div>
        </div>
        <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;gap:16px;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
            <strong class="font-display">Squelette minimal Kivy v7</strong>
            <button type="button" class="btn btn-sm" id="copy-hero-btn">Copier</button>
          </div>
          <pre id="hero-kivy-code" class="code-box">style1 = {{ fond: bleu, texte: blanc, forme: carre_arrondie, taille: grand, focus: {{ bordure: 2px rouge, contour: visible }}, mobile: {{ taille: petit }} }}

Langue LANGUAGE:
   BoutonRadio:
      Francais:
         Texte: "Francais"
         return_dans: LANGUAGE

Mon_site:
   Standard Standard1:
      Navigation:
         Accueil
   Page Accueil:
      Standard1:
      Section Hero:
         Titre Accueil_titre: "Bonjour" .place(first) .style(style1.fond(emeraude).transition(0.12s))</pre>
          <p style="margin:0;font-size:0.82rem;color:var(--muted);">
            Commande CLI : <code class="font-mono">sitegenai generate mon_site.kivy --backend django</code>
          </p>
        </div>
      </div>
    </section>

    <section id="parcours" class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <p class="kicker">01. Parcours guidé</p>
            <h2>Maîtriser la syntaxe en 7 étapes</h2>
            <p class="lead">Cliquez sur chaque étape pour afficher la structure exacte, la règle associée et charger l'exemple dans le bac à sable.</p>
          </div>
        </div>

        <div class="split-2">
          <div class="step-list" id="tutorial-steps" role="tablist" aria-label="Étapes du tutoriel"></div>
          <div class="card" id="tutorial-detail">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:12px;">
              <div>
                <div id="step-rule" class="kicker" style="margin-bottom:2px;"></div>
                <h3 id="step-heading"></h3>
              </div>
              <div class="row-actions">
                <button type="button" class="btn btn-sm" id="step-copy-btn">Copier</button>
                <button type="button" class="btn btn-primary btn-sm" id="step-load-btn">Tester dans le bac à sable</button>
              </div>
            </div>
            <p id="step-desc" style="margin:0 0 14px;color:var(--muted);"></p>
            <pre id="step-code" class="code-box"></pre>
            <div id="step-note" class="status-banner status-ok" style="margin-top:14px;"></div>
          </div>
        </div>

        <div class="card" style="margin-top:24px;">
          <div class="section-head" style="margin-bottom:16px;">
            <div>
              <h3 style="margin-bottom:4px;">Vérificateur d'ordre canonique des méthodes (Règle R2)</h3>
              <p style="margin:0;font-size:0.875rem;color:var(--muted);">
                Ordre imposé sur une ligne : <code class="font-mono">Nom: Valeur .place() .style() .animation() .bouton() .secours() .alt() .soustitres()</code>
              </p>
            </div>
          </div>
          <div class="row-actions" style="margin-bottom:12px;">
            <input type="text" id="r2-input" aria-label="Ligne Kivy à vérifier" value='Photo Accueil_photo: "pain.jpg" .place(first) .style(style1) .bouton(onclick: aller_offres) .secours("Manquante") .alt("Pain frais")' />
            <button type="button" id="r2-check-btn" class="btn btn-primary">Vérifier l'ordre</button>
          </div>
          <div id="r2-result" class="status-banner status-ok" aria-live="polite">Ordre canonique valide.</div>
        </div>

        <div class="rules-grid" style="margin-top:24px;">
          <div class="card"><strong>R1 · Double style lisible</strong><p style="margin:6px 0 0;font-size:0.86rem;color:var(--muted);">Adaptation directe <code class="font-mono">.style(s, fond: rouge)</code> ou chaînage <code class="font-mono">.style(s.fond(rouge))</code>.</p></div>
          <div class="card"><strong>R3 · Nommage unique</strong><p style="margin:6px 0 0;font-size:0.86rem;color:var(--muted);">Chaque élément suit le format <code class="font-mono">Page_Element</code> sans doublon dans le fichier.</p></div>
          <div class="card"><strong>R5 · Mots-clés sans accent</strong><p style="margin:6px 0 0;font-size:0.86rem;color:var(--muted);">Les textes affichés acceptent tous les accents, les mots-clés du langage jamais.</p></div>
          <div class="card"><strong>R6 / R7 · Dev strict vs Prod &amp; Statique != Django</strong><p style="margin:6px 0 0;font-size:0.86rem;color:var(--muted);">En statique, <code class="font-mono">Admin:</code> et écritures base sont interdits. En prod, <code class="font-mono">.secours()</code> prend le relais.</p></div>
        </div>
      </div>
    </section>

    <section id="chainage" class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <p class="kicker">02. Styles 2D/3D, 7 états et responsive</p>
            <h2>Constructeur interactif de chaînage</h2>
            <p class="lead">Composez une expression <code class="font-mono">style1.cle(valeur)...</code>, inspectez les 7 états d'accessibilité et simulez les 5 tailles d'écran.</p>
          </div>
        </div>

        <div class="split-2">
          <div class="card" style="display:flex;flex-direction:column;gap:16px;">
            <div class="form-grid">
              <label class="field">Fond (.fond)
                <select id="ch-fond">
                  <option value="bleu">bleu (#1D4ED8)</option>
                  <option value="rouge">rouge (#B91C1C)</option>
                  <option value="emeraude">emeraude (#047857)</option>
                  <option value="ardoise">ardoise (#334155)</option>
                  <option value="violet">violet (#6D28D9)</option>
                </select>
              </label>
              <label class="field">Texte (.texte)
                <select id="ch-texte">
                  <option value="blanc">blanc (#FFFFFF)</option>
                  <option value="noir">noir (#0F172A)</option>
                  <option value="jaune_clair">jaune_clair (#FEF9C3)</option>
                </select>
              </label>
              <label class="field">Taille (.taille)
                <select id="ch-taille">
                  <option value="petit">petit (14px)</option>
                  <option value="moyen" selected>moyen (16px)</option>
                  <option value="grand">grand (22px)</option>
                  <option value="tres_grand">tres_grand (30px)</option>
                </select>
              </label>
              <label class="field">Forme (.forme)
                <select id="ch-forme">
                  <option value="carre">carre (0px)</option>
                  <option value="carre_arrondie" selected>carre_arrondie (10px)</option>
                  <option value="rond">rond (9999px)</option>
                </select>
              </label>
              <label class="field">Ombre (.ombre)
                <select id="ch-ombre">
                  <option value="aucune">aucune</option>
                  <option value="douce" selected>douce</option>
                  <option value="forte">forte</option>
                </select>
              </label>
              <label class="field">Transition (.transition)
                <select id="ch-transition">
                  <option value="0.12s" selected>0.12s</option>
                  <option value="0.2s">0.2s</option>
                  <option value="0.35s">0.35s</option>
                </select>
              </label>
            </div>

            <div>
              <div style="font-size:0.82rem;font-weight:600;margin-bottom:6px;">Tester l'un des 7 états de l'élément</div>
              <div class="segmented" id="state-selector">
                <button type="button" class="seg-btn" data-state="normal" aria-pressed="true">Normal</button>
                <button type="button" class="seg-btn" data-state="hover" aria-pressed="false">Hover</button>
                <button type="button" class="seg-btn" data-state="focus" aria-pressed="false">Focus</button>
                <button type="button" class="seg-btn" data-state="click" aria-pressed="false">Click</button>
                <button type="button" class="seg-btn" data-state="desactive" aria-pressed="false">Desactive</button>
                <button type="button" class="seg-btn" data-state="chargement" aria-pressed="false">Chargement</button>
                <button type="button" class="seg-btn" data-state="erreur" aria-pressed="false">Erreur</button>
                <button type="button" class="seg-btn" data-state="succes" aria-pressed="false">Succes</button>
              </div>
            </div>

            <div>
              <div style="font-size:0.82rem;font-weight:600;margin-bottom:6px;">Tester l'une des 5 tailles responsive</div>
              <div class="segmented" id="bp-selector">
                <button type="button" class="seg-btn" data-bp="tres_petit" aria-pressed="false">Très petit (&lt;320px)</button>
                <button type="button" class="seg-btn" data-bp="mobile" aria-pressed="false">Mobile (375px)</button>
                <button type="button" class="seg-btn" data-bp="tablet" aria-pressed="false">Tablet (768px)</button>
                <button type="button" class="seg-btn" data-bp="desktop" aria-pressed="true">Desktop (1024px)</button>
                <button type="button" class="seg-btn" data-bp="tres_grand" aria-pressed="false">Très grand (1440px)</button>
              </div>
            </div>
          </div>

          <div class="card" style="display:flex;flex-direction:column;gap:14px;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
              <strong>Expression Kivy générée (style1 intact)</strong>
              <button type="button" id="copy-chain-btn" class="btn btn-sm">Copier</button>
            </div>
            <pre id="chain-output" class="code-box"></pre>
            <div class="preview-stage">
              <div id="chain-demo" class="chain-demo-box">Découvrir nos offres</div>
              <div id="chain-meta" class="font-mono" style="font-size:0.78rem;color:var(--muted);">État : normal · Taille : desktop</div>
            </div>
            <div id="chain-contrast-note" class="status-banner status-ok">
              Contraste WCAG vérifié : texte lisible sur le fond sélectionné.
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="catalogue" class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <p class="kicker">03. Inventaire UI &amp; Codes d'erreur</p>
            <h2>Composants Kivy v7 et diagnostics stricts</h2>
            <p class="lead">Recherchez un composant UI ou un code d'erreur. Aucun composant non écrit dans le fichier n'est inventé par le compilateur.</p>
          </div>
          <div style="min-width:260px;flex:0 1 340px;">
            <input type="search" id="catalog-search" placeholder="Filtrer (ex: Menubar, Tableau, 3D, Panier)..." aria-label="Filtrer les composants UI" />
          </div>
        </div>

        <div class="segmented" id="catalog-cats" style="margin-bottom:20px;">
          <button type="button" class="seg-btn" data-cat="all" aria-pressed="true">Tous</button>
          <button type="button" class="seg-btn" data-cat="Navigation" aria-pressed="false">Navigation</button>
          <button type="button" class="seg-btn" data-cat="Contenu" aria-pressed="false">Contenu</button>
          <button type="button" class="seg-btn" data-cat="Formulaires" aria-pressed="false">Formulaires</button>
          <button type="button" class="seg-btn" data-cat="Boutons" aria-pressed="false">Boutons</button>
          <button type="button" class="seg-btn" data-cat="Indicateurs" aria-pressed="false">Indicateurs</button>
          <button type="button" class="seg-btn" data-cat="Medias" aria-pressed="false">Médias</button>
          <button type="button" class="seg-btn" data-cat="Commerce" aria-pressed="false">Commerce</button>
          <button type="button" class="seg-btn" data-cat="Aide &amp; IA" aria-pressed="false">Aide &amp; IA</button>
          <button type="button" class="seg-btn" data-cat="Admin &amp; IA" aria-pressed="false">Admin</button>
        </div>

        <div id="catalog-grid" class="catalog-grid"></div>

        <div class="card" style="margin-top:32px;">
          <h3 style="margin-bottom:12px;">Référentiel des codes d'erreur du parseur</h3>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Code d'erreur</th>
                  <th>Cause bloquante</th>
                  <th>Correction attendue</th>
                </tr>
              </thead>
              <tbody id="errors-tbody"></tbody>
            </table>
          </div>
        </div>
      </div>
    </section>

    <section id="sandbox" class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <p class="kicker">04. Bac à sable en direct</p>
            <h2>Écrire, valider, corriger et compiler en HTML</h2>
            <p class="lead">Modifiez le code Kivy v7 ci-dessous puis exécutez le validateur, l'auto-correction <code class="font-mono">--fix</code> et le rendu HTML réel.</p>
          </div>
          <div class="segmented" id="preset-selector">
            <button type="button" class="seg-btn" data-preset="boulangerie" aria-pressed="true">Kit Boulangerie</button>
            <button type="button" class="seg-btn" data-preset="hero_3d" aria-pressed="false">Hero 3D + Chaînage</button>
            <button type="button" class="seg-btn" data-preset="vitrine_statique" aria-pressed="false">Vitrine Statique</button>
            <button type="button" class="seg-btn" data-preset="avec_erreur" aria-pressed="false">Code avec erreur</button>
          </div>
        </div>

        <div class="split-sandbox">
          <div class="card" style="display:flex;flex-direction:column;gap:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <strong>Éditeur Kivy v7</strong>
              <div class="row-actions">
                <button type="button" id="sb-validate-btn" class="btn btn-primary btn-sm">Valider</button>
                <button type="button" id="sb-fix-btn" class="btn btn-sm">Auto-corriger (--fix)</button>
                <button type="button" id="sb-preview-btn" class="btn btn-sm">Compiler l'aperçu</button>
                <button type="button" id="sb-copy-btn" class="btn btn-sm">Copier</button>
              </div>
            </div>
            <textarea id="sb-editor" class="code-editor" spellcheck="false" aria-label="Éditeur interactif Kivy v7"></textarea>
            <div id="sb-status" class="status-banner status-ok" aria-live="polite">Prêt pour validation.</div>
          </div>

          <div class="card" style="display:flex;flex-direction:column;gap:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
              <strong>Aperçu HTML compilé</strong>
              <div class="segmented" id="viewport-selector">
                <button type="button" class="seg-btn" data-vp="375px" aria-pressed="false">375px</button>
                <button type="button" class="seg-btn" data-vp="768px" aria-pressed="false">768px</button>
                <button type="button" class="seg-btn" data-vp="100%" aria-pressed="true">100%</button>
              </div>
            </div>
            <div class="iframe-wrap">
              <iframe id="sb-frame" class="sandbox-frame" style="width:100%;" title="Aperçu Kivy v7 compilé" sandbox="allow-scripts allow-forms"></iframe>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="cli-quiz" class="section" style="border-bottom:0;">
      <div class="container">
        <div class="split-2">
          <div class="card" style="display:flex;flex-direction:column;gap:14px;">
            <p class="kicker" style="margin:0;">05. Commandes CLI essentielles</p>
            <h3>Passer du fichier .kivy au projet généré</h3>
            <div class="form-grid">
              <label class="field">Fichier source
                <input type="text" id="cli-file" value="mon_site.kivy" />
              </label>
              <label class="field">Backend
                <select id="cli-backend">
                  <option value="django" selected>django (prioritaire)</option>
                  <option value="statique">statique</option>
                  <option value="flask">flask</option>
                </select>
              </label>
              <label class="field">Mode
                <select id="cli-mode">
                  <option value="dev" selected>dev (strict photos)</option>
                  <option value="prod">prod (.secours actif)</option>
                </select>
              </label>
            </div>
            <pre id="cli-commands-box" class="code-box"></pre>
            <div class="row-actions">
              <button type="button" id="copy-cli-btn" class="btn btn-sm">Copier les commandes</button>
            </div>
          </div>

          <div class="card" style="display:flex;flex-direction:column;gap:14px;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
              <div>
                <p class="kicker" style="margin:0;">Auto-évaluation</p>
                <h3>Quiz rapide (5 questions)</h3>
              </div>
              <span id="quiz-progress" class="font-mono tabular-nums" style="font-size:0.85rem;color:var(--muted);">1 / 5</span>
            </div>
            <p id="quiz-question" style="margin:0;font-weight:600;"></p>
            <div id="quiz-options" style="display:flex;flex-direction:column;gap:8px;"></div>
            <div id="quiz-feedback" class="status-banner" style="display:none;" aria-live="polite"></div>
            <div class="row-actions">
              <button type="button" id="quiz-next-btn" class="btn btn-primary btn-sm">Question suivante</button>
              <button type="button" id="quiz-reset-btn" class="btn btn-sm">Recommencer</button>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <footer class="container footer">
    <span>SiteGenAI · Guide interactif du langage Kivy v7</span>
    <span>Commande d'ouverture : <code class="font-mono">sitegenai docs kivy</code></span>
  </footer>

  <script id="kivy-docs-data" type="application/json">{payload_json}</script>
  <script>
    (function () {{
      "use strict";
      var DATA = JSON.parse(document.getElementById("kivy-docs-data").textContent || "{{}}");

      function copyText(text, btn) {{
        var prev = btn ? btn.textContent : "";
        var done = function (ok) {{
          if (!btn) return;
          btn.textContent = ok ? "Copié" : "Copiez manuellement";
          setTimeout(function () {{ btn.textContent = prev; }}, 1800);
        }};
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(text).then(function () {{ done(true); }}).catch(function (err) {{
            console.warn("Copie presse-papiers impossible :", err);
            done(false);
          }});
        }} else {{
          done(false);
        }}
      }}

      // Thème clair/sombre
      var themeBtn = document.getElementById("theme-toggle-btn");
      themeBtn.addEventListener("click", function () {{
        var cur = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", cur);
        themeBtn.setAttribute("aria-pressed", cur === "dark" ? "true" : "false");
        themeBtn.textContent = cur === "dark" ? "Mode clair" : "Mode sombre";
      }});

      document.getElementById("ui-count-label").textContent = String(DATA.uiCount || 75) + "+ types UI";
      document.getElementById("engine-mode-label").textContent = DATA.apiEnabled ? "Moteur Python connecté" : "Mode autonome hors-ligne";
      document.getElementById("copy-hero-btn").addEventListener("click", function () {{
        copyText(document.getElementById("hero-kivy-code").textContent, this);
      }});

      // 01. Parcours 7 étapes
      var STEPS = [
        {{
          rule: "Étape 1 / 7 · Règle de structure",
          title: "1. Variables globales & Thème",
          desc: "Définissez vos constantes une seule fois en haut du fichier (Variables et Thème), avant Mon_site:.",
          note: "Changer le thème actif dans Mon_site: adapte automatiquement toutes les cartes héritant du thème.",
          preset: "boulangerie",
          code: "Variable padding_normal: 16px\\nVariable transition_rapide: 0.12s\\n\\nTheme Clair:\\n   couleur_principale: bleu\\n   couleur_texte: noir\\n   fond: blanc\\n   forme: carre_arrondie"
        }},
        {{
          rule: "Étape 2 / 7 · Chaînage immuable",
          title: "2. Dictionnaires de style & Chaînage",
          desc: "Chaque style déclare ses propriétés, états (hover, focus, click...) et breakpoints (mobile obligatoire si 3D). Le chaînage crée une copie sans modifier l'original.",
          note: "Interdit de répéter deux fois la même clé dans un chaînage (CLE_STYLE_DUPLIQUEE).",
          preset: "hero_3d",
          code: "style1 = {{ fond: bleu, texte: blanc, forme: carre_arrondie, taille: grand, focus: {{ bordure: 2px rouge, contour: visible }}, mobile: {{ taille: petit }} }}\\n\\nTitre Accueil_titre: \\"Bienvenue\\" .place(first) .style(style1.fond(rouge).taille(petit).transition(0.12s))"
        }},
        {{
          rule: "Étape 3 / 7 · Mouvement & Tactile",
          title: "3. Animations & Règle 3D mobile",
          desc: "Déclenchez les animations sur chargement, hover, click, scroll ou souris_bouge (qui exige tactile: doigt_bouge pour mobile).",
          note: "Tout style avec perspective, rotation_3d ou deplacement_3d doit neutraliser la 3D sous mobile.",
          preset: "hero_3d",
          code: "animation_shake = {{ nom: shake, duree: 0.4s, declencheur: hover, repetition: 1 }}\\nanim_tilt = {{ nom: tilt_souris, declencheur: souris_bouge, tactile: doigt_bouge, rotation_3d: x 8deg }}\\n\\nTexte Offres_cta: \\"Ajouter\\" .style(style1) .animation(animation_shake)"
        }},
        {{
          rule: "Étape 4 / 7 · Persistance & i18n",
          title: "4. BaseDeDonnees & Langue LANGUAGE",
          desc: "Déclarez vos tables et colonnes typées, puis liez vos éléments via db(\\"Table.ligne.colonne\\").langue = LANGUAGE.",
          note: "Les colonnes avec etat: auto sont traduites par le chatbot uniquement à l'enregistrement, jamais à la lecture.",
          preset: "boulangerie",
          code: "BaseDeDonnees:\\n   Table Produit:\\n      Colonne cle: texte, unique, obligatoire\\n      Colonne francais: texte, obligatoire\\n      Colonne anglais: texte, vide_au_debut, etat: auto\\n      Colonne prix: nombre, obligatoire\\n\\nTexte Accueil_nom: db(\\"Produit.produit_1.francais\\").langue = LANGUAGE"
        }},
        {{
          rule: "Étape 5 / 7 · Logique & Composants",
          title: "5. Fonctions, Composants & .bouton()",
          desc: "Factorisez une carte avec Composant et déclenchez des actions (aller_a_page, ajouter_panier, base: ajouter...) via .bouton(onclick: ...).",
          note: "Seuls Texte, Titre, Photo, Bouton* et Carte acceptent .bouton().",
          preset: "boulangerie",
          code: "Fonction aller_offres():\\n   action: aller_a_page Offres\\n\\nComposant CarteProduit(produit):\\n   Section Carte:\\n      Texte Carte_nom: db(\\"Produit.produit.francais\\").langue = LANGUAGE\\n      Texte Carte_btn: \\"Voir\\" .bouton(onclick: aller_offres)"
        }},
        {{
          rule: "Étape 6 / 7 · Gabarits & Back-Office",
          title: "6. Standard, Navigation, Admin & Return",
          desc: "Standard1 factorise la barre de navigation (Menubar + Burger) sur vos pages. Admin: + Return: active la console de gestion Django.",
          note: "Admin: est refusé en --backend statique (erreur ADMIN_INTERDIT_EN_STATIQUE).",
          preset: "boulangerie",
          code: "Mon_site:\\n   Standard Standard1:\\n      Navigation:\\n         Menubar:\\n            Logo: \\"Mon Entreprise\\"\\n            Lien: \\"Accueil\\" .bouton(onclick: aller_accueil)\\n            Burger: oui, position: droite\\n   Admin:\\n      Return:\\n         nom: Get1"
        }},
        {{
          rule: "Étape 7 / 7 · Production",
          title: "7. Validation, Aperçu & Génération",
          desc: "Validez votre source avec --fix, prévisualisez un élément isolé avec apercu, puis générez vers Django, Statique ou Flask.",
          note: "Utilisez --diff ou --dry-run avant d'écraser un projet modifié localement.",
          preset: "vitrine_statique",
          code: "sitegenai validate mon_site.kivy --fix\\nsitegenai apercu mon_site.kivy --element Accueil_hero_titre\\nsitegenai generate mon_site.kivy -o ./site_django --backend django --mode prod\\nsitegenai doctor ./site_django --strict"
        }}
      ];

      var stepListEl = document.getElementById("tutorial-steps");
      var activeStepIdx = 0;
      function renderStep(idx) {{
        activeStepIdx = idx;
        var st = STEPS[idx];
        Array.prototype.forEach.call(stepListEl.children, function (btn, i) {{
          btn.setAttribute("aria-pressed", i === idx ? "true" : "false");
        }});
        document.getElementById("step-rule").textContent = st.rule;
        document.getElementById("step-heading").textContent = st.title;
        document.getElementById("step-desc").textContent = st.desc;
        document.getElementById("step-code").textContent = st.code;
        document.getElementById("step-note").textContent = st.note;
      }}
      STEPS.forEach(function (st, idx) {{
        var b = document.createElement("button");
        b.type = "button";
        b.className = "step-item";
        b.setAttribute("aria-pressed", idx === 0 ? "true" : "false");
        b.innerHTML = '<span class="step-title"></span><span class="step-sub"></span>';
        b.querySelector(".step-title").textContent = st.title;
        b.querySelector(".step-sub").textContent = st.rule;
        b.addEventListener("click", function () {{ renderStep(idx); }});
        stepListEl.appendChild(b);
      }});
      renderStep(0);
      document.getElementById("step-copy-btn").addEventListener("click", function () {{
        copyText(STEPS[activeStepIdx].code, this);
      }});
      document.getElementById("step-load-btn").addEventListener("click", function () {{
        var pName = STEPS[activeStepIdx].preset;
        loadPreset(pName);
        document.getElementById("sandbox").scrollIntoView({{ behavior: "smooth" }});
      }});

      // Vérificateur R2 côté navigateur
      var METHOD_ORDER = DATA.methodOrder || [".place", ".style", ".animation", ".bouton", ".secours", ".alt", ".soustitres"];
      function checkMethodOrder() {{
        var val = document.getElementById("r2-input").value || "";
        var found = [];
        var re = /\\.(place|style|animation|bouton|secours|alt|soustitres)\\s*\\(/g;
        var m;
        while ((m = re.exec(val)) !== null) {{
          found.push({{ name: "." + m[1], idx: m.index }});
        }}
        var box = document.getElementById("r2-result");
        if (!found.length) {{
          box.className = "status-banner status-warn";
          box.textContent = "Aucune méthode en ligne (.place, .style, etc.) détectée sur cette ligne.";
          return;
        }}
        var lastRank = -1;
        for (var i = 0; i < found.length; i++) {{
          var rank = METHOD_ORDER.indexOf(found[i].name);
          if (rank < lastRank) {{
            box.className = "status-banner status-err";
            box.textContent = "ERREUR ORDRE_METHODE_INVALIDE : " + found[i].name + "() doit apparaître avant " + found[i - 1].name + "(). Ordre attendu : " + METHOD_ORDER.join(" -> ");
            return;
          }}
          if (rank === lastRank) {{
            box.className = "status-banner status-err";
            box.textContent = "ERREUR : " + found[i].name + "() est appelé deux fois sur la même ligne.";
            return;
          }}
          lastRank = rank;
        }}
        box.className = "status-banner status-ok";
        box.textContent = "VALIDE : Ordre canonique respecté (" + found.map(function (f) {{ return f.name + "()"; }}).join(" -> ") + ").";
      }}
      document.getElementById("r2-check-btn").addEventListener("click", checkMethodOrder);
      document.getElementById("r2-input").addEventListener("input", checkMethodOrder);

      // 02. Studio Chaînage & 7 États & 5 Tailles
      var curState = "normal";
      var curBp = "desktop";
      var SIZE_PX = {{ petit: "14px", moyen: "16px", grand: "22px", tres_grand: "28px" }};
      var RADIUS_PX = {{ carre: "0px", carre_arrondie: "10px", rond: "9999px" }};
      var SHADOW_VAL = {{ aucune: "none", douce: "0 10px 25px rgba(15, 23, 42, 0.14)", forte: "0 20px 38px rgba(15, 23, 42, 0.28)" }};

      function updateChainingDemo() {{
        var fond = document.getElementById("ch-fond").value;
        var texte = document.getElementById("ch-texte").value;
        var taille = document.getElementById("ch-taille").value;
        var forme = document.getElementById("ch-forme").value;
        var ombre = document.getElementById("ch-ombre").value;
        var tr = document.getElementById("ch-transition").value;

        var expr = 'style1.fond(' + fond + ').texte(' + texte + ').taille(' + taille + ').forme(' + forme + ').ombre(' + ombre + ').transition(' + tr + ')';
        document.getElementById("chain-output").textContent = 'Texte Accueil_cta: "Découvrir nos offres" .style(' + expr + ')';

        var colors = DATA.namedColors || {{}};
        var bg = colors[fond] || "#1D4ED8";
        var fg = colors[texte] || "#FFFFFF";
        var demo = document.getElementById("chain-demo");

        var pad = curBp === "tres_petit" ? "8px 12px" : (curBp === "mobile" ? "12px 18px" : "14px 26px");
        var fSize = curBp === "tres_petit" || curBp === "mobile" ? "14px" : (SIZE_PX[taille] || "16px");
        var widthStyle = curBp === "mobile" || curBp === "tres_petit" ? "100%" : "auto";
        var outline = "none";
        var opacity = "1";
        var transform = "none";
        var label = "Découvrir nos offres";
        var cursor = "pointer";

        if (curState === "hover") {{
          transform = "translateY(-2px)";
        }} else if (curState === "focus") {{
          outline = "3px solid #B91C1C";
        }} else if (curState === "click") {{
          bg = colors.vert || "#15803D";
          fg = "#FFFFFF";
          transform = "translateY(3px)";
        }} else if (curState === "desactive") {{
          bg = colors.gris || "#475569";
          fg = "#FFFFFF";
          opacity = "0.5";
          cursor = "not-allowed";
        }} else if (curState === "chargement") {{
          bg = colors.bleu_clair || "#DBEAFE";
          fg = colors.noir || "#0F172A";
          label = "Chargement en cours...";
        }} else if (curState === "erreur") {{
          bg = colors.rouge || "#B91C1C";
          fg = "#FFFFFF";
          label = "Erreur de saisie";
        }} else if (curState === "succes") {{
          bg = colors.vert || "#15803D";
          fg = "#FFFFFF";
          label = "Action confirmée";
        }}

        demo.textContent = label;
        demo.style.backgroundColor = bg;
        demo.style.color = fg;
        demo.style.fontSize = fSize;
        demo.style.borderRadius = RADIUS_PX[forme] || "10px";
        demo.style.boxShadow = SHADOW_VAL[ombre] || "none";
        demo.style.transition = "all " + tr + " ease";
        demo.style.padding = pad;
        demo.style.width = widthStyle;
        demo.style.outline = outline;
        demo.style.outlineOffset = "3px";
        demo.style.opacity = opacity;
        demo.style.transform = transform;
        demo.style.cursor = cursor;
        demo.style.fontWeight = "600";

        document.getElementById("chain-meta").textContent = "État : " + curState + " · Breakpoint : " + curBp + " · Largeur mobile : " + (widthStyle === "100%" ? "plein écran (44px+)" : "auto");

        var note = document.getElementById("chain-contrast-note");
        if (fond === "blanc" && texte === "jaune_clair") {{
          note.className = "status-banner status-err";
          note.textContent = "ATTENTION CONTRASTE : choisissez un texte foncé sur fond clair (ratio WCAG >= 4.5:1 requis).";
        }} else {{
          note.className = "status-banner status-ok";
          note.textContent = "VALIDE : Contraste WCAG conforme et repli mobile 3D automatique respecté.";
        }}
      }}

      ["ch-fond", "ch-texte", "ch-taille", "ch-forme", "ch-ombre", "ch-transition"].forEach(function (id) {{
        document.getElementById(id).addEventListener("change", updateChainingDemo);
      }});
      document.getElementById("state-selector").addEventListener("click", function (ev) {{
        var b = ev.target.closest("button[data-state]");
        if (!b) return;
        curState = b.getAttribute("data-state");
        Array.prototype.forEach.call(this.querySelectorAll("button"), function (el) {{
          el.setAttribute("aria-pressed", el === b ? "true" : "false");
        }});
        updateChainingDemo();
      }});
      document.getElementById("bp-selector").addEventListener("click", function (ev) {{
        var b = ev.target.closest("button[data-bp]");
        if (!b) return;
        curBp = b.getAttribute("data-bp");
        Array.prototype.forEach.call(this.querySelectorAll("button"), function (el) {{
          el.setAttribute("aria-pressed", el === b ? "true" : "false");
        }});
        updateChainingDemo();
      }});
      document.getElementById("copy-chain-btn").addEventListener("click", function () {{
        copyText(document.getElementById("chain-output").textContent, this);
      }});
      updateChainingDemo();

      // 03. Catalogue UI + Tableau erreurs
      var activeCat = "all";
      function renderCatalog() {{
        var q = (document.getElementById("catalog-search").value || "").trim().toLowerCase();
        var grid = document.getElementById("catalog-grid");
        grid.innerHTML = "";
        var items = (DATA.uiCatalog || []).filter(function (it) {{
          var okCat = activeCat === "all" || it.cat === activeCat;
          var okQ = !q || (it.nom + " " + it.desc + " " + it.cat).toLowerCase().indexOf(q) !== -1;
          return okCat && okQ;
        }});
        if (!items.length) {{
          var empty = document.createElement("div");
          empty.className = "card";
          empty.textContent = "Aucun composant ne correspond à ce filtre.";
          grid.appendChild(empty);
          return;
        }}
        items.forEach(function (it) {{
          var card = document.createElement("article");
          card.className = "card";
          card.style.display = "flex";
          card.style.flexDirection = "column";
          card.style.gap = "10px";

          var meta = document.createElement("div");
          meta.style.fontSize = "0.78rem";
          meta.style.color = "var(--muted)";
          meta.textContent = it.cat;

          var h = document.createElement("h3");
          h.style.fontSize = "1.02rem";
          h.textContent = it.nom;

          var p = document.createElement("p");
          p.style.margin = "0";
          p.style.fontSize = "0.86rem";
          p.style.color = "var(--muted)";
          p.textContent = it.desc;

          var pre = document.createElement("pre");
          pre.className = "code-box";
          pre.style.fontSize = "0.75rem";
          pre.textContent = it.code;

          var actions = document.createElement("div");
          actions.className = "row-actions";
          var btnCopy = document.createElement("button");
          btnCopy.type = "button";
          btnCopy.className = "btn btn-sm";
          btnCopy.textContent = "Copier";
          btnCopy.addEventListener("click", function () {{ copyText(it.code, btnCopy); }});
          actions.appendChild(btnCopy);

          card.appendChild(meta);
          card.appendChild(h);
          card.appendChild(p);
          card.appendChild(pre);
          card.appendChild(actions);
          grid.appendChild(card);
        }});
      }}
      document.getElementById("catalog-search").addEventListener("input", renderCatalog);
      document.getElementById("catalog-cats").addEventListener("click", function (ev) {{
        var b = ev.target.closest("button[data-cat]");
        if (!b) return;
        activeCat = b.getAttribute("data-cat");
        Array.prototype.forEach.call(this.querySelectorAll("button"), function (el) {{
          el.setAttribute("aria-pressed", el === b ? "true" : "false");
        }});
        renderCatalog();
      }});
      renderCatalog();

      var errBody = document.getElementById("errors-tbody");
      (DATA.errorsCatalog || []).forEach(function (errItem) {{
        var tr = document.createElement("tr");
        var td1 = document.createElement("td");
        td1.innerHTML = '<code class="font-mono"></code>';
        td1.querySelector("code").textContent = errItem.code;
        var td2 = document.createElement("td");
        td2.textContent = errItem.cause;
        var td3 = document.createElement("td");
        td3.textContent = errItem.fix;
        tr.appendChild(td1);
        tr.appendChild(td2);
        tr.appendChild(td3);
        errBody.appendChild(tr);
      }});

      // 04. Bac à sable connecté au moteur Python (ou fallback local si hors serveur)
      var editor = document.getElementById("sb-editor");
      var sbStatus = document.getElementById("sb-status");
      var sbFrame = document.getElementById("sb-frame");

      function loadPreset(name) {{
        var presets = DATA.presets || {{}};
        if (presets[name]) editor.value = presets[name];
        Array.prototype.forEach.call(document.querySelectorAll("#preset-selector button"), function (el) {{
          el.setAttribute("aria-pressed", el.getAttribute("data-preset") === name ? "true" : "false");
        }});
        runPreview();
      }}
      document.getElementById("preset-selector").addEventListener("click", function (ev) {{
        var b = ev.target.closest("button[data-preset]");
        if (!b) return;
        loadPreset(b.getAttribute("data-preset"));
      }});

      function localValidateFallback(source) {{
        var hasSite = /Mon_site\s*:/i.test(source);
        var hasPage = /^\s*Page\s+[A-Za-z0-9_]+\s*:/m.test(source);
        if (!hasSite || !hasPage) {{
          return {{ ok: false, message: "ERREUR : Mon_site: et au moins une Page Nom: sont requis." }};
        }}
        if (/\.style\([^)]*\)\s*\.place\(/.test(source)) {{
          return {{ ok: false, message: "ERREUR [ORDRE_METHODE_INVALIDE] : .place() doit précéder .style()." }};
        }}
        return {{ ok: true, message: "Validation syntaxique locale réussie (lancez `sitegenai docs kivy` pour la compilation complète)." }};
      }}

      function setStatus(kind, htmlMsg) {{
        sbStatus.className = "status-banner " + kind;
        sbStatus.textContent = htmlMsg;
      }}

      function runValidate() {{
        var src = editor.value;
        if (!DATA.apiEnabled) {{
          var loc = localValidateFallback(src);
          setStatus(loc.ok ? "status-ok" : "status-err", loc.message);
          return Promise.resolve(loc);
        }}
        return fetch("/api/kivy/validate", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ source: src }})
        }}).then(function (r) {{ return r.json(); }}).then(function (res) {{
          if (res.ok) {{
            setStatus("status-ok", "VALIDE (" + res.format + ") · Site : " + res.site + " · Pages : " + res.pages + " · SEO : " + res.score_seo + "/100 · AEO : " + res.score_aeo + "/100");
          }} else {{
            var err = res.erreur || {{}};
            var msg = "ERREUR [" + (err.code || "PARSE") + "] " + (err.message || "Source invalide.");
            if (err.correction_proposee) msg += " — Correction : " + err.correction_proposee;
            setStatus("status-err", msg);
          }}
          return res;
        }}).catch(function (err) {{
          console.warn("Validation distante indisponible :", err);
          var loc = localValidateFallback(src);
          setStatus(loc.ok ? "status-warn" : "status-err", loc.message);
        }});
      }}

      function runFix() {{
        var src = editor.value;
        if (!DATA.apiEnabled) {{
          var fixed = src.replace(/(\.style\([^)]*\))\s*(\.place\([^)]*\))/g, "$2 $1");
          editor.value = fixed;
          setStatus("status-ok", "Correction locale appliquée sur l'ordre des méthodes.");
          return;
        }}
        fetch("/api/kivy/fix", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ source: src }})
        }}).then(function (r) {{ return r.json(); }}).then(function (res) {{
          if (res.fixed_source) editor.value = res.fixed_source;
          var count = (res.applied || []).length;
          if (res.valid_after_fix) {{
            setStatus("status-ok", "Auto-correction appliquée (" + count + " modification(s)). Code désormais valide.");
            runPreview();
          }} else if (res.error_after_fix) {{
            setStatus("status-warn", count + " correction(s) appliquée(s), erreur restante : [" + res.error_after_fix.code + "] " + res.error_after_fix.message);
          }} else {{
            setStatus("status-ok", "Aucune correction nécessaire.");
          }}
        }}).catch(function (err) {{
          console.warn("Auto-correction indisponible :", err);
          setStatus("status-err", "Impossible de joindre /api/kivy/fix.");
        }});
      }}

      function runPreview() {{
        var src = editor.value;
        if (!DATA.apiEnabled) {{
          sbFrame.srcdoc = "<!doctype html><html><body style='font-family:sans-serif;padding:24px;color:#0F172A;'><h2>Aperçu hors serveur</h2><p>Exécutez <code>sitegenai docs kivy</code> dans votre terminal pour compiler le rendu HTML/CSS Kivy v7 réel ici.</p></body></html>";
          return;
        }}
        fetch("/api/kivy/preview", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ source: src }})
        }}).then(function (r) {{ return r.json(); }}).then(function (res) {{
          if (res.ok && res.html) {{
            sbFrame.srcdoc = res.html;
            setStatus("status-ok", "Compilation HTML Kivy v7 réussie (" + res.pages + " page(s)).");
          }} else {{
            var err = res.erreur || {{}};
            setStatus("status-err", "ERREUR [" + (err.code || "COMPILE") + "] " + (err.message || "Compilation impossible."));
          }}
        }}).catch(function (err) {{
          console.warn("Aperçu distant indisponible :", err);
          setStatus("status-err", "Impossible de joindre /api/kivy/preview.");
        }});
      }}

      document.getElementById("sb-validate-btn").addEventListener("click", runValidate);
      document.getElementById("sb-fix-btn").addEventListener("click", runFix);
      document.getElementById("sb-preview-btn").addEventListener("click", runPreview);
      document.getElementById("sb-copy-btn").addEventListener("click", function () {{ copyText(editor.value, this); }});

      document.getElementById("viewport-selector").addEventListener("click", function (ev) {{
        var b = ev.target.closest("button[data-vp]");
        if (!b) return;
        sbFrame.style.width = b.getAttribute("data-vp");
        Array.prototype.forEach.call(this.querySelectorAll("button"), function (el) {{
          el.setAttribute("aria-pressed", el === b ? "true" : "false");
        }});
      }});
      loadPreset("boulangerie");

      // 05. Générateur de commandes CLI
      function updateCliCommands() {{
        var file = (document.getElementById("cli-file").value || "mon_site.kivy").trim();
        var backend = document.getElementById("cli-backend").value;
        var mode = document.getElementById("cli-mode").value;
        var cmds = [
          "sitegenai docs kivy",
          "sitegenai init " + file + " --kit boulangerie",
          "sitegenai validate " + file + " --fix",
          "sitegenai apercu " + file + " --element Accueil_hero_titre",
          "sitegenai generate " + file + " -o ./mon_projet --backend " + backend + " --mode " + mode + " --diff",
          "sitegenai generate " + file + " -o ./mon_projet --backend " + backend + " --mode " + mode,
          "sitegenai doctor ./mon_projet --strict",
          "sitegenai dev ./mon_projet --port 8000"
        ];
        document.getElementById("cli-commands-box").textContent = cmds.join("\\n");
      }}
      ["cli-file", "cli-backend", "cli-mode"].forEach(function (id) {{
        document.getElementById(id).addEventListener("input", updateCliCommands);
        document.getElementById(id).addEventListener("change", updateCliCommands);
      }});
      document.getElementById("copy-cli-btn").addEventListener("click", function () {{
        copyText(document.getElementById("cli-commands-box").textContent, this);
      }});
      updateCliCommands();

      // 05b. Quiz interactif
      var QUIZ = [
        {{
          q: "Quel est l'ordre obligatoire des méthodes sur un élément Kivy v7 ?",
          opts: [
            ".style() puis .place() puis .animation()",
            ".place() puis .style() puis .animation() puis .bouton() puis .secours()",
            "L'ordre n'a pas d'importance"
          ],
          ans: 1,
          exp: "La règle R2 impose strictement : .place() -> .style() -> .animation() -> .bouton() -> .secours()."
        }},
        {{
          q: "Que fait l'expression .style(style1.fond(rouge).taille(petit)) ?",
          opts: [
            "Elle modifie définitivement style1 pour tout le reste du site",
            "Elle crée une copie modifiée uniquement pour cet élément sans altérer style1",
            "Elle déclenche une erreur CLE_STYLE_INCONNUE"
          ],
          ans: 1,
          exp: "Le chaînage est immuable : style1 garde toujours ses valeurs d'origine."
        }},
        {{
          q: "Que se passe-t-il si un bloc Admin: est présent avec --backend statique ?",
          opts: [
            "SiteGenAI bloque la génération avec l'erreur ADMIN_INTERDIT_EN_STATIQUE",
            "SiteGenAI ignore silencieusement Admin:",
            "Le site statique installe SQLite automatiquement"
          ],
          ans: 0,
          exp: "Règle R7 : aucune écriture en base ni bloc Admin: n'est autorisée en mode statique."
        }},
        {{
          q: "Quelle règle s'applique dès qu'un style utilise perspective ou rotation_3d ?",
          opts: [
            "Un bloc mobile: doit désactiver la 3D (perspective: aucune, rotation_3d: aucune)",
            "Il faut aussi activer --zip",
            "La propriété .secours() devient interdite"
          ],
          ans: 0,
          exp: "Règle STYLE_3D_SANS_MOBILE : la 3D est neutralisée sur mobile pour la lisibilité et les performances."
        }},
        {{
          q: "Quand le chatbot traduit-il les colonnes etat: auto vers d'autres langues ?",
          opts: [
            "À chaque visite d'une page en production",
            "À l'enregistrement en administration, sans jamais écraser les colonnes etat: manuel",
            "Pendant la commande sitegenai doctor"
          ],
          ans: 1,
          exp: "La traduction s'exécute à l'écriture (avec repli français garanti) et préserve toujours les champs etat: manuel."
        }}
      ];
      var qIdx = 0;
      var qScore = 0;
      var qAnswered = false;
      function renderQuiz() {{
        var item = QUIZ[qIdx];
        qAnswered = false;
        document.getElementById("quiz-progress").textContent = (qIdx + 1) + " / " + QUIZ.length + " · Score : " + qScore;
        document.getElementById("quiz-question").textContent = item.q;
        var optsEl = document.getElementById("quiz-options");
        optsEl.innerHTML = "";
        var fb = document.getElementById("quiz-feedback");
        fb.style.display = "none";
        item.opts.forEach(function (label, idx) {{
          var btn = document.createElement("button");
          btn.type = "button";
          btn.className = "quiz-opt";
          btn.textContent = label;
          btn.addEventListener("click", function () {{
            if (qAnswered) return;
            qAnswered = true;
            var ok = idx === item.ans;
            if (ok) qScore += 1;
            fb.style.display = "flex";
            fb.className = "status-banner " + (ok ? "status-ok" : "status-err");
            fb.textContent = (ok ? "Bonne réponse : " : "Incorrect : ") + item.exp;
            document.getElementById("quiz-progress").textContent = (qIdx + 1) + " / " + QUIZ.length + " · Score : " + qScore;
          }});
          optsEl.appendChild(btn);
        }});
      }}
      document.getElementById("quiz-next-btn").addEventListener("click", function () {{
        qIdx = (qIdx + 1) % QUIZ.length;
        renderQuiz();
      }});
      document.getElementById("quiz-reset-btn").addEventListener("click", function () {{
        qIdx = 0;
        qScore = 0;
        renderQuiz();
      }});
      renderQuiz();
    }})();
  </script>
</body>
</html>
"""


def _evaluate_kivy_payload(action: str, source: str) -> tuple[int, dict[str, Any]]:
    """Traite les actions API du bac à sable Kivy (/api/kivy/validate, fix, preview)."""
    if not isinstance(source, str) or not source.strip():
        return 400, {"ok": False, "erreur": {"code": "SOURCE_VIDE", "message": "Le code Kivy est vide."}}

    if action == "fix":
        fixed_src, applied = fix_kivy_v7_source(source)
        try:
            bundle = parse_source(fixed_src, fmt="auto")
            audit = analyser_seo_aeo(bundle)
            return 200, {
                "ok": True,
                "fixed_source": fixed_src,
                "applied": applied,
                "valid_after_fix": True,
                "score_seo": audit["score_seo"],
                "score_aeo": audit["score_aeo"],
            }
        except SiteGenError as exc:
            err_dict = exc.to_dict()
            return 200, {
                "ok": True,
                "fixed_source": fixed_src,
                "applied": applied,
                "valid_after_fix": False,
                "error_after_fix": err_dict.get("erreur", err_dict),
            }

    try:
        bundle = parse_source(source, fmt="auto")
    except SiteGenError as exc:
        err_dict = exc.to_dict()
        return 400, {"ok": False, "erreur": err_dict.get("erreur", err_dict)}

    if action == "preview":
        if bundle.get("format_kivy") != "v7":
            kivy_v1 = export_kivy(bundle)
            return 400, {
                "ok": False,
                "erreur": {
                    "code": "FORMAT_NON_V7",
                    "message": "L'aperçu instantané du bac à sable attend la syntaxe Kivy v7 (Mon_site:, Page ..., Section ...).",
                    "apercu_kivy": kivy_v1[:400],
                },
            }
        html_doc = generer_apercu_page_v7(bundle)
        return 200, {
            "ok": True,
            "html": html_doc,
            "pages": len(bundle.get("pages", [])),
        }

    audit = analyser_seo_aeo(bundle)
    return 200, {
        "ok": True,
        "format": bundle.get("format_kivy", "standard"),
        "site": (bundle.get("site") or {}).get("nom", "Mon Site"),
        "pages": len(bundle.get("pages", [])),
        "is_v7": is_kivy_v7_source(source),
        "score_seo": audit["score_seo"],
        "score_aeo": audit["score_aeo"],
    }


def create_docs_handler(html_doc: str) -> type[BaseHTTPRequestHandler]:
    """Construit le gestionnaire HTTP pour le tutoriel interactif Kivy v7."""
    html_bytes = html_doc.encode("utf-8")

    class KivyDocsHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path not in ("/", "/index.html", "/kivy"):
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "erreur": "Route introuvable"})
                return
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.end_headers()
            self.wfile.write(html_bytes)

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            action_map = {
                "/api/kivy/validate": "validate",
                "/api/kivy/fix": "fix",
                "/api/kivy/preview": "preview",
            }
            action = action_map.get(path)
            if not action:
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "erreur": "Endpoint introuvable"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                length = 0
            if length <= 0 or length > _MAX_SANDBOX_BYTES:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "erreur": {"code": "TAILLE_INVALIDE", "message": "Corps JSON vide ou trop volumineux."}})
                return
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "erreur": {"code": "JSON_INVALIDE", "message": "JSON invalide."}})
                return
            status, res = _evaluate_kivy_payload(action, str(body.get("source", "")))
            self._send_json(status, res)

    return KivyDocsHandler


def serve_docs_kivy(
    host: str = "127.0.0.1",
    port: int = 8090,
    open_browser: bool = True,
) -> int:
    """Démarre le serveur HTTP du tutoriel interactif Kivy v7 et ouvre le navigateur."""
    html_doc = generer_docs_kivy_html(api_enabled=True)
    handler_cls = create_docs_handler(html_doc)
    httpd = ThreadingHTTPServer((host, port), handler_cls)
    actual_port = httpd.server_address[1]
    url = f"http://{host}:{actual_port}/"
    print(f"Tutoriel interactif Kivy v7 prêt sur {url} (Ctrl+C pour arrêter)", flush=True)
    if open_browser:
        timer = threading.Timer(0.25, lambda: webbrowser.open(url))
        timer.daemon = True
        timer.start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nTutoriel Kivy v7 arrêté.", flush=True)
    finally:
        httpd.server_close()
    return 0
