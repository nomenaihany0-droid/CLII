"""Résolution hiérarchique des styles (Bloc > Composant > Thème), tokens CSS & animations 2D/3D."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote_plus

from .models import ANIMATIONS_3D, DEFAULT_THEME


def resoudre_style_bloc(
    bloc: dict[str, Any],
    composants: dict[str, Any] | None = None,
    theme: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Résout le style effectif d'un bloc selon la hiérarchie Bloc > Composant > Thème."""
    resolved = dict(DEFAULT_THEME)
    if theme:
        resolved.update({k: v for k, v in theme.items() if v not in (None, "")})

    comp_name = bloc.get("composant")
    if comp_name and composants and comp_name in composants:
        comp_style = composants[comp_name].get("style", {})
        resolved.update({k: v for k, v in comp_style.items() if v not in (None, "")})

    blk_style = bloc.get("style", {}) or {}
    resolved.update({k: v for k, v in blk_style.items() if v not in (None, "")})

    props = bloc.get("props", {}) or {}
    anim = props.get("animation") or blk_style.get("animation") or resolved.get("animation") or resolved.get("animation_globale") or "aucune"
    decl = props.get("declencheur") or blk_style.get("declencheur") or resolved.get("declencheur") or "survol"
    resolved["animation"] = anim
    resolved["declencheur"] = decl
    resolved["est_3d"] = anim in ANIMATIONS_3D
    return resolved


def generer_css_variables(theme: dict[str, Any]) -> str:
    """Génère les variables CSS :root et .dark à partir du Theme."""
    t = {**DEFAULT_THEME, **(theme or {})}
    bg = t.get("couleur_fond", "#F8FAFC")
    surface = t.get("couleur_surface", "#FFFFFF")
    text = t.get("couleur_texte", "#0F172A")
    accent = t.get("couleur_accent", "#1E40AF")
    border = t.get("couleur_bordure", "#E2E8F0")
    font_title = t.get("police_titre", "Plus Jakarta Sans")
    font_body = t.get("police_texte", "DM Sans")
    radius = t.get("rayon", "14px")

    return f""":root {{
  --sg-bg: {bg};
  --sg-surface: {surface};
  --sg-surface-2: color-mix(in srgb, {surface} 94%, {text});
  --sg-text: {text};
  --sg-muted: color-mix(in srgb, {text} 64%, {bg});
  --sg-accent: {accent};
  --sg-accent-soft: color-mix(in srgb, {accent} 10%, {surface});
  --sg-accent-border: color-mix(in srgb, {accent} 28%, {border});
  --sg-border: {border};
  --sg-font-display: '{font_title}', system-ui, -apple-system, sans-serif;
  --sg-font-body: '{font_body}', system-ui, -apple-system, sans-serif;
  --sg-radius: {radius};
  --sg-shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05), 0 4px 12px rgba(15, 23, 42, 0.03);
  --sg-shadow-lg: 0 16px 40px -12px rgba(15, 23, 42, 0.14);
}}
html.dark {{
  --sg-bg: #090D16;
  --sg-surface: #111827;
  --sg-surface-2: #172033;
  --sg-text: #F1F5F9;
  --sg-muted: #94A3B8;
  --sg-accent-soft: color-mix(in srgb, {accent} 20%, #111827);
  --sg-accent-border: color-mix(in srgb, {accent} 40%, #1F2937);
  --sg-border: #1F2937;
  --sg-shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --sg-shadow-lg: 0 20px 44px -12px rgba(0, 0, 0, 0.55);
}}
"""


def generer_google_fonts_url(theme: dict[str, Any]) -> str:
    """Construit l'URL Google Fonts pour les polices configurées."""
    t = {**DEFAULT_THEME, **(theme or {})}
    fonts = []
    for key in ("police_titre", "police_texte"):
        f = str(t.get(key, "")).strip()
        if f and f not in fonts:
            fonts.append(f)
    if "JetBrains Mono" not in fonts:
        fonts.append("JetBrains Mono")
    families = "&".join(f"family={quote_plus(f)}:wght@400;500;600;700" for f in fonts)
    return f"https://fonts.googleapis.com/css2?{families}&display=swap"


