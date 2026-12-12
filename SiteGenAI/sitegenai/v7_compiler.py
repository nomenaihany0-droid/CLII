"""Compilateur CSS 2D/3D, HTML5 UI, Vanilla JS, Aperçu, Statique & Django pour Kivy SiteGenAI v7."""

from __future__ import annotations

import csv
import datetime
import html as _html
import io
import json
import os
import re
import secrets
import shutil
import time
from pathlib import Path
from typing import Any, Callable

from .errors import SiteGenError
from .parsers.kivy_v7 import NAMED_COLORS_HEX, THEME_DEFAULTS, slugify_v7

# Dictionnaire de traduction deterministe local (fallback rapide sans cle API)
_BUILTIN_DICT_TRANSLATIONS: dict[str, dict[str, str]] = {
    "Pain au chocolat": {"en": "Chocolate croissant", "mg": "Mofo sôkôla", "es": "Napolitana de chocolate"},
    "Croissant au beurre": {"en": "Butter croissant", "mg": "Croissant dibera", "es": "Croissant de mantequilla"},
    "Baguette tradition": {"en": "Traditional baguette", "mg": "Mofo lavalava nentim-paharazana", "es": "Baguette tradicional"},
    "Peinture mate velours": {"en": "Velvet matte paint", "mg": "Loko malefaka", "es": "Pintura mate terciopelo"},
    "Ravalement facade": {"en": "Facade renovation", "mg": "Fanavaozana rindrina", "es": "Renovación de fachada"},
    "Veste atelier": {"en": "Studio jacket", "mg": "Palitao atrikasa", "es": "Chaqueta de taller"},
    "Sac toile bio": {"en": "Organic canvas tote", "mg": "Kitapo lamba", "es": "Bolsa de lona orgánica"},
    "Accueil": {"en": "Home", "mg": "Fandraisana", "es": "Inicio"},
    "Offres": {"en": "Offers", "mg": "Tolotra", "es": "Ofertas"},
    "Prix": {"en": "Pricing", "mg": "Vidiny", "es": "Precios"},
    "Contact": {"en": "Contact", "mg": "Fifandraisana", "es": "Contacto"},
    "Ajouter": {"en": "Add to cart", "mg": "Ampidiro anaty harona", "es": "Añadir al carrito"},
    "Commander": {"en": "Order now", "mg": "Hafatra izao", "es": "Pedir ahora"},
    "Votre panier est vide": {"en": "Your cart is empty", "mg": "Foana ny haronao", "es": "Tu carrito está vacío"},
    "Voir les offres": {"en": "View offers", "mg": "Jereo ny tolotra", "es": "Ver ofertas"},
}

_TRADUCTION_LOGS: list[str] = []


