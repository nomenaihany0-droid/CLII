"""Parseur de texte simple indenté convertissant vers le bundle SiteGenAI."""

from __future__ import annotations

import re
from typing import Any

from ..errors import ParseError
from ..models import make_empty_bundle
from .kivy import _slugify, validate_bundle


def parse_texte_imbrique(source: str) -> dict[str, Any]:
    """Parse un fichier texte simple indenté (pages, titres, textes, listes, produits)."""
    lines = source.splitlines()
    if not any(line.strip() for line in lines):
        raise ParseError("STRUCTURE_INVALIDE", "Le document texte est vide.", ligne=1)

    bundle = make_empty_bundle()
    current_page: dict[str, Any] | None = None
    current_list: dict[str, Any] | None = None
    current_products: dict[str, Any] | None = None

    for lineno, raw in enumerate(lines, start=1):
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if "\t" in raw[: len(raw) - len(raw.lstrip(" \t"))]:
            raise ParseError("INDENTATION_INVALIDE", "Tabulations interdites ; utilisez 2 espaces.", ligne=lineno)

        spaces = len(raw) - len(raw.lstrip(" "))
        if spaces % 2 != 0:
            raise ParseError("INDENTATION_INVALIDE", "Utilisez un multiple de 2 espaces.", ligne=lineno)
        level = spaces // 2
        text = raw.strip()

        # En-têtes de métadonnées rapides (Site:, Description:, Email:, Couleur:)
        if level == 0 and ":" in text and not text.lower().startswith(("page ", "produit:")):
            key, val = [p.strip() for p in text.split(":", 1)]
            lk = key.lower()
            if lk in ("site", "nom"):
                bundle["site"]["nom"] = val
                continue
            if lk == "description":
                bundle["site"]["description"] = val
                continue
            if lk == "email":
                bundle["site"]["email"] = val
                continue
            if lk == "domaine":
                bundle["site"]["domaine"] = val
                continue
            if lk in ("accent", "couleur_accent"):
                bundle["theme"]["couleur_accent"] = val
                continue

        # Nouvelle page
        if level == 0 and (text.lower().startswith("page ") or text.startswith("# ")):
            title = text[5:].strip(": ") if text.lower().startswith("page ") else text[2:].strip()
            slug = _slugify(title)
            current_page = {
                "type": "Page",
                "id": slug,
                "slug": slug,
                "titre": title,
                "description": "",
                "mots_cles": [],
                "visible_menu": True,
                "style": {},
                "blocs": [],
                "sous_pages": [],
                "_line": lineno,
            }
            bundle["pages"].append(current_page)
            current_list = None
            current_products = None
            continue

        if current_page is None:
            current_page = {
                "type": "Page",
                "id": "accueil",
                "slug": "accueil",
                "titre": "Accueil",
                "description": "",
                "mots_cles": [],
                "visible_menu": True,
                "style": {},
                "blocs": [],
                "sous_pages": [],
                "_line": lineno,
            }
            bundle["pages"].append(current_page)

        if text.startswith("- "):
            item_val = text[2:].strip()
            # Produit format: - Nom | 12.50 | Description
            if "|" in item_val:
                parts = [p.strip() for p in item_val.split("|")]
                if current_products is None:
                    current_products = {
                        "type": "Produits",
                        "nom": "Catalogue",
                        "composant": None,
                        "props": {"titre": "Nos offres", "colonnes": 3},
                        "style": {},
                        "enfants": [],
                        "_line": lineno,
                    }
                    current_page["blocs"].append(current_products)
                current_products["enfants"].append({
                    "type": "Produit",
                    "nom": parts[0],
                    "composant": None,
                    "props": {
                        "nom": parts[0],
                        "prix": parts[1] if len(parts) > 1 else "0",
                        "description": parts[2] if len(parts) > 2 else "",
                    },
                    "style": {},
                    "enfants": [],
                    "_line": lineno,
                })
                continue

            if current_list is None:
                current_list = {
                    "type": "Liste",
                    "nom": None,
                    "composant": None,
                    "props": {"elements": []},
                    "style": {},
                    "enfants": [],
                    "_line": lineno,
                }
                current_page["blocs"].append(current_list)
            current_list["props"]["elements"].append(item_val)
            continue

        current_list = None
        current_products = None

        if level == 1 and len(text) < 90 and not text.endswith("."):
            if not current_page["blocs"]:
                current_page["blocs"].append({
                    "type": "Hero",
                    "nom": None,
                    "composant": None,
                    "props": {"titre": text, "sous_titre": bundle["site"]["slogan"], "bouton_texte": "Découvrir", "bouton_lien": "#contact"},
                    "style": {},
                    "enfants": [],
                    "_line": lineno,
                })
            else:
                current_page["blocs"].append({
                    "type": "Titre",
                    "nom": None,
                    "composant": None,
                    "props": {"texte": text, "niveau": 2},
                    "style": {},
                    "enfants": [],
                    "_line": lineno,
                })
        else:
            current_page["blocs"].append({
                "type": "Texte",
                "nom": None,
                "composant": None,
                "props": {"contenu": text},
                "style": {},
                "enfants": [],
                "_line": lineno,
            })

    return validate_bundle(bundle)