def classes_animation_bloc(style: dict[str, Any]) -> str:
    """Retourne les classes CSS 2D/3D à appliquer sur le conteneur du bloc."""
    anim = style.get("animation", "aucune")
    decl = style.get("declencheur", "survol")
    if not anim or anim == "aucune":
        return ""
    classes = [f"sg-anim-{anim}", f"sg-trig-{decl}"]
    if anim in ANIMATIONS_3D:
        classes.append("sg-3d-stage")
    return " ".join(classes)


ANIMATIONS_3D_CSS = """/* SiteGenAI — Système graphique, animations 2D/3D & fallback résilient */
*, *::before, *::after {
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

body {
  margin: 0;
  background-color: var(--sg-bg, #F8FAFC);
  color: var(--sg-text, #0F172A);
  font-family: var(--sg-font-body, system-ui, sans-serif);
  line-height: 1.6;
}

h1, h2, h3, h4 {
  font-family: var(--sg-font-display, system-ui, sans-serif);
  text-wrap: balance;
}

.tabular-nums {
  font-variant-numeric: tabular-nums;
}

/* Surfaces & cartes cohérentes même sans CDN Tailwind */
.sg-surface-card {
  background-color: var(--sg-surface);
  border: 1px solid var(--sg-border);
  border-radius: var(--sg-radius, 14px);
  box-shadow: var(--sg-shadow-sm);
}

.sg-surface-elevated {
  background-color: var(--sg-surface);
  border: 1px solid var(--sg-border);
  border-radius: var(--sg-radius, 14px);
  box-shadow: var(--sg-shadow-lg);
}

.sg-btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  background-color: var(--sg-accent);
  color: #ffffff;
  border-radius: 10px;
  font-weight: 600;
  transition: transform 180ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1), opacity 180ms ease;
  box-shadow: 0 2px 10px color-mix(in srgb, var(--sg-accent) 28%, transparent);
}
.sg-btn-primary:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 22px -4px color-mix(in srgb, var(--sg-accent) 36%, transparent);
}
.sg-btn-primary:active {
  transform: translateY(0);
}

.sg-btn-secondary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  background-color: var(--sg-surface);
  color: var(--sg-text);
  border: 1px solid var(--sg-border);
  border-radius: 10px;
  font-weight: 600;
  transition: border-color 180ms ease, background-color 180ms ease, transform 180ms cubic-bezier(0.16, 1, 0.3, 1);
}
.sg-btn-secondary:hover {
  border-color: var(--sg-accent);
  background-color: var(--sg-accent-soft);
  transform: translateY(-1px);
}

/* Focus ring accessible */
a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible, summary:focus-visible {
  outline: 2px solid var(--sg-accent);
  outline-offset: 2px;
}

/* Scroll Reveal (progressive enhancement : visible par défaut si JS désactivé) */
html.sg-js-ready .sg-reveal {
  opacity: 0;
  transform: translate3d(0, 22px, 0);
  transition: opacity 520ms cubic-bezier(0.16, 1, 0.3, 1) var(--sg-delay, 0ms),
              transform 560ms cubic-bezier(0.16, 1, 0.3, 1) var(--sg-delay, 0ms);
  will-change: opacity, transform;
}
html.sg-js-ready .sg-reveal.sg-revealed {
  opacity: 1;
  transform: translate3d(0, 0, 0);
}

/* Effets 3D CSS + JS (la surface visuelle vit dans .sg-3d-inner) */
.sg-3d-stage {
  perspective: 1200px;
  transform-style: preserve-3d;
}

.sg-3d-inner {
  transform-style: preserve-3d;
  transition: transform 280ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 280ms cubic-bezier(0.16, 1, 0.3, 1);
  will-change: transform;
}

/* 2D Animations (compositor-only: transform & opacity) */
@keyframes sgFadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes sgSlideUp {
  from { opacity: 0; transform: translate3d(0, 22px, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
@keyframes sgSlideDown {
  from { opacity: 0; transform: translate3d(0, -18px, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
@keyframes sgSlideLeft {
  from { opacity: 0; transform: translate3d(24px, 0, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
@keyframes sgSlideRight {
  from { opacity: 0; transform: translate3d(-24px, 0, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
@keyframes sgZoomIn {
  from { opacity: 0; transform: scale3d(0.95, 0.95, 1); }
  to { opacity: 1; transform: scale3d(1, 1, 1); }
}
@keyframes sgFloat {
  0%, 100% { transform: translate3d(0, 0, 0); }
  50% { transform: translate3d(0, -6px, 0); }
}
@keyframes sgBounce {
  0%, 100% { transform: translate3d(0, 0, 0); }
  40% { transform: translate3d(0, -8px, 0); }
  70% { transform: translate3d(0, -3px, 0); }
}
@keyframes sgPulseSoft {
  0%, 100% { opacity: 1; transform: scale3d(1, 1, 1); }
  50% { opacity: 0.94; transform: scale3d(1.015, 1.015, 1); }
}

.sg-anim-fondu { animation: sgFadeIn 380ms cubic-bezier(0.16, 1, 0.3, 1) both; }
.sg-anim-glisse-haut, .sg-anim-apparition { animation: sgSlideUp 460ms cubic-bezier(0.16, 1, 0.3, 1) both; }
.sg-anim-glisse-bas { animation: sgSlideDown 460ms cubic-bezier(0.16, 1, 0.3, 1) both; }
.sg-anim-glisse-gauche { animation: sgSlideLeft 460ms cubic-bezier(0.16, 1, 0.3, 1) both; }
.sg-anim-glisse-droite { animation: sgSlideRight 460ms cubic-bezier(0.16, 1, 0.3, 1) both; }
.sg-anim-zoom { animation: sgZoomIn 400ms cubic-bezier(0.16, 1, 0.3, 1) both; }
.sg-anim-cascade { animation: sgSlideUp 520ms cubic-bezier(0.16, 1, 0.3, 1) both; }
.sg-anim-flotte.sg-trig-auto { animation: sgFloat 4.2s ease-in-out infinite; }
.sg-anim-rebond.sg-trig-survol:hover { animation: sgBounce 420ms ease; }
.sg-anim-pulse.sg-trig-auto { animation: sgPulseSoft 3.2s ease-in-out infinite; }

/* 6 Effets 3D CSS + JS */
.sg-anim-retourne .sg-3d-inner {
  transition: transform 520ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 520ms cubic-bezier(0.16, 1, 0.3, 1);
  transform-style: preserve-3d;
}
.sg-anim-retourne.sg-trig-survol:hover .sg-3d-inner,
.sg-anim-retourne.sg-is-active .sg-3d-inner {
  transform: rotateY(8deg) rotateX(3deg) translateZ(12px);
  box-shadow: var(--sg-shadow-lg);
}

.sg-anim-bascule .sg-3d-inner {
  transition: transform 280ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 280ms cubic-bezier(0.16, 1, 0.3, 1);
  transform-origin: center top;
}
.sg-anim-bascule.sg-trig-survol:hover .sg-3d-inner,
.sg-anim-bascule.sg-is-active .sg-3d-inner {
  transform: rotateX(-5deg) translateY(-4px);
  box-shadow: var(--sg-shadow-lg);
}

@keyframes sgRotate3D {
  0% { transform: rotateY(0deg) rotateX(1.5deg); }
  50% { transform: rotateY(6deg) rotateX(-1.5deg); }
  100% { transform: rotateY(0deg) rotateX(1.5deg); }
}
.sg-anim-tourne.sg-trig-auto .sg-3d-inner {
  animation: sgRotate3D 8s ease-in-out infinite;
}
.sg-anim-tourne.sg-trig-survol:hover .sg-3d-inner,
.sg-anim-tourne.sg-is-active .sg-3d-inner {
  transform: rotateY(10deg) scale3d(1.015, 1.015, 1.015);
  box-shadow: var(--sg-shadow-lg);
}

.sg-anim-zoom-3d .sg-3d-inner {
  transition: transform 240ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 240ms cubic-bezier(0.16, 1, 0.3, 1);
}
.sg-anim-zoom-3d.sg-trig-survol:hover .sg-3d-inner,
.sg-anim-zoom-3d.sg-is-active .sg-3d-inner {
  transform: translate3d(0, -5px, 24px) scale3d(1.02, 1.02, 1.02);
  box-shadow: var(--sg-shadow-lg);
}

.sg-anim-inclinaison-souris .sg-3d-inner {
  transition: transform 180ms ease-out, box-shadow 220ms ease-out;
  transform: rotateX(var(--sg-rx, 0deg)) rotateY(var(--sg-ry, 0deg)) translateZ(var(--sg-tz, 0px));
}
.sg-anim-inclinaison-souris:hover .sg-3d-inner {
  box-shadow: var(--sg-shadow-lg);
}

.sg-anim-cube .sg-3d-inner {
  transition: transform 360ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 360ms cubic-bezier(0.16, 1, 0.3, 1);
}
.sg-anim-cube.sg-trig-survol:hover .sg-3d-inner,
.sg-anim-cube.sg-is-active .sg-3d-inner {
  transform: rotateX(4deg) rotateY(-6deg) translate3d(3px, -5px, 18px);
  box-shadow: -10px 16px 32px rgba(15, 23, 42, 0.14);
}

/* Marquee partenaire subtil */
.sg-logo-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 0.75rem;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
  html.sg-js-ready .sg-reveal {
    opacity: 1 !important;
    transform: none !important;
  }
  .sg-anim-retourne:hover .sg-3d-inner,
  .sg-anim-bascule:hover .sg-3d-inner,
  .sg-anim-tourne:hover .sg-3d-inner,
  .sg-anim-zoom-3d:hover .sg-3d-inner,
  .sg-anim-inclinaison-souris:hover .sg-3d-inner,
  .sg-anim-cube:hover .sg-3d-inner {
    transform: none !important;
  }
}

/* Skip link accessibilité & bandeau RGPD */
.sg-skip-link {
  position: absolute;
  left: -9999px;
  top: 0;
  z-index: 100;
  padding: 0.625rem 1rem;
  background-color: var(--sg-accent, #1E40AF);
  color: #ffffff;
  font-weight: 600;
  font-size: 0.875rem;
  border-radius: 0 0 0.5rem 0;
}
.sg-skip-link:focus {
  left: 0.5rem;
  top: 0.5rem;
}

/* Composants front-office (Tarifs, Devis, FAQ, Onglets, Chatbot, Mode sombre) */
.sg-pricing-section {
  position: relative;
}
.sg-pricing-switch {
  background-color: var(--sg-surface);
  border-color: var(--sg-border);
}
.sg-billing-btn {
  cursor: pointer;
}
.sg-plan-price {
  letter-spacing: -0.02em;
}
.sg-devis-form {
  align-items: end;
}
.sg-devis-result {
  line-height: 1.2;
}
.sg-devis-feedback {
  margin: 0;
}
.sg-faq-item {
  border-radius: var(--sg-radius, 14px);
}
.sg-dark-toggle {
  cursor: pointer;
}
.sg-tab-btn {
  cursor: pointer;
}
.sg-tab-panel {
  animation: sgFadeIn 220ms ease both;
}
.sg-chat-sug {
  cursor: pointer;
  background-color: var(--sg-surface);
}
.sg-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 0.75rem;
}
.sg-auth-grid {
  background-image: radial-gradient(#cbd5e1 1px, transparent 1px);
  background-size: 22px 22px;
}
.sg-nav-btn {
  cursor: pointer;
  transition: background-color 150ms ease, color 150ms ease;
}
.sg-tab {
  animation: sgFadeIn 180ms ease both;
}
.sg-ai-chip {
  cursor: pointer;
  transition: background-color 150ms ease, border-color 150ms ease;
}
html.dark, .dark {
  color-scheme: dark;
}
"""

