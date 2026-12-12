"""Gestion multilingue (barre des langues & matching CSV ID, Anglais, Français, Espagnol, ..., Portugais)."""

from __future__ import annotations

import copy
import csv
import io
import re
from typing import Any

LANG_ALIAS_MAP: dict[str, tuple[str, str]] = {
    "en": ("en", "Anglais"),
    "anglais": ("en", "Anglais"),
    "english": ("en", "Anglais"),
    "fr": ("fr", "Français"),
    "français": ("fr", "Français"),
    "francais": ("fr", "Français"),
    "french": ("fr", "Français"),
    "es": ("es", "Espagnol"),
    "espagnol": ("es", "Espagnol"),
    "español": ("es", "Espagnol"),
    "spanish": ("es", "Espagnol"),
    "pt": ("pt", "Portugais"),
    "portugais": ("pt", "Portugais"),
    "português": ("pt", "Portugais"),
    "portugues": ("pt", "Portugais"),
    "portuguese": ("pt", "Portugais"),
    "de": ("de", "Allemand"),
    "allemand": ("de", "Allemand"),
    "german": ("de", "Allemand"),
    "deutsch": ("de", "Allemand"),
    "it": ("it", "Italien"),
    "italien": ("it", "Italien"),
    "italian": ("it", "Italien"),
    "italiano": ("it", "Italien"),
    "ar": ("ar", "Arabe"),
    "arabe": ("ar", "Arabe"),
    "arabic": ("ar", "Arabe"),
    "nl": ("nl", "Néerlandais"),
    "néerlandais": ("nl", "Néerlandais"),
    "dutch": ("nl", "Néerlandais"),
}

_TRANSLATABLE_PROPS = {
    "titre",
    "sous_titre",
    "texte",
    "contenu",
    "bouton_texte",
    "bouton_secondaire_texte",
    "label",
    "nom",
    "description",
    "categorie",
    "badge",
    "unite",
    "legende",
    "alt",
    "question",
    "reponse",
    "commentaire",
    "resultat",
    "horaires",
    "placeholder",
    "cible",
    "label_mensuel",
    "label_annuel",
    "colonne_nous",
    "colonne_autre",
    "nous",
    "autre",
    "detail",
    "role",
    "bio",
    "specialite",
    "secteur",
    "citation",
}


def normaliser_colonne_langue(header_name: str) -> tuple[str, str]:
    """Normalise un nom de colonne CSV (ex: 'Français' -> ('fr', 'Français'))."""
    raw = header_name.strip()
    low = raw.lower()
    if low in LANG_ALIAS_MAP:
        return LANG_ALIAS_MAP[low]
    slug = re.sub(r"[^a-z0-9]+", "", low)[:6] or "lang"
    return slug, raw


def parser_csv_traductions(csv_text: str, existing_i18n: dict[str, Any] | None = None) -> dict[str, Any]:
    """Parse un CSV au format `ID, Anglais, Français, Espagnol, ..., Portugais`."""
    cleaned = (csv_text or "").lstrip("\ufeff").strip()
    if not cleaned:
        return copy.deepcopy(existing_i18n) if existing_i18n else {"actif": False, "langue_defaut": "fr", "langues": [], "entrees": {}}

    # Détection simple du séparateur (, ou ;)
    first_line = cleaned.splitlines()[0]
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","

    reader = csv.reader(io.StringIO(cleaned), delimiter=delimiter)
    rows = [r for r in reader if any(cell.strip() for cell in r)]
    if not rows:
        return {"actif": False, "langue_defaut": "fr", "langues": [], "entrees": {}}

    headers = [h.strip() for h in rows[0]]
    if len(headers) < 2:
        raise ValueError("Le CSV doit contenir au moins une colonne ID et une colonne de langue (ex: ID,Anglais,Français).")

    lang_cols: list[tuple[int, str, str]] = []
    seen_codes: set[str] = set()
    for col_idx, col_name in enumerate(headers[1:], start=1):
        if not col_name:
            continue
        code, label = normaliser_colonne_langue(col_name)
        if code in seen_codes:
            code = f"{code}{col_idx}"
        seen_codes.add(code)
        lang_cols.append((col_idx, code, label))

    entrees: dict[str, dict[str, str]] = {}
    for row in rows[1:]:
        row_id = row[0].strip() if row else ""
        if not row_id:
            continue
        entry: dict[str, str] = {}
        for col_idx, code, _ in lang_cols:
            entry[code] = row[col_idx].strip() if col_idx < len(row) else ""
        entrees[row_id] = entry

    langues = [{"code": code, "nom": label} for _, code, label in lang_cols]
    default_lang = (existing_i18n or {}).get("langue_defaut")
    valid_codes = [l["code"] for l in langues]
    if default_lang not in valid_codes:
        default_lang = "fr" if "fr" in valid_codes else (valid_codes[0] if valid_codes else "fr")

    return {
        "actif": len(langues) >= 1,
        "langue_defaut": default_lang,
        "langues": langues,
        "entrees": entrees,
    }


