"""Point d'entrée unifié des parseurs et exportateurs (aller-retour Kivy/Texte/JSON)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..errors import ParseError
from .json_parser import parse_json_site
from .kivy import parse_kivy
from .kivy_v7 import fix_kivy_v7_source, is_kivy_v7_source, parse_kivy_v7
from .texte import parse_texte_imbrique


def _format_scalar(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, list):
        return json.dumps(val, ensure_ascii=False)
    s = str(val)
    if s == "" or any(ch in s for ch in (":", "#", "\n")) or s.startswith((" ", "-", '"', "'")):
        return json.dumps(s, ensure_ascii=False)
    return s


def export_kivy(bundle: dict[str, Any]) -> str:
    """Exporte un bundle canonique au format DSL Kivy (round-trip)."""
    lines: list[str] = []

    def _emit_dict_section(title: str, data: dict[str, Any]) -> None:
        if not data:
            return
        lines.append(f"{title}:")
        for k, v in data.items():
            if v is None or v == "" or v == [] or v == {}:
                continue
            lines.append(f"  {k}: {_format_scalar(v)}")
        lines.append("")

    _emit_dict_section("Site", bundle.get("site", {}))
    _emit_dict_section("Theme", bundle.get("theme", {}))

    for cname, cdata in bundle.get("composants", {}).items():
        base = cdata.get("type_base", "Generique")
        lines.append(f"Composant {cname}@{base}:")
        for k, v in cdata.get("style", {}).items():
            lines.append(f"  {k}: {_format_scalar(v)}")
        lines.append("")

    vars_dict = bundle.get("variables", {})
    if vars_dict:
        lines.append("Variables:")
        for vname, vinfo in vars_dict.items():
            lines.append(f"  Variable {vname}:")
            if isinstance(vinfo, dict):
                for k in ("valeur", "unite", "description"):
                    if vinfo.get(k):
                        lines.append(f"    {k}: {_format_scalar(vinfo[k])}")
            else:
                lines.append(f"    valeur: {_format_scalar(vinfo)}")
        lines.append("")

    kb = bundle.get("base_connaissance", [])
    if kb:
        lines.append("BaseConnaissance:")
        for idx, item in enumerate(kb, start=1):
            titre = item.get("titre", f"Entree{idx}")
            lines.append(f"  Entree {titre}:")
            if item.get("categorie"):
                lines.append(f"    categorie: {_format_scalar(item['categorie'])}")
            lines.append(f"    contenu: {_format_scalar(item.get('contenu', ''))}")
        lines.append("")

    _emit_dict_section("CataloguePhotos", {k: v.get("url", "") if isinstance(v, dict) else v for k, v in (bundle.get("catalogue_photos") or {}).items()})
    _emit_dict_section("SEO", bundle.get("seo", {}))
    _emit_dict_section("Analytics", bundle.get("analytics", {}))
    _emit_dict_section("ReseauxSociaux", bundle.get("reseaux_sociaux", {}))
    _emit_dict_section("Chatbot", bundle.get("chatbot", {}))
    _emit_dict_section("BulleDiscussion", bundle.get("bulle_discussion", {}))
    _emit_dict_section("Dashboard", bundle.get("dashboard", {}))
    _emit_dict_section("Legales", bundle.get("legales", {}))
    _emit_dict_section("Securite", bundle.get("securite", {}))
    _emit_dict_section("Integrations", bundle.get("integrations", {}))

    def _emit_block(blk: dict[str, Any], indent: int) -> None:
        pad = "  " * indent
        btype = blk.get("type", "Texte")
        name_part = f" {blk['nom']}" if blk.get("nom") else ""
        comp_part = f"@{blk['composant']}" if blk.get("composant") else ""
        lines.append(f"{pad}{btype}{name_part}{comp_part}:")
        for k, v in blk.get("props", {}).items():
            if k == "elements" and isinstance(v, list):
                lines.append(f"{pad}  Elements:")
                for el in v:
                    lines.append(f"{pad}    - {_format_scalar(el)}")
            else:
                lines.append(f"{pad}  {k}: {_format_scalar(v)}")
        if blk.get("style"):
            lines.append(f"{pad}  Style:")
            for sk, sv in blk["style"].items():
                lines.append(f"{pad}    {sk}: {_format_scalar(sv)}")
        for child in blk.get("enfants", []):
            _emit_block(child, indent + 1)

    def _emit_page(page: dict[str, Any], indent: int = 0) -> None:
        pad = "  " * indent
        lines.append(f"{pad}Page {page.get('titre', 'Page')}:")
        for pk in ("slug", "description", "mots_cles", "visible_menu"):
            if pk in page and page[pk] not in ("", [], None):
                lines.append(f"{pad}  {pk}: {_format_scalar(page[pk])}")
        for blk in page.get("blocs", []):
            _emit_block(blk, indent + 1)
        for sp in page.get("sous_pages", []):
            _emit_page(sp, indent + 1)
        if indent == 0:
            lines.append("")

    for page in bundle.get("pages", []):
        _emit_page(page, 0)

    return "\n".join(lines).strip() + "\n"


def export_json(bundle: dict[str, Any]) -> str:
    """Exporte le bundle au format JSON formaté."""
    return json.dumps(bundle, ensure_ascii=False, indent=2) + "\n"


def export_texte(bundle: dict[str, Any]) -> str:
    """Exporte un résumé lisible au format texte simple indenté."""
    site = bundle.get("site", {})
    lines = [
        f"Site: {site.get('nom', 'Mon Entreprise')}",
        f"Description: {site.get('description', '')}",
        f"Email: {site.get('email', '')}",
        "",
    ]
    for page in bundle.get("pages", []):
        lines.append(f"Page {page.get('titre', 'Accueil')}:")
        for blk in page.get("blocs", []):
            p = blk.get("props", {})
            if blk["type"] == "Hero":
                lines.append(f"  {p.get('titre', '')}")
                if p.get("sous_titre"):
                    lines.append(f"  {p['sous_titre']}")
            elif blk["type"] == "Titre":
                lines.append(f"  {p.get('texte', '')}")
            elif blk["type"] == "Texte":
                lines.append(f"  {p.get('contenu') or p.get('texte', '')}")
            elif blk["type"] == "Liste":
                for el in p.get("elements", []):
                    lines.append(f"  - {el}")
            elif blk["type"] == "Produits":
                for prod in blk.get("enfants", []):
                    pp = prod.get("props", {})
                    lines.append(f"  - {pp.get('nom', '')} | {pp.get('prix', '0')} | {pp.get('description', '')}")
            elif blk["type"] in ("Cartes", "Grille"):
                if p.get("titre"):
                    lines.append(f"  {p['titre']}")
                for card in blk.get("enfants", []):
                    cp = card.get("props", {})
                    lines.append(f"  - {cp.get('titre') or card.get('nom', '')}: {cp.get('description') or cp.get('texte', '')}")
                    for el in cp.get("elements") or cp.get("items") or cp.get("points") or []:
                        lines.append(f"    * {el}")
            elif blk["type"] == "Tarifs":
                if p.get("titre"):
                    lines.append(f"  {p['titre']}")
                for plan in blk.get("enfants", []):
                    pp = plan.get("props", {})
                    lines.append(f"  - {pp.get('nom', '')}: {pp.get('prix_mensuel') or pp.get('prix', '')}")
            elif blk["type"] == "Statistiques":
                for m in blk.get("enfants", []):
                    mp = m.get("props", {})
                    lines.append(f"  - {mp.get('valeur', '')} {mp.get('unite', '')}: {mp.get('label', '')}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def parse_source(source: str, fmt: str = "auto", smart_mobile: bool = False) -> dict[str, Any]:
    """Détecte automatiquement ou utilise le format demandé ('kivy', 'kivy_v7', 'texte', 'json')."""
    fmt_clean = fmt.lower().strip()
    if fmt_clean == "json":
        return parse_json_site(source)
    if fmt_clean == "kivy_v7":
        return parse_kivy_v7(source, smart_mobile=smart_mobile)
    if fmt_clean == "kivy":
        if is_kivy_v7_source(source):
            return parse_kivy_v7(source, smart_mobile=smart_mobile)
        return parse_kivy(source)
    if fmt_clean in ("texte", "text", "txt"):
        return parse_texte_imbrique(source)

    stripped = source.lstrip()
    if stripped.startswith("{"):
        return parse_json_site(source)

    if is_kivy_v7_source(source):
        return parse_kivy_v7(source, smart_mobile=smart_mobile)

    # Si présence de blocs DSL typiques (v1-v3)
    kivy_markers = (
        "Theme:", "Hero:", "Variables:", "Chatbot:", "Devis:", "Produits:",
        "BaseConnaissance:", "Langues:", "Traductions:", "Tarifs:", "Comparatif:",
        "Equipe:", "Partenaires:", "Statistiques:", "Legales:", "Securite:", "Integrations:",
    )
    if any(marker in source for marker in kivy_markers):
        return parse_kivy(source)
    return parse_texte_imbrique(source)


def parse_file(path: str | Path, fmt: str = "auto", smart_mobile: bool = False) -> dict[str, Any]:
    """Lit et parse un fichier source sur disque."""
    file_path = Path(path)
    if not file_path.exists():
        raise ParseError("FICHIER_INTROUVABLE", f"Fichier introuvable: {file_path}")
    content = file_path.read_text(encoding="utf-8")
    if fmt == "auto":
        ext = file_path.suffix.lower()
        if ext == ".json":
            fmt = "json"
        elif ext in (".kivy", ".kv", ".sg"):
            fmt = "kivy"
        elif ext in (".txt", ".text"):
            fmt = "texte"
    bundle = parse_source(content, fmt=fmt, smart_mobile=smart_mobile)
    csv_ref = (bundle.get("i18n") or {}).get("fichier_csv")
    if csv_ref:
        csv_path = Path(csv_ref)
        if not csv_path.is_absolute():
            csv_path = file_path.parent / csv_path
        if not csv_path.exists():
            raise ParseError("FICHIER_INTROUVABLE", f"Fichier CSV de traductions introuvable: {csv_path}", champ="fichier_csv")
        from ..i18n import parser_csv_traductions
        parsed_i18n = parser_csv_traductions(csv_path.read_text(encoding="utf-8"), existing_i18n=bundle.get("i18n"))
        parsed_i18n["fichier_csv"] = str(csv_ref)
        bundle["i18n"] = parsed_i18n
    return bundle


__all__ = [
    "parse_kivy",
    "parse_kivy_v7",
    "fix_kivy_v7_source",
    "is_kivy_v7_source",
    "parse_texte_imbrique",
    "parse_json_site",
    "parse_source",
    "parse_file",
    "export_kivy",
    "export_json",
    "export_texte",
]