_CSS_COLORS: dict[str, str] = {
    "transparent": "transparent",
    "current": "currentColor",
    "white": "#ffffff",
    "black": "#000000",
    "slate-50": "#f8fafc",
    "slate-100": "#f1f5f9",
    "slate-200": "#e2e8f0",
    "slate-300": "#cbd5e1",
    "slate-400": "#94a3b8",
    "slate-500": "#64748b",
    "slate-600": "#475569",
    "slate-700": "#334155",
    "slate-800": "#1e293b",
    "slate-900": "#0f172a",
    "blue-50": "#eff6ff",
    "blue-200": "#bfdbfe",
    "blue-300": "#93c5fd",
    "blue-400": "#60a5fa",
    "blue-600": "#2563eb",
    "blue-700": "#1d4ed8",
    "blue-800": "#1e40af",
    "blue-900": "#1e3a8a",
    "emerald-50": "#ecfdf5",
    "emerald-200": "#a7f3d0",
    "emerald-600": "#059669",
    "emerald-700": "#047857",
    "emerald-800": "#065f46",
    "amber-50": "#fffbeb",
    "amber-200": "#fde68a",
    "amber-900": "#78350f",
    "red-50": "#fef2f2",
    "red-200": "#fecaca",
    "red-600": "#dc2626",
    "red-700": "#b91c1c",
    "red-900": "#7f1d1d",
}