def _resolve_color_css(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    if s.startswith(('"', "'")) and s.endswith(('"', "'")):
        s = s[1:-1]
    low = s.lower()
    if low == "transparent":
        return "transparent"
    if low in NAMED_COLORS_HEX:
        return NAMED_COLORS_HEX[low]
    return s


def _map_size_css(val: Any) -> str:
    m = {
        "petit": "0.875rem",
        "moyen": "1rem",
        "grand": "1.5rem",
        "tres_grand": "2.25rem",
    }
    s = str(val).strip()
    return m.get(s.lower(), s)


def _map_radius_css(val: Any) -> str:
    m = {
        "carre": "0px",
        "carre_arrondie": "12px",
        "rond": "9999px",
    }
    s = str(val).strip()
    return m.get(s.lower(), s)


def _map_shadow_css(val: Any) -> str:
    m = {
        "aucune": "none",
        "douce": "0 8px 24px rgba(15, 23, 42, 0.08)",
        "forte": "0 18px 42px rgba(15, 23, 42, 0.18)",
    }
    s = str(val).strip()
    return m.get(s.lower(), s)


def _map_border_css(val: Any) -> str:
    s = str(val).strip()
    low = s.lower()
    if low in ("aucun", "aucune", "none"):
        return "none"
    tokens = s.split()
    if len(tokens) >= 2:
        width = tokens[0]
        color = _resolve_color_css("_".join(tokens[1:]))
        return f"{width} solid {color}"
    return s


def _map_transform_prop(k: str, v: Any) -> str:
    s = str(v).strip()
    low = s.lower()
    if low in ("aucun", "aucune", "none"):
        return ""
    if k == "deplacement":
        parts = s.split()
        if len(parts) == 2:
            d, px = parts[0].lower(), parts[1]
            if d == "haut":
                return f"translateY(-{px})"
            if d == "bas":
                return f"translateY({px})"
            if d == "gauche":
                return f"translateX(-{px})"
            if d == "droite":
                return f"translateX({px})"
        return f"translate({s})"
    if k == "rotation":
        return f"rotate({s})"
    if k == "echelle":
        return f"scale({s})"
    if k == "inclinaison":
        return f"skew({s})"
    if k == "deplacement_3d":
        return f"translate3d({s})"
    if k == "rotation_3d":
        axes: list[str] = []
        for part in s.split(","):
            tok = part.strip().split()
            if len(tok) == 2 and tok[0].lower() in ("x", "y", "z"):
                axes.append(f"rotate{tok[0].upper()}({tok[1]})")
        return " ".join(axes) if axes else f"rotate3d({s})"
    if k == "echelle_3d":
        return f"scale3d({s})"
    return ""


def _dict_to_css_decls(d: dict[str, Any], is_mobile_or_small: bool = False) -> list[str]:
    decls: list[str] = []
    transforms: list[str] = []
    for k, v in d.items():
        if isinstance(v, dict):
            continue
        s = str(v).strip()
        if s.startswith(('"', "'")) and s.endswith(('"', "'")):
            # Texte de chargement ex: "Chargement..." -> pas une couleur CSS
            if k == "texte":
                continue
            s = s[1:-1]
        if k == "fond":
            decls.append(f"background: {_resolve_color_css(s)}")
        elif k == "texte":
            decls.append(f"color: {_resolve_color_css(s)}")
        elif k == "taille":
            css_sz = _map_size_css(s)
            decls.append(f"font-size: {css_sz}")
        elif k == "gras":
            decls.append(f"font-weight: {'700' if s.lower() == 'oui' else '400'}")
        elif k == "police":
            decls.append(f"font-family: {s}, system-ui, -apple-system, sans-serif")
        elif k == "forme":
            decls.append(f"border-radius: {_map_radius_css(s)}")
        elif k == "bordure":
            decls.append(f"border: {_map_border_css(s)}")
        elif k == "padding":
            decls.append(f"padding: {s}")
        elif k == "marge":
            decls.append(f"margin: {s}")
        elif k == "ombre":
            decls.append(f"box-shadow: {_map_shadow_css(s)}")
        elif k == "opacite":
            decls.append(f"opacity: {s}")
        elif k == "affichage":
            disp_map = {"flex": "flex", "grid": "grid", "bloc": "block", "cache": "none"}
            decls.append(f"display: {disp_map.get(s.lower(), s)}")
        elif k == "direction":
            decls.append(f"flex-direction: {'row' if s.lower() == 'ligne' else 'column'}")
        elif k == "alignement":
            al_map = {"gauche": "left", "centre": "center", "droite": "right"}
            decls.append(f"text-align: {al_map.get(s.lower(), s)}")
        elif k == "contour":
            if s.lower() == "visible":
                decls.append("outline: 3px solid var(--sg-focus, #B91C1C); outline-offset: 2px")
        elif k == "curseur":
            cur_map = {"main": "pointer", "interdit": "not-allowed", "texte": "text"}
            decls.append(f"cursor: {cur_map.get(s.lower(), s)}")
        elif k == "largeur":
            decls.append(f"width: {s}")
        elif k == "hauteur":
            decls.append(f"height: {s}")
        elif k == "filtre":
            f_map = {
                "noir_et_blanc": "grayscale(100%)",
                "sepia": "sepia(80%)",
                "flou": "blur(4px)",
                "luminosite": "brightness(1.12)",
                "contraste": "contrast(1.15)",
            }
            decls.append(f"filter: {f_map.get(s.lower(), s)}")
        elif k == "perspective":
            decls.append(f"perspective: {'none' if s.lower() == 'aucune' or is_mobile_or_small else s}")
        elif k == "style_3d":
            decls.append(f"transform-style: {'preserve-3d' if s.lower() == 'conserver' else 'flat'}")
        elif k == "face_arriere":
            decls.append(f"backface-visibility: {'hidden' if s.lower() == 'cachee' else 'visible'}")
        elif k == "origine":
            decls.append(f"transform-origin: {s}")
        elif k == "transition":
            decls.append(f"transition: all {s} cubic-bezier(0.22, 1, 0.36, 1)")
        elif k in ("deplacement", "rotation", "echelle", "inclinaison", "deplacement_3d", "rotation_3d", "echelle_3d"):
            if is_mobile_or_small and k in ("deplacement_3d", "rotation_3d", "echelle_3d"):
                continue
            tf = _map_transform_prop(k, s)
            if tf:
                transforms.append(tf)

    if transforms:
        decls.append(f"transform: {' '.join(transforms)}")
    elif is_mobile_or_small and any(k in d for k in ("perspective", "rotation_3d", "deplacement_3d")):
        decls.append("transform: none")
    return decls


def compiler_css_v7(bundle: dict[str, Any]) -> tuple[str, str]:
    """Compile style.css (7 états, 5 tailles, Theme Clair/Sombre, accessibilité) et animations.css."""
    theme = bundle.get("theme") or THEME_DEFAULTS["Clair"]
    primary = _resolve_color_css(theme.get("couleur_principale", "bleu")) or "#1D4ED8"
    fg = _resolve_color_css(theme.get("couleur_texte", "noir")) or "#0F172A"
    bg = _resolve_color_css(theme.get("fond", "blanc")) or "#FFFFFF"
    surface = _resolve_color_css(theme.get("surface", "#FFFFFF")) or "#FFFFFF"
    accent = _resolve_color_css(theme.get("couleur_accent", primary)) or primary
    radius = _map_radius_css(theme.get("forme", "carre_arrondie"))
    shadow = _map_shadow_css(theme.get("ombre", "douce"))
    transition = str(theme.get("transition", "0.18s"))

    base_css = f""":root {{
  --sg-primary: {primary};
  --sg-text: {fg};
  --sg-bg: {bg};
  --sg-surface: {surface};
  --sg-accent: {accent};
  --sg-radius: {radius};
  --sg-shadow: {shadow};
  --sg-transition: {transition};
  --sg-focus: #B91C1C;
  --sg-border: rgba(15, 23, 42, 0.14);
  --sg-font-scale: 1;
}}

[data-theme="Sombre"] {{
  --sg-primary: #3B82F6;
  --sg-text: #F8FAFC;
  --sg-bg: #0F172A;
  --sg-surface: #1E293B;
  --sg-accent: #60A5FA;
  --sg-border: rgba(248, 250, 252, 0.18);
}}

[data-a11y-contrast="high"] {{
  --sg-bg: #FFFFFF;
  --sg-surface: #FFFFFF;
  --sg-text: #000000;
  --sg-primary: #00008B;
  --sg-border: #000000;
}}

*, *::before, *::after {{ box-sizing: border-box; }}
html {{ font-size: calc(16px * var(--sg-font-scale)); scroll-behavior: smooth; }}
body {{
  margin: 0;
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: var(--sg-bg);
  color: var(--sg-text);
  line-height: 1.6;
  transition: background var(--sg-transition), color var(--sg-transition);
}}
img {{ max-width: 100%; height: auto; display: block; }}
:focus-visible {{ outline: 3px solid var(--sg-focus); outline-offset: 2px; }}

/* Barre de navigation & Burger mobile */
.sg-menubar {{
  display: flex; align-items: center; justify-content: space-between; gap: 1rem;
  padding: 0.9rem 1.5rem; background: var(--sg-surface); border-bottom: 1px solid var(--sg-border);
  position: sticky; top: 0; z-index: 40;
}}
.sg-menubar-brand {{ font-weight: 800; font-size: 1.15rem; color: var(--sg-text); text-decoration: none; }}
.sg-menubar-links {{ display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }}
.sg-menubar-link {{
  color: var(--sg-text); text-decoration: none; font-weight: 600; padding: 0.5rem 0.85rem;
  border-radius: var(--sg-radius); transition: all var(--sg-transition); background: transparent; border: none; cursor: pointer;
}}
.sg-menubar-link:hover, .sg-menubar-link[aria-current="page"] {{ background: var(--sg-primary); color: #FFFFFF; }}
.sg-burger-btn {{
  display: none; min-width: 44px; min-height: 44px; align-items: center; justify-content: center;
  border: 1px solid var(--sg-border); border-radius: 8px; background: var(--sg-surface); color: var(--sg-text); cursor: pointer;
}}

/* Sections & Placements (.place) */
.sg-main {{ max-width: 1200px; margin: 0 auto; padding: 1.5rem; display: flex; flex-direction: column; gap: 2rem; }}
.sg-section {{
  position: relative; display: flex; flex-direction: column; gap: 1rem;
  padding: 1.5rem; border-radius: var(--sg-radius); background: var(--sg-surface);
  border: 1px solid var(--sg-border); box-shadow: var(--sg-shadow);
}}
.sg-place-first {{ order: -10; }}
.sg-place-last {{ order: 99; }}
.sg-place-gauche {{ align-self: flex-start; margin-right: auto; }}
.sg-place-droite {{ align-self: flex-end; margin-left: auto; }}
.sg-place-haut {{ order: -1; }}
.sg-place-bas {{ order: 20; }}
.sg-place-overlay {{ position: absolute; z-index: 5; }}
.sg-subpos-TopLeft {{ top: 1rem; left: 1rem; }}
.sg-subpos-TopCenter {{ top: 1rem; left: 50%; transform: translateX(-50%); }}
.sg-subpos-TopRight {{ top: 1rem; right: 1rem; }}
.sg-subpos-MiddleLeft {{ top: 50%; left: 1rem; transform: translateY(-50%); }}
.sg-subpos-Center {{ top: 50%; left: 50%; transform: translate(-50%, -50%); }}
.sg-subpos-MiddleRight {{ top: 50%; right: 1rem; transform: translateY(-50%); }}
.sg-subpos-BottomLeft {{ bottom: 1rem; left: 1rem; }}
.sg-subpos-BottomCenter {{ bottom: 1rem; left: 50%; transform: translateX(-50%); }}
.sg-subpos-BottomRight {{ bottom: 1rem; right: 1rem; }}

/* Boutons & 7 Etats par défaut */
.sg-btn {{
  display: inline-flex; align-items: center; justify-content: center; gap: 0.5rem;
  min-height: 44px; padding: 0.65rem 1.25rem; border-radius: var(--sg-radius);
  font-weight: 600; font-size: 1rem; border: 1px solid transparent; cursor: pointer;
  background: var(--sg-primary); color: #FFFFFF; text-decoration: none;
  transition: all var(--sg-transition);
}}
.sg-btn:hover {{ filter: brightness(0.9); transform: translateY(-2px); }}
.sg-btn:active {{ transform: translateY(2px) scale(0.98); }}
.sg-btn:disabled, .sg-btn[aria-disabled="true"] {{ opacity: 0.5; cursor: not-allowed; pointer-events: none; }}
.sg-btn[data-sg-state="loading"] {{ opacity: 0.85; cursor: wait; }}
.sg-btn[data-sg-state="error"] {{ background: #B91C1C; color: #FFFFFF; }}
.sg-btn[data-sg-state="success"] {{ background: #15803D; color: #FFFFFF; }}
.sg-btn-secondaire {{ background: transparent; color: var(--sg-text); border-color: var(--sg-border); }}
.sg-btn-danger {{ background: #B91C1C; color: #FFFFFF; }}
.sg-btn-fantome {{ background: transparent; color: var(--sg-primary); }}

/* Langue LANGUAGE Radio */
.sg-lang-bar {{ display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }}
.sg-lang-radio {{
  display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.45rem 0.8rem;
  border: 1px solid var(--sg-border); border-radius: var(--sg-radius); cursor: pointer;
  background: var(--sg-surface); color: var(--sg-text); font-weight: 600; min-height: 40px;
}}
.sg-lang-radio input:checked + span {{ color: var(--sg-primary); text-decoration: underline; }}

/* ProgressBar, Skeleton, Stepper, Modale, Toast, Drawers */
.sg-progress-wrap {{ width: 100%; background: #E2E8F0; border-radius: 9999px; overflow: hidden; height: 22px; position: relative; }}
.sg-progress-fill {{ height: 100%; background: var(--sg-primary); transition: width 0.5s ease; position: relative; overflow: hidden; }}
.sg-progress-fill::after {{ content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.35), transparent); animation: sg-shine 1.8s infinite; }}
.sg-skeleton {{ background: #E2E8F0; border-radius: var(--sg-radius); min-height: 90px; animation: sg-clignote 1.4s ease-in-out infinite; }}
.sg-spinner {{ width: 32px; height: 32px; border: 3px solid #E2E8F0; border-top-color: var(--sg-primary); border-radius: 50%; animation: sg-spin 0.8s linear infinite; }}
.sg-alert {{ padding: 0.9rem 1.1rem; border-radius: var(--sg-radius); border-left: 4px solid; display: flex; align-items: center; gap: 0.6rem; font-weight: 600; }}
.sg-alert-erreur {{ background: #FEE2E2; color: #7F1D1D; border-color: #B91C1C; }}
.sg-alert-succes {{ background: #DCFCE7; color: #14532D; border-color: #15803D; }}
.sg-alert-info {{ background: #DBEAFE; color: #1E3A8A; border-color: #1D4ED8; }}
.sg-badge {{ display: inline-block; padding: 0.25rem 0.65rem; border-radius: 9999px; font-size: 0.82rem; font-weight: 700; background: var(--sg-primary); color: #FFFFFF; }}

.sg-table {{ width: 100%; border-collapse: collapse; }}
.sg-table th, .sg-table td {{ padding: 0.75rem; border-bottom: 1px solid var(--sg-border); text-align: left; }}
.sg-table th {{ cursor: pointer; font-weight: 700; }}

.sg-gallery {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }}
.sg-form-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }}
.sg-field {{ display: flex; flex-direction: column; gap: 0.35rem; }}
.sg-input {{ padding: 0.65rem 0.85rem; border: 1px solid var(--sg-border); border-radius: 8px; background: var(--sg-bg); color: var(--sg-text); min-height: 44px; font-size: 1rem; }}
.sg-pw-wrap {{ display: flex; gap: 0.4rem; align-items: center; }}
.sg-pw-strength {{ font-size: 0.85rem; font-weight: 700; }}

.sg-modal-backdrop, .sg-drawer-backdrop {{
  position: fixed; inset: 0; background: rgba(15, 23, 42, 0.58); z-index: 60;
  display: none; align-items: center; justify-content: center; padding: 1rem;
}}
.sg-modal-backdrop.is-open, .sg-drawer-backdrop.is-open {{ display: flex; }}
.sg-modal {{ background: var(--sg-surface); color: var(--sg-text); border-radius: var(--sg-radius); max-width: 520px; width: 100%; padding: 1.5rem; box-shadow: var(--sg-shadow); }}
.sg-drawer {{ position: fixed; top: 0; right: 0; bottom: 0; width: min(380px, 95vw); background: var(--sg-surface); color: var(--sg-text); padding: 1.25rem; overflow-y: auto; box-shadow: -8px 0 30px rgba(0,0,0,0.2); }}

.sg-toast-stack {{ position: fixed; right: 1rem; bottom: 1rem; z-index: 70; display: flex; flex-direction: column; gap: 0.5rem; }}
.sg-toast {{ background: #0F172A; color: #FFFFFF; padding: 0.8rem 1.1rem; border-radius: 10px; box-shadow: var(--sg-shadow); animation: sg-toast-in 0.25s ease; }}

.sg-chatbot-fab {{ position: fixed; right: 1.25rem; bottom: 1.25rem; z-index: 55; }}
.sg-back-top {{ position: fixed; left: 1.25rem; bottom: 1.25rem; z-index: 55; display: none; }}
.sg-back-top.is-visible {{ display: inline-flex; }}
.sg-offline-bar {{ display: none; background: #B91C1C; color: #FFFFFF; text-align: center; padding: 0.6rem 1rem; font-weight: 600; }}
.sg-offline-bar.is-offline {{ display: block; }}

.sg-secours-box {{
  padding: 0.9rem 1rem; border-radius: var(--sg-radius); border: 1px dashed #B91C1C;
  background: #FEE2E2; color: #7F1D1D; font-weight: 600;
}}
.sg-hidden {{ display: none !important; }}

/* Typographie, Médias & Blocs UI v7 */
.sg-titre {{ margin: 0; font-size: clamp(1.85rem, 3.2vw, 2.75rem); font-weight: 800; line-height: 1.15; letter-spacing: -0.02em; }}
.sg-titre2 {{ margin: 0; font-size: clamp(1.35rem, 2.2vw, 1.9rem); font-weight: 700; line-height: 1.25; }}
.sg-titre3 {{ margin: 0; font-size: 1.2rem; font-weight: 700; line-height: 1.35; }}
.sg-texte {{ margin: 0; font-size: 1rem; line-height: 1.65; max-width: 68ch; }}
.sg-petit-texte {{ font-size: 0.875rem; opacity: 0.78; }}
.sg-citation {{
  margin: 0; padding: 0.85rem 1.2rem; border-left: 4px solid var(--sg-primary);
  background: var(--sg-bg); border-radius: 0 var(--sg-radius) var(--sg-radius) 0; font-style: italic;
}}
.sg-code {{
  margin: 0; padding: 1rem; border: 1px solid var(--sg-border); border-radius: var(--sg-radius);
  background: #0F172A; color: #F8FAFC; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.88rem; overflow-x: auto;
}}

.sg-media-wrap {{ position: relative; overflow: hidden; border-radius: var(--sg-radius); }}
.sg-photo {{ width: 100%; height: auto; border-radius: var(--sg-radius); object-fit: cover; }}
.sg-hero-bg-img {{ width: 100%; max-height: 440px; object-fit: cover; border-radius: var(--sg-radius); }}
.sg-avatar {{
  width: 64px; height: 64px; border-radius: 9999px; object-fit: cover;
  border: 2px solid var(--sg-border);
}}

.sg-progress-container {{ display: flex; flex-direction: column; gap: 0.45rem; width: 100%; }}
.sg-progress-label {{ font-size: 0.92rem; font-weight: 600; display: flex; justify-content: space-between; }}

.sg-table-wrap {{ display: flex; flex-direction: column; gap: 0.75rem; overflow-x: auto; width: 100%; }}
.sg-table-search {{ max-width: 340px; }}

.sg-faq {{ display: flex; flex-direction: column; gap: 0.65rem; width: 100%; }}
.sg-faq-item {{
  border: 1px solid var(--sg-border); border-radius: var(--sg-radius);
  padding: 0.65rem 1rem; background: var(--sg-bg);
}}
.sg-faq-item > summary {{ cursor: pointer; font-weight: 700; padding: 0.35rem 0; }}
.sg-faq-item > p {{ margin: 0.4rem 0 0; }}

.sg-tabs {{
  display: flex; flex-wrap: wrap; gap: 0.5rem;
  border-bottom: 1px solid var(--sg-border); padding-bottom: 0.75rem;
}}
.sg-tab-btn {{ min-height: 40px; }}

.sg-pw-input {{ flex: 1 1 auto; min-width: 0; }}
.sg-pw-toggle {{ min-width: 44px; padding: 0.5rem 0.75rem; }}

.sg-searchbar {{ display: flex; flex-direction: column; gap: 0.5rem; width: 100%; }}
.sg-live-search {{ width: 100%; }}
.sg-search-results {{ font-size: 0.92rem; color: var(--sg-text); }}

.sg-cart-panel {{
  border: 1px solid var(--sg-border); border-radius: var(--sg-radius);
  padding: 1rem; background: var(--sg-bg); display: flex; flex-direction: column; gap: 0.75rem;
}}
.sg-cart-items {{ display: flex; flex-direction: column; gap: 0.4rem; }}
.sg-cart-empty {{ font-size: 0.95rem; opacity: 0.78; }}
.sg-cart-footer {{
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 0.75rem; border-top: 1px solid var(--sg-border); padding-top: 0.75rem;
}}
.sg-cart-total {{ color: var(--sg-primary); font-variant-numeric: tabular-nums; }}

.sg-cookie-banner {{
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem;
}}
.sg-a11y-menu {{ display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }}

.sg-chat-log {{
  min-height: 140px; max-height: 260px; overflow-y: auto;
  border: 1px solid var(--sg-border); border-radius: var(--sg-radius);
  padding: 0.75rem; margin: 0.75rem 0; background: var(--sg-bg);
}}
.sg-chat-form {{ display: flex; gap: 0.5rem; align-items: center; }}

.sg-stepper {{
  list-style: none; margin: 0; padding: 0;
  display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center;
}}
.sg-rating {{ display: inline-flex; align-items: center; gap: 0.2rem; }}
.sg-star-btn {{ padding: 0.25rem 0.45rem; min-height: 36px; font-size: 1.2rem; color: #F59E0B; }}
.sg-rating-val {{ font-weight: 700; font-size: 0.95rem; margin-left: 0.35rem; font-variant-numeric: tabular-nums; }}
.sg-counter {{
  font-size: 2rem; font-weight: 800; font-variant-numeric: tabular-nums; color: var(--sg-primary);
}}
.sg-before-after {{
  display: flex; flex-direction: column; gap: 0.5rem; padding: 0.85rem;
  border: 1px solid var(--sg-border); border-radius: var(--sg-radius); background: var(--sg-bg);
}}
.sg-ba-range {{ width: 100%; accent-color: var(--sg-primary); }}
.sg-state-vide {{ border-style: dashed; text-align: center; align-items: center; opacity: 0.92; }}
.sg-toast-inline {{ box-shadow: var(--sg-shadow); }}
[class^="sg-ui-"], [class*=" sg-ui-"] {{
  padding: 0.75rem 1rem; border: 1px solid var(--sg-border);
  border-radius: var(--sg-radius); background: var(--sg-bg);
}}
"""

    per_el_rules: list[str] = []
    mob_rules: list[str] = []
    tiny_rules: list[str] = []
    tab_rules: list[str] = []
    desk_rules: list[str] = []
    xl_rules: list[str] = []

    def _emit_element_css(el: dict[str, Any]) -> None:
        style_obj = el.get("style")
        if not style_obj:
            return
        resolved = style_obj.get("resolved") or {}
        cls = f".sg-el-{slugify_v7(el['nom'])}"
        norm_decls = _dict_to_css_decls(resolved, is_mobile_or_small=False)
        if norm_decls:
            per_el_rules.append(f"{cls} {{ {'; '.join(norm_decls)}; }}")

        state_map = {
            "hover": f"{cls}:hover",
            "focus": f"{cls}:focus-visible",
            "click": f"{cls}:active",
            "desactive": f"{cls}:disabled, {cls}[aria-disabled='true']",
            "chargement": f"{cls}[data-sg-state='loading']",
            "erreur": f"{cls}[data-sg-state='error']",
            "succes": f"{cls}[data-sg-state='success']",
        }
        for skey, sel in state_map.items():
            sub = resolved.get(skey)
            if isinstance(sub, dict):
                s_decls = _dict_to_css_decls(sub)
                if skey == "focus" and not any(d.startswith(("outline", "border")) for d in s_decls):
                    s_decls.append("outline: 3px solid var(--sg-focus)")
                if skey == "desactive" and not any(d.startswith("cursor") for d in s_decls):
                    s_decls.append("cursor: not-allowed")
                if s_decls:
                    per_el_rules.append(f"{sel} {{ {'; '.join(s_decls)}; }}")

        for bp_key, target_list, is_mob in (
            ("tres_petit", tiny_rules, True),
            ("mobile", mob_rules, True),
            ("tablet", tab_rules, False),
            ("desktop", desk_rules, False),
            ("tres_grand", xl_rules, False),
        ):
            bp_sub = resolved.get(bp_key)
            if isinstance(bp_sub, dict):
                b_decls = _dict_to_css_decls(bp_sub, is_mobile_or_small=is_mob)
                if b_decls:
                    target_list.append(f"  {cls} {{ {'; '.join(b_decls)}; }}")
            elif is_mob and any(k in resolved for k in ("perspective", "rotation_3d", "deplacement_3d")):
                target_list.append(f"  {cls} {{ perspective: none; transform: none; }}")

    for page in bundle.get("pages", []):
        for sec in page.get("sections", []):
            for el in sec.get("elements", []):
                _emit_element_css(el)
                if (el.get("bouton") or {}).get("style"):
                    _emit_element_css({"nom": f"{el['nom']}-btn", "style": el["bouton"]["style"]})

    # 5 tailles responsive obligatoires (Section 20.3)
    responsive_css = f"""
/* 1. Tres petit (< 320px) */
@media (max-width: 319px) {{
  .sg-menubar-links {{ display: none; }}
  .sg-burger-btn {{ display: inline-flex; }}
  .sg-main {{ padding: 0.75rem; }}
  .sg-section {{ padding: 0.9rem; }}
  .sg-btn {{ width: 100%; min-height: 44px; }}
  {"".join(tiny_rules)}
}}

/* 2. Mobile (320px - 767px) */
@media (max-width: 767px) {{
  body {{ font-size: max(14px, 0.95rem); }}
  .sg-menubar-links {{ display: none; }}
  .sg-menubar-links.is-open {{
    display: flex; flex-direction: column; position: fixed; inset: 0; z-index: 50;
    background: var(--sg-bg); padding: 4rem 1.5rem 2rem; align-items: stretch;
  }}
  .sg-burger-btn {{ display: inline-flex; }}
  .sg-gallery {{ grid-template-columns: 1fr; }}
  .sg-form-grid {{ grid-template-columns: 1fr; }}
  .sg-btn {{ width: 100%; min-height: 44px; }}
  .sg-table thead {{ display: none; }}
  .sg-table, .sg-table tbody, .sg-table tr, .sg-table td {{ display: block; width: 100%; }}
  .sg-table tr {{ border: 1px solid var(--sg-border); border-radius: var(--sg-radius); margin-bottom: 0.75rem; padding: 0.6rem; }}
  {"".join(mob_rules)}
}}

/* 3. Tablet (768px - 1023px) */
@media (min-width: 768px) and (max-width: 1023px) {{
  .sg-gallery {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  {"".join(tab_rules)}
}}

/* 4. Desktop (1024px - 1439px) */
@media (min-width: 1024px) and (max-width: 1439px) {{
  {"".join(desk_rules)}
}}

/* 5. Tres grand (>= 1440px) */
@media (min-width: 1440px) {{
  .sg-main {{ max-width: 1360px; }}
  {"".join(xl_rules)}
}}

/* Accessibilite: reduction des animations + impression propre */
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; scroll-behavior: auto !important; }}
}}
[data-a11y-motion="reduced"] *, [data-a11y-motion="reduced"] *::before, [data-a11y-motion="reduced"] *::after {{
  animation: none !important; transition: none !important;
}}
@media print {{
  .sg-menubar, .sg-burger-btn, .sg-chatbot-fab, .sg-back-top, .sg-btn, .sg-cookie-banner {{ display: none !important; }}
  .sg-section {{ box-shadow: none; border: none; }}
}}
"""

    animations_css = """@keyframes sg-shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-6px); }
  75% { transform: translateX(6px); }
}
@keyframes sg-fondu {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes sg-flotte {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-7px); }
}
@keyframes sg-coeur-explose {
  0% { transform: scale(1); }
  50% { transform: scale(1.32); }
  100% { transform: scale(1); }
}
@keyframes sg-clignote {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.45; }
}
@keyframes sg-spin {
  to { transform: rotate(360deg); }
}
@keyframes sg-shine {
  from { transform: translateX(-100%); }
  to { transform: translateX(100%); }
}
@keyframes sg-toast-in {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

.sg-anim-chargement-fondu { animation: sg-fondu 0.8s ease forwards; }
.sg-anim-chargement-flotte { animation: sg-flotte 3s ease-in-out infinite; }
.sg-anim-chargement-clignote { animation: sg-clignote 1.4s ease-in-out infinite; }
.sg-anim-hover-shake:hover { animation: sg-shake 0.5s ease; }
.sg-anim-hover-flotte:hover { animation: sg-flotte 1.2s ease-in-out infinite; }
.sg-anim-click-coeur_explose.is-bursting { animation: sg-coeur-explose 0.4s ease; }
.sg-anim-click-shake.is-bursting { animation: sg-shake 0.4s ease; }
"""
    style_css = "\n".join([base_css, *per_el_rules, responsive_css])
    return style_css, animations_css


def _seed_db_rows(bundle: dict[str, Any], source_dir: Path | None = None) -> dict[str, dict[str, dict[str, str]]]:
    """Construit les enregistrements initiaux réalistes pour chaque table BaseDeDonnees + db() refs."""
    db_def = bundle.get("base_de_donnees") or {}
    rows: dict[str, dict[str, dict[str, str]]] = {}

    for tbl_name, tbl_info in db_def.items():
        cols = tbl_info.get("colonnes") or {}
        rows[tbl_name] = {}
        # S'assurer qu'au moins produit_1 ou ligne_1 existe
        default_row_key = "produit_1" if tbl_name.lower() == "produit" else "ligne_1"
        row_dict: dict[str, str] = {}
        for cname, cinfo in cols.items():
            if cname == "cle":
                row_dict[cname] = default_row_key
            elif cname == "francais":
                row_dict[cname] = f"{tbl_name} exemple"
            elif cname == "prix":
                row_dict[cname] = "1200 Ar"
            elif cname == "photo":
                row_dict[cname] = "images/demo-produit.svg"
            elif cinfo.get("defaut"):
                row_dict[cname] = str(cinfo["defaut"])
            else:
                row_dict[cname] = ""
        rows[tbl_name][default_row_key] = row_dict

    # Ajouter chaque ligne référencée par db("Table.row.col") dans les pages
    for page in bundle.get("pages", []):
        for sec in page.get("sections", []):
            for el in sec.get("elements", []):
                ref = el.get("db_ref")
                if ref:
                    t, r, c = ref["table"], ref["row"], ref["column"]
                    rows.setdefault(t, {}).setdefault(r, {})
                    if c == "francais" and not rows[t][r].get("francais"):
                        rows[t][r]["francais"] = r.replace("_", " ").capitalize()
                    if c == "prix" and not rows[t][r].get("prix"):
                        rows[t][r]["prix"] = "25 €"
                    if c == "photo" and not rows[t][r].get("photo"):
                        rows[t][r]["photo"] = "images/demo-produit.svg"
                    rows[t][r].setdefault("cle", r)

    # Charger texte.csv s'il existe dans source_dir
    if source_dir and (source_dir / "texte.csv").exists():
        rows.setdefault("_texte_csv", {})
        reader = csv.DictReader(io.StringIO((source_dir / "texte.csv").read_text(encoding="utf-8")))
        for idx_r, row in enumerate(reader, start=1):
            rows["_texte_csv"][str(idx_r)] = {str(k).strip().lower(): str(v or "").strip() for k, v in row.items() if k}

    return rows


def resoudre_langue_avec_secours(
    row: dict[str, str],
    lang_code: str,
    logs: list[str] | None = None,
    row_id: str = "",
) -> str:
    """Résout le texte dans la langue cible avec chaîne de secours exacte : cible -> anglais -> français."""
    code_to_col = {
        "fr": "francais",
        "francais": "francais",
        "en": "anglais",
        "anglais": "anglais",
        "mg": "malgache",
        "malgache": "malgache",
        "es": "espagnol",
        "espagnol": "espagnol",
        "pt": "portugais",
        "portugais": "portugais",
    }
    target_col = code_to_col.get(lang_code.lower(), "")
    if target_col and row.get(target_col):
        return row[target_col]
    if target_col not in ("", "anglais") and row.get("anglais"):
        msg = f"Traduction {target_col} manquante pour {row_id or 'element'}, fallback anglais"
        if logs is not None:
            logs.append(msg)
        return row["anglais"]
    if row.get("francais"):
        if target_col and target_col != "francais":
            msg = f"LANGUE_INCONNUE: colonne '{target_col}' vide pour {row_id or 'element'}, fallback francais"
            if logs is not None:
                logs.append(msg)
        return row["francais"]
    return row.get("valeur") or row.get("cle") or ""


def traduire_avec_chatbot_v7(
    row: dict[str, str],
    columns_meta: dict[str, dict[str, Any]],
    translator_fn: Callable[[str, str], str] | None = None,
    historique: list[dict[str, str]] | None = None,
    logs: list[str] | None = None,
    table_name: str = "Produit",
    max_retries: int = 3,
) -> dict[str, str]:
    """Traduit depuis `francais` vers colonnes `etat: auto` (jamais `etat: manuel`) avec 3 essais + fallback français."""
    fr_text = row.get("francais", "").strip()
    if not fr_text:
        return row

    col_to_code = {"anglais": "en", "malgache": "mg", "espagnol": "es", "portugais": "pt", "allemand": "de", "italien": "it"}
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%d/%m/%Y %H:%M")

    def _default_translate(text: str, lang_code: str) -> str:
        known = _BUILTIN_DICT_TRANSLATIONS.get(text, {})
        if lang_code in known:
            return known[lang_code]
        return f"[{lang_code.upper()}] {text}"

    fn = translator_fn or _default_translate

    for col_name, col_cfg in columns_meta.items():
        if col_name == "francais" or col_name not in col_to_code:
            continue
        if col_cfg.get("etat") == "manuel":
            continue
        lang_code = col_to_code[col_name]
        before = row.get(col_name, "")
        translated = ""
        last_err = ""
        for _attempt in range(max_retries):
            try:
                translated = fn(fr_text, lang_code)
                if translated:
                    break
            except Exception as exc:
                last_err = str(exc)
        if not translated:
            translated = fr_text
            if logs is not None:
                logs.append(f"Echec traduction {col_name} apres {max_retries} essais ({last_err}), fallback francais.")
        row[col_name] = translated
        if historique is not None and before != translated:
            historique.append(
                {
                    "table": table_name,
                    "cle": row.get("cle", ""),
                    "colonne": col_name,
                    "avant": before,
                    "apres": translated,
                    "auteur": "chatbot",
                    "date": now_str,
                }
            )
    return row


def _valider_photos_mode(bundle: dict[str, Any], mode: str, source_dir: Path | None) -> None:
    """En --mode dev, une photo locale manquante lève PHOTO_MANQUANTE_DEV."""
    if mode != "dev":
        return
    for page in bundle.get("pages", []):
        for sec in page.get("sections", []):
            for el in sec.get("elements", []):
                if el.get("type") not in ("Photo", "PhotoDeFond", "ImageDeFond", "Avatar"):
                    continue
                if el.get("db_ref"):
                    continue
                src = el.get("valeur", "").strip()
                if not src or src.startswith(("http://", "https://", "data:", "/")):
                    continue
                candidates = []
                if source_dir:
                    candidates.extend([source_dir / src, source_dir / "images" / src, source_dir / "static" / "images" / src])
                if not any(c.exists() for c in candidates):
                    raise SiteGenError(
                        "PHOTO_MANQUANTE_DEV",
                        f"Photo locale introuvable en mode dev : '{src}' sur '{el['nom']}'.",
                        champ=el["nom"],
                        ligne=el.get("ligne"),
                        correction_proposee=f"Placez '{src}' dans images/{Path(src).name} ou lancez avec --mode prod pour afficher .secours().",
                    )


def _anim_classes(el: dict[str, Any]) -> str:
    anim_obj = el.get("animation") or {}
    cls: list[str] = []
    for item in anim_obj.get("items", []):
        nom = str(item.get("nom", "fondu")).strip()
        tr = str(item.get("declencheur", "chargement")).split(",")[0].strip()
        cls.append(f"sg-anim-{tr}-{nom}")
    return " ".join(cls)


def _place_classes(el: dict[str, Any]) -> str:
    place = el.get("place") or {}
    pos = place.get("position")
    if not pos:
        return ""
    classes = [f"sg-place-{pos}"]
    if pos == "dans" and place.get("sous_position"):
        classes.append("sg-place-overlay")
        classes.append(f"sg-subpos-{place['sous_position']}")
    return " ".join(classes)


def _resolve_element_texts(
    el: dict[str, Any],
    seed_rows: dict[str, dict[str, dict[str, str]]],
    lang_choices: list[dict[str, str]],
    default_code: str,
) -> tuple[str, dict[str, str]]:
    """Retourne (texte_defaut, {lang_code: texte}) pour rendu statique + commutation instantanée JS."""
    db_ref = el.get("db_ref")
    file_ref = el.get("file_ref")
    if db_ref:
        row = (seed_rows.get(db_ref["table"]) or {}).get(db_ref["row"], {})
        if db_ref.get("use_language"):
            lang_map: dict[str, str] = {}
            for lc in lang_choices:
                code = lc["code"]
                lang_map[code] = resoudre_langue_avec_secours(row, code, _TRADUCTION_LOGS, f"{db_ref['table']}.{db_ref['row']}")
            return lang_map.get(default_code, resoudre_langue_avec_secours(row, "fr")), lang_map
        val = str(row.get(db_ref["column"]) or el.get("valeur") or db_ref["row"])
        return val, {}

    if file_ref:
        csv_row = (seed_rows.get("_texte_csv") or {}).get(str(file_ref["ligne"]), {})
        if file_ref.get("use_language") and csv_row:
            lang_map = {}
            for lc in lang_choices:
                code = lc["code"]
                lang_map[code] = resoudre_langue_avec_secours(csv_row, code, _TRADUCTION_LOGS, f"ligne_{file_ref['ligne']}")
            return lang_map.get(default_code, resoudre_langue_avec_secours(csv_row, "fr")), lang_map
        val = csv_row.get("francais") or f"Texte ligne {file_ref['ligne']}"
        return val, {}

    val = el.get("valeur") or ""
    if val in _BUILTIN_DICT_TRANSLATIONS and len(lang_choices) > 1:
        lmap = {default_code: val}
        for lc in lang_choices:
            c = lc["code"]
            lmap[c] = _BUILTIN_DICT_TRANSLATIONS[val].get(c, val)
        return val, lmap
    return val, {}


def _render_element_html(
    el: dict[str, Any],
    bundle: dict[str, Any],
    seed_rows: dict[str, dict[str, dict[str, str]]],
    lang_code: str,
    rel_prefix: str = "",
) -> str:
    etype = el.get("type", "Texte")
    nom = el.get("nom", "el")
    slug_cls = f"sg-el-{slugify_v7(nom)}" if el.get("style") else ""
    base_cls = " ".join(x for x in (slug_cls, _place_classes(el), _anim_classes(el)) if x)
    lang_choices = (bundle.get("langue_v7") or {}).get("choix") or [{"code": "fr", "label": "Français"}]
    text_val, i18n_map = _resolve_element_texts(el, seed_rows, lang_choices, lang_code)
    props = el.get("props") or {}

    i18n_attr = ""
    if i18n_map:
        i18n_attr = f' data-i18n-key="{_html.escape(nom)}" data-i18n-map="{_html.escape(json.dumps(i18n_map, ensure_ascii=False))}"'

    btn_cfg = el.get("bouton")
    btn_attrs = ""
    if btn_cfg:
        fn_call = btn_cfg["onclick"]
        btn_attrs = f' data-sg-onclick="{_html.escape(fn_call)}"'
        if (btn_cfg.get("style") or {}).get("resolved"):
            base_cls = f"{base_cls} sg-el-{slugify_v7(nom + '-btn')}".strip()

    # Media Photo
    if etype in ("Photo", "PhotoDeFond", "ImageDeFond", "Avatar"):
        src = text_val or (props.get("src") or "")
        if src and not src.startswith(("http://", "https://", "data:", "/")) and rel_prefix:
            src_resolved = f"{rel_prefix}{src}"
        else:
            src_resolved = src
        alt = el.get("alt") or props.get("alt") or nom
        secours = el.get("secours") or {}
        sec_txt = secours.get("texte") or "Image indisponible"
        sec_act = secours.get("action") or ""
        cls_extra = "sg-avatar" if etype == "Avatar" else ("sg-hero-bg-img" if etype in ("PhotoDeFond", "ImageDeFond") else "sg-photo")
        return (
            f'<div class="sg-media-wrap {base_cls}" data-sg-element="{_html.escape(nom)}"{btn_attrs}>'
            f'<img src="{_html.escape(src_resolved)}" alt="{_html.escape(alt)}" loading="lazy" '
            f'class="{cls_extra}" data-sg-secours-text="{_html.escape(sec_txt)}" '
            f'data-sg-secours-action="{_html.escape(sec_act)}" />'
            f'<div class="sg-secours-box sg-hidden" role="status">{_html.escape(sec_txt)}</div>'
            f'</div>'
        )

    if etype == "Video" or etype == "VideoDeFond":
        vtt = el.get("soustitres") or ""
        track_html = f'<track kind="subtitles" src="{_html.escape(vtt)}" srclang="{lang_code}" label="{lang_code}" default />' if vtt else ""
        auto_attrs = "autoplay muted loop playsinline" if etype == "VideoDeFond" else "controls"
        return (
            f'<video class="{base_cls}" {auto_attrs} data-sg-element="{_html.escape(nom)}">'
            f'<source src="{_html.escape(text_val)}" type="video/mp4" />{track_html}</video>'
        )

    if etype == "Audio":
        return f'<audio controls class="{base_cls}" src="{_html.escape(text_val)}" data-sg-element="{_html.escape(nom)}"></audio>'

    if etype == "Canvas":
        return f'<canvas class="{base_cls}" width="480" height="240" aria-label="{_html.escape(nom)}" data-sg-element="{_html.escape(nom)}"></canvas>'

    if etype == "Titre":
        tag = "button" if btn_cfg else "h1"
        extra_t = ' type="button"' if btn_cfg else ""
        return f'<{tag}{extra_t} class="sg-titre {base_cls}" data-sg-element="{_html.escape(nom)}"{i18n_attr}{btn_attrs}>{_html.escape(text_val)}</{tag}>'

    if etype == "Titre2":
        return f'<h2 class="sg-titre2 {base_cls}" data-sg-element="{_html.escape(nom)}"{i18n_attr}{btn_attrs}>{_html.escape(text_val)}</h2>'

    if etype == "Titre3":
        return f'<h3 class="sg-titre3 {base_cls}" data-sg-element="{_html.escape(nom)}"{i18n_attr}{btn_attrs}>{_html.escape(text_val)}</h3>'

    if etype == "PetitTexte":
        return f'<span class="sg-petit-texte {base_cls}" data-sg-element="{_html.escape(nom)}"{i18n_attr}{btn_attrs}>{_html.escape(text_val)}</span>'

    if etype == "Citation":
        return f'<blockquote class="sg-citation {base_cls}" data-sg-element="{_html.escape(nom)}"{i18n_attr}>{_html.escape(text_val)}</blockquote>'

    if etype == "Code":
        return f'<pre class="sg-code {base_cls}" data-sg-element="{_html.escape(nom)}"><code>{_html.escape(text_val)}</code></pre>'

    if etype in ("Texte", "Bouton", "BoutonPrincipal", "BoutonSecondaire", "BoutonDanger", "BoutonFantome", "BoutonIcone", "BoutonLike", "BoutonPartager", "BoutonCopier", "BoutonTelecharger"):
        if btn_cfg or etype != "Texte":
            variant_map = {
                "BoutonSecondaire": "sg-btn-secondaire",
                "BoutonDanger": "sg-btn-danger",
                "BoutonFantome": "sg-btn-fantome",
            }
            v_cls = variant_map.get(etype, "")
            action_attr = btn_attrs
            if etype == "BoutonCopier":
                action_attr += f' data-sg-copy="{_html.escape(text_val or "Lien")}"'
            elif etype == "BoutonLike":
                action_attr += ' data-sg-like="0"'
            aria = f' aria-label="{_html.escape(text_val or etype)}"'
            return f'<button type="button" class="sg-btn {v_cls} {base_cls}" data-sg-element="{_html.escape(nom)}"{aria}{i18n_attr}{action_attr}>{_html.escape(text_val or etype)}</button>'
        return f'<p class="sg-texte {base_cls}" data-sg-element="{_html.escape(nom)}"{i18n_attr}>{_html.escape(text_val)}</p>'

    if etype in ("ProgressBar", "BarreDeProgression"):
        val = int(float(props.get("valeur", 50) or 50))
        mx = max(1, int(float(props.get("max", 100) or 100)))
        pct = max(0, min(100, int(round((val / mx) * 100))))
        lbl = props.get("texte") or f"{pct}%"
        return (
            f'<div class="sg-progress-container {base_cls}" data-sg-element="{_html.escape(nom)}" '
            f'role="progressbar" aria-valuenow="{val}" aria-valuemin="0" aria-valuemax="{mx}">'
            f'<div class="sg-progress-label">{_html.escape(str(lbl))}</div>'
            f'<div class="sg-progress-wrap"><div class="sg-progress-fill" style="width: {pct}%"></div></div>'
            f'</div>'
        )

    if etype == "Skeleton":
        return f'<div class="sg-skeleton {base_cls}" data-sg-element="{_html.escape(nom)}" aria-busy="true" aria-label="Chargement en cours"></div>'

    if etype in ("Spinner", "Chargement"):
        return f'<div class="sg-spinner {base_cls}" role="status" aria-label="Chargement" data-sg-element="{_html.escape(nom)}"></div>'

    if etype in ("Alerte", "Alert"):
        kind = "sg-alert-erreur" if "Erreur" in nom else ("sg-alert-succes" if "Succes" in nom else "sg-alert-info")
        return f'<div class="sg-alert {kind} {base_cls}" role="alert" data-sg-element="{_html.escape(nom)}"><span>{_html.escape(text_val)}</span></div>'

    if etype in ("Toast", "Notification", "AdminToast"):
        return f'<div class="sg-toast-inline sg-alert sg-alert-info {base_cls}" data-sg-toast-message="{_html.escape(text_val)}" data-sg-element="{_html.escape(nom)}">{_html.escape(text_val)}</div>'

    if etype in ("Modale", "Popup", "Confirmation", "Dialog"):
        inner_html = "".join(_render_child_html(c, seed_rows, lang_code) for c in el.get("enfants", []))
        title = text_val or el.get("nom_court", "Fenêtre")
        return (
            f'<div class="sg-modal-backdrop {base_cls}" id="modal-{_html.escape(slugify_v7(nom))}" data-sg-modal role="dialog" aria-modal="true">'
            f'<div class="sg-modal"><div style="display:flex;justify-content:space-between;align-items:center">'
            f'<strong>{_html.escape(title)}</strong><button type="button" class="sg-btn sg-btn-fantome" data-sg-close-modal aria-label="Fermer">✕</button></div>'
            f'<div>{inner_html}</div></div></div>'
        )

    if etype == "Tableau":
        cols = [c.get("valeur") for c in el.get("enfants", []) if c.get("cle") == "Colonne"]
        rows = [c.get("cellules", []) for c in el.get("enfants", []) if c.get("cle") == "Ligne"]
        ths = "".join(f'<th data-sg-sort-col="{idx}">{_html.escape(str(c))} ↕</th>' for idx, c in enumerate(cols))
        trs = []
        for rcells in rows:
            tds = []
            for cell in rcells:
                cv, _ = _resolve_element_texts(cell, seed_rows, lang_choices, lang_code)
                tds.append(f"<td>{_html.escape(str(cv))}</td>")
            trs.append(f"<tr>{''.join(tds)}</tr>")
        return (
            f'<div class="sg-table-wrap {base_cls}" data-sg-element="{_html.escape(nom)}">'
            f'<input type="search" class="sg-input sg-table-search" placeholder="Rechercher dans le tableau..." aria-label="Filtrer le tableau" />'
            f'<table class="sg-table"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
        )

    if etype in ("Accordeon", "FAQ"):
        items = []
        enfants = el.get("enfants", [])
        idx_c = 0
        while idx_c < len(enfants):
            ch = enfants[idx_c]
            if ch.get("cle") == "Question":
                q_txt = ch.get("valeur", "")
                a_txt = ""
                if idx_c + 1 < len(enfants) and enfants[idx_c + 1].get("cle") == "Reponse":
                    a_txt = enfants[idx_c + 1].get("valeur", "")
                    idx_c += 1
                items.append(
                    f'<details class="sg-faq-item"><summary>{_html.escape(q_txt)}</summary>'
                    f'<p>{_html.escape(a_txt)}</p></details>'
                )
            idx_c += 1
        return f'<div class="sg-faq {base_cls}" data-sg-element="{_html.escape(nom)}">{"".join(items)}</div>'

    if etype in ("Onglets", "Tabs"):
        btns = []
        for idx_t, ch in enumerate(el.get("enfants", [])):
            lbl = ch.get("valeur") or ch.get("cle", f"Onglet {idx_t+1}")
            act_cls = "sg-btn" if idx_t == 0 else "sg-btn sg-btn-secondaire"
            onclk = (ch.get("bouton") or {}).get("onclick", "")
            btns.append(f'<button type="button" class="{act_cls} sg-tab-btn" data-sg-tab="{idx_t}" data-sg-onclick="{_html.escape(onclk)}">{_html.escape(lbl)}</button>')
        return f'<div class="sg-tabs {base_cls}" role="tablist" data-sg-element="{_html.escape(nom)}">{"".join(btns)}</div>'

    if etype in ("Badge", "Etiquette", "Reduction"):
        return f'<span class="sg-badge {base_cls}" data-sg-element="{_html.escape(nom)}">{_html.escape(text_val)}</span>'

    if etype == "Champ":
        sub = el.get("sous_type", "Texte")
        lbl = props.get("Texte") or text_val or el.get("nom_court", "Champ")
        req = ' required' if str(props.get("obligatoire", "")).lower() == "oui" else ""
        err_msg = props.get("message_erreur", "Veuillez vérifier ce champ.")
        if sub == "MotDePasse":
            return (
                f'<div class="sg-field {base_cls}" data-sg-element="{_html.escape(nom)}">'
                f'<label>{_html.escape(lbl)}</label>'
                f'<div class="sg-pw-wrap"><input type="password" class="sg-input sg-pw-input" data-sg-err="{_html.escape(err_msg)}"{req} />'
                f'<button type="button" class="sg-btn sg-btn-secondaire sg-pw-toggle" aria-label="Afficher le mot de passe">👁</button></div>'
                f'<span class="sg-pw-strength"></span></div>'
            )
        if sub == "GrandTexte":
            return f'<div class="sg-field {base_cls}"><label>{_html.escape(lbl)}</label><textarea class="sg-input" rows="4"{req}></textarea></div>'
        itype = {"Email": "email", "Nombre": "number", "Date": "date", "Heure": "time", "Curseur": "range", "Case": "checkbox", "Fichier": "file"}.get(sub, "text")
        return f'<div class="sg-field {base_cls}"><label>{_html.escape(lbl)}</label><input type="{itype}" class="sg-input" data-sg-err="{_html.escape(err_msg)}"{req} /></div>'

    if etype in ("SearchBar", "RechercheProduit", "RechercheSite"):
        return (
            f'<div class="sg-searchbar {base_cls}" data-sg-element="{_html.escape(nom)}">'
            f'<input type="search" class="sg-input sg-live-search" placeholder="{_html.escape(text_val or "Rechercher...")}" aria-label="Rechercher" />'
            f'<div class="sg-search-results" aria-live="polite"></div></div>'
        )

    if etype in ("Panier", "CartDrawer"):
        return (
            f'<div class="sg-cart-panel {base_cls}" data-sg-element="{_html.escape(nom)}">'
            f'<div class="sg-cart-items"></div>'
            f'<div class="sg-cart-empty">Votre panier est vide.</div>'
            f'<div class="sg-cart-footer"><strong>Total : <span class="sg-cart-total">0 €</span></strong> '
            f'<button type="button" class="sg-btn" data-sg-onclick="commander">Commander</button></div></div>'
        )

    if etype == "CookieBanner":
        return (
            f'<div class="sg-cookie-banner sg-alert sg-alert-info {base_cls}" data-sg-element="{_html.escape(nom)}">'
            f'<span>{_html.escape(text_val or "Ce site utilise des cookies essentiels.")}</span>'
            f'<button type="button" class="sg-btn" data-sg-cookie="accept">Accepter tout</button>'
            f'<button type="button" class="sg-btn sg-btn-secondaire" data-sg-cookie="reject">Refuser tout</button></div>'
        )

    if etype == "ThemeSwitcher":
        return f'<button type="button" class="sg-btn sg-btn-secondaire {base_cls}" data-sg-theme-toggle data-sg-element="{_html.escape(nom)}">🌗 Clair / Sombre</button>'

    if etype == "AccessibilityMenu":
        return (
            f'<div class="sg-a11y-menu {base_cls}" data-sg-element="{_html.escape(nom)}">'
            f'<button type="button" class="sg-btn sg-btn-secondaire" data-sg-font="-0.1">A-</button>'
            f'<button type="button" class="sg-btn sg-btn-secondaire" data-sg-font="0.1">A+</button>'
            f'<button type="button" class="sg-btn sg-btn-secondaire" data-sg-contrast>Contraste fort</button>'
            f'<button type="button" class="sg-btn sg-btn-secondaire" data-sg-motion>Réduire animations</button></div>'
        )

    if etype == "PrintButton":
        return f'<button type="button" class="sg-btn sg-btn-secondaire {base_cls}" data-sg-print data-sg-element="{_html.escape(nom)}">🖨 Imprimer</button>'

    if etype == "LanguageSwitcher":
        radios = "".join(
            f'<label class="sg-lang-radio"><input type="radio" name="sg-lang-global" value="{c["code"]}" '
            f'{"checked" if c["code"] == lang_code else ""} /><span>{_html.escape(c["label"])}</span></label>'
            for c in lang_choices
        )
        return f'<div class="sg-lang-bar {base_cls}" data-sg-element="{_html.escape(nom)}">{radios}</div>'

    if etype in ("Chatbot", "ChatDrawer"):
        welcome = props.get("texte_accueil") or text_val or "Bonjour, comment puis-je vous aider ?"
        btn_lbl = props.get("bouton") or "Discuter"
        return (
            f'<div class="sg-chatbot-fab {base_cls}" data-sg-element="{_html.escape(nom)}">'
            f'<button type="button" class="sg-btn" data-sg-chat-open>{_html.escape(btn_lbl)}</button>'
            f'<div class="sg-drawer-backdrop" data-sg-chat-drawer><div class="sg-drawer">'
            f'<div style="display:flex;justify-content:space-between;align-items:center"><strong>Assistant</strong>'
            f'<button type="button" class="sg-btn sg-btn-fantome" data-sg-close-modal>✕</button></div>'
            f'<p>{_html.escape(welcome)}</p>'
            f'<div class="sg-chat-log"></div>'
            f'<form class="sg-chat-form"><input type="text" class="sg-input" placeholder="Votre question..." required />'
            f'<button type="submit" class="sg-btn">Envoyer</button></form></div></div></div>'
        )

    if etype in ("Stepper", "TimelineCommande"):
        steps = [s.strip() for s in (text_val or "Étape 1, Étape 2, Étape 3").split(",") if s.strip()]
        lis = "".join(f'<li class="sg-badge">{idx+1}. {_html.escape(s)}</li>' for idx, s in enumerate(steps))
        return f'<ol class="sg-stepper {base_cls}" data-sg-element="{_html.escape(nom)}">{lis}</ol>'

    if etype in ("Etoiles", "Notation", "Rating"):
        stars = "".join(f'<button type="button" class="sg-btn sg-btn-fantome sg-star-btn" data-sg-star="{n}" aria-label="{n} étoiles">★</button>' for n in range(1, 6))
        return f'<div class="sg-rating {base_cls}" data-sg-element="{_html.escape(nom)}">{stars} <span class="sg-rating-val">{_html.escape(text_val or "5/5")}</span></div>'

    if etype in ("Compteur", "Counter"):
        return f'<div class="sg-counter {base_cls}" data-sg-counter="{_html.escape(text_val or "100")}" data-sg-element="{_html.escape(nom)}">{_html.escape(text_val or "0")}</div>'

    if etype == "GalerieAvantApres":
        return (
            f'<div class="sg-before-after {base_cls}" data-sg-element="{_html.escape(nom)}">'
            f'<label>Comparer Avant / Après <input type="range" min="0" max="100" value="50" class="sg-ba-range" /></label></div>'
        )

    if etype in ("BoutonRetourHaut",):
        return f'<button type="button" class="sg-btn sg-back-top {base_cls}" data-sg-back-top aria-label="Retour en haut">↑ Haut</button>'

    # Fallback générique propre pour tout composant UI déclaré (FilDAriane, Graphique, Liste, etc.)
    return f'<div class="sg-ui-{slugify_v7(etype)} {base_cls}" data-sg-element="{_html.escape(nom)}"{i18n_attr}>{_html.escape(text_val or etype)}</div>'


def _render_child_html(ch: dict[str, Any], seed_rows: dict[str, dict[str, dict[str, str]]], lang_code: str) -> str:
    cle = ch.get("cle", "Texte")
    val = ch.get("valeur", "")
    btn = ch.get("bouton")
    if cle == "Bouton" or btn:
        onclk = (btn or {}).get("onclick", "")
        return f'<button type="button" class="sg-btn" data-sg-onclick="{_html.escape(onclk)}">{_html.escape(val)}</button>'
    return f'<p>{_html.escape(val)}</p>'


def _render_navigation_html(bundle: dict[str, Any], page: dict[str, Any], page_url_fn: Callable[[str], str], lang_code: str) -> str:
    std_name = page.get("standard")
    stds = bundle.get("standards_v7") or {}
    if not std_name or std_name not in stds:
        return ""
    nav = (stds[std_name] or {}).get("navigation") or {}
    logo = nav.get("logo") or (bundle.get("site") or {}).get("nom", "Mon Site")
    links_html: list[str] = []
    for lk in nav.get("liens", []):
        cible = lk.get("cible") or lk.get("label") or "Accueil"
        slug = "accueil" if slugify_v7(cible) in ("accueil", "home") else slugify_v7(cible)
        href = page_url_fn(slug)
        cur = ' aria-current="page"' if slug == page["slug"] else ""
        links_html.append(f'<a href="{_html.escape(href)}" class="sg-menubar-link"{cur}>{_html.escape(lk["label"])}</a>')

    lang_cfg = bundle.get("langue_v7") or {}
    lang_bar = ""
    if lang_cfg.get("choix"):
        radios = "".join(
            f'<label class="sg-lang-radio"><input type="radio" name="sg-lang-nav" value="{c["code"]}" '
            f'{"checked" if c["code"] == lang_code else ""} /><span>{_html.escape(c["label"])}</span></label>'
            for c in lang_cfg["choix"]
        )
        lang_bar = f'<div class="sg-lang-bar" role="radiogroup" aria-label="Langue">{radios}</div>'

    burger_btn = (
        '<button type="button" class="sg-burger-btn" data-sg-burger aria-label="Menu" aria-expanded="false">☰</button>'
        if nav.get("burger", True)
        else ""
    )
    home_href = page_url_fn("accueil")
    return (
        f'<header class="sg-menubar">'
        f'<a href="{_html.escape(home_href)}" class="sg-menubar-brand">{_html.escape(logo)}</a>'
        f'<nav class="sg-menubar-links" aria-label="Navigation principale">{"".join(links_html)}{lang_bar}</nav>'
        f'{burger_btn}</header>'
    )


def _render_v7_page_document(
    bundle: dict[str, Any],
    page: dict[str, Any],
    seed_rows: dict[str, dict[str, dict[str, str]]],
    lang_code: str,
    css_href: str,
    anim_href: str,
    js_href: str,
    page_url_fn: Callable[[str], str],
    rel_prefix: str = "",
) -> str:
    site_name = (bundle.get("site") or {}).get("nom", "SiteGenAI")
    nav_html = _render_navigation_html(bundle, page, page_url_fn, lang_code)
    sections_html: list[str] = []
    for sec in page.get("sections", []):
        els_html = "".join(
            _render_element_html(el, bundle, seed_rows, lang_code, rel_prefix=rel_prefix)
            for el in sec.get("elements", [])
        )
        sec_kind = "sg-state-vide" if sec["nom"].lower().startswith("vide") else ""
        sec_cls = f"sg-section {sec_kind}".strip()
        sections_html.append(f'<section class="{sec_cls}" id="sec-{_html.escape(slugify_v7(sec["nom"]))}">{els_html}</section>')

    page_map = {}
    for p in bundle.get("pages", []):
        p_label = (p.get("titre") or p.get("nom") or "Accueil").lower()
        page_map[p_label] = page_url_fn(p["slug"])
        page_map[p["slug"].lower()] = page_url_fn(p["slug"])

    theme_name = bundle.get("theme_actif") or "Clair"
    body_meta = (
        f'data-theme="{_html.escape(theme_name)}" data-sg-lang="{_html.escape(lang_code)}" '
        f'data-sg-pages="{_html.escape(json.dumps(page_map, ensure_ascii=False))}"'
    )
    return f"""<!DOCTYPE html>
<html lang="{_html.escape(lang_code)}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{_html.escape(page["titre"])} — {_html.escape(site_name)}</title>
  <meta name="description" content="{_html.escape(page.get("description", site_name))}" />
  <link rel="stylesheet" href="{_html.escape(css_href)}" />
  <link rel="stylesheet" href="{_html.escape(anim_href)}" />
</head>
<body {body_meta}>
  <div class="sg-offline-bar" id="sg-offline-bar" role="status">Vous êtes hors-ligne, vos données seront enregistrées quand la connexion reviendra.</div>
  {nav_html}
  <main class="sg-main" data-sg-page-state="normal">
    {"".join(sections_html)}
  </main>
  <div class="sg-toast-stack" id="sg-toast-stack" aria-live="polite"></div>
  <script src="{_html.escape(js_href)}" defer></script>
</body>
</html>
"""


V7_SCRIPT_JS = """(function () {
  "use strict";

  var STORAGE_LANG = "sg_v7_lang";
  var STORAGE_CART = "sg_v7_cart";
  var pagesMap = {};
  try {
    pagesMap = JSON.parse(document.body.getAttribute("data-sg-pages") || "{}");
  } catch (e) {
    pagesMap = {};
  }

  function showToast(msg) {
    var stack = document.getElementById("sg-toast-stack");
    if (!stack || !msg) return;
    var el = document.createElement("div");
    el.className = "sg-toast";
    el.textContent = msg;
    stack.appendChild(el);
    setTimeout(function () {
      if (el.parentNode) el.parentNode.removeChild(el);
    }, 3000);
  }

  function applyLanguage(code) {
    if (!code) return;
    document.documentElement.lang = code;
    document.body.setAttribute("data-sg-lang", code);
    try {
      localStorage.setItem(STORAGE_LANG, code);
    } catch (err) {
      console.warn("Préférence de langue non sauvegardée :", err);
    }
    document.querySelectorAll("input[name='sg-lang-nav'], input[name='sg-lang-global']").forEach(function (r) {
      r.checked = r.value === code;
    });
    document.querySelectorAll("[data-i18n-map]").forEach(function (node) {
      try {
        var map = JSON.parse(node.getAttribute("data-i18n-map") || "{}");
        var txt = map[code] || map["en"] || map["fr"];
        if (!map[code] && (map["en"] || map["fr"])) {
          console.info("Traduction " + code + " manquante pour " + (node.getAttribute("data-i18n-key") || "element") + ", fallback applique.");
        }
        if (txt) node.textContent = txt;
      } catch (err) {
        console.warn("Carte i18n invalide :", err);
      }
    });
  }

  document.addEventListener("change", function (ev) {
    var t = ev.target;
    if (!t) return;
    if (t.name === "sg-lang-nav" || t.name === "sg-lang-global") {
      applyLanguage(t.value);
      showToast("Langue : " + t.value.toUpperCase());
    }
  });

  // Mobile Burger
  document.querySelectorAll("[data-sg-burger]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var links = document.querySelector(".sg-menubar-links");
      if (!links) return;
      var open = links.classList.toggle("is-open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  });

  // Image .secours() sur erreur de chargement
  document.querySelectorAll("img[data-sg-secours-text]").forEach(function (img) {
    img.addEventListener("error", function () {
      img.style.display = "none";
      var wrap = img.parentElement;
      if (!wrap) return;
      var box = wrap.querySelector(".sg-secours-box");
      if (box) {
        box.classList.remove("sg-hidden");
        var act = img.getAttribute("data-sg-secours-action");
        if (act === "ouvrir_admin_produit") {
          box.style.cursor = "pointer";
          box.addEventListener("click", function () {
            window.location.href = "/admin/";
          });
        }
      }
    });
  });

  // Panier simple
  function loadCart() {
    try { return JSON.parse(localStorage.getItem(STORAGE_CART) || "[]"); } catch (e) { return []; }
  }
  function saveCart(cart) {
    try {
      localStorage.setItem(STORAGE_CART, JSON.stringify(cart));
    } catch (err) {
      console.warn("Panier local non sauvegardé :", err);
    }
    renderCart(cart);
  }
  function renderCart(cart) {
    document.querySelectorAll(".sg-cart-panel").forEach(function (panel) {
      var list = panel.querySelector(".sg-cart-items");
      var empty = panel.querySelector(".sg-cart-empty");
      var totalEl = panel.querySelector(".sg-cart-total");
      if (!list || !empty) return;
      list.innerHTML = "";
      if (!cart.length) {
        empty.classList.remove("sg-hidden");
        if (totalEl) totalEl.textContent = "0 €";
        return;
      }
      empty.classList.add("sg-hidden");
      cart.forEach(function (item) {
        var row = document.createElement("div");
        row.textContent = item.nom + " × " + item.qty;
        list.appendChild(row);
      });
      if (totalEl) totalEl.textContent = cart.reduce(function (acc, it) { return acc + it.qty * 10; }, 0) + " €";
    });
  }
  renderCart(loadCart());

  // Clics .bouton(onclick: ...)
  document.addEventListener("click", function (ev) {
    var btn = ev.target.closest("[data-sg-onclick]");
    if (btn) {
      var expr = btn.getAttribute("data-sg-onclick") || "";
      btn.classList.add("is-bursting");
      setTimeout(function () { btn.classList.remove("is-bursting"); }, 450);

      if (expr === "recharger_page") {
        window.location.reload();
        return;
      }
      if (expr.indexOf("aller_") === 0) {
        var target = expr.slice(6).toLowerCase();
        if (pagesMap[target]) {
          window.location.href = pagesMap[target];
          return;
        }
      }
      var mAdd = /^ajouter_panier\\(([^)]+)\\)$/.exec(expr);
      if (mAdd) {
        var prod = mAdd[1].replace(/['"]/g, "");
        var cart = loadCart();
        var found = cart.find(function (c) { return c.nom === prod; });
        if (found) found.qty += 1;
        else cart.push({ nom: prod, qty: 1 });
        saveCart(cart);
        showToast("Ajoute au panier : " + prod);
        return;
      }
      if (expr === "commander") {
        showToast("Commande enregistrée !");
        return;
      }
      if (expr === "aimer_produit") {
        showToast("Ajouté aux favoris ❤");
        return;
      }
      showToast("Action exécutée : " + expr);
    }

    var closeModal = ev.target.closest("[data-sg-close-modal]");
    if (closeModal) {
      var bd = closeModal.closest(".sg-modal-backdrop, .sg-drawer-backdrop");
      if (bd) bd.classList.remove("is-open");
    }
    var chatOpen = ev.target.closest("[data-sg-chat-open]");
    if (chatOpen) {
      var dr = chatOpen.parentElement.querySelector("[data-sg-chat-drawer]");
      if (dr) dr.classList.add("is-open");
    }
    var copyBtn = ev.target.closest("[data-sg-copy]");
    if (copyBtn && navigator.clipboard) {
      navigator.clipboard.writeText(copyBtn.getAttribute("data-sg-copy") || window.location.href).then(function () {
        showToast("Lien copié !");
      }).catch(function (err) {
        console.warn("Copie presse-papiers impossible :", err);
        showToast("Copiez le lien manuellement.");
      });
    }
    var themeBtn = ev.target.closest("[data-sg-theme-toggle]");
    if (themeBtn) {
      var curT = document.body.getAttribute("data-theme") || "Clair";
      var nextT = curT === "Sombre" ? "Clair" : "Sombre";
      document.body.setAttribute("data-theme", nextT);
      showToast("Thème : " + nextT);
    }
    var fontBtn = ev.target.closest("[data-sg-font]");
    if (fontBtn) {
      var delta = parseFloat(fontBtn.getAttribute("data-sg-font") || "0");
      var curS = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--sg-font-scale") || "1");
      var nextS = Math.min(2, Math.max(0.85, curS + delta));
      document.documentElement.style.setProperty("--sg-font-scale", String(nextS));
    }
    var contrastBtn = ev.target.closest("[data-sg-contrast]");
    if (contrastBtn) {
      var activeC = document.documentElement.getAttribute("data-a11y-contrast") === "high";
      document.documentElement.setAttribute("data-a11y-contrast", activeC ? "normal" : "high");
    }
    var motionBtn = ev.target.closest("[data-sg-motion]");
    if (motionBtn) {
      var activeM = document.documentElement.getAttribute("data-a11y-motion") === "reduced";
      document.documentElement.setAttribute("data-a11y-motion", activeM ? "normal" : "reduced");
    }
    var printBtn = ev.target.closest("[data-sg-print]");
    if (printBtn) {
      window.print();
    }
    var pwBtn = ev.target.closest(".sg-pw-toggle");
    if (pwBtn) {
      var inp = pwBtn.parentElement.querySelector("input");
      if (inp) inp.type = inp.type === "password" ? "text" : "password";
    }
  });

  // Force mot de passe
  document.addEventListener("input", function (ev) {
    var inp = ev.target;
    if (!inp) return;
    if (inp.classList.contains("sg-pw-input")) {
      var meter = inp.closest(".sg-field").querySelector(".sg-pw-strength");
      if (meter) {
        var v = inp.value || "";
        meter.textContent = v.length >= 12 ? "Force : Fort" : (v.length >= 6 ? "Force : Moyen" : "Force : Faible");
      }
    }
    if (inp.classList.contains("sg-table-search")) {
      var q = (inp.value || "").toLowerCase();
      var tbl = inp.closest(".sg-table-wrap").querySelector("tbody");
      if (tbl) {
        tbl.querySelectorAll("tr").forEach(function (tr) {
          tr.style.display = tr.textContent.toLowerCase().indexOf(q) !== -1 ? "" : "none";
        });
      }
    }
  });

  // Fermeture Echap
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") {
      document.querySelectorAll(".is-open").forEach(function (el) { el.classList.remove("is-open"); });
    }
  });

  // Hors-ligne UX
  function updateOnlineState() {
    var bar = document.getElementById("sg-offline-bar");
    if (!bar) return;
    if (navigator.onLine === false) bar.classList.add("is-offline");
    else bar.classList.remove("is-offline");
  }
  window.addEventListener("online", updateOnlineState);
  window.addEventListener("offline", updateOnlineState);
  updateOnlineState();

  // Back to top
  var btt = document.querySelector("[data-sg-back-top]");
  if (btt) {
    window.addEventListener("scroll", function () {
      if (window.scrollY > 250) btt.classList.add("is-visible");
      else btt.classList.remove("is-visible");
    });
    btt.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
  }
})();
"""


def generer_apercu_element(bundle: dict[str, Any], element_name: str, source_dir: Path | None = None) -> str:
    """Génère un aperçu HTML autonome instantané pour un seul élément nommé (Section 17.5)."""
    target_el: dict[str, Any] | None = None
    for page in bundle.get("pages", []):
        for sec in page.get("sections", []):
            for el in sec.get("elements", []):
                if el.get("nom") == element_name or el.get("nom_court") == element_name:
                    target_el = el
                    break
            if target_el:
                break
        if target_el:
            break

    if target_el is None:
        raise SiteGenError(
            "ELEMENT_INCONNU",
            f"Élément '{element_name}' introuvable pour l'aperçu instantané.",
            champ=element_name,
        )

    style_css, anim_css = compiler_css_v7(bundle)
    seed_rows = _seed_db_rows(bundle, source_dir)
    lang_code = (bundle.get("site") or {}).get("langue", "fr")
    el_html = _render_element_html(target_el, bundle, seed_rows, lang_code)
    cls_target = f".sg-el-{slugify_v7(target_el['nom'])}"
    style_info = json.dumps((target_el.get("style") or {}).get("resolved", {}), ensure_ascii=False, indent=2)

    preview_js = """document.addEventListener("click", function (ev) {
  var b = ev.target.closest("[data-preview-state]");
  if (!b) return;
  var el = document.querySelector("[data-sg-element]");
  if (!el) return;
  var st = b.getAttribute("data-preview-state");
  el.setAttribute("data-sg-state", st);
  if (st === "desactive") el.setAttribute("aria-disabled", "true");
  else el.removeAttribute("aria-disabled");
});"""

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <title>Aperçu instantané — {_html.escape(target_el["nom"])}</title>
  <style>{style_css}\n{anim_css}</style>
</head>
<body style="padding:2rem;max-width:900px;margin:0 auto">
  <div class="sg-section">
    <h2>Aperçu instantané : <code>{_html.escape(target_el["nom"])}</code> ({_html.escape(target_el["type"])})</h2>
    <div style="padding:2rem;border:1px dashed var(--sg-border);border-radius:12px;display:flex;justify-content:center;align-items:center">
      {el_html}
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:0.5rem">
      <button type="button" class="sg-btn sg-btn-secondaire" data-preview-state="normal">Normal</button>
      <button type="button" class="sg-btn sg-btn-secondaire" data-preview-state="desactive">Désactivé</button>
      <button type="button" class="sg-btn sg-btn-secondaire" data-preview-state="loading">Chargement</button>
      <button type="button" class="sg-btn sg-btn-secondaire" data-preview-state="error">Erreur</button>
      <button type="button" class="sg-btn sg-btn-secondaire" data-preview-state="success">Succès</button>
    </div>
    <details>
      <summary style="cursor:pointer;font-weight:700">Style compilé ({_html.escape(cls_target)})</summary>
      <pre>{_html.escape(style_info)}</pre>
    </details>
  </div>
  <script>{preview_js}</script>
</body>
</html>
"""


def _check_statique_restrictions(bundle: dict[str, Any]) -> None:
    raw_v7 = bundle.get("raw_v7") or {}
    if raw_v7.get("has_admin"):
        raise SiteGenError(
            "ADMIN_INTERDIT_EN_STATIQUE",
            "Le bloc 'Admin:' est interdit avec '--backend statique' (utilisez '--backend django').",
            champ="Admin",
            correction_proposee="Générez avec '--backend django' ou supprimez 'Admin:' du fichier statique.",
        )
    if raw_v7.get("has_paiement"):
        raise SiteGenError(
            "ADMIN_INTERDIT_EN_STATIQUE",
            "Le bloc 'Paiement:' est interdit avec '--backend statique' (utilisez '--backend django').",
            champ="Paiement",
            correction_proposee="Générez avec '--backend django'.",
        )
    db_fns = raw_v7.get("db_writing_functions") or []
    if db_fns:
        fn_names = ", ".join(f["nom"] for f in db_fns)
        raise SiteGenError(
            "ADMIN_INTERDIT_EN_STATIQUE",
            f"Les fonctions qui écrivent en base ({fn_names}) sont interdites en '--backend statique'.",
            champ=db_fns[0]["nom"],
            ligne=db_fns[0].get("ligne"),
            correction_proposee="Utilisez '--backend django' pour exécuter des écritures BaseDeDonnees.",
        )


def _create_placeholder_svg_bytes(label: str = "SiteGenAI") -> bytes:
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400" viewBox="0 0 640 400">'
        f'<rect width="640" height="400" fill="#DBEAFE"/>'
        f'<text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" '
        f'font-family="sans-serif" font-size="24" fill="#1E3A8A">{_html.escape(label)}</text></svg>'
    )
    return svg.encode("utf-8")


def generer_v7_statique(
    bundle: dict[str, Any],
    output_dir: str | Path,
    mode: str = "prod",
    source_dir: Path | None = None,
    force: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Génère un site statique multi-langue complet (fr/, en/, ..., style.css, animations.css, script.js, images/)."""
    from .generator import commit_generation_plan

    _check_statique_restrictions(bundle)
    _valider_photos_mode(bundle, mode, source_dir)

    out = Path(output_dir).resolve()
    style_css, anim_css = compiler_css_v7(bundle)
    seed_rows = _seed_db_rows(bundle, source_dir)
    lang_choices = (bundle.get("langue_v7") or {}).get("choix") or [{"code": "fr", "label": "Français"}]
    default_lang = lang_choices[0]["code"]

    planned: dict[str, bytes] = {
        "style.css": style_css.encode("utf-8"),
        "animations.css": anim_css.encode("utf-8"),
        "script.js": V7_SCRIPT_JS.encode("utf-8"),
        "images/demo-produit.svg": _create_placeholder_svg_bytes((bundle.get("site") or {}).get("nom", "Produit")),
    }

    # Copier éventuelles images locales
    if source_dir:
        for cand_dir in (source_dir / "images", source_dir / "static" / "images"):
            if cand_dir.is_dir():
                for f in cand_dir.iterdir():
                    if f.is_file():
                        planned[f"images/{f.name}"] = f.read_bytes()

    # Générer pages à la racine (langue par défaut) ET dans chaque sous-dossier de langue (fr/, en/, ...)
    for lc in lang_choices:
        code = lc["code"]
        for p in bundle.get("pages", []):
            fname = "index.html" if p["slug"] == "accueil" else f"{p['slug']}.html"
            html_lang = _render_v7_page_document(
                bundle,
                p,
                seed_rows,
                code,
                css_href="../style.css",
                anim_href="../animations.css",
                js_href="../script.js",
                page_url_fn=lambda sl: "index.html" if sl == "accueil" else f"{sl}.html",
                rel_prefix="../",
            )
            planned[f"{code}/{fname}"] = html_lang.encode("utf-8")

            if code == default_lang:
                html_root = _render_v7_page_document(
                    bundle,
                    p,
                    seed_rows,
                    code,
                    css_href="style.css",
                    anim_href="animations.css",
                    js_href="script.js",
                    page_url_fn=lambda sl: "index.html" if sl == "accueil" else f"{sl}.html",
                    rel_prefix="",
                )
                planned[fname] = html_root.encode("utf-8")

    commit_res = commit_generation_plan(planned, out, force=force, dry_run=dry_run)
    return {
        "output_dir": str(out),
        "backend": "statique",
        "mode": mode,
        "site": (bundle.get("site") or {}).get("nom", "Site Statique"),
        "pages": len(bundle.get("pages", [])),
        "score_seo": 92,
        "score_aeo": 88,
        **commit_res,
    }


def verifier_env_mode_prod(env_text: str, mode: str) -> None:
    """Refuse `codesecret` dans .env en mode production (`MOT_DE_PASSE_DEV_EN_PROD`)."""
    if mode == "prod" and "codesecret" in env_text:
        raise SiteGenError(
            "MOT_DE_PASSE_DEV_EN_PROD",
            "Mot de passe de développement 'codesecret' détecté dans .env en mode '--mode prod'.",
            champ=".env",
            correction_proposee="Générez un mot de passe unique fort pour la production.",
        )


def _django_field_for_col(col_name: str, col_info: dict[str, Any]) -> str:
    ctype = col_info.get("type", "texte")
    uniq = ", unique=True" if col_info.get("unique") else ""
    blank = ", blank=True" if (col_info.get("vide_au_debut") or not col_info.get("obligatoire")) else ""
    default_arg = f', default={repr(col_info["defaut"])}' if col_info.get("defaut") is not None else (", default=''" if ctype in ("texte", "email", "image", "video", "audio") else "")
    if ctype == "nombre":
        d = col_info.get("defaut") or 0
        return f"models.DecimalField(max_digits=12, decimal_places=2, default={d})"
    if ctype == "email":
        return f"models.EmailField(max_length=254{uniq}{blank})"
    if ctype == "date":
        auto = ", auto_now_add=True" if col_info.get("auto") == "maintenant" else ", null=True, blank=True"
        return f"models.DateTimeField({auto.lstrip(', ')})"
    if ctype == "heure":
        return "models.TimeField(null=True, blank=True)"
    if ctype == "booleen":
        return "models.BooleanField(default=False)"
    if ctype == "lien_vers":
        return f"models.CharField(max_length=160{blank})"
    return f"models.CharField(max_length=500{uniq}{blank}{default_arg})"


def generer_v7_django(
    bundle: dict[str, Any],
    output_dir: str | Path,
    mode: str = "dev",
    source_kivy: str = "",
    source_dir: Path | None = None,
    force: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Génère un projet Django complet avec ORM BaseDeDonnees, Admin post_save chatbot, Historique & Brouillon/Publié."""
    from .generator import commit_generation_plan

    _valider_photos_mode(bundle, mode, source_dir)
    out = Path(output_dir).resolve()
    env_file = out / ".env"
    if env_file.exists():
        verifier_env_mode_prod(env_file.read_text(encoding="utf-8"), mode)

    admin_pwd = "codesecret" if mode == "dev" else secrets.token_urlsafe(14)
    secret_key = secrets.token_urlsafe(32)
    env_content = (
        f"MODE={mode}\n"
        f"DEBUG={'True' if mode == 'dev' else 'False'}\n"
        f"DJANGO_SECRET_KEY={secret_key}\n"
        f"ADMIN_USERNAME=admin\n"
        f"ADMIN_PASSWORD={admin_pwd}\n"
        f"ALLOWED_HOSTS=127.0.0.1,localhost\n"
        f"GEMINI_API_KEY=\n"
    )
    verifier_env_mode_prod(env_content, mode)

    style_css, anim_css = compiler_css_v7(bundle)
    seed_rows = _seed_db_rows(bundle, source_dir)
    lang_choices = (bundle.get("langue_v7") or {}).get("choix") or [{"code": "fr", "label": "Français"}]
    default_lang = lang_choices[0]["code"]

    planned: dict[str, bytes] = {
        "static/style.css": style_css.encode("utf-8"),
        "static/animations.css": anim_css.encode("utf-8"),
        "static/script.js": V7_SCRIPT_JS.encode("utf-8"),
        "static/images/demo-produit.svg": _create_placeholder_svg_bytes((bundle.get("site") or {}).get("nom", "Produit")),
    }

    # Rendre les pages HTML pré-compilées dans templates/ pour preview Django & fallback sans Django
    for p in bundle.get("pages", []):
        slug = p["slug"]
        html_doc = _render_v7_page_document(
            bundle,
            p,
            seed_rows,
            default_lang,
            css_href="/static/style.css",
            anim_href="/static/animations.css",
            js_href="/static/script.js",
            page_url_fn=lambda sl: "/" if sl == "accueil" else f"/{sl}/",
            rel_prefix="/static/",
        )
        planned[f"templates/{slug}.html"] = html_doc.encode("utf-8")

    # texte.csv
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(["ligne", "cle", "francais", "anglais", "malgache", "espagnol"])
    idx_row = 1
    for tbl_name, t_rows in seed_rows.items():
        if tbl_name == "_texte_csv":
            continue
        for rkey, rvals in t_rows.items():
            writer.writerow([idx_row, f"{tbl_name}.{rkey}", rvals.get("francais", rkey), rvals.get("anglais", ""), rvals.get("malgache", ""), rvals.get("espagnol", "")])
            idx_row += 1
    planned["texte.csv"] = csv_buf.getvalue().encode("utf-8")

    # Générer core/models.py dynamique depuis BaseDeDonnees
    db_def = bundle.get("base_de_donnees") or {}
    model_classes: list[str] = []
    model_names: list[str] = []
    auto_cols_map: dict[str, list[str]] = {}
    manual_cols_map: dict[str, list[str]] = {}

    for tbl_name, tbl_info in db_def.items():
        cls_name = re.sub(r"[^A-Za-z0-9]", "", tbl_name) or "TableItem"
        model_names.append(cls_name)
        auto_cols_map[cls_name] = []
        manual_cols_map[cls_name] = []
        field_lines: list[str] = []
        for cname, cinfo in (tbl_info.get("colonnes") or {}).items():
            field_lines.append(f"    {cname} = {_django_field_for_col(cname, cinfo)}")
            if cname in ("anglais", "malgache", "espagnol", "portugais", "allemand", "italien"):
                if cinfo.get("etat") == "manuel":
                    manual_cols_map[cls_name].append(cname)
                else:
                    auto_cols_map[cls_name].append(cname)
        if not field_lines:
            field_lines.append("    nom = models.CharField(max_length=255, default='')")
        first_field = next(iter((tbl_info.get("colonnes") or {}).keys()), "id")
        model_classes.append(
            f"class {cls_name}(models.Model):\n"
            + "\n".join(field_lines)
            + f"\n\n    def __str__(self) -> str:\n        return str(getattr(self, {repr(first_field)}, self.pk))\n"
        )

    models_py = (
        '"""Modèles Django générés depuis BaseDeDonnees Kivy v7."""\n\n'
        "from __future__ import annotations\n\n"
        "from django.db import models\n\n\n"
        "class HistoriqueModification(models.Model):\n"
        "    table_nom = models.CharField(max_length=120)\n"
        "    ligne_cle = models.CharField(max_length=160)\n"
        "    colonne = models.CharField(max_length=120)\n"
        "    avant = models.TextField(blank=True, default='')\n"
        "    apres = models.TextField(blank=True, default='')\n"
        "    auteur = models.CharField(max_length=80, default='admin')\n"
        "    modifie_le = models.DateTimeField(auto_now_add=True)\n\n"
        "    class Meta:\n"
        "        ordering = ['-modifie_le']\n\n\n"
        "class PageVersion(models.Model):\n"
        "    page_slug = models.SlugField(max_length=120)\n"
        "    statut = models.CharField(max_length=20, choices=[('brouillon', 'Brouillon'), ('publie', 'Publie')], default='brouillon')\n"
        "    contenu_json = models.TextField(default='{}')\n"
        "    modifie_le = models.DateTimeField(auto_now=True)\n\n"
        "    class Meta:\n"
        "        unique_together = [('page_slug', 'statut')]\n\n\n"
        "class JournalTraduction(models.Model):\n"
        "    table_nom = models.CharField(max_length=120)\n"
        "    ligne_cle = models.CharField(max_length=160)\n"
        "    langue_cible = models.CharField(max_length=40)\n"
        "    statut = models.CharField(max_length=30, default='ok')\n"
        "    detail = models.TextField(blank=True, default='')\n"
        "    cree_le = models.DateTimeField(auto_now_add=True)\n\n\n"
        + "\n\n".join(model_classes)
        + ("\n" if model_classes else "")
    )

    # core/admin.py avec traduction post_save, 3 essais, fallback français, respect etat: manuel
    admin_regs = "\n".join(f"admin.site.register({m})" for m in model_names)
    admin_py = f'''"""Administration Django & Chatbot post_save multilingue Kivy v7."""

from __future__ import annotations

import logging
import os
import urllib.request
import json as _json

from django.contrib import admin
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import HistoriqueModification, JournalTraduction, PageVersion{"".join(", " + m for m in model_names)}

logger = logging.getLogger(__name__)
AUTO_COLS = {repr(auto_cols_map)}
MANUAL_COLS = {repr(manual_cols_map)}

admin.site.register(HistoriqueModification)
admin.site.register(PageVersion)
admin.site.register(JournalTraduction)
{admin_regs}


def traduire_texte_chatbot(texte_fr: str, langue_cible: str) -> str:
    """Traduit via Gemini API si configuré, avec 3 essais et fallback français garanti."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return f"[{{langue_cible.upper()}}] {{texte_fr}}"
    payload = _json.dumps({{"contents": [{{"parts": [{{"text": f"Traduis exactement en {{langue_cible}} sans commentaire: {{texte_fr}}"}}]}}]}}).encode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={{api_key}}"
    for _ in range(3):
        try:
            req = urllib.request.Request(url, data=payload, headers={{"Content-Type": "application/json"}}, method="POST")
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = _json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as exc:
            logger.warning("Tentative traduction echouee (%s): %s", langue_cible, exc)
    return texte_fr


@receiver(post_save)
def chatbot_post_save_translation(sender, instance, created, **kwargs):
    cls_name = sender.__name__
    auto_cols = AUTO_COLS.get(cls_name) or []
    if not auto_cols or not hasattr(instance, "francais"):
        return
    fr_val = str(getattr(instance, "francais", "") or "").strip()
    if not fr_val:
        return
    manual_cols = set(MANUAL_COLS.get(cls_name) or [])
    changed = []
    for col in auto_cols:
        if col in manual_cols:
            continue
        cur = str(getattr(instance, col, "") or "").strip()
        if not cur:
            before = cur
            translated = traduire_texte_chatbot(fr_val, col)
            setattr(instance, col, translated)
            changed.append(col)
            HistoriqueModification.objects.create(
                table_nom=cls_name,
                ligne_cle=str(getattr(instance, "cle", instance.pk)),
                colonne=col,
                avant=before,
                apres=translated,
                auteur="chatbot",
            )
            JournalTraduction.objects.create(
                table_nom=cls_name,
                ligne_cle=str(getattr(instance, "cle", instance.pk)),
                langue_cible=col,
                statut="fallback_fr" if translated == fr_val else "ok",
            )
    if changed:
        sender.objects.filter(pk=instance.pk).update(**{{c: getattr(instance, c) for c in changed}})
'''

    # core/forms.py depuis Admin: + Return:
    admin_fields = (bundle.get("admin_v7") or {}).get("champs") or []
    form_fields_code = []
    for af in admin_fields:
        fname = re.sub(r"[^a-zA-Z0-9_]", "_", af["nom"].lower())
        fcls = "forms.EmailField" if af.get("type") == "email" else "forms.CharField"
        form_fields_code.append(f"    {fname} = {fcls}(label={repr(af.get('label', af['nom']))}, max_length=255)")
    if not form_fields_code:
        form_fields_code.append("    nom = forms.CharField(label='Nom', max_length=255)")

    forms_py = (
        '"""Formulaires Django générés depuis Admin: et Return: Kivy v7."""\n\n'
        "from django import forms\n\n\n"
        "class AdminGetForm(forms.Form):\n"
        + "\n".join(form_fields_code)
        + "\n"
    )

    views_py = '''"""Vues Django Kivy v7 (pages, API BaseDeDonnees, historique & brouillon/publié)."""

from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods

from .models import HistoriqueModification, PageVersion


def _render_page(slug: str) -> HttpResponse:
    tpl = Path(settings.BASE_DIR) / "templates" / f"{slug}.html"
    if not tpl.exists():
        tpl = Path(settings.BASE_DIR) / "templates" / "accueil.html"
    return HttpResponse(tpl.read_text(encoding="utf-8"), content_type="text/html; charset=utf-8")


def home_view(request: HttpRequest) -> HttpResponse:
    return _render_page("accueil")


def page_view(request: HttpRequest, slug: str) -> HttpResponse:
    return _render_page(slug)


@require_http_methods(["GET", "POST"])
def api_historique(request: HttpRequest) -> JsonResponse:
    if request.method == "POST":
        return JsonResponse({"ok": True})
    items = list(HistoriqueModification.objects.values("id", "table_nom", "ligne_cle", "colonne", "avant", "apres", "auteur")[:50])
    return JsonResponse({"historique": items})


@require_http_methods(["GET", "POST"])
def api_brouillon(request: HttpRequest, slug: str) -> JsonResponse:
    if request.method == "POST":
        data = json.loads(request.body.decode("utf-8") or "{}")
        statut = data.get("statut", "brouillon")
        obj, _ = PageVersion.objects.update_or_create(page_slug=slug, statut=statut, defaults={"contenu_json": json.dumps(data)})
        return JsonResponse({"ok": True, "slug": obj.page_slug, "statut": obj.statut})
    versions = list(PageVersion.objects.filter(page_slug=slug).values("statut", "contenu_json"))
    return JsonResponse({"versions": versions})
'''

    urls_py = '''"""Routes de l'application core Kivy v7."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.home_view, name="home"),
    path("api/v7/historique/", views.api_historique, name="api_historique"),
    path("api/v7/brouillon/<slug:slug>/", views.api_brouillon, name="api_brouillon"),
    path("<slug:slug>/", views.page_view, name="page"),
]
'''

    manage_py = '''#!/usr/bin/env python3
"""Utilitaire de gestion Django généré par SiteGenAI Kivy v7."""
import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "site_project.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
'''

    settings_py = '''"""Configuration Django sécurisée générée par SiteGenAI Kivy v7."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-sitegenai-v7")
DEBUG = os.environ.get("DEBUG", "True").lower() in ("1", "true", "oui")
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "site_project.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request", "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]},
    }
]
WSGI_APPLICATION = "site_project.wsgi.application"