def exporter_csv_traductions(i18n_data: dict[str, Any]) -> str:
    """Exporte la table multilingue au format CSV standard `ID,Anglais,Français,...`."""
    langues = i18n_data.get("langues", []) or [{"code": "en", "nom": "Anglais"}, {"code": "fr", "nom": "Français"}]
    entrees = i18n_data.get("entrees", {}) or {}

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["ID"] + [l.get("nom") or l.get("code") for l in langues])
    for row_id, values in entrees.items():
        writer.writerow([row_id] + [values.get(l["code"], "") for l in langues])
    return buf.getvalue()


def _build_reverse_lookup(entrees: dict[str, dict[str, str]]) -> dict[str, str]:
    """Indexe chaque texte connu vers son ID CSV pour matching automatique."""
    rev: dict[str, str] = {}
    for row_id, translations in entrees.items():
        for txt in translations.values():
            clean = (txt or "").strip()
            if clean and clean not in rev:
                rev[clean] = row_id
    return rev


def resoudre_texte_i18n(
    valeur: str,
    i18n_data: dict[str, Any] | None,
    lang_code: str,
    reverse_lookup: dict[str, str] | None = None,
) -> str:
    """Résout un texte par ID explicite (@t:ID / {t:ID} / ID exact) ou matching sur le texte CSV."""
    if not valeur or not isinstance(valeur, str) or not i18n_data:
        return valeur
    entrees = i18n_data.get("entrees") or {}
    if not entrees:
        return valeur

    s = valeur.strip()
    key: str | None = None

    if s.startswith("@t:"):
        key = s[3:].strip()
    elif s.startswith("{{t:") and s.endswith("}}"):
        key = s[4:-2].strip()
    elif s.startswith("{t:") and s.endswith("}"):
        key = s[3:-1].strip()
    elif s in entrees:
        key = s
    else:
        rev = reverse_lookup if reverse_lookup is not None else _build_reverse_lookup(entrees)
        if s in rev:
            key = rev[s]

    if not key or key not in entrees:
        return valeur

    trans = entrees[key]
    if trans.get(lang_code):
        return trans[lang_code]
    default_lang = i18n_data.get("langue_defaut", "fr")
    if trans.get(default_lang):
        return trans[default_lang]
    for v in trans.values():
        if v:
            return v
    return valeur


