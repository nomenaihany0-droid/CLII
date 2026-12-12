"""Parseur, validateur strict et moteur d'auto-correction pour le Langage Kivy SiteGenAI v7."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from ..errors import ParseError

# Ordre canonique R2 des méthodes en ligne sur un élément Kivy v7
METHOD_ORDER = (".place", ".style", ".animation", ".bouton", ".secours", ".alt", ".soustitres")

# Clés de style autorisées (Section 3.2 + Section 20)
STYLE_VALID_KEYS = {
    "fond",
    "texte",
    "taille",
    "gras",
    "police",
    "forme",
    "bordure",
    "padding",
    "marge",
    "ombre",
    "opacite",
    "affichage",
    "direction",
    "alignement",
    "contour",
    "curseur",
    "largeur",
    "hauteur",
    "filtre",
    "zoom",
    "deplacement",
    "rotation",
    "echelle",
    "inclinaison",
    "perspective",
    "style_3d",
    "deplacement_3d",
    "rotation_3d",
    "echelle_3d",
    "face_arriere",
    "origine",
    "transition",
    # 7 états + 5 tailles responsive
    "hover",
    "click",
    "focus",
    "desactive",
    "chargement",
    "erreur",
    "succes",
    "tres_petit",
    "mobile",
    "tablet",
    "desktop",
    "tres_grand",
}

STYLE_STATE_KEYS = {"hover", "click", "focus", "desactive", "chargement", "erreur", "succes"}
STYLE_BREAKPOINT_KEYS = {"tres_petit", "mobile", "tablet", "desktop", "tres_grand"}
STYLE_3D_KEYS = {"perspective", "rotation_3d", "deplacement_3d"}
STYLE_NO_CHAIN_KEYS = STYLE_STATE_KEYS | STYLE_BREAKPOINT_KEYS

STYLE_KEY_SUGGESTIONS = {
    "couleur": "fond ou texte",
    "background": "fond",
    "color": "texte",
    "font_size": "taille",
    "font-size": "taille",
    "border": "bordure",
    "border_radius": "forme",
    "margin": "marge",
    "shadow": "ombre",
    "opacity": "opacite",
    "display": "affichage",
    "align": "alignement",
    "width": "largeur",
    "height": "hauteur",
    "outline": "contour",
}

ANIMATION_VALID_KEYS = {
    "nom",
    "duree",
    "declencheur",
    "tactile",
    "repetition",
    "opacite",
    "deplacement",
    "rotation",
    "rotation_3d",
    "echelle",
    "echelle_3d",
    "transition",
    "son",
    "delai",
}

ANIMATION_VALID_TRIGGERS = {
    "hover",
    "click",
    "chargement",
    "scroll",
    "souris_bouge",
    "doigt_bouge",
    "souris_entre",
    "souris_sort",
    "auto",
}

VALID_POSITIONS = {"first", "last", "gauche", "droite", "haut", "bas", "dans"}
VALID_SUBPOSITIONS = {
    "TopLeft",
    "TopCenter",
    "TopRight",
    "MiddleLeft",
    "Center",
    "MiddleRight",
    "BottomLeft",
    "BottomCenter",
    "BottomRight",
}

VALID_DB_TYPES = {
    "texte",
    "nombre",
    "email",
    "date",
    "heure",
    "image",
    "video",
    "audio",
    "booleen",
    "lien_vers",
}

KNOWN_LANGUAGES: dict[str, dict[str, str]] = {
    "francais": {"code": "fr", "nom": "Français"},
    "français": {"code": "fr", "nom": "Français"},
    "fr": {"code": "fr", "nom": "Français"},
    "anglais": {"code": "en", "nom": "English"},
    "english": {"code": "en", "nom": "English"},
    "en": {"code": "en", "nom": "English"},
    "malgache": {"code": "mg", "nom": "Malagasy"},
    "malagasy": {"code": "mg", "nom": "Malagasy"},
    "mg": {"code": "mg", "nom": "Malagasy"},
    "espagnol": {"code": "es", "nom": "Español"},
    "espanol": {"code": "es", "nom": "Español"},
    "español": {"code": "es", "nom": "Español"},
    "es": {"code": "es", "nom": "Español"},
    "portugais": {"code": "pt", "nom": "Português"},
    "português": {"code": "pt", "nom": "Português"},
    "pt": {"code": "pt", "nom": "Português"},
    "allemand": {"code": "de", "nom": "Deutsch"},
    "deutsch": {"code": "de", "nom": "Deutsch"},
    "de": {"code": "de", "nom": "Deutsch"},
    "italien": {"code": "it", "nom": "Italiano"},
    "italiano": {"code": "it", "nom": "Italiano"},
    "it": {"code": "it", "nom": "Italiano"},
}

# Palette nommée avec contrastes WCAG conformes (>= 4.5:1 blanc sur couleurs vives/foncées)
NAMED_COLORS_HEX: dict[str, str] = {
    "blanc": "#FFFFFF",
    "noir": "#0F172A",
    "bleu": "#1D4ED8",
    "bleu_fonce": "#1E3A8A",
    "bleu_clair": "#DBEAFE",
    "rouge": "#B91C1C",
    "rouge_clair": "#FEE2E2",
    "vert": "#15803D",
    "vert_clair": "#DCFCE7",
    "gris": "#475569",
    "gris_clair": "#E2E8F0",
    "gris_fonce": "#1E293B",
    "jaune": "#CA8A04",
    "jaune_clair": "#FEF9C3",
    "orange": "#C2410C",
    "violet": "#6D28D9",
    "rose": "#BE185D",
    "beige": "#F5F0E6",
    "marron": "#78350F",
    "or": "#B45309",
    "emeraude": "#047857",
    "ardoise": "#334155",
}

# Inventaire complet UI Sections 5, 18 et 20
UI_ELEMENT_TYPES = {
    # Section 5 & 18.2 Texte & Contenu
    "Titre",
    "Titre2",
    "Titre3",
    "Texte",
    "PetitTexte",
    "Citation",
    "Code",
    "Liste",
    "ElementListe",
    "Tableau",
    "Accordeon",
    "Carrousel",
    "Slider",
    "Galerie",
    "Lightbox",
    "Timeline",
    "Chronologie",
    "Badge",
    "Etiquette",
    "Tooltip",
    "InfoBulle",
    "Popover",
    # Section 18.1 Navigation & Structure
    "Menubar",
    "BarreDeMenu",
    "FilDAriane",
    "Breadcrumb",
    "Sidebar",
    "BarreLaterale",
    "Onglets",
    "Tabs",
    "Onglet",
    "Pagination",
    "ScrollBar",
    # Section 18.3 Formulaires
    "Formulaire",
    "Champ",
    "BoutonRadio",
    "ChampRecherche",
    "ChampAutocompletion",
    "Calendrier",
    "SelecteurCouleur",
    "UploadFichier",
    "Captcha",
    # Section 18.4 Boutons & Actions
    "Bouton",
    "BoutonPrincipal",
    "BoutonSecondaire",
    "BoutonDanger",
    "BoutonFantome",
    "BoutonIcone",
    "Switch",
    "BoutonBascule",
    "BoutonLike",
    "BoutonPartager",
    "BoutonCopier",
    "BoutonTelecharger",
    "BoutonRetourHaut",
    # Section 18.5 Indicateurs & Progression
    "ProgressBar",
    "BarreDeProgression",
    "Spinner",
    "Chargement",
    "Skeleton",
    "Etape",
    "Stepper",
    "TimelineCommande",
    "Jauge",
    "Gauge",
    "Compteur",
    "Counter",
    "Etoiles",
    "Notation",
    "Reduction",
    # Section 18.6 Fenêtres & Messages
    "Modale",
    "Popup",
    "Toast",
    "Notification",
    "Alerte",
    "Alert",
    "Confirmation",
    "Dialog",
    "Banniere",
    "Banner",
    "CookieBanner",
    "Dropdown",
    "MenuDeroulant",
    "ClicDroit",
    "MenuContextuel",
    # Section 18.7 Médias & Visuel
    "Photo",
    "Video",
    "Audio",
    "Canvas",
    "PhotoDeFond",
    "ImageDeFond",
    "VideoDeFond",
    "Carte",
    "Carte3D",
    "Avatar",
    "GalerieAvantApres",
    "Icone",
    # Section 18.8 Commerce & Client
    "Panier",
    "CartDrawer",
    "FicheProduit",
    "Wishlist",
    "Favoris",
    "WishlistDrawer",
    "RechercheProduit",
    "SearchBar",
    "Filtre",
    "FilterBar",
    "Tri",
    "SortBar",
    "CodePromo",
    "Paiement",
    "SuiviCommande",
    "Compare",
    "AvisClient",
    "Temoignage",
    # Section 18.9 Admin & Dashboard
    "Dashboard",
    "TableauDeBordChiffres",
    "AdminStats",
    "Graphique",
    "Chart",
    "AdminChart",
    "ListeAdmin",
    "AdminTable",
    "FormulaireAdmin",
    "AdminForm",
    "RechercheAdmin",
    "FiltreAdmin",
    "PaginationAdmin",
    "NotificationAdmin",
    "HistoriqueAdmin",
    "GestionLanguesAdmin",
    "GestionPhotosAdmin",
    "GestionUtilisateursAdmin",
    "AdminSidebar",
    "AdminToast",
    # Section 18.10 & 20.9 Chat, Aide & Accessibilité
    "Chatbot",
    "ChatDrawer",
    "FAQ",
    "Aide",
    "Help",
    "RechercheSite",
    "LanguageSwitcher",
    "ThemeSwitcher",
    "AccessibilityMenu",
    "PrintButton",
    "ShareMenu",
    "Rating",
    "ReviewForm",
    "NotificationCenter",
    "UserMenu",
}

# Éléments autorisés à recevoir .bouton() (Section 6 + boutons explicites)
BOUTON_ALLOWED_ELEMENTS = {
    "Texte",
    "Titre",
    "Titre2",
    "Titre3",
    "PetitTexte",
    "Photo",
    "Bouton",
    "BoutonPrincipal",
    "BoutonSecondaire",
    "BoutonDanger",
    "BoutonFantome",
    "BoutonIcone",
    "BoutonLike",
    "BoutonPartager",
    "BoutonCopier",
    "BoutonTelecharger",
    "Onglet",
    "Lien",
    "Question",
    "Carte",
    "Carte3D",
}

BUILTIN_ACTIONS = {
    "aller_accueil",
    "recharger_page",
    "ouvrir_admin_produit",
    "fermer_modale",
    "ouvrir_modale",
    "commander",
    "vider_panier",
    "imprimer_page",
}

THEME_DEFAULTS: dict[str, dict[str, str]] = {
    "Clair": {
        "couleur_principale": "bleu",
        "couleur_texte": "noir",
        "fond": "blanc",
        "surface": "#FFFFFF",
        "couleur_accent": "bleu",
        "taille_titre": "grand",
        "taille_texte": "moyen",
        "forme": "carre_arrondie",
        "ombre": "douce",
        "transition": "0.18s",
    },
    "Sombre": {
        "couleur_principale": "#3B82F6",
        "couleur_texte": "#F8FAFC",
        "fond": "#0F172A",
        "surface": "#1E293B",
        "couleur_accent": "#60A5FA",
        "taille_titre": "grand",
        "taille_texte": "moyen",
        "forme": "carre_arrondie",
        "ombre": "forte",
        "transition": "0.18s",
    },
}


def slugify_v7(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", norm.lower()).strip("-")
    return slug or "page"


def is_kivy_v7_source(source: str) -> bool:
    """Détecte de manière déterministe si la source utilise la syntaxe Kivy SiteGenAI v7."""
    lines = source.splitlines()
    for ln in lines:
        raw = ln.strip()
        if not raw or raw.startswith("#"):
            continue
        is_top_level = len(ln) == len(ln.lstrip(" "))
        if is_top_level:
            if raw in ("Mon_site:", "BaseDeDonnees:", "Langue LANGUAGE:"):
                return True
            if raw.startswith(("Fonction ", "Theme ")):
                return True
            if re.match(r"^Composant\s+[A-Za-z_][A-Za-z0-9_]*\s*\(", raw):
                return True
            if raw.startswith("Variable ") and ":" in raw:
                return True
            if re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*=\s*\{", raw):
                return True
        if any(m in raw for m in (".style(", ".animation(", ".place(", ".secours(", ".soustitres(", ".langue = LANGUAGE")):
            return True
        if re.match(r"^Section\s+[A-Za-z0-9_]+:$", raw):
            return True
    return False


def _raise(
    code: str,
    message: str,
    line_no: int | None = None,
    champ: str | None = None,
    correction: str | None = None,
    ligne_corrigee: str | None = None,
) -> None:
    raise ParseError(
        code=code,
        message=message,
        champ=champ,
        ligne=line_no,
        correction_proposee=correction,
        ligne_corrigee=ligne_corrigee,
    )


def _strip_inline_comment(line: str) -> str:
    in_q: str | None = None
    esc = False
    for idx, ch in enumerate(line):
        if esc:
            esc = False
            continue
        if ch == "\\" and in_q:
            esc = True
            continue
        if ch in ('"', "'"):
            if in_q is None:
                in_q = ch
            elif in_q == ch:
                in_q = None
            continue
        if ch == "#" and in_q is None:
            # Ne coupe pas les codes couleur #FFFFFF
            if idx + 1 < len(line) and re.match(r"[0-9a-fA-F]{3,8}\b", line[idx + 1 :]):
                continue
            return line[:idx].rstrip()
    return line.rstrip()


def _split_top_level(text: str, sep: str = ",") -> list[str]:
    parts: list[str] = []
    cur: list[str] = []
    depth_paren = 0
    depth_brace = 0
    depth_brack = 0
    in_q: str | None = None
    esc = False
    for ch in text:
        if esc:
            cur.append(ch)
            esc = False
            continue
        if ch == "\\" and in_q:
            cur.append(ch)
            esc = True
            continue
        if ch in ('"', "'"):
            if in_q is None:
                in_q = ch
            elif in_q == ch:
                in_q = None
            cur.append(ch)
            continue
        if in_q is None:
            if ch == "(":
                depth_paren += 1
            elif ch == ")":
                depth_paren = max(0, depth_paren - 1)
            elif ch == "{":
                depth_brace += 1
            elif ch == "}":
                depth_brace = max(0, depth_brace - 1)
            elif ch == "[":
                depth_brack += 1
            elif ch == "]":
                depth_brack = max(0, depth_brack - 1)
            elif ch == sep and depth_paren == 0 and depth_brace == 0 and depth_brack == 0:
                item = "".join(cur).strip()
                if item:
                    parts.append(item)
                cur = []
                continue
        cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    return parts


def _find_matching_brace(text: str, start_idx: int) -> int:
    depth = 0
    in_q: str | None = None
    esc = False
    for idx in range(start_idx, len(text)):
        ch = text[idx]
        if esc:
            esc = False
            continue
        if ch == "\\" and in_q:
            esc = True
            continue
        if ch in ('"', "'"):
            if in_q is None:
                in_q = ch
            elif in_q == ch:
                in_q = None
            continue
        if in_q is None:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return idx
    return -1


def _find_matching_paren(text: str, start_idx: int) -> int:
    depth = 0
    in_q: str | None = None
    esc = False
    for idx in range(start_idx, len(text)):
        ch = text[idx]
        if esc:
            esc = False
            continue
        if ch == "\\" and in_q:
            esc = True
            continue
        if ch in ('"', "'"):
            if in_q is None:
                in_q = ch
            elif in_q == ch:
                in_q = None
            continue
        if in_q is None:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return idx
    return -1


def _unquote(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        return s[1:-1]
    return s


def _resolve_color_rgb(token: Any) -> tuple[int, int, int] | None:
    if not isinstance(token, str):
        return None
    raw = token.strip()
    if not raw or raw.startswith(('"', "'")):
        return None
    low = raw.lower()
    hex_str = NAMED_COLORS_HEX.get(low)
    if hex_str is None:
        if re.fullmatch(r"#[0-9a-fA-F]{6}", raw):
            hex_str = raw
        elif re.fullmatch(r"#[0-9a-fA-F]{3}", raw):
            hex_str = "#" + "".join(c * 2 for c in raw[1:])
        else:
            return None
    return int(hex_str[1:3], 16), int(hex_str[3:5], 16), int(hex_str[5:7], 16)


def _contrast_ratio(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> float:
    def _lum(rgb: tuple[int, int, int]) -> float:
        vals: list[float] = []
        for c in rgb:
            s = c / 255.0
            vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]

    l1 = _lum(c1)
    l2 = _lum(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _parse_braced_dict(
    body: str,
    line_no: int,
    valid_keys: set[str],
    dict_name: str,
    variables: dict[str, str],
    allow_nested: bool = True,
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    items = _split_top_level(body, ",")
    for item in items:
        if ":" not in item:
            # Gestion d'une valeur avec virgule interne (ex: rotation_3d: x 12deg, y 14deg)
            if "rotation_3d" in result and re.match(r"^[xyz]\s+[-0-9.]+deg$", item.strip()):
                result["rotation_3d"] = f"{result['rotation_3d']}, {item.strip()}"
                continue
            if "declencheur" in result and item.strip() in ANIMATION_VALID_TRIGGERS:
                prev = result["declencheur"]
                result["declencheur"] = prev + [item.strip()] if isinstance(prev, list) else [prev, item.strip()]
                continue
            _raise(
                "CLE_STYLE_INCONNUE" if valid_keys is STYLE_VALID_KEYS else "ANIMATION_INCONNUE",
                f"Entrée mal formée dans '{dict_name}' : '{item}'. Attendu 'cle: valeur'.",
                line_no=line_no,
                champ=dict_name,
            )
        k_raw, v_raw = item.split(":", 1)
        key = k_raw.strip()
        val_str = v_raw.strip()

        if key not in valid_keys:
            hint = STYLE_KEY_SUGGESTIONS.get(key)
            corr = f"Remplacez '{key}' par '{hint}'." if hint else f"Utilisez une clé valide parmi : {', '.join(sorted(valid_keys)[:10])}..."
            _raise(
                "CLE_STYLE_INCONNUE" if valid_keys is STYLE_VALID_KEYS else "ANIMATION_INCONNUE",
                f"Clé inconnue '{key}' dans '{dict_name}'.",
                line_no=line_no,
                champ=key,
                correction=corr,
            )
        if key in result:
            _raise(
                "CLE_STYLE_DUPLIQUEE" if valid_keys is STYLE_VALID_KEYS else "ANIMATION_INCONNUE",
                f"Clé '{key}' répétée dans '{dict_name}'. Choisissez une seule valeur.",
                line_no=line_no,
                champ=key,
                correction=f"Supprimez la seconde occurrence de '{key}'.",
            )

        if val_str.startswith("{") and val_str.endswith("}"):
            if not allow_nested or key not in (STYLE_STATE_KEYS | STYLE_BREAKPOINT_KEYS):
                _raise(
                    "CLE_STYLE_INCONNUE",
                    f"Sous-dictionnaire inattendu sur la clé '{key}' dans '{dict_name}'.",
                    line_no=line_no,
                    champ=key,
                )
            inner = val_str[1:-1].strip()
            result[key] = _parse_braced_dict(
                inner,
                line_no,
                STYLE_VALID_KEYS - STYLE_STATE_KEYS - STYLE_BREAKPOINT_KEYS,
                f"{dict_name}.{key}",
                variables,
                allow_nested=False,
            )
        elif val_str.startswith("[") and val_str.endswith("]"):
            inner_list = [x.strip() for x in _split_top_level(val_str[1:-1], ",")]
            result[key] = [variables.get(x, _unquote(x)) for x in inner_list]
        else:
            resolved = variables.get(val_str, val_str)
            result[key] = resolved
    return result


def _validate_style_dict(
    style_name: str,
    style_data: dict[str, Any],
    line_no: int,
    raw_line: str,
    smart_mobile: bool = False,
) -> None:
    has_3d = any(k in style_data for k in STYLE_3D_KEYS)
    if has_3d and not smart_mobile:
        mob = style_data.get("mobile")
        if not isinstance(mob, dict) or not (
            mob.get("perspective") == "aucune"
            or mob.get("rotation_3d") == "aucune"
            or mob.get("deplacement_3d") == "aucune"
        ):
            fixed_line = raw_line
            if raw_line.rstrip().endswith("}"):
                fixed_line = (
                    raw_line.rstrip()[:-1].rstrip().rstrip(",")
                    + ", mobile: { perspective: aucune, rotation_3d: aucune, deplacement_3d: aucune } }"
                )
            _raise(
                "STYLE_3D_SANS_MOBILE",
                f"Le style 3D '{style_name}' doit désactiver la 3D sur mobile.",
                line_no=line_no,
                champ=style_name,
                correction="Ajoutez 'mobile: { perspective: aucune, rotation_3d: aucune, deplacement_3d: aucune }'.",
                ligne_corrigee=fixed_line,
            )

    focus_cfg = style_data.get("focus")
    if isinstance(focus_cfg, dict):
        contour = str(focus_cfg.get("contour", "")).strip().lower()
        bordure = str(focus_cfg.get("bordure", "")).strip().lower()
        if contour in ("aucun", "aucune", "invisible", "cache", "non", "none", "0") or bordure in ("aucun", "aucune", "none", "0", "0px"):
            fixed = re.sub(
                r"focus\s*:\s*\{[^}]*\}",
                "focus: { bordure: 2px rouge, contour: visible }",
                raw_line,
            )
            _raise(
                "ACCESSIBILITE_SANS_FOCUS",
                f"Le style '{style_name}' supprime le contour focus visible au clavier (interdit en accessibilité).",
                line_no=line_no,
                champ=f"{style_name}.focus",
                correction="Gardez un contour clavier visible : focus: { bordure: 2px rouge, contour: visible }.",
                ligne_corrigee=fixed if fixed != raw_line else None,
            )
    if str(style_data.get("contour", "")).strip().lower() in ("aucun", "aucune", "invisible", "none", "0"):
        _raise(
            "ACCESSIBILITE_SANS_FOCUS",
            f"Le style '{style_name}' masque le contour focus clavier.",
            line_no=line_no,
            champ=f"{style_name}.contour",
            correction="Supprimez 'contour: aucun' ou remplacez par 'contour: visible'.",
        )

    bg_rgb = _resolve_color_rgb(style_data.get("fond"))
    fg_rgb = _resolve_color_rgb(style_data.get("texte"))
    if bg_rgb and fg_rgb:
        ratio = _contrast_ratio(bg_rgb, fg_rgb)
        if ratio < 4.5:
            suggested_fg = "noir" if sum(bg_rgb) > 380 else "blanc"
            fixed = re.sub(
                rf"(texte\s*:\s*)({re.escape(str(style_data['texte']))})",
                rf"\g<1>{suggested_fg}",
                raw_line,
            )
            _raise(
                "ACCESSIBILITE_CONTRASTE",
                f"Contraste insuffisant ({ratio:.2f}:1 < 4.5:1) dans '{style_name}' entre fond '{style_data['fond']}' et texte '{style_data['texte']}'.",
                line_no=line_no,
                champ=style_name,
                correction=f"Remplacez 'texte: {style_data['texte']}' par 'texte: {suggested_fg}' pour atteindre >= 4.5:1.",
                ligne_corrigee=fixed if fixed != raw_line else None,
            )


def _validate_animation_dict(anim_name: str, anim_data: dict[str, Any], line_no: int, raw_line: str) -> None:
    raw_trig = anim_data.get("declencheur")
    if isinstance(raw_trig, list):
        triggers = [str(t).strip() for t in raw_trig]
    elif isinstance(raw_trig, str):
        triggers = [t.strip() for t in raw_trig.replace(",", " ").split() if t.strip()]
    else:
        triggers = []

    for t in triggers:
        if t not in ANIMATION_VALID_TRIGGERS:
            _raise(
                "ANIMATION_INCONNUE",
                f"Déclencheur d'animation inconnu '{t}' dans '{anim_name}'.",
                line_no=line_no,
                champ=anim_name,
                correction=f"Déclencheurs autorisés : {', '.join(sorted(ANIMATION_VALID_TRIGGERS))}.",
            )

    has_tactile = "doigt_bouge" in triggers or str(anim_data.get("tactile", "")).strip() == "doigt_bouge"
    if "souris_bouge" in triggers and not has_tactile:
        fixed = re.sub(r"(declencheur\s*:\s*souris_bouge)", r"\1, doigt_bouge", raw_line)
        _raise(
            "ANIMATION_SANS_TACTILE",
            f"L'animation '{anim_name}' utilise 'souris_bouge' sans équivalent tactile 'doigt_bouge'.",
            line_no=line_no,
            champ=anim_name,
            correction="Ajoutez ', doigt_bouge' au déclencheur pour les écrans tactiles.",
            ligne_corrigee=fixed if fixed != raw_line else None,
        )


def _extract_method_calls(tail: str, line_no: int, raw_line: str) -> list[tuple[str, str, int, int]]:
    """Extrait les appels de méthodes `.nom(args)` en préservant positions et validation."""
    calls: list[tuple[str, str, int, int]] = []
    idx = 0
    n = len(tail)
    while idx < n:
        while idx < n and tail[idx].isspace():
            idx += 1
        if idx >= n:
            break
        if tail[idx] != ".":
            _raise(
                "ORDRE_METHODE_INVALIDE",
                f"Texte inattendu dans les méthodes de l'élément : '{tail[idx:]}'.",
                line_no=line_no,
            )
        m = re.match(r"^\.([A-Za-z_][A-Za-z0-9_]*)\s*", tail[idx:])
        if not m:
            _raise("ORDRE_METHODE_INVALIDE", f"Syntaxe de méthode invalide près de '{tail[idx:]}'.", line_no=line_no)
        name = m.group(1)
        after = idx + m.end()

        # .language ou .langue = LANGUAGE
        if name == "language":
            fixed = re.sub(r"\.language(\s*=\s*[A-Za-z_]+)?", ".langue = LANGUAGE", raw_line)
            _raise(
                "LANGUE_INCONNUE",
                "Syntaxe '.language' interdite en v7. Utilisez '.langue = LANGUAGE'.",
                line_no=line_no,
                champ="langue",
                correction="Remplacez '.language' par '.langue = LANGUAGE' (avec espaces autour de =).",
                ligne_corrigee=fixed,
            )
        if name == "langue":
            m_lang = re.match(r"^=\s*([A-Za-z_][A-Za-z0-9_]*)", tail[after:])
            if not m_lang or tail[idx:].startswith(".langue="):
                fixed = re.sub(r"\.langue\s*=\s*LANGUAGE", ".langue = LANGUAGE", raw_line)
                _raise(
                    "LANGUE_INCONNUE",
                    "'.langue = LANGUAGE' requiert un espace avant et après '='.",
                    line_no=line_no,
                    champ="langue",
                    correction="Écrivez '.langue = LANGUAGE'.",
                    ligne_corrigee=fixed,
                )
            calls.append((".langue", m_lang.group(1), idx, after + m_lang.end()))
            idx = after + m_lang.end()
            continue

        if after >= n or tail[after] != "(":
            _raise(
                "ORDRE_METHODE_INVALIDE",
                f"La méthode '.{name}' doit être suivie de parenthèses '(...)'.",
                line_no=line_no,
            )
        end_p = _find_matching_paren(tail, after)
        if end_p == -1:
            _raise("ORDRE_METHODE_INVALIDE", f"Parenthèse non fermée pour '.{name}('.", line_no=line_no)
        arg_body = tail[after + 1 : end_p].strip()
        calls.append((f".{name}", arg_body, idx, end_p + 1))
        idx = end_p + 1
    return calls


def _parse_style_spec_arg(
    arg_str: str,
    styles: dict[str, dict[str, Any]],
    variables: dict[str, str],
    line_no: int,
    raw_line: str,
) -> dict[str, Any]:
    """Parse `.style(style1.fond(rouge).taille(petit), style2, cle: val)` sans muter les styles source."""
    if not arg_str:
        _raise("STYLE_INCONNU", "'.style()' requiert au moins un nom de style défini.", line_no=line_no)

    parts = _split_top_level(arg_str, ",")
    merged: dict[str, Any] = {}
    base_names: list[str] = []
    chains: list[dict[str, Any]] = []
    direct_overrides: dict[str, Any] = {}

    for part in parts:
        # Adaptation directe cle: val (ex: fond: rouge ou hover: { fond: rouge })
        if ":" in part and not re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*\(", part):
            if not base_names:
                _raise(
                    "STYLE_INCONNU",
                    "Vous devez toujours partir d'un style défini avant une adaptation directe.",
                    line_no=line_no,
                    correction="Exemple : .style(style1, fond: rouge)",
                )
            sub = _parse_braced_dict(part, line_no, STYLE_VALID_KEYS, ".style()", variables, allow_nested=True)
            for k, v in sub.items():
                direct_overrides[k] = v
                if isinstance(v, dict) and isinstance(merged.get(k), dict):
                    merged[k] = {**merged[k], **v}
                else:
                    merged[k] = v
            continue

        # Nom simple ou chainage style1.fond(rouge).taille(petit)
        m_base = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)(.*)$", part.strip())
        if not m_base:
            _raise("STYLE_INCONNU", f"Référence de style invalide : '{part}'.", line_no=line_no)
        base_name = m_base.group(1)
        chain_tail = m_base.group(2).strip()

        if base_name in STYLE_VALID_KEYS and chain_tail.startswith("("):
            _raise(
                "STYLE_INCONNU",
                f"'{part}' n'a pas de style de base (style1, style_carte...).",
                line_no=line_no,
                correction=f"Écrivez par exemple : .style(style1.{part})",
            )
        if base_name not in styles:
            _raise(
                "STYLE_INCONNU",
                f"Style inconnu '{base_name}'. Définissez '{base_name} = {{ ... }}' avant Mon_site:.",
                line_no=line_no,
                champ=base_name,
            )

        base_names.append(base_name)
        # Copie profonde des sous-dicts sans toucher au style d'origine
        for k, v in styles[base_name].items():
            merged[k] = dict(v) if isinstance(v, dict) else (list(v) if isinstance(v, list) else v)

        if chain_tail:
            chain_calls = _extract_method_calls(chain_tail, line_no, raw_line)
            seen_chain_keys: set[str] = set()
            chain_map: dict[str, Any] = {}
            for m_name, m_arg, _, _ in chain_calls:
                key = m_name[1:]
                if key in STYLE_NO_CHAIN_KEYS:
                    _raise(
                        "CLE_STYLE_INCONNUE",
                        f"Le chaînage '.{key}(...)' est interdit. Utilisez l'adaptation directe : '{key}: {{ ... }}'.",
                        line_no=line_no,
                        champ=key,
                        correction=f"Écrivez .style({base_name}, {key}: {{ ... }}).",
                    )
                if key not in STYLE_VALID_KEYS:
                    hint = STYLE_KEY_SUGGESTIONS.get(key)
                    corr = f"Utilisez '.{hint}(...)'." if hint else f"'{key}' n'est pas une clé de style CSS Kivy valide."
                    _raise("CLE_STYLE_INCONNUE", f"Clé de style inconnue '.{key}()' dans le chaînage.", line_no=line_no, champ=key, correction=corr)
                if key in seen_chain_keys:
                    fixed = raw_line
                    _raise(
                        "CLE_STYLE_DUPLIQUEE",
                        f"Clé '{key}' répétée deux fois dans le même chaînage sur '{base_name}'.",
                        line_no=line_no,
                        champ=key,
                        correction=f"Ne gardez qu'un seul '.{key}(...)' dans le chaînage.",
                        ligne_corrigee=fixed,
                    )
                if "," in m_arg:
                    _raise(
                        "CLE_STYLE_INCONNUE",
                        f"'.{key}({m_arg})' accepte une seule valeur sans virgule. Utilisez '_' pour les valeurs composées (ex: bleu_fonce).",
                        line_no=line_no,
                        champ=key,
                    )
                seen_chain_keys.add(key)
                resolved_val = variables.get(m_arg, m_arg)
                merged[key] = resolved_val
                chain_map[key] = resolved_val
            chains.append({"base": base_name, "chain": chain_map})

    # Re-vérifier contraste après chaînage / fusion (ex: fond(blanc) + texte(blanc))
    bg_rgb = _resolve_color_rgb(merged.get("fond"))
    fg_rgb = _resolve_color_rgb(merged.get("texte"))
    if bg_rgb and fg_rgb and _contrast_ratio(bg_rgb, fg_rgb) < 4.5:
        suggested = "noir" if sum(bg_rgb) > 380 else "blanc"
        _raise(
            "ACCESSIBILITE_CONTRASTE",
            f"Contraste insuffisant après adaptation de style (fond='{merged.get('fond')}', texte='{merged.get('texte')}').",
            line_no=line_no,
            correction=f"Adaptez aussi .texte({suggested}) pour respecter le ratio >= 4.5:1.",
        )

    return {
        "bases": base_names,
        "chains": chains,
        "overrides": direct_overrides,
        "resolved": merged,
    }


def _parse_animation_spec_arg(
    arg_str: str,
    animations: dict[str, dict[str, Any]],
    variables: dict[str, str],
    line_no: int,
    raw_line: str,
) -> dict[str, Any]:
    if not arg_str:
        _raise("ANIMATION_INCONNUE", "'.animation()' requiert un nom d'animation.", line_no=line_no)
    parts = _split_top_level(arg_str, ",")
    resolved_anims: list[dict[str, Any]] = []
    direct_overrides: dict[str, Any] = {}

    for part in parts:
        if re.match(r"^(onhover|onclick|onload)\s*\(", part.strip(), re.I):
            _raise(
                "ANIMATION_INCONNUE",
                f"Syntaxe '{part}' interdite. Le déclencheur doit être défini dans le dictionnaire animation.",
                line_no=line_no,
                correction="Définissez 'animation_x = { nom: ..., declencheur: hover }' puis '.animation(animation_x)'.",
            )
        if ":" in part and not re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*\(", part):
            sub = _parse_braced_dict(part, line_no, ANIMATION_VALID_KEYS, ".animation()", variables, allow_nested=False)
            direct_overrides.update(sub)
            if resolved_anims:
                resolved_anims[-1].update(sub)
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)(.*)$", part.strip())
        if not m:
            _raise("ANIMATION_INCONNUE", f"Animation invalide '{part}'.", line_no=line_no)
        anim_name = m.group(1)
        chain_tail = m.group(2).strip()
        if anim_name not in animations:
            _raise("ANIMATION_INCONNUE", f"Animation inconnue '{anim_name}'.", line_no=line_no, champ=anim_name)
        copied = dict(animations[anim_name])
        if chain_tail:
            seen_keys: set[str] = set()
            for m_name, m_arg, _, _ in _extract_method_calls(chain_tail, line_no, raw_line):
                key = m_name[1:]
                if key not in ANIMATION_VALID_KEYS:
                    _raise("ANIMATION_INCONNUE", f"Clé d'animation inconnue '.{key}()'.", line_no=line_no, champ=key)
                if key in seen_keys:
                    _raise("CLE_STYLE_DUPLIQUEE", f"Clé d'animation '{key}' répétée dans le chaînage.", line_no=line_no, champ=key)
                seen_keys.add(key)
                copied[key] = variables.get(m_arg, m_arg)
        copied["_ref"] = anim_name
        resolved_anims.append(copied)

    return {"items": resolved_anims, "overrides": direct_overrides}


def _parse_place_arg(arg_str: str, line_no: int, raw_line: str) -> dict[str, Any]:
    if not arg_str.strip():
        _raise(
            "PLACE_SANS_ARGUMENT",
            "'.place()' ne peut pas être vide.",
            line_no=line_no,
            correction="Indiquez une position : .place(first), .place(last) ou .place(gauche, Element).",
        )
    if "(" in arg_str or ")." in arg_str:
        fixed_arg = re.sub(r"([A-Za-z_]+)\(([^)]+)\)", r"\1, \2", arg_str).replace(").", ", ")
        fixed = raw_line.replace(f".place({arg_str})", f".place({fixed_arg})")
        _raise(
            "POSITION_INCONNUE",
            f"Syntaxe '.place({arg_str})' invalide : utilisez des virgules, jamais des parenthèses imbriquées.",
            line_no=line_no,
            correction=f"Remplacez par '.place({fixed_arg})'.",
            ligne_corrigee=fixed,
        )
    parts = [p.strip() for p in _split_top_level(arg_str, ",")]
    pos = parts[0]
    if pos not in VALID_POSITIONS:
        _raise(
            "POSITION_INCONNUE",
            f"Position inconnue '{pos}'. Valeurs autorisées : {', '.join(sorted(VALID_POSITIONS))}.",
            line_no=line_no,
            champ="place",
        )
    target = parts[1] if len(parts) > 1 else None
    subpos = parts[2] if len(parts) > 2 else None
    if pos in ("gauche", "droite", "haut", "bas", "dans") and not target:
        _raise(
            "POSITION_INCONNUE",
            f"La position '{pos}' nécessite un élément cible : .place({pos}, NomElement).",
            line_no=line_no,
        )
    if subpos and subpos not in VALID_SUBPOSITIONS:
        _raise(
            "POSITION_INCONNUE",
            f"Sous-position inconnue '{subpos}'. Valeurs autorisées : {', '.join(sorted(VALID_SUBPOSITIONS))}.",
            line_no=line_no,
        )
    return {"position": pos, "cible": target, "sous_position": subpos}


def _parse_bouton_arg(
    arg_str: str,
    elem_type: str,
    styles: dict[str, dict[str, Any]],
    animations: dict[str, dict[str, Any]],
    variables: dict[str, str],
    line_no: int,
    raw_line: str,
) -> dict[str, Any]:
    if elem_type not in BOUTON_ALLOWED_ELEMENTS:
        _raise(
            "BOUTON_SUR_ELEMENT_INTERDIT",
            f"'.bouton()' est interdit sur '{elem_type}'. Autorisé uniquement sur Texte, Titre, Photo, Bouton, Onglet, Lien.",
            line_no=line_no,
            champ=elem_type,
            correction="Déplacez '.bouton()' sur un Texte, un Titre ou une Photo.",
        )
    if not arg_str.strip():
        _raise(
            "BOUTON_SANS_ARGUMENT",
            "'.bouton()' nécessite au moins 'onclick: nom_fonction'.",
            line_no=line_no,
            correction="Exemple : .bouton(onclick: aller_offres)",
        )
    if re.match(r"^onclick\s*\(", arg_str.strip()):
        fixed_arg = re.sub(r"onclick\s*\(\s*([^)]+)\s*\(\s*\)\s*\)", r"onclick: \1", arg_str)
        fixed_arg = re.sub(r"onclick\s*\(\s*([^)]+)\s*\)", r"onclick: \1", fixed_arg)
        _raise(
            "ORDRE_METHODE_INVALIDE",
            "'.bouton()' utilise des arguments nommés 'onclick: ...', pas 'onclick(...)'.",
            line_no=line_no,
            correction=f"Écrivez .bouton({fixed_arg}).",
            ligne_corrigee=raw_line.replace(f".bouton({arg_str})", f".bouton({fixed_arg})"),
        )
    parts = _split_top_level(arg_str, ",")
    cfg: dict[str, Any] = {"onclick": "", "onclick_fn": "", "onclick_arg": None, "style": None, "animation": None}
    for p in parts:
        if ":" not in p:
            _raise("BOUTON_SANS_ARGUMENT", f"Argument nommé attendu dans .bouton(): '{p}'.", line_no=line_no)
        k, v = p.split(":", 1)
        key = k.strip()
        val = v.strip()
        if key == "onclick":
            cfg["onclick"] = val
            m_call = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)$", val)
            if m_call:
                cfg["onclick_fn"] = m_call.group(1)
                cfg["onclick_arg"] = _unquote(m_call.group(2)) if m_call.group(2).strip() else None
            else:
                cfg["onclick_fn"] = val
        elif key == "style":
            cfg["style"] = _parse_style_spec_arg(val, styles, variables, line_no, raw_line)
        elif key == "animation":
            cfg["animation"] = _parse_animation_spec_arg(val, animations, variables, line_no, raw_line)
        else:
            _raise("ORDRE_METHODE_INVALIDE", f"Argument inconnu '{key}' dans .bouton(). Utilisez onclick, style, animation.", line_no=line_no)
    if not cfg["onclick_fn"]:
        _raise("BOUTON_SANS_ARGUMENT", "'.bouton()' doit définir 'onclick: nom_fonction'.", line_no=line_no)
    return cfg


def _parse_secours_arg(
    arg_str: str,
    styles: dict[str, dict[str, Any]],
    animations: dict[str, dict[str, Any]],
    variables: dict[str, str],
    line_no: int,
    raw_line: str,
) -> dict[str, Any]:
    if ")." in arg_str and ".style(" in arg_str:
        fixed = re.sub(r'\.secours\("([^"]+)"\.style\(([^)]+)\)\)', r'.secours("\1", style: \2)', raw_line)
        _raise(
            "ORDRE_METHODE_INVALIDE",
            "Dans '.secours()', passez 'style:' séparé par une virgule, jamais enchaîné sur le texte.",
            line_no=line_no,
            correction='Écrivez .secours("Texte", style: style_secours).',
            ligne_corrigee=fixed if fixed != raw_line else None,
        )
    parts = _split_top_level(arg_str, ",")
    if not parts:
        _raise("ORDRE_METHODE_INVALIDE", "'.secours()' attend un texte de secours.", line_no=line_no)
    cfg: dict[str, Any] = {"texte": _unquote(parts[0]), "style": None, "animation": None, "action": None}
    for p in parts[1:]:
        if ":" not in p:
            continue
        k, v = p.split(":", 1)
        key = k.strip()
        val = v.strip()
        if key == "style":
            cfg["style"] = _parse_style_spec_arg(val, styles, variables, line_no, raw_line)
        elif key == "animation":
            cfg["animation"] = _parse_animation_spec_arg(val, animations, variables, line_no, raw_line)
        elif key == "action":
            cfg["action"] = val
    return cfg


def _parse_element_value_and_methods(
    elem_type: str,
    rhs: str,
    styles: dict[str, dict[str, Any]],
    animations: dict[str, dict[str, Any]],
    variables: dict[str, str],
    line_no: int,
    raw_line: str,
) -> dict[str, Any]:
    """Sépare la valeur principale (`"..."`, `db(...)`, `file(...)`, props) des méthodes `.place() .style() .animation() .bouton() .secours() .alt() .soustitres()`."""
    # Trouver le premier appel de méthode R2 (hors db(...).langue / file(...).ligne(...).langue)
    method_names_re = re.compile(
        r"\s+(?=\.(?:place|style|animation|bouton|Bouton|secours|textesimanquant|alt|soustitres)\b)"
    )
    # Gérer aussi cas invalide `.style(x).fond(y)` ou `.Bouton(` collé
    split_match = method_names_re.search(rhs)
    if split_match:
        value_part = rhs[: split_match.start()].strip()
        methods_tail = rhs[split_match.end() :].strip()
    else:
        # Vérifier si méthode commencée dès le début ou après valeur sans espace
        m_early = re.match(r"^(\.(?:place|style|animation|bouton|Bouton|secours|textesimanquant|alt|soustitres)\b.*)$", rhs.strip())
        if m_early:
            value_part = ""
            methods_tail = m_early.group(1)
        else:
            value_part = rhs.strip()
            methods_tail = ""

    # Parser la valeur (db, file, props cle: val, ou scalaire)
    db_ref: dict[str, Any] | None = None
    file_ref: dict[str, Any] | None = None
    inline_props: dict[str, Any] = {}
    literal_val = ""

    m_db = re.match(r'^db\(\s*["\']([^"\']+)["\']\s*\)(.*)$', value_part)
    m_file = re.match(r'^file\(\s*["\']([^"\']+)["\']\s*\)\.ligne\(\s*([0-9]+)\s*\)(.*)$', value_part)
    if m_db:
        path_parts = [p.strip() for p in m_db.group(1).split(".")]
        if len(path_parts) != 3:
            _raise(
                "TABLE_INCONNUE",
                f'Référence db("{m_db.group(1)}") invalide : doit comporter exactement 3 parties "Table.ligne.colonne".',
                line_no=line_no,
                champ="db",
            )
        lang_suffix = m_db.group(2).strip()
        use_lang = False
        if lang_suffix:
            if ".language" in lang_suffix:
                fixed = re.sub(r"\.language(\s*=\s*[A-Za-z_]+)?", ".langue = LANGUAGE", raw_line)
                _raise(
                    "LANGUE_INCONNUE",
                    "'.language' est interdit : écrivez '.langue = LANGUAGE'.",
                    line_no=line_no,
                    correction="Remplacez par '.langue = LANGUAGE'.",
                    ligne_corrigee=fixed,
                )
            if not re.fullmatch(r"\.langue\s+=\s+LANGUAGE", lang_suffix):
                fixed = re.sub(r"\.langue\s*=\s*LANGUAGE", ".langue = LANGUAGE", raw_line)
                _raise(
                    "LANGUE_INCONNUE",
                    f"Syntaxe multilingue invalide '{lang_suffix}' : écrivez exactement '.langue = LANGUAGE'.",
                    line_no=line_no,
                    correction="Ajoutez un espace autour de '=' : '.langue = LANGUAGE'.",
                    ligne_corrigee=fixed,
                )
            use_lang = True
        db_ref = {"table": path_parts[0], "row": path_parts[1], "column": path_parts[2], "use_language": use_lang}
    elif m_file:
        lang_suffix = m_file.group(3).strip()
        file_ref = {"file": m_file.group(1), "ligne": int(m_file.group(2)), "use_language": bool(lang_suffix)}
    elif value_part:
        if ":" in value_part and not (value_part.startswith(('"', "'")) and value_part.endswith(('"', "'"))):
            for p in _split_top_level(value_part, ","):
                if ":" in p:
                    pk, pv = p.split(":", 1)
                    inline_props[pk.strip()] = variables.get(_unquote(pv.strip()), _unquote(pv.strip()))
        else:
            unq = _unquote(value_part)
            literal_val = variables.get(unq, unq)

    # Extraire et vérifier les méthodes
    place_cfg: dict[str, Any] | None = None
    style_cfg: dict[str, Any] | None = None
    anim_cfg: dict[str, Any] | None = None
    bouton_cfg: dict[str, Any] | None = None
    secours_cfg: dict[str, Any] | None = None
    alt_text = ""
    soustitres_text = ""

    if methods_tail:
        raw_calls = _extract_method_calls(methods_tail, line_no, raw_line)
        rank_map = {name: i for i, name in enumerate(METHOD_ORDER)}
        last_rank = -1
        for m_name, m_arg, _, _ in raw_calls:
            if m_name == ".Bouton":
                fixed = raw_line.replace(".Bouton(", ".bouton(")
                _raise(
                    "ORDRE_METHODE_INVALIDE",
                    "'.Bouton()' doit s'écrire en minuscule : '.bouton()'.",
                    line_no=line_no,
                    correction="Remplacez '.Bouton(' par '.bouton('.",
                    ligne_corrigee=fixed,
                )
            if m_name == ".textesimanquant":
                fixed = raw_line.replace(".textesimanquant(", ".secours(")
                _raise(
                    "ORDRE_METHODE_INVALIDE",
                    "'.textesimanquant()' est supprimé en v7. Utilisez '.secours()'.",
                    line_no=line_no,
                    correction="Remplacez '.textesimanquant(' par '.secours('.",
                    ligne_corrigee=fixed,
                )
            if m_name not in rank_map:
                # Ex: .style(style1).fond(rouge)
                if m_name[1:] in STYLE_VALID_KEYS and style_cfg is not None:
                    fixed = re.sub(
                        r"\.style\(([^)]+)\)\s*(\.[A-Za-z_]+\([^)]+\))+",
                        lambda mm: f".style({mm.group(1)}{mm.group(0).split(')', 1)[1]})",
                        raw_line,
                    )
                    _raise(
                        "ORDRE_METHODE_INVALIDE",
                        f"Le chaînage '{m_name}({m_arg})' doit être à l'intérieur de '.style(...)', jamais après.",
                        line_no=line_no,
                        correction=f"Placez '{m_name}({m_arg})' à l'intérieur de '.style(...)'.",
                        ligne_corrigee=fixed if fixed != raw_line else None,
                    )
                _raise("ORDRE_METHODE_INVALIDE", f"Méthode inconnue '{m_name}()' sur '{elem_type}'.", line_no=line_no)

            cur_rank = rank_map[m_name]
            if cur_rank <= last_rank:
                # Construire ligne corrigée triée selon METHOD_ORDER
                prefix = raw_line[: raw_line.index(methods_tail)].rstrip()
                sorted_calls = sorted(raw_calls, key=lambda c: rank_map.get(c[0], 99))
                reordered = " ".join(
                    f"{c[0]}({c[1]})" for c in sorted_calls
                )
                fixed_line = f"{prefix} {reordered}".strip()
                expected_prev = METHOD_ORDER[last_rank]
                _raise(
                    "ORDRE_METHODE_INVALIDE",
                    f"Ordre invalide : '{m_name}()' doit venir AVANT '{expected_prev}()'. Ordre fixe : .place() .style() .animation() .bouton() .secours() .alt() .soustitres().",
                    line_no=line_no,
                    correction=f"Déplacez '{m_name}({m_arg})' avant '{expected_prev}()'.",
                    ligne_corrigee=fixed_line,
                )
            last_rank = cur_rank

            if m_name == ".place":
                place_cfg = _parse_place_arg(m_arg, line_no, raw_line)
            elif m_name == ".style":
                style_cfg = _parse_style_spec_arg(m_arg, styles, variables, line_no, raw_line)
            elif m_name == ".animation":
                anim_cfg = _parse_animation_spec_arg(m_arg, animations, variables, line_no, raw_line)
            elif m_name == ".bouton":
                bouton_cfg = _parse_bouton_arg(m_arg, elem_type, styles, animations, variables, line_no, raw_line)
            elif m_name == ".secours":
                secours_cfg = _parse_secours_arg(m_arg, styles, animations, variables, line_no, raw_line)
            elif m_name == ".alt":
                alt_text = _unquote(m_arg)
            elif m_name == ".soustitres":
                soustitres_text = _unquote(m_arg)

    if elem_type == "Photo" and not alt_text:
        fixed = f"{raw_line.rstrip()} .alt(\"Image descriptive\")"
        _raise(
            "ACCESSIBILITE_SANS_ALT",
            "Chaque élément 'Photo' doit obligatoirement avoir '.alt(\"...\")' pour l'accessibilité.",
            line_no=line_no,
            champ="alt",
            correction='Ajoutez .alt("description de la photo") en fin de ligne.',
            ligne_corrigee=fixed,
        )

    return {
        "valeur": literal_val,
        "db_ref": db_ref,
        "file_ref": file_ref,
        "inline_props": inline_props,
        "place": place_cfg,
        "style": style_cfg,
        "animation": anim_cfg,
        "bouton": bouton_cfg,
        "secours": secours_cfg,
        "alt": alt_text,
        "soustitres": soustitres_text,
        "ligne": line_no,
    }


def _collect_logical_lines(source: str) -> list[tuple[int, int, str, str]]:
    """Retourne [(line_no, indent, stripped_content, raw_line)] en gérant dictionnaires `{ ... }` multi-lignes."""
    raw_lines = source.splitlines()
    out: list[tuple[int, int, str, str]] = []
    i = 0
    n = len(raw_lines)
    while i < n:
        raw = raw_lines[i]
        if "\t" in raw:
            _raise("INDENTATION_INVALIDE", "Tabulations interdites en Kivy v7 : utilisez des espaces.", line_no=i + 1)
        cleaned = _strip_inline_comment(raw)
        if not cleaned.strip():
            i += 1
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        stripped = cleaned.strip()

        # Fusionner bloc dictionnaire multi-ligne `nom = { ... }`
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*=\s*\{", stripped):
            start_no = i + 1
            buf = [cleaned]
            joined = cleaned
            while _find_matching_brace(joined, joined.index("{")) == -1:
                i += 1
                if i >= n:
                    _raise("CLE_STYLE_INCONNUE", "Accolade '}' manquante pour le dictionnaire.", line_no=start_no)
                nxt = _strip_inline_comment(raw_lines[i])
                if nxt.strip():
                    buf.append(nxt.strip())
                    joined = " ".join(buf)
            merged_raw = " ".join(b.strip() for b in buf)
            out.append((start_no, indent, merged_raw, merged_raw))
            i += 1
            continue

        out.append((i + 1, indent, stripped, raw))
        i += 1
    return out


def parse_kivy_v7(source: str, smart_mobile: bool = False) -> dict[str, Any]:
    """Parse et valide un fichier Kivy SiteGenAI v7 complet et retourne un bundle canonique v7."""
    lines = _collect_logical_lines(source)
    if not lines:
        _raise("SOURCE_VIDE", "Le fichier .kivy v7 est vide.")

    styles: dict[str, dict[str, Any]] = {}
    animations: dict[str, dict[str, Any]] = {}
    themes: dict[str, dict[str, str]] = {k: dict(v) for k, v in THEME_DEFAULTS.items()}
    variables: dict[str, str] = {}
    database: dict[str, dict[str, Any]] = {}
    functions: dict[str, dict[str, Any]] = {}
    components: dict[str, dict[str, Any]] = {}
    lang_config: dict[str, Any] | None = None
    mon_site: dict[str, Any] | None = None

    used_element_names: dict[str, int] = {}
    nav_targets_to_check: list[tuple[str, int]] = []
    db_refs_to_check: list[tuple[dict[str, Any], int]] = []
    fn_refs_to_check: list[tuple[str, int]] = []

    idx = 0
    total = len(lines)
    seen_mon_site = False
    seen_db = False
    seen_lang = False

    def _collect_block(parent_indent: int) -> list[tuple[int, int, str, str]]:
        nonlocal idx
        block: list[tuple[int, int, str, str]] = []
        while idx < total and lines[idx][1] > parent_indent:
            block.append(lines[idx])
            idx += 1
        return block

    def _warn_after_mon_site(line_no: int, label: str) -> None:
        if seen_mon_site:
            _raise(
                "BLOC_INCONNU",
                f"'{label}' doit être défini AVANT 'Mon_site:'.",
                line_no=line_no,
                correction=f"Déplacez '{label}' au-dessus de 'Mon_site:'.",
            )

    while idx < total:
        line_no, indent, content, raw = lines[idx]
        if indent != 0:
            _raise("INDENTATION_INVALIDE", f"Bloc inattendu avec indentation {indent} au niveau racine : '{content}'.", line_no=line_no)

        # 1. style_* = { ... } ou animation_* = { ... }
        m_dict = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*\{(.*)\}$", content)
        if m_dict:
            _warn_after_mon_site(line_no, m_dict.group(1))
            d_name = m_dict.group(1)
            d_body = m_dict.group(2).strip()
            if d_name.startswith("animation"):
                parsed_anim = _parse_braced_dict(d_body, line_no, ANIMATION_VALID_KEYS, d_name, variables, allow_nested=False)
                _validate_animation_dict(d_name, parsed_anim, line_no, raw)
                animations[d_name] = parsed_anim
            else:
                parsed_style = _parse_braced_dict(d_body, line_no, STYLE_VALID_KEYS, d_name, variables, allow_nested=True)
                _validate_style_dict(d_name, parsed_style, line_no, raw, smart_mobile=smart_mobile)
                styles[d_name] = parsed_style
            idx += 1
            continue

        # 2. Variable nom: valeur
        m_var = re.match(r"^Variable\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.+)$", content)
        if m_var:
            _warn_after_mon_site(line_no, f"Variable {m_var.group(1)}")
            variables[m_var.group(1)] = _unquote(m_var.group(2).strip())
            idx += 1
            continue

        # 3. Theme Nom:
        m_theme = re.match(r"^Theme\s+([A-Za-z_][A-Za-z0-9_]*)\s*:$", content)
        if m_theme:
            _warn_after_mon_site(line_no, f"Theme {m_theme.group(1)}")
            t_name = m_theme.group(1)
            idx += 1
            sub = _collect_block(indent)
            t_cfg = dict(themes.get(t_name, THEME_DEFAULTS["Clair"]))
            for _, _, sc, _ in sub:
                if ":" in sc:
                    tk, tv = sc.split(":", 1)
                    t_cfg[tk.strip()] = variables.get(_unquote(tv.strip()), _unquote(tv.strip()))
            themes[t_name] = t_cfg
            continue

        # 4. BaseDeDonnees:
        if content == "BaseDeDonnees:":
            _warn_after_mon_site(line_no, "BaseDeDonnees")
            if seen_db:
                _raise("BLOC_INCONNU", "Un seul bloc 'BaseDeDonnees:' est autorisé par fichier.", line_no=line_no)
            seen_db = True
            idx += 1
            sub = _collect_block(indent)
            cur_table: str | None = None
            table_indent: int | None = None
            for s_no, s_ind, s_cnt, _ in sub:
                m_tbl = re.match(r"^Table\s+([A-Za-z_][A-Za-z0-9_]*)\s*:$", s_cnt)
                if m_tbl:
                    cur_table = m_tbl.group(1)
                    table_indent = s_ind
                    if cur_table in database:
                        _raise("NOM_DUPLIQUE", f"Table '{cur_table}' déclarée deux fois.", line_no=s_no)
                    database[cur_table] = {"nom": cur_table, "colonnes": {}}
                    continue
                m_col = re.match(r"^Colonne\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.+)$", s_cnt)
                if m_col and cur_table is not None and s_ind > (table_indent or 0):
                    col_name = m_col.group(1)
                    col_spec = [c.strip() for c in _split_top_level(m_col.group(2), ",")]
                    raw_type = col_spec[0]
                    base_type = raw_type.split()[0]
                    if base_type not in VALID_DB_TYPES:
                        _raise(
                            "COLONNE_INCONNUE",
                            f"Type de colonne inconnu '{base_type}' sur '{cur_table}.{col_name}'.",
                            line_no=s_no,
                        )
                    col_info: dict[str, Any] = {
                        "type": base_type,
                        "cible": raw_type.split()[1] if base_type == "lien_vers" and len(raw_type.split()) > 1 else None,
                        "unique": "unique" in col_spec[1:],
                        "obligatoire": "obligatoire" in col_spec[1:],
                        "vide_au_debut": "vide_au_debut" in col_spec[1:],
                        "etat": "auto",
                        "defaut": None,
                        "auto": None,
                    }
                    for opt in col_spec[1:]:
                        if opt.startswith("etat:"):
                            col_info["etat"] = opt.split(":", 1)[1].strip()
                        elif opt.startswith("defaut:"):
                            col_info["defaut"] = _unquote(opt.split(":", 1)[1].strip())
                        elif opt.startswith("auto:"):
                            col_info["auto"] = opt.split(":", 1)[1].strip()
                    database[cur_table]["colonnes"][col_name] = col_info
                    continue
                _raise("BLOC_INCONNU", f"Directive inconnue dans BaseDeDonnees : '{s_cnt}'.", line_no=s_no)
            continue

        # 5. Fonction [async] nom(params):
        m_fn = re.match(r"^Fonction\s+(async\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*:$", content)
        if m_fn:
            _warn_after_mon_site(line_no, f"Fonction {m_fn.group(2)}")
            is_async = bool(m_fn.group(1))
            fn_name = m_fn.group(2)
            params = [p.strip() for p in m_fn.group(3).split(",") if p.strip()]
            idx += 1
            sub = _collect_block(indent)
            body_lines = [{"ligne": sn, "indent": si, "texte": sc} for sn, si, sc, _ in sub]
            full_body_text = "\n".join(b["texte"] for b in body_lines).lower()
            writes_db = any(
                kw in full_body_text
                for kw in (
                    "base: ajouter",
                    "base: modifier",
                    "base: supprimer",
                    "base: enregistrer",
                    "ecrire dans basededonnees",
                )
            )
            action_target_page: str | None = None
            for b in body_lines:
                m_go = re.match(r"^action:\s*aller_a_page\s+([A-Za-z0-9_]+)$", b["texte"])
                if m_go:
                    action_target_page = m_go.group(1)
            functions[fn_name] = {
                "nom": fn_name,
                "async": is_async,
                "params": params,
                "body": body_lines,
                "writes_db": writes_db,
                "aller_a_page": action_target_page,
                "ligne": line_no,
            }
            continue

        # 6. Composant Nom(params):
        m_comp = re.match(r"^Composant\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*:$", content)
        if m_comp:
            _warn_after_mon_site(line_no, f"Composant {m_comp.group(1)}")
            c_name = m_comp.group(1)
            c_params = [p.strip() for p in m_comp.group(2).split(",") if p.strip()]
            idx += 1
            sub = _collect_block(indent)
            components[c_name] = {"nom": c_name, "params": c_params, "raw_lines": sub, "ligne": line_no}
            continue

        # 7. Langue LANGUAGE:
        if content == "Langue LANGUAGE:":
            _warn_after_mon_site(line_no, "Langue LANGUAGE")
            if seen_lang:
                _raise("LANGUE_INCONNUE", "Un seul bloc 'Langue LANGUAGE:' est autorisé.", line_no=line_no)
            seen_lang = True
            idx += 1
            sub = _collect_block(indent)
            choices: list[dict[str, str]] = []
            cur_choice: dict[str, str] | None = None
            for s_no, _, s_cnt, _ in sub:
                if s_cnt == "BoutonRadio:":
                    continue
                if s_cnt.endswith(":") and ":" not in s_cnt[:-1]:
                    lang_key = s_cnt[:-1].strip()
                    norm_lang = KNOWN_LANGUAGES.get(lang_key.lower())
                    if norm_lang is None:
                        _raise(
                            "LANGUE_INCONNUE",
                            f"Langue inconnue '{lang_key}' dans Langue LANGUAGE:.",
                            line_no=s_no,
                            champ="Langue",
                            correction="Utilisez Francais, Anglais, Malgache, Espagnol, Portugais, Allemand ou Italien.",
                        )
                    cur_choice = {"cle": lang_key, "code": norm_lang["code"], "label": norm_lang["nom"], "return_dans": ""}
                    choices.append(cur_choice)
                    continue
                if cur_choice is not None and ":" in s_cnt:
                    ck, cv = s_cnt.split(":", 1)
                    ck = ck.strip()
                    cv = _unquote(cv.strip())
                    if ck == "Texte":
                        cur_choice["label"] = cv
                    elif ck == "return_dans":
                        if cv != "LANGUAGE":
                            _raise("RETURN_INCONNU", f"Attendu 'return_dans: LANGUAGE', trouvé '{cv}'.", line_no=s_no)
                        cur_choice["return_dans"] = cv
            lang_config = {"variable": "LANGUAGE", "choix": choices}
            continue

        # 8. Mon_site:
        if content == "Mon_site:":
            if seen_mon_site:
                _raise("BLOC_INCONNU", "Un seul bloc 'Mon_site:' est autorisé par fichier.", line_no=line_no)
            seen_mon_site = True
            idx += 1
            sub = _collect_block(indent)
            mon_site = _parse_mon_site_block(
                sub,
                styles=styles,
                animations=animations,
                themes=themes,
                variables=variables,
                components=components,
                used_element_names=used_element_names,
                nav_targets_to_check=nav_targets_to_check,
                db_refs_to_check=db_refs_to_check,
                fn_refs_to_check=fn_refs_to_check,
            )
            continue

        _raise("BLOC_INCONNU", f"Bloc racine inconnu : '{content}'.", line_no=line_no)

    if mon_site is None:
        _raise("BLOC_INCONNU", "Bloc 'Mon_site:' manquant dans le fichier Kivy v7.")

    # Vérifications croisées finales (R4 explicite, jamais deviné)
    page_names = {p["nom"] for p in mon_site["pages"]}
    page_slugs = {slugify_v7(p["nom"]) for p in mon_site["pages"]}

    for target_name, ln in nav_targets_to_check:
        if target_name not in page_names and slugify_v7(target_name) not in page_slugs:
            _raise(
                "PAGE_INCONNUE_DANS_NAV",
                f"La page '{target_name}' est référencée dans Navigation mais n'est pas déclarée dans Mon_site:.",
                line_no=ln,
                champ="Navigation",
                correction=f"Ajoutez 'Page {target_name}:' dans Mon_site: ou corrigez le lien dans Navigation.",
            )

    for ref, ln in db_refs_to_check:
        tbl = ref["table"]
        col = ref["column"]
        if tbl not in database:
            _raise(
                "TABLE_INCONNUE",
                f"Table '{tbl}' inconnue dans db(\"{tbl}.{ref['row']}.{col}\").",
                line_no=ln,
                champ=tbl,
                correction=f"Déclarez 'Table {tbl}:' dans BaseDeDonnees:.",
            )
        if col not in database[tbl]["colonnes"]:
            _raise(
                "COLONNE_INCONNUE",
                f"Colonne '{col}' inconnue dans la table '{tbl}'.",
                line_no=ln,
                champ=col,
                correction=f"Ajoutez 'Colonne {col}: texte' dans 'Table {tbl}:' ou vérifiez l'orthographe.",
            )

    for fn_name, ln in fn_refs_to_check:
        if fn_name not in functions and fn_name not in BUILTIN_ACTIONS:
            # Autoriser aller_<page_decl> seulement si page existe ? Non, si inconnu -> FONCTION_INCONNUE sauf aller_accueil
            _raise(
                "FONCTION_INCONNUE",
                f"Fonction '{fn_name}' appelée par .bouton(onclick: {fn_name}) introuvable.",
                line_no=ln,
                champ=fn_name,
                correction=f"Définissez 'Fonction {fn_name}():' avant Mon_site:.",
            )

    # Construire un bundle compatible avec le pipeline SiteGenAI tout en portant la richesse v7
    chosen_theme_name = mon_site.get("theme_name") or "Clair"
    chosen_theme = themes.get(chosen_theme_name, THEME_DEFAULTS["Clair"])
    lang_choices = (lang_config or {}).get("choix") or [{"cle": "Francais", "code": "fr", "label": "Français"}]

    pages_compat: list[dict[str, Any]] = []
    for p in mon_site["pages"]:
        pages_compat.append(
            {
                "titre": p["nom"],
                "slug": "accueil" if slugify_v7(p["nom"]) in ("accueil", "home") else slugify_v7(p["nom"]),
                "description": f"Page {p['nom']}",
                "visible_menu": True,
                "standard": p.get("standard"),
                "sections": p["sections"],
                "blocs": [],
            }
        )

    site_title = _infer_site_name(mon_site)
    return {
        "format_kivy": "v7",
        "site": {
            "nom": site_title,
            "slogan": "",
            "description": f"{site_title} — généré avec SiteGenAI Kivy v7",
            "langue": lang_choices[0]["code"] if lang_choices else "fr",
            "devise": "EUR",
            "symbole_devise": "€",
        },
        "theme": chosen_theme,
        "themes": themes,
        "theme_actif": chosen_theme_name,
        "styles_v7": styles,
        "animations_v7": animations,
        "variables": {k: {"valeur": v, "unite": "", "description": ""} for k, v in variables.items()},
        "variables_v7": variables,
        "base_de_donnees": database,
        "fonctions_v7": functions,
        "composants_v7": components,
        "langue_v7": lang_config,
        "i18n": {
            "actif": len(lang_choices) > 1,
            "langue_defaut": lang_choices[0]["code"] if lang_choices else "fr",
            "langues": [{"nom": c["label"], "code": c["code"]} for c in lang_choices],
            "entrees": {},
        },
        "standards_v7": mon_site["standards"],
        "admin_v7": mon_site["admin"],
        "pages": pages_compat,
        "catalogue_photos": {},
        "chatbot": {"actif": True, "nom_assistant": "Assistant", "modele": "gemini-2.5-flash"},
        "bulle_discussion": {"active": _has_element_type(mon_site, "Chatbot") or _has_element_type(mon_site, "ChatDrawer")},
        "seo": {"auto_optimisation": True},
        "legales": {},
        "securite": {"two_factor_optionnel": False},
        "integrations": {},
        "dashboard": {"actif": bool(mon_site["admin"]) or _has_element_type(mon_site, "Dashboard")},
        "raw_v7": {
            "has_admin": bool(mon_site["admin"]),
            "has_paiement": _has_element_type(mon_site, "Paiement"),
            "db_writing_functions": [fn for fn in functions.values() if fn["writes_db"]],
        },
    }


def _has_element_type(mon_site: dict[str, Any], target_type: str) -> bool:
    for p in mon_site.get("pages", []):
        for sec in p.get("sections", []):
            for el in sec.get("elements", []):
                if el.get("type") == target_type:
                    return True
    return False


def _infer_site_name(mon_site: dict[str, Any]) -> str:
    for std in mon_site.get("standards", {}).values():
        nav = std.get("navigation") or {}
        if nav.get("logo"):
            return str(nav["logo"])
    return "Mon Site SiteGenAI"


def _parse_mon_site_block(
    lines: list[tuple[int, int, str, str]],
    styles: dict[str, dict[str, Any]],
    animations: dict[str, dict[str, Any]],
    themes: dict[str, dict[str, str]],
    variables: dict[str, str],
    components: dict[str, dict[str, Any]],
    used_element_names: dict[str, int],
    nav_targets_to_check: list[tuple[str, int]],
    db_refs_to_check: list[tuple[dict[str, Any], int]],
    fn_refs_to_check: list[tuple[str, int]],
) -> dict[str, Any]:
    standards: dict[str, dict[str, Any]] = {}
    admin_cfg: dict[str, Any] | None = None
    pages: list[dict[str, Any]] = []
    theme_name: str | None = None

    i = 0
    n = len(lines)
    if n == 0:
        _raise("BLOC_INCONNU", "Le bloc 'Mon_site:' ne peut pas être vide.")
    base_indent = lines[0][1]

    def _collect_sub(parent_ind: int) -> list[tuple[int, int, str, str]]:
        nonlocal i
        res: list[tuple[int, int, str, str]] = []
        while i < n and lines[i][1] > parent_ind:
            res.append(lines[i])
            i += 1
        return res

    while i < n:
        ln, ind, cnt, raw = lines[i]
        if ind != base_indent:
            _raise("INDENTATION_INVALIDE", f"Indentation incohérente dans Mon_site: près de '{cnt}'.", line_no=ln)

        # Theme: Clair
        m_th = re.match(r"^Theme\s*:\s*([A-Za-z_][A-Za-z0-9_]*)$", cnt)
        if m_th:
            t_req = m_th.group(1)
            if t_req not in themes:
                _raise("STYLE_INCONNU", f"Thème inconnu '{t_req}'. Définissez 'Theme {t_req}:' ou utilisez Clair / Sombre.", line_no=ln)
            theme_name = t_req
            i += 1
            continue

        # Standard Standard1:
        m_std = re.match(r"^Standard\s+([A-Za-z_][A-Za-z0-9_]*)\s*:$", cnt)
        if m_std:
            s_name = m_std.group(1)
            if s_name in standards:
                _raise("STANDARD_DUPLIQUE", f"Standard '{s_name}' déclaré deux fois.", line_no=ln)
            i += 1
            sub = _collect_sub(ind)
            standards[s_name] = _parse_standard_block(sub, styles, animations, variables, nav_targets_to_check, fn_refs_to_check)
            continue

        # Admin:
        if cnt == "Admin:":
            i += 1
            sub = _collect_sub(ind)
            admin_cfg = _parse_admin_block(sub, styles, variables)
            continue

        # Page NomPage:
        m_pg = re.match(r"^Page\s+([A-Za-z0-9_]+)\s*:$", cnt)
        if m_pg:
            p_name = m_pg.group(1)
            if any(p["nom"] == p_name for p in pages):
                _raise("NOM_DUPLIQUE", f"Page '{p_name}' déclarée deux fois.", line_no=ln)
            i += 1
            sub = _collect_sub(ind)
            if not sub:
                _raise("PAGE_VIDE", f"La page '{p_name}' est vide. Ajoutez au moins une 'Section ...:'.", line_no=ln)
            page_obj = _parse_page_block(
                p_name,
                ln,
                sub,
                standards=standards,
                styles=styles,
                animations=animations,
                variables=variables,
                components=components,
                used_element_names=used_element_names,
                db_refs_to_check=db_refs_to_check,
                fn_refs_to_check=fn_refs_to_check,
            )
            pages.append(page_obj)
            continue

        _raise(
            "BLOC_INCONNU",
            f"Élément '{cnt}' non autorisé directement dans Mon_site:. Utilisez Standard, Admin ou Page.",
            line_no=ln,
        )

    return {"theme_name": theme_name, "standards": standards, "admin": admin_cfg, "pages": pages}


def _parse_standard_block(
    lines: list[tuple[int, int, str, str]],
    styles: dict[str, dict[str, Any]],
    animations: dict[str, dict[str, Any]],
    variables: dict[str, str],
    nav_targets_to_check: list[tuple[str, int]],
    fn_refs_to_check: list[tuple[str, int]],
) -> dict[str, Any]:
    nav: dict[str, Any] = {"logo": "", "liens": [], "burger": True, "burger_position": "droite"}
    for ln, _, cnt, raw in lines:
        if cnt in ("Navigation:", "Menubar:", "BarreDeMenu:"):
            continue
        if cnt.startswith("Logo:"):
            rhs = cnt.split(":", 1)[1].strip()
            parsed = _parse_element_value_and_methods("Texte", rhs, styles, animations, variables, ln, raw)
            nav["logo"] = parsed["valeur"]
            continue
        if cnt.startswith("Burger:"):
            rhs = cnt.split(":", 1)[1].strip()
            nav["burger"] = not rhs.startswith("non")
            m_pos = re.search(r"position\s*:\s*([A-Za-z_]+)", rhs)
            if m_pos:
                nav["burger_position"] = m_pos.group(1)
            continue
        m_lien = re.match(r"^Lien(?:\s*:\s*|\s+)([^.]+)(.*)$", cnt)
        if m_lien:
            label = _unquote(m_lien.group(1).strip())
            tail = m_lien.group(2).strip()
            parsed = _parse_element_value_and_methods("Lien", f'"{label}" {tail}'.strip(), styles, animations, variables, ln, raw)
            btn = parsed.get("bouton")
            target_page = label
            if btn:
                fn_refs_to_check.append((btn["onclick_fn"], ln))
                if btn["onclick_fn"].startswith("aller_"):
                    target_page = btn["onclick_fn"][len("aller_") :].capitalize()
            nav["liens"].append({"label": label, "cible": target_page, "bouton": btn, "style": parsed.get("style"), "ligne": ln})
            nav_targets_to_check.append((target_page, ln))
            continue
        # Simple page name in Navigation (ex: Accueil, Offres, Prix, Contact)
        if re.fullmatch(r"[A-Za-z0-9_]+", cnt):
            nav["liens"].append({"label": cnt, "cible": cnt, "bouton": None, "style": None, "ligne": ln})
            nav_targets_to_check.append((cnt, ln))
            continue
        _raise("BLOC_INCONNU", f"Directive inconnue dans Navigation : '{cnt}'.", line_no=ln)
    return {"navigation": nav}


def _parse_admin_block(
    lines: list[tuple[int, int, str, str]],
    styles: dict[str, dict[str, Any]],
    variables: dict[str, str],
) -> dict[str, Any]:
    returns: set[str] = set()
    fields: list[dict[str, Any]] = []
    cur_section: str | None = None
    cur_field: dict[str, Any] | None = None
    has_return_name = False

    if not lines:
        _raise("RETURN_SANS_NOM", "Le bloc 'Admin:' doit contenir un bloc 'Return:' avec 'nom: ...'.")

    top_ind = lines[0][1]
    for ln, ind, cnt, _ in lines:
        if ind == top_ind and cnt == "Return:":
            cur_section = "Return"
            cur_field = None
            continue
        if cur_section == "Return" and ind > top_ind:
            if cnt.startswith("nom:"):
                rname = _unquote(cnt.split(":", 1)[1].strip())
                if not rname:
                    _raise("RETURN_SANS_NOM", "La directive 'Return:' nécessite un nom non vide (ex: nom: Get1).", line_no=ln)
                if rname in returns:
                    _raise("RETURN_DUPLIQUE", f"Nom de Return dupliqué '{rname}'.", line_no=ln)
                returns.add(rname)
                has_return_name = True
                continue
        if ind == top_ind and cnt.endswith(":") and ":" not in cnt[:-1]:
            if cur_section == "Return" and not has_return_name:
                _raise("RETURN_SANS_NOM", "Le bloc 'Return:' doit contenir 'nom: <Nom>'.", line_no=ln)
            cur_section = "Field"
            cur_field = {"nom": cnt[:-1].strip(), "label": cnt[:-1].strip(), "type": "texte", "style": None, "return_dans": None}
            fields.append(cur_field)
            continue
        if cur_field is not None and ":" in cnt:
            fk, fv = cnt.split(":", 1)
            fk = fk.strip()
            fv_clean = _unquote(fv.strip())
            if fk == "Texte":
                cur_field["label"] = fv_clean
            elif fk == "type":
                cur_field["type"] = fv_clean
            elif fk == "style":
                if fv_clean not in styles:
                    _raise("STYLE_INCONNU", f"Style inconnu '{fv_clean}' dans Admin.{cur_field['nom']}.", line_no=ln)
                cur_field["style"] = fv_clean
            elif fk == "return_dans":
                if fv_clean not in returns:
                    _raise(
                        "RETURN_INCONNU",
                        f"Return inconnu '{fv_clean}' dans Admin.{cur_field['nom']}.",
                        line_no=ln,
                        correction=f"Déclarez 'Return:\\n  nom: {fv_clean}' au début de Admin:.",
                    )
                cur_field["return_dans"] = fv_clean
            continue

    if not returns:
        _raise("RETURN_SANS_NOM", "Le bloc 'Admin:' doit définir 'Return:' avec 'nom: <Identifiant>'.", line_no=lines[0][0])

    return {"returns": sorted(returns), "champs": fields}


def _parse_page_block(
    page_name: str,
    page_line: int,
    lines: list[tuple[int, int, str, str]],
    standards: dict[str, dict[str, Any]],
    styles: dict[str, dict[str, Any]],
    animations: dict[str, dict[str, Any]],
    variables: dict[str, str],
    components: dict[str, dict[str, Any]],
    used_element_names: dict[str, int],
    db_refs_to_check: list[tuple[dict[str, Any], int]],
    fn_refs_to_check: list[tuple[str, int]],
) -> dict[str, Any]:
    page_indent = lines[0][1]
    page_std: str | None = None
    sections: list[dict[str, Any]] = []
    i = 0
    n = len(lines)

    while i < n:
        ln, ind, cnt, raw = lines[i]
        if ind != page_indent:
            _raise("INDENTATION_INVALIDE", f"Indentation incohérente dans 'Page {page_name}:' près de '{cnt}'.", line_no=ln)

        # Référence Standard1:
        if cnt.endswith(":") and not cnt.startswith("Section ") and " " not in cnt[:-1]:
            std_name = cnt[:-1].strip()
            if std_name in UI_ELEMENT_TYPES:
                _raise(
                    "BLOC_INCONNU",
                    f"Un élément ('{std_name}') ne peut pas être placé directement dans 'Page {page_name}:'. Mettez-le dans une 'Section ...:'.",
                    line_no=ln,
                )
            if std_name not in standards:
                _raise("STANDARD_INCONNU", f"Standard inconnu '{std_name}' appelé dans 'Page {page_name}:'.", line_no=ln, champ=std_name)
            page_std = std_name
            i += 1
            continue

        m_sec = re.match(r"^Section\s+([A-Za-z0-9_]+)\s*:$", cnt)
        if not m_sec:
            first_word = cnt.split(":", 1)[0].split()[0]
            if first_word in UI_ELEMENT_TYPES:
                _raise(
                    "BLOC_INCONNU",
                    f"L'élément '{first_word}' doit être à l'intérieur d'une 'Section Nom:', jamais directement dans 'Page {page_name}:'.",
                    line_no=ln,
                )
            _raise("BLOC_INCONNU", f"Attendu 'Section Nom:' dans 'Page {page_name}:', trouvé '{cnt}'.", line_no=ln)

        sec_name = m_sec.group(1)
        i += 1
        sec_lines: list[tuple[int, int, str, str]] = []
        while i < n and lines[i][1] > ind:
            sec_lines.append(lines[i])
            i += 1
        if not sec_lines:
            _raise("PAGE_VIDE", f"La section '{sec_name}' de la page '{page_name}' est vide.", line_no=ln)
        elements = _parse_section_elements(
            page_name,
            sec_name,
            sec_lines,
            styles=styles,
            animations=animations,
            variables=variables,
            components=components,
            used_element_names=used_element_names,
            db_refs_to_check=db_refs_to_check,
            fn_refs_to_check=fn_refs_to_check,
        )
        sections.append({"nom": sec_name, "elements": elements, "ligne": ln})

    if not sections:
        _raise("PAGE_VIDE", f"La page '{page_name}' ne contient aucune Section.", line_no=page_line)

    return {"nom": page_name, "standard": page_std, "sections": sections, "ligne": page_line}


def _parse_section_elements(
    page_name: str,
    sec_name: str,
    lines: list[tuple[int, int, str, str]],
    styles: dict[str, dict[str, Any]],
    animations: dict[str, dict[str, Any]],
    variables: dict[str, str],
    components: dict[str, dict[str, Any]],
    used_element_names: dict[str, int],
    db_refs_to_check: list[tuple[dict[str, Any], int]],
    fn_refs_to_check: list[tuple[str, int]],
    instance_suffix: str = "",
) -> list[dict[str, Any]]:
    elements: list[dict[str, Any]] = []
    sec_indent = lines[0][1]
    i = 0
    n = len(lines)

    while i < n:
        ln, ind, cnt, raw = lines[i]
        if ind != sec_indent:
            _raise("INDENTATION_INVALIDE", f"Indentation inattendue dans 'Section {sec_name}:' près de '{cnt}'.", line_no=ln)

        # Expansion de Composant Nom(arg1, ...)
        m_comp_call = re.match(r"^Composant\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)$", cnt)
        if m_comp_call:
            c_name = m_comp_call.group(1)
            c_args = [a.strip() for a in _split_top_level(m_comp_call.group(2), ",")]
            if c_name not in components:
                _raise("BLOC_INCONNU", f"Composant inconnu '{c_name}'.", line_no=ln, champ=c_name)
            comp = components[c_name]
            param_map = {p: c_args[idx_p] for idx_p, p in enumerate(comp["params"]) if idx_p < len(c_args)}
            expanded_lines: list[tuple[int, int, str, str]] = []
            suffix = f"_{'_'.join(c_args)}" if c_args else f"_{len(elements)+1}"
            comp_base_ind = comp["raw_lines"][0][1] if comp["raw_lines"] else 0
            for cln, cind, ccnt, craw in comp["raw_lines"]:
                if re.match(r"^Section\s+[A-Za-z0-9_]+:$", ccnt):
                    continue
                new_cnt = ccnt
                new_raw = craw
                for pname, pval in param_map.items():
                    new_cnt = re.sub(rf"\b{re.escape(pname)}\b", pval, new_cnt)
                    new_raw = re.sub(rf"\b{re.escape(pname)}\b", pval, new_raw)
                expanded_lines.append((cln, cind - comp_base_ind, new_cnt, new_raw))
            if expanded_lines:
                sub_base = min(x[1] for x in expanded_lines)
                norm_lines = [(x[0], x[1] - sub_base, x[2], x[3]) for x in expanded_lines]
                elements.extend(
                    _parse_section_elements(
                        page_name,
                        sec_name,
                        norm_lines,
                        styles=styles,
                        animations=animations,
                        variables=variables,
                        components=components,
                        used_element_names=used_element_names,
                        db_refs_to_check=db_refs_to_check,
                        fn_refs_to_check=fn_refs_to_check,
                        instance_suffix=suffix,
                    )
                )
            i += 1
            continue

        # Syntaxe : Type [NomElement]: [valeur] [.methodes...]
        if ":" not in cnt:
            _raise("ELEMENT_INCONNU", f"Syntaxe d'élément invalide (':' manquant) : '{cnt}'.", line_no=ln)
        lhs, rhs = cnt.split(":", 1)
        lhs_tokens = lhs.strip().split()
        if not lhs_tokens:
            _raise("ELEMENT_INCONNU", f"Type d'élément manquant près de '{cnt}'.", line_no=ln)

        elem_type = lhs_tokens[0]
        if elem_type == "Champ" and len(lhs_tokens) >= 2:
            # Champ Texte Nom: / Champ Email Nom: / Champ Email:
            sub_type = lhs_tokens[1]
            elem_name = lhs_tokens[2] if len(lhs_tokens) > 2 else ""
            elem_subtype = sub_type
        else:
            if elem_type not in UI_ELEMENT_TYPES:
                _raise(
                    "ELEMENT_INCONNU",
                    f"Type d'élément inconnu '{elem_type}' dans 'Section {sec_name}:'.",
                    line_no=ln,
                    champ=elem_type,
                )
            elem_name = lhs_tokens[1] if len(lhs_tokens) > 1 else ""
            elem_subtype = ""

        if elem_name:
            if "_" not in elem_name:
                fixed = raw.replace(f"{elem_type} {elem_name}:", f"{elem_type} {page_name}_{elem_name}:", 1)
                _raise(
                    "NOM_SANS_PREFIXE",
                    f"Le nom d'élément '{elem_name}' doit avoir la forme 'Page_nom' (ex: {page_name}_{elem_name}).",
                    line_no=ln,
                    champ=elem_name,
                    correction=f"Préfixez par '{page_name}_' : '{page_name}_{elem_name}'.",
                    ligne_corrigee=fixed,
                )
            full_elem_name = f"{elem_name}{instance_suffix}"
            if full_elem_name in used_element_names:
                _raise(
                    "NOM_DUPLIQUE",
                    f"Nom d'élément '{full_elem_name}' déjà utilisé à la ligne {used_element_names[full_elem_name]}. Un nom = une seule chose.",
                    line_no=ln,
                    champ=full_elem_name,
                )
            used_element_names[full_elem_name] = ln
        else:
            full_elem_name = f"{page_name}_{sec_name}_{elem_type}_{len(elements) + 1}{instance_suffix}"

        parsed_rhs = _parse_element_value_and_methods(elem_type, rhs.strip(), styles, animations, variables, ln, raw)
        if parsed_rhs["db_ref"]:
            db_refs_to_check.append((parsed_rhs["db_ref"], ln))
        if parsed_rhs["bouton"]:
            fn_refs_to_check.append((parsed_rhs["bouton"]["onclick_fn"], ln))

        i += 1
        # Collecter sous-propriétés éventuelles (ex: Tableau / Accordeon / Champ / Modale / ProgressBar)
        children: list[dict[str, Any]] = []
        sub_props: dict[str, Any] = dict(parsed_rhs["inline_props"])
        while i < n and lines[i][1] > ind:
            c_ln, c_ind, c_cnt, c_raw = lines[i]
            if c_cnt.startswith("."):
                extra = _parse_element_value_and_methods(elem_type, c_cnt, styles, animations, variables, c_ln, c_raw)
                for key_m in ("place", "style", "animation", "bouton", "secours"):
                    if extra.get(key_m):
                        parsed_rhs[key_m] = extra[key_m]
                if extra.get("alt"):
                    parsed_rhs["alt"] = extra["alt"]
                if extra.get("soustitres"):
                    parsed_rhs["soustitres"] = extra["soustitres"]
                if extra.get("bouton"):
                    fn_refs_to_check.append((extra["bouton"]["onclick_fn"], c_ln))
                i += 1
                continue
            if ":" not in c_cnt:
                i += 1
                continue
            ck, cv = c_cnt.split(":", 1)
            ck_head = ck.strip().split()[0]
            if ck_head == "Ligne":
                cells = []
                for cell_raw in _split_top_level(cv.strip(), ","):
                    cell_parsed = _parse_element_value_and_methods("Texte", cell_raw, styles, animations, variables, c_ln, c_raw)
                    if cell_parsed["db_ref"]:
                        db_refs_to_check.append((cell_parsed["db_ref"], c_ln))
                    cells.append(cell_parsed)
                children.append({"cle": "Ligne", "cellules": cells, "ligne": c_ln})
            elif ck_head in UI_ELEMENT_TYPES or ck_head in ("Colonne", "Question", "Reponse", "Bouton"):
                sub_parsed = _parse_element_value_and_methods(
                    ck_head if ck_head in UI_ELEMENT_TYPES else "Texte",
                    cv.strip(),
                    styles,
                    animations,
                    variables,
                    c_ln,
                    c_raw,
                )
                if sub_parsed["db_ref"]:
                    db_refs_to_check.append((sub_parsed["db_ref"], c_ln))
                if sub_parsed["bouton"]:
                    fn_refs_to_check.append((sub_parsed["bouton"]["onclick_fn"], c_ln))
                children.append({"cle": ck.strip(), **sub_parsed})
            elif ck_head == "style":
                s_val = cv.strip()
                sub_props["style_nom"] = s_val
                if s_val in styles:
                    parsed_rhs["style"] = {"bases": [s_val], "chains": [], "overrides": {}, "resolved": dict(styles[s_val])}
            elif "," in cv and ":" in cv:
                for p in _split_top_level(c_cnt, ","):
                    if ":" in p:
                        pk, pv = p.split(":", 1)
                        sub_props[pk.strip()] = variables.get(_unquote(pv.strip()), _unquote(pv.strip()))
            else:
                sub_props[ck.strip()] = variables.get(_unquote(cv.strip()), _unquote(cv.strip()))
            i += 1

        elements.append(
            {
                "type": elem_type,
                "sous_type": elem_subtype,
                "nom": full_elem_name,
                "nom_court": elem_name or full_elem_name,
                "valeur": parsed_rhs["valeur"],
                "db_ref": parsed_rhs["db_ref"],
                "file_ref": parsed_rhs["file_ref"],
                "props": sub_props,
                "enfants": children,
                "place": parsed_rhs["place"],
                "style": parsed_rhs["style"],
                "animation": parsed_rhs["animation"],
                "bouton": parsed_rhs["bouton"],
                "secours": parsed_rhs["secours"],
                "alt": parsed_rhs["alt"],
                "soustitres": parsed_rhs["soustitres"],
                "ligne": ln,
                "source_brute": raw,
            }
        )
    return elements


def fix_kivy_v7_source(source: str, max_passes: int = 20) -> tuple[str, list[dict[str, Any]]]:
    """Applique automatiquement les corrections proposées (`ligne_corrigee`) jusqu'à validation ou limite."""
    lines = source.splitlines()
    applied: list[dict[str, Any]] = []
    for _ in range(max_passes):
        current = "\n".join(lines)
        try:
            parse_kivy_v7(current)
            return current + ("\n" if source.endswith("\n") else ""), applied
        except ParseError as exc:
            if not exc.ligne or not exc.ligne_corrigee:
                raise
            line_idx = exc.ligne - 1
            if line_idx < 0 or line_idx >= len(lines):
                raise
            orig_line = lines[line_idx]
            leading_ws = orig_line[: len(orig_line) - len(orig_line.lstrip(" "))]
            fixed_stripped = exc.ligne_corrigee.lstrip(" ")
            lines[line_idx] = f"{leading_ws}{fixed_stripped}"
            applied.append(
                {
                    "ligne": exc.ligne,
                    "code": exc.code,
                    "avant": orig_line,
                    "apres": lines[line_idx],
                }
            )
    return "\n".join(lines), applied
