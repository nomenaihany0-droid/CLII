"""Parseur et exportateur JSON canonique pour SiteGenAI."""

from __future__ import annotations

import json
from typing import Any

from ..errors import ParseError
from ..models import make_empty_bundle
from .kivy import validate_bundle


def parse_json_site(source: str | dict[str, Any]) -> dict[str, Any]:
    """Parse et normalise un bundle JSON en structure SiteGenAI validée."""
    if isinstance(source, str):
        try:
            data = json.loads(source)
        except json.JSONDecodeError as exc:
            raise ParseError(
                code="JSON_INVALIDE",
                message=f"JSON invalide: {exc.msg}",
                ligne=exc.lineno,
            ) from exc
    elif isinstance(source, dict):
        data = source
    else:
        raise ParseError("JSON_INVALIDE", "Source JSON attendue (str ou dict).")

    if not isinstance(data, dict):
        raise ParseError("JSON_INVALIDE", "La racine JSON doit être un objet.")

    bundle = make_empty_bundle()
    for key in (
        "theme",
        "site",
        "seo",
        "analytics",
        "reseaux_sociaux",
        "chatbot",
        "bulle_discussion",
        "dashboard",
        "i18n",
    ):
        if key in data and isinstance(data[key], dict):
            bundle[key].update(data[key])

    for key in ("composants", "variables", "catalogue_photos"):
        if key in data and isinstance(data[key], dict):
            bundle[key] = dict(data[key])

    if "base_connaissance" in data and isinstance(data["base_connaissance"], list):
        bundle["base_connaissance"] = list(data["base_connaissance"])

    if "pages" in data:
        if not isinstance(data["pages"], list):
            raise ParseError("STRUCTURE_INVALIDE", "Le champ 'pages' doit être une liste.", champ="pages")
        bundle["pages"] = data["pages"]

    return validate_bundle(bundle)