def traduire_bundle(bundle: dict[str, Any], lang_code: str | None = None) -> tuple[dict[str, Any], str]:
    """Retourne une copie du bundle traduite dans lang_code ainsi que le code actif."""
    i18n = bundle.get("i18n") or {}
    langues = i18n.get("langues") or []
    valid_codes = [l.get("code") for l in langues if l.get("code")]
    default_code = i18n.get("langue_defaut") or bundle.get("site", {}).get("langue", "fr")
    if valid_codes:
        active = lang_code if (lang_code and lang_code in valid_codes) else (
            default_code if default_code in valid_codes else valid_codes[0]
        )
    else:
        active = lang_code or default_code or "fr"

    entrees = i18n.get("entrees") or {}
    if not entrees:
        clone = copy.deepcopy(bundle)
        clone.setdefault("site", {})["langue"] = active
        return clone, active

    clone = copy.deepcopy(bundle)
    rev = _build_reverse_lookup(entrees)

    def _tr(val: Any) -> Any:
        if isinstance(val, str):
            return resoudre_texte_i18n(val, i18n, active, reverse_lookup=rev)
        return val

    site = clone.get("site", {})
    for sk in ("slogan", "description", "nom"):
        if site.get(sk):
            site[sk] = _tr(site[sk])
    site["langue"] = active

    def _tr_block(blk: dict[str, Any]) -> None:
        props = blk.get("props", {}) or {}
        for k in list(props.keys()):
            if k in _TRANSLATABLE_PROPS and isinstance(props[k], str):
                props[k] = _tr(props[k])
            elif k in ("elements", "items", "points") and isinstance(props[k], list):
                props[k] = [_tr(el) for el in props[k]]
        if blk.get("type") in ("Produit", "Champ", "Carte", "Plan", "Metrique", "Critere", "Membre", "Partenaire") and isinstance(blk.get("nom"), str):
            blk["nom"] = _tr(blk["nom"])
        for child in blk.get("enfants", []):
            _tr_block(child)

    def _tr_page(page: dict[str, Any]) -> None:
        for pk in ("titre", "description"):
            if page.get(pk):
                page[pk] = _tr(page[pk])
        for blk in page.get("blocs", []):
            _tr_block(blk)
        for sp in page.get("sous_pages", []):
            _tr_page(sp)

    for page in clone.get("pages", []):
        _tr_page(page)

    kb = clone.get("base_connaissance", [])
    for item in kb:
        if item.get("titre"):
            item["titre"] = _tr(item["titre"])
        if item.get("contenu"):
            item["contenu"] = _tr(item["contenu"])

    cb = clone.get("chatbot", {})
    if cb.get("message_accueil"):
        cb["message_accueil"] = _tr(cb["message_accueil"])
    if isinstance(cb.get("suggestions"), list):
        cb["suggestions"] = [_tr(s) for s in cb["suggestions"]]
    bulle = clone.get("bulle_discussion", {})
    if bulle.get("label"):
        bulle["label"] = _tr(bulle["label"])

    return clone, active


_UI_DEFAULTS: dict[str, dict[str, str]] = {
    "fr": {
        "contact_cta": "Nous contacter",
        "owner_space": "Administration",
        "rights": "Tous droits réservés.",
        "quote_estimate": "Estimation exacte",
        "chat_subtitle": "Réponses instantanées basées sur le site",
        "chat_placeholder": "Votre question...",
        "send": "Envoyer",
        "lang_label": "Langue",
        "monthly": "Mensuel",
        "yearly": "Annuel",
        "recommended": "Recommandée",
        "legal_notices": "Mentions légales",
        "privacy_policy": "Confidentialité (RGPD)",
        "terms": "CGU / CGV",
    },
    "en": {
        "contact_cta": "Contact us",
        "owner_space": "Admin Panel",
        "rights": "All rights reserved.",
        "quote_estimate": "Exact estimate",
        "chat_subtitle": "Instant answers based on this website",
        "chat_placeholder": "Ask a question...",
        "send": "Send",
        "lang_label": "Language",
        "monthly": "Monthly",
        "yearly": "Annual",
        "recommended": "Recommended",
        "legal_notices": "Legal Notice",
        "privacy_policy": "Privacy Policy (GDPR)",
        "terms": "Terms of Service",
    },
    "es": {
        "contact_cta": "Contáctenos",
        "owner_space": "Administración",
        "rights": "Todos los derechos reservados.",
        "quote_estimate": "Estimación exacta",
        "chat_subtitle": "Respuestas instantáneas basadas en el sitio",
        "chat_placeholder": "Su pregunta...",
        "send": "Enviar",
        "lang_label": "Idioma",
        "monthly": "Mensual",
        "yearly": "Anual",
        "recommended": "Recomendado",
        "legal_notices": "Aviso legal",
        "privacy_policy": "Privacidad (RGPD)",
        "terms": "Términos y condiciones",
    },
    "pt": {
        "contact_cta": "Contate-nos",
        "owner_space": "Administração",
        "rights": "Todos os direitos reservados.",
        "quote_estimate": "Estimativa exata",
        "chat_subtitle": "Respostas instantâneas baseadas no site",
        "chat_placeholder": "Sua pergunta...",
        "send": "Enviar",
        "lang_label": "Idioma",
        "monthly": "Mensal",
        "yearly": "Anual",
        "recommended": "Recomendado",
        "legal_notices": "Aviso legal",
        "privacy_policy": "Privacidade (LGPD/RGPD)",
        "terms": "Termos de uso",
    },
    "de": {
        "contact_cta": "Kontakt",
        "owner_space": "Administration",
        "rights": "Alle Rechte vorbehalten.",
        "quote_estimate": "Genaue Schätzung",
        "chat_subtitle": "Sofortige Antworten basierend auf der Website",
        "chat_placeholder": "Ihre Frage...",
        "send": "Senden",
        "lang_label": "Sprache",
        "monthly": "Monatlich",
        "yearly": "Jährlich",
        "recommended": "Empfohlen",
        "legal_notices": "Impressum",
        "privacy_policy": "Datenschutz (DSGVO)",
        "terms": "AGB",
    },
    "it": {
        "contact_cta": "Contattaci",
        "owner_space": "Amministrazione",
        "rights": "Tutti i diritti riservati.",
        "quote_estimate": "Stima esatta",
        "chat_subtitle": "Risposte istantanee basate sul sito",
        "chat_placeholder": "La tua domanda...",
        "send": "Invia",
        "lang_label": "Lingua",
        "monthly": "Mensile",
        "yearly": "Annuale",
        "recommended": "Consigliato",
        "legal_notices": "Note legali",
        "privacy_policy": "Privacy (GDPR)",
        "terms": "Termini e condizioni",
    },
}