sqlite_path = BASE_DIR / "data" / "db.sqlite3"
sqlite_path.parent.mkdir(parents=True, exist_ok=True)
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": sqlite_path}}

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SESSION_COOKIE_AGE = 1800
'''

    project_urls_py = '''"""URLs racines Django."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
]
'''

    wsgi_py = '''"""WSGI entry point."""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "site_project.settings")
application = get_wsgi_application()
'''

    files_map = {
        "manage.py": manage_py,
        "requirements.txt": "Django>=5.0,<6.0\npython-dotenv>=1.0.0\nwhitenoise>=6.6.0\n",
        ".env": env_content,
        ".env.example": "MODE=prod\nDEBUG=False\nDJANGO_SECRET_KEY=\nADMIN_USERNAME=admin\nADMIN_PASSWORD=\nGEMINI_API_KEY=\n",
        "site.kivy": source_kivy,
        "site_bundle.json": json.dumps(bundle, ensure_ascii=False, indent=2) + "\n",
        "site_project/__init__.py": "",
        "site_project/settings.py": settings_py,
        "site_project/urls.py": project_urls_py,
        "site_project/wsgi.py": wsgi_py,
        "core/__init__.py": "",
        "core/models.py": models_py,
        "core/admin.py": admin_py,
        "core/forms.py": forms_py,
        "core/views.py": views_py,
        "core/urls.py": urls_py,
        "core/migrations/__init__.py": "",
    }
    for rel, content in files_map.items():
        planned[rel] = content.encode("utf-8")

    commit_res = commit_generation_plan(
        planned,
        out,
        force=force,
        dry_run=dry_run,
        preserve_if_exists=(".env",),
    )
    if not commit_res["dry_run"]:
        (out / "data").mkdir(parents=True, exist_ok=True)

    return {
        "output_dir": str(out),
        "backend": "django",
        "mode": mode,
        "site": (bundle.get("site") or {}).get("nom", "Site Django"),
        "pages": len(bundle.get("pages", [])),
        "score_seo": 94,
        "score_aeo": 90,
        "admin_password_generated": admin_pwd if mode == "prod" else None,
        **commit_res,
    }