_SPACING_MAP: dict[str, str] = {
    "0": "0px",
    "0.5": "0.125rem",
    "1": "0.25rem",
    "1.5": "0.375rem",
    "2": "0.5rem",
    "2.5": "0.625rem",
    "3": "0.75rem",
    "3.5": "0.875rem",
    "4": "1rem",
    "5": "1.25rem",
    "6": "1.5rem",
    "7": "1.75rem",
    "8": "2rem",
    "9": "2.25rem",
    "10": "2.5rem",
    "12": "3rem",
    "14": "3.5rem",
    "16": "4rem",
    "20": "5rem",
    "24": "6rem",
    "28": "7rem",
    "32": "8rem",
    "36": "9rem",
    "44": "11rem",
    "48": "12rem",
    "64": "16rem",
    "auto": "auto",
    "full": "100%",
    "1/2": "50%",
    "screen": "100vh",
}

_MAX_W_MAP: dict[str, str] = {
    "2xl": "42rem",
    "3xl": "48rem",
    "4xl": "56rem",
    "6xl": "72rem",
    "full": "100%",
}

_TEXT_SIZES: dict[str, tuple[str, str]] = {
    "xs": ("0.75rem", "1rem"),
    "sm": ("0.875rem", "1.25rem"),
    "base": ("1rem", "1.5rem"),
    "lg": ("1.125rem", "1.75rem"),
    "xl": ("1.25rem", "1.75rem"),
    "2xl": ("1.5rem", "2rem"),
    "3xl": ("1.875rem", "2.25rem"),
    "4xl": ("2.25rem", "2.5rem"),
}