def obtenir_libelles_ui(lang_code: str, i18n_data: dict[str, Any] | None = None) -> dict[str, str]:
    """Retourne les libellés d'interface traduits (avec surcharge CSV possible via ui_<cle>)."""
    base = dict(_UI_DEFAULTS.get(lang_code, _UI_DEFAULTS["fr"]))
    if i18n_data and i18n_data.get("entrees"):
        for k in list(base.keys()):
            csv_key = f"ui_{k}"
            if csv_key in i18n_data["entrees"]:
                base[k] = resoudre_texte_i18n(csv_key, i18n_data, lang_code)
    return base


def extraire_csv_depuis_bundle(
    bundle: dict[str, Any],
    colonnes: list[str] | None = None,
) -> str:
    """Extrait tous les textes du site vers un fichier CSV prêt à traduire."""
    cols = colonnes or ["Anglais", "Français", "Espagnol", "Portugais"]
    langues = []
    for c in cols:
        code, nom = normaliser_colonne_langue(c)
        langues.append({"code": code, "nom": nom})

    src_lang = bundle.get("site", {}).get("langue", "fr")
    entrees: dict[str, dict[str, str]] = {}

    def _add(row_id: str, text: Any) -> None:
        if not isinstance(text, str) or not text.strip():
            return
        clean_id = re.sub(r"[^a-zA-Z0-9_]+", "_", row_id.lower()).strip("_")
        if not clean_id or clean_id in entrees:
            return
        entrees[clean_id] = {l["code"]: (text.strip() if l["code"] == src_lang else "") for l in langues}

    site = bundle.get("site", {})
    _add("site_slogan", site.get("slogan", ""))
    _add("site_description", site.get("description", ""))

    for p_idx, page in enumerate(bundle.get("pages", []), start=1):
        pslug = page.get("slug", f"page{p_idx}")
        _add(f"{pslug}_titre", page.get("titre", ""))
        _add(f"{pslug}_description", page.get("description", ""))
        for b_idx, blk in enumerate(page.get("blocs", []), start=1):
            btype = blk.get("type", "bloc").lower()
            props = blk.get("props", {}) or {}
            for pk in ("titre", "sous_titre", "texte", "contenu", "bouton_texte", "description", "commentaire"):
                if props.get(pk):
                    _add(f"{pslug}_{btype}{b_idx}_{pk}", props[pk])
            for c_idx, child in enumerate(blk.get("enfants", []), start=1):
                cprops = child.get("props", {}) or {}
                for ck in ("nom", "titre", "sous_titre", "description", "texte", "question", "reponse", "label", "badge", "bouton_texte"):
                    if cprops.get(ck):
                        _add(f"{pslug}_{btype}{b_idx}_item{c_idx}_{ck}", cprops[ck])

    return exporter_csv_traductions({"langues": langues, "entrees": entrees})