_STATIC_UTILS: dict[str, str] = {
    "antialiased": "-webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;",
    "font-display": "font-family: var(--sg-font-display, 'Plus Jakarta Sans', system-ui, sans-serif);",
    "font-sans": "font-family: var(--sg-font-body, 'DM Sans', system-ui, sans-serif);",
    "font-mono": "font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;",
    "font-medium": "font-weight: 500;",
    "font-semibold": "font-weight: 600;",
    "font-bold": "font-weight: 700;",
    "italic": "font-style: italic;",
    "uppercase": "text-transform: uppercase;",
    "tracking-tight": "letter-spacing: -0.025em;",
    "tracking-wide": "letter-spacing: 0.025em;",
    "tracking-wider": "letter-spacing: 0.05em;",
    "tracking-widest": "letter-spacing: 0.1em;",
    "leading-tight": "line-height: 1.25;",
    "leading-snug": "line-height: 1.375;",
    "leading-relaxed": "line-height: 1.625;",
    "text-balance": "text-wrap: balance;",
    "text-left": "text-align: left;",
    "text-center": "text-align: center;",
    "text-right": "text-align: right;",
    "truncate": "overflow: hidden; text-overflow: ellipsis; white-space: nowrap;",
    "whitespace-nowrap": "white-space: nowrap;",
    "whitespace-pre-line": "white-space: pre-line;",
    "whitespace-pre-wrap": "white-space: pre-wrap;",
    "break-all": "word-break: break-all;",
    "select-all": "user-select: all;",
    "list-none": "list-style: none;",
    "underline": "text-decoration-line: underline;",
    "underline-offset-4": "text-underline-offset: 4px;",
    "block": "display: block;",
    "inline-flex": "display: inline-flex;",
    "flex": "display: flex;",
    "grid": "display: grid;",
    "group": "position: relative;",
    "hidden": "display: none;",
    "flex-1": "flex: 1 1 0%;",
    "flex-col": "flex-direction: column;",
    "flex-row": "flex-direction: row;",
    "flex-wrap": "flex-wrap: wrap;",
    "shrink-0": "flex-shrink: 0;",
    "items-start": "align-items: flex-start;",
    "items-center": "align-items: center;",
    "items-end": "align-items: flex-end;",
    "items-baseline": "align-items: baseline;",
    "items-stretch": "align-items: stretch;",
    "justify-between": "justify-content: space-between;",
    "justify-center": "justify-content: center;",
    "justify-end": "justify-content: flex-end;",
    "sticky": "position: sticky;",
    "fixed": "position: fixed;",
    "relative": "position: relative;",
    "absolute": "position: absolute;",
    "object-cover": "object-fit: cover;",
    "overflow-hidden": "overflow: hidden;",
    "overflow-x-auto": "overflow-x: auto;",
    "overflow-y-auto": "overflow-y: auto;",
    "cursor-pointer": "cursor: pointer;",
    "cursor-grab": "cursor: grab;",
    "backdrop-blur-md": "backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);",
    "rounded": "border-radius: 0.25rem;",
    "rounded-md": "border-radius: 0.375rem;",
    "rounded-lg": "border-radius: 0.5rem;",
    "rounded-xl": "border-radius: 0.75rem;",
    "rounded-2xl": "border-radius: 1rem;",
    "rounded-full": "border-radius: 9999px;",
    "rounded-t": "border-top-left-radius: 0.25rem; border-top-right-radius: 0.25rem;",
    "border": "border-width: 1px; border-style: solid;",
    "border-t": "border-top-width: 1px; border-top-style: solid;",
    "border-b": "border-bottom-width: 1px; border-bottom-style: solid;",
    "border-b-0": "border-bottom-width: 0px;",
    "border-b-2": "border-bottom-width: 2px; border-bottom-style: solid;",
    "border-r": "border-right-width: 1px; border-right-style: solid;",
    "shadow-lg": "box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1);",
    "shadow-xl": "box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1);",
    "shadow-2xl": "box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);",
    "transition-colors": "transition-property: color, background-color, border-color; transition-duration: 150ms;",
    "transition-opacity": "transition-property: opacity; transition-duration: 150ms;",
    "transition-shadow": "transition-property: box-shadow; transition-duration: 150ms;",
    "transition-transform": "transition-property: transform; transition-duration: 150ms;",
    "ring-2": "box-shadow: 0 0 0 2px var(--sg-ring, #2563eb);",
    "outline-none": "outline: 2px solid transparent; outline-offset: 2px;",
    "sr-only": "position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border-width: 0;",
}


def _css_escape_selector(cls: str) -> str:
    return re.sub(r"([^A-Za-z0-9_-])", lambda m: "\\" + m.group(1), cls)


def _resolve_color_with_alpha(token: str) -> str | None:
    if "/" in token:
        base, alpha = token.split("/", 1)
        hex_c = _CSS_COLORS.get(base)
        if not hex_c or not hex_c.startswith("#"):
            return None
        try:
            pct = int(alpha)
        except ValueError:
            return None
        r = int(hex_c[1:3], 16)
        g = int(hex_c[3:5], 16)
        b = int(hex_c[5:7], 16)
        return f"rgba({r}, {g}, {b}, {pct / 100:.2f})"
    return _CSS_COLORS.get(token)


def _compile_single_utility(core: str) -> tuple[str, str] | None:
    """Compile un utilitaire Tailwind sans préfixe en (decl_css, child_selector_suffix)."""
    if core in _STATIC_UTILS:
        return _STATIC_UTILS[core], ""
    if core == "min-h-screen":
        return "min-height: 100vh;", ""
    if core == "h-fit":
        return "height: fit-content;", ""
    if core == "h-full":
        return "height: 100%;", ""
    if core == "w-full":
        return "width: 100%;", ""
    if core == "mx-auto":
        return "margin-left: auto; margin-right: auto;", ""
    if core == "ml-auto":
        return "margin-left: auto;", ""
    if core == "mr-auto":
        return "margin-right: auto;", ""
    if core == "-translate-y-1/2":
        return "transform: translateY(-50%);", ""
    if core == "rotate-45":
        return "transform: rotate(45deg);", ""

    if core.startswith("space-y-") and core[8:] in _SPACING_MAP:
        v = _SPACING_MAP[core[8:]]
        return f"margin-top: {v};", " > :not([hidden]) ~ :not([hidden])"
    if core.startswith("space-x-") and core[8:] in _SPACING_MAP:
        v = _SPACING_MAP[core[8:]]
        return f"margin-left: {v};", " > :not([hidden]) ~ :not([hidden])"
    if core == "divide-y":
        return "border-top-width: 1px; border-top-style: solid;", " > :not([hidden]) ~ :not([hidden])"
    if core.startswith("divide-") and core[7:] in _CSS_COLORS:
        c = _CSS_COLORS[core[7:]]
        return f"border-color: {c};", " > :not([hidden]) ~ :not([hidden])"

    if core.startswith("grid-cols-"):
        val = core[10:]
        if val.isdigit():
            return f"grid-template-columns: repeat({val}, minmax(0, 1fr));", ""
    if core.startswith("col-span-"):
        val = core[9:]
        if val.isdigit():
            return f"grid-column: span {val} / span {val};", ""

    for prefix, props in (
        ("p-", ("padding",)),
        ("px-", ("padding-left", "padding-right")),
        ("py-", ("padding-top", "padding-bottom")),
        ("pt-", ("padding-top",)),
        ("pr-", ("padding-right",)),
        ("pb-", ("padding-bottom",)),
        ("pl-", ("padding-left",)),
        ("mt-", ("margin-top",)),
        ("mb-", ("margin-bottom",)),
        ("my-", ("margin-top", "margin-bottom")),
        ("gap-", ("gap",)),
        ("w-", ("width",)),
        ("h-", ("height",)),
        ("min-w-", ("min-width",)),
        ("min-h-", ("min-height",)),
        ("max-h-", ("max-height",)),
        ("top-", ("top",)),
        ("right-", ("right",)),
        ("bottom-", ("bottom",)),
        ("left-", ("left",)),
    ):
        if core.startswith(prefix):
            raw = core[len(prefix):]
            val = _SPACING_MAP.get(raw)
            if val is None and raw.startswith("[") and raw.endswith("]"):
                val = raw[1:-1]
            if val is not None:
                return " ".join(f"{p}: {val};" for p in props), ""

    if core.startswith("max-w-"):
        raw = core[6:]
        val = _MAX_W_MAP.get(raw)
        if val is None and raw.startswith("[") and raw.endswith("]"):
            val = raw[1:-1]
        if val is not None:
            return f"max-width: {val};", ""

    if core.startswith("aspect-[") and core.endswith("]"):
        return f"aspect-ratio: {core[8:-1]};", ""
    if core.startswith("leading-[") and core.endswith("]"):
        return f"line-height: {core[9:-1]};", ""
    if core.startswith("tracking-[") and core.endswith("]"):
        return f"letter-spacing: {core[10:-1]};", ""

    if core.startswith("z-") and core[2:].isdigit():
        return f"z-index: {core[2:]};", ""
    if core.startswith("opacity-") and core[8:].isdigit():
        return f"opacity: {int(core[8:]) / 100:.2f};", ""

    if core.startswith("text-"):
        tok = core[5:]
        if tok in _TEXT_SIZES:
            fs, lh = _TEXT_SIZES[tok]
            return f"font-size: {fs}; line-height: {lh};", ""
        if tok.startswith("[") and tok.endswith("]"):
            return f"font-size: {tok[1:-1]};", ""
        col = _resolve_color_with_alpha(tok)
        if col:
            return f"color: {col};", ""

    if core.startswith("bg-"):
        col = _resolve_color_with_alpha(core[3:])
        if col:
            return f"background-color: {col};", ""

    if core.startswith("border-"):
        col = _resolve_color_with_alpha(core[7:])
        if col:
            return f"border-color: {col};", ""

    if core.startswith("ring-"):
        col = _resolve_color_with_alpha(core[5:])
        if col:
            return f"--sg-ring: {col};", ""

    return None


def compiler_css_statique(*sources: str) -> str:
    """Compile statiquement toutes les classes utilitaires Tailwind présentes dans les templates fournis."""
    raw_tokens: set[str] = set()
    joined = "\n".join(sources)
    for pattern in (r'class(?:Name)?\s*=\s*"([^"]+)"', r"class(?:Name)?\s*=\s*'([^']+)'"):
        for m in re.finditer(pattern, joined):
            cleaned_attr = re.sub(r"\{\{.*?\}\}|\{%.*?%\}", " ", m.group(1))
            for tok in cleaned_attr.split():
                if "{" not in tok and "}" not in tok:
                    raw_tokens.add(tok)
    for m in re.finditer(r'class(?:Name)?\s*=\s*`([^`]+)`', joined):
        cleaned = re.sub(r"\$\{[^}]+\}", " ", m.group(1))
        for tok in cleaned.split():
            raw_tokens.add(tok)
    for m in re.finditer(r'classList\.(?:add|remove|toggle)\(\s*["\']([^"\']+)["\']', joined):
        raw_tokens.add(m.group(1))

    # Toujours inclure les utilitaires dynamiques manipulés via JS ou conditions de gabarit
    raw_tokens.update({
        "hidden", "block", "flex", "inline-flex", "grid",
        "grid-cols-1", "grid-cols-2", "grid-cols-3", "grid-cols-4",
        "sm:grid-cols-2", "sm:grid-cols-3", "sm:grid-cols-4", "sm:grid-cols-12",
        "lg:grid-cols-1", "lg:grid-cols-2", "lg:grid-cols-3", "lg:grid-cols-4", "lg:grid-cols-12",
        "opacity-50", "opacity-80", "opacity-100", "text-white",
        "bg-slate-100", "text-slate-900", "text-slate-600",
        "border-emerald-200", "bg-emerald-50", "text-emerald-800",
        "border-red-200", "bg-red-50", "text-red-700", "text-red-900",
        "border-amber-200", "bg-amber-50", "text-amber-900",
        "w-2.5", "rounded-t", "bg-slate-800", "bg-blue-600", "bg-emerald-600",
        "ml-auto", "mr-auto", "max-w-[85%]", "max-w-[90%]",
    })

    breakpoints = {"sm": "640px", "md": "768px", "lg": "1024px", "xl": "1280px"}
    base_rules: list[str] = []
    pseudo_rules: list[str] = []
    media_rules: dict[str, list[str]] = {bp: [] for bp in breakpoints}

    for tok in sorted(raw_tokens):
        parts = tok.split(":")
        core = parts[-1]
        mods = parts[:-1]
        compiled = _compile_single_utility(core)
        if not compiled:
            continue
        decl, child_suffix = compiled
        sel = f".{_css_escape_selector(tok)}"
        bp_mod = None
        extra_pseudo = ""
        prefix_sel = ""
        for mod in mods:
            if mod in breakpoints:
                bp_mod = mod
            elif mod == "hover":
                extra_pseudo += ":hover"
            elif mod == "focus":
                extra_pseudo += ":focus"
            elif mod == "group-open":
                prefix_sel = "details[open] "
            elif mod == "selection":
                extra_pseudo += "::selection"
            elif mod == "dark":
                prefix_sel = "html.dark "

        full_sel = f"{prefix_sel}{sel}{extra_pseudo}{child_suffix}"
        rule = f"{full_sel} {{ {decl} }}"
        if bp_mod:
            media_rules[bp_mod].append("  " + rule)
        elif mods:
            pseudo_rules.append(rule)
        else:
            base_rules.append(rule)

    sections = [
        "/* SiteGenAI — Feuille de styles utilitaires statique (zéro dépendance CDN) */",
        "*, *::before, *::after { box-sizing: border-box; }",
        "img, svg { max-width: 100%; display: block; }",
        "button, input, select, textarea { font: inherit; color: inherit; }",
        "\n".join(base_rules),
        "\n".join(pseudo_rules),
    ]
    for bp, min_w in breakpoints.items():
        if media_rules[bp]:
            sections.append(f"@media (min-width: {min_w}) {{\n" + "\n".join(media_rules[bp]) + "\n}")
    return "\n\n".join(s for s in sections if s.strip()) + "\n"

