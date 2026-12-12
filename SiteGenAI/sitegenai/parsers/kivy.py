"""Parseur strict pour la syntaxe imbriquée style Kivy (indentation 2 espaces)."""

from __future__ import annotations

import json
import re
from typing import Any

from ..errors import ParseError
from ..formules import extraire_variables_formule
from ..models import (
    ANIMATIONS_AUTORISEES,
    BLOCK_ALLOWED_PROPS,
    BLOCK_TYPES,
    DECLENCHEURS_AUTORISES,
    ROOT_SECTIONS,
    STYLE_ALLOWED_PROPS,
    make_empty_bundle,
)

from ..security import is_safe_url

SECTION_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)(?:\s+([^:@]+?))?(?:@([A-Za-z_][A-Za-z0-9_]*))?\s*:\s*$")
KV_RE = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(.*)$")


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return slug or "page"


def _parse_scalar(raw: str) -> Any:
    val = raw.strip()
    if val == "":
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    low = val.lower()
    if low == "true" or low == "oui":
        return True
    if low == "false" or low == "non":
        return False
    if val.startswith("[") and val.endswith("]"):
        try:
            return json.loads(val)
        except json.JSONDecodeError:
            inner = val[1:-1].strip()
            if not inner:
                return []
            return [_parse_scalar(part) for part in inner.split(",")]
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    if re.fullmatch(r"-?\d+\.\d+", val):
        return val  # Conserver en string exacte pour Decimal
    return val


def _strip_comment(line: str) -> str:
    in_quote: str | None = None
    for idx, ch in enumerate(line):
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
        elif ch == "#" and in_quote is None:
            return line[:idx]
    return line


def _tokenize_lines(source: str) -> list[tuple[int, int, str]]:
    """Valide l'indentation exacte de 2 espaces et retourne (ligne, niveau, texte)."""
    tokens: list[tuple[int, int, str]] = []
    prev_level = 0
    for lineno, raw_line in enumerate(source.splitlines(), start=1):
        stripped_comment = _strip_comment(raw_line).rstrip()
        if not stripped_comment.strip():
            continue
        if "\t" in raw_line[: len(raw_line) - len(raw_line.lstrip(" \t"))]:
            raise ParseError(
                code="INDENTATION_INVALIDE",
                message="Les tabulations sont interdites pour l'indentation ; utilisez exactement 2 espaces par niveau.",
                ligne=lineno,
            )
        spaces = len(stripped_comment) - len(stripped_comment.lstrip(" "))
        if spaces % 2 != 0:
            raise ParseError(
                code="INDENTATION_INVALIDE",
                message=f"Indentation invalide ({spaces} espaces). Utilisez un multiple exact de 2 espaces.",
                ligne=lineno,
            )
        level = spaces // 2
        if level > prev_level + 1:
            raise ParseError(
                code="INDENTATION_INVALIDE",
                message=f"Saut d'indentation excessif (niveau {prev_level} vers {level}).",
                ligne=lineno,
            )
        content = stripped_comment.strip()
        tokens.append((lineno, level, content))
        prev_level = level
    return tokens


def _parse_block_tree(
    tokens: list[tuple[int, int, str]],
    start_idx: int,
    expected_level: int,
) -> tuple[dict[str, Any], int]:
    """Parse récursivement un bloc ou une section à expected_level."""
    lineno, level, content = tokens[start_idx]
    m_sec = SECTION_RE.match(content)
    if m_sec:
        kind, name, ref = m_sec.group(1), m_sec.group(2), m_sec.group(3)
    else:
        m_kv_head = KV_RE.match(content)
        has_children = (start_idx + 1 < len(tokens)) and (tokens[start_idx + 1][1] > expected_level)
        if m_kv_head and has_children:
            kind = m_kv_head.group(1)
            name = str(_parse_scalar(m_kv_head.group(2)))
            ref = None
        else:
            raise ParseError(
                code="STRUCTURE_INVALIDE",
                message=f"Déclaration de bloc ou section attendue (ex: 'Hero:' ou 'Page Accueil:'), trouvé: '{content}'",
                ligne=lineno,
            )
    node: dict[str, Any] = {
        "_kind": kind,
        "_name": name.strip() if name else None,
        "_ref": ref.strip() if ref else None,
        "_line": lineno,
        "props": {},
        "list_items": [],
        "children": [],
    }
    idx = start_idx + 1
    while idx < len(tokens):
        c_line, c_level, c_text = tokens[idx]
        if c_level <= expected_level:
            break
        if c_level != expected_level + 1:
            raise ParseError(
                code="INDENTATION_INVALIDE",
                message=f"Niveau d'indentation inattendu ({c_level * 2} espaces).",
                ligne=c_line,
            )
        if c_text.startswith("- "):
            node["list_items"].append((c_line, _parse_scalar(c_text[2:])))
            idx += 1
            continue
        if SECTION_RE.match(c_text):
            child, idx = _parse_block_tree(tokens, idx, c_level)
            node["children"].append(child)
            continue
        m_kv = KV_RE.match(c_text)
        if m_kv:
            key, raw_val = m_kv.group(1), m_kv.group(2)
            node["props"][key] = (c_line, _parse_scalar(raw_val))
            idx += 1
            continue
        raise ParseError(
            code="STRUCTURE_INVALIDE",
            message=f"Ligne non reconnue: '{c_text}' (attendu 'cle: valeur' ou 'SousBloc:')",
            ligne=c_line,
        )
    return node, idx


def _extract_props_dict(node: dict[str, Any]) -> dict[str, Any]:
    return {k: val for k, (_, val) in node["props"].items()}


def _build_block(
    node: dict[str, Any],
    composants: dict[str, Any],
    parent_type: str | None,
) -> dict[str, Any]:
    kind = node["_kind"]
    lineno = node["_line"]
    name = node["_name"]
    comp_ref = node["_ref"]

    if kind not in BLOCK_TYPES:
        raise ParseError(
            code="TYPE_INCONNU",
            message=f"Type de bloc inconnu: '{kind}'.",
            champ=kind,
            ligne=lineno,
        )

    # Règles d'imbrication strictes
    if kind == "Produit" and parent_type != "Produits":
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Produit' doit être placé directement sous 'Produits:'.",
            champ="Produit",
            ligne=lineno,
        )
    if kind == "Champ" and parent_type != "Devis":
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Champ' doit être placé directement sous 'Devis:'.",
            champ="Champ",
            ligne=lineno,
        )
    if kind == "Question" and parent_type != "FAQ":
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Question' doit être placé directement sous 'FAQ:'.",
            champ="Question",
            ligne=lineno,
        )
    if kind == "Carte" and parent_type not in ("Cartes", "Grille"):
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Carte' doit être placé directement sous 'Cartes:' ou 'Grille:'.",
            champ="Carte",
            ligne=lineno,
        )
    if kind == "Partenaire" and parent_type != "Partenaires":
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Partenaire' doit être placé directement sous 'Partenaires:'.",
            champ="Partenaire",
            ligne=lineno,
        )
    if kind == "Metrique" and parent_type != "Statistiques":
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Metrique' doit être placé directement sous 'Statistiques:'.",
            champ="Metrique",
            ligne=lineno,
        )
    if kind == "Plan" and parent_type != "Tarifs":
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Plan' doit être placé directement sous 'Tarifs:'.",
            champ="Plan",
            ligne=lineno,
        )
    if kind == "Critere" and parent_type != "Comparatif":
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Critere' doit être placé directement sous 'Comparatif:'.",
            champ="Critere",
            ligne=lineno,
        )
    if kind == "Membre" and parent_type != "Equipe":
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Un bloc 'Membre' doit être placé directement sous 'Equipe:'.",
            champ="Membre",
            ligne=lineno,
        )
    if kind == "Page" and parent_type not in (None, "Page"):
        raise ParseError(
            code="NESTING_INVALIDE",
            message="Une sous-page 'Page' ne peut être imbriquée que sous une autre 'Page'.",
            champ="Page",
            ligne=lineno,
        )

    if comp_ref and comp_ref not in composants:
        raise ParseError(
            code="COMPOSANT_INCONNU",
            message=f"Composant '@{comp_ref}' non déclaré dans la section Composant.",
            champ=comp_ref,
            ligne=lineno,
        )

    allowed = BLOCK_ALLOWED_PROPS[kind]
    props: dict[str, Any] = {}
    style_overrides: dict[str, Any] = {}

    for key, (p_line, val) in node["props"].items():
        if key in allowed:
            props[key] = val
        elif key in STYLE_ALLOWED_PROPS:
            style_overrides[key] = val
        else:
            raise ParseError(
                code="PROPRIETE_INTERDITE",
                message=f"Propriété '{key}' interdite sur le bloc '{kind}'.",
                champ=key,
                ligne=p_line,
            )

    # Validation animation / declencheur
    anim = props.get("animation") or style_overrides.get("animation")
    if anim is not None and anim not in ANIMATIONS_AUTORISEES:
        raise ParseError(
            code="PROPRIETE_INTERDITE",
            message=f"Animation '{anim}' inconnue. Autorisées: {', '.join(sorted(ANIMATIONS_AUTORISEES))}",
            champ="animation",
            ligne=lineno,
        )
    decl = props.get("declencheur") or style_overrides.get("declencheur")
    if decl is not None and decl not in DECLENCHEURS_AUTORISES:
        raise ParseError(
            code="PROPRIETE_INTERDITE",
            message=f"Déclencheur '{decl}' invalide. Autorisés: survol, clic, auto.",
            champ="declencheur",
            ligne=lineno,
        )

    # Construire enfants
    children_blocks: list[dict[str, Any]] = []
    sub_style: dict[str, Any] = {}
    extra_items: list[Any] = [v for _, v in node["list_items"]]

    for child in node["children"]:
        c_kind = child["_kind"]
        if c_kind == "Style":
            for s_key, (s_line, s_val) in child["props"].items():
                if s_key not in STYLE_ALLOWED_PROPS:
                    raise ParseError(
                        code="PROPRIETE_INTERDITE",
                        message=f"Propriété de style '{s_key}' interdite.",
                        champ=s_key,
                        ligne=s_line,
                    )
                sub_style[s_key] = s_val
        elif kind in ("Liste", "Carte", "Plan") and c_kind == "Elements":
            extra_items.extend(v for _, v in child["list_items"])
        else:
            children_blocks.append(_build_block(child, composants, parent_type=kind))

    if isinstance(props.get("style"), dict):
        sub_style.update(props["style"])
    sub_style.update(style_overrides)

    if extra_items and kind in ("Liste", "Carte", "Plan") and "elements" not in props:
        props["elements"] = extra_items
    elif extra_items and kind == "Galerie" and "photos" not in props:
        props["photos"] = extra_items
    elif extra_items and kind == "Partenaires" and "logos" not in props:
        props["logos"] = extra_items

    if kind == "Page":
        page_title = props.get("titre") or name or "Page"
        slug = props.get("slug") or _slugify(page_title)
        sub_pages = [c for c in children_blocks if c.get("type") == "Page"]
        blocs = [c for c in children_blocks if c.get("type") != "Page"]
        return {
            "type": "Page",
            "id": slug,
            "slug": slug,
            "titre": page_title,
            "description": props.get("description", ""),
            "mots_cles": props.get("mots_cles", []),
            "visible_menu": props.get("visible_menu", True),
            "est_legale": bool(props.get("est_legale", False)),
            "style": sub_style,
            "blocs": blocs,
            "sous_pages": sub_pages,
            "_line": lineno,
        }

    block_obj: dict[str, Any] = {
        "type": kind,
        "nom": name,
        "composant": comp_ref,
        "props": props,
        "style": sub_style,
        "enfants": children_blocks,
        "_line": lineno,
    }
    return block_obj


def validate_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    """Valide toutes les références croisées (variables, photos, composants, formules, URLs)."""
    variables = bundle.get("variables", {})
    catalogue = bundle.get("catalogue_photos", {})
    composants = bundle.get("composants", {})

    def _walk_block(blk: dict[str, Any], inherited_fields: set[str] | None = None) -> None:
        btype = blk.get("type")
        lineno = blk.get("_line")
        props = blk.get("props", {})
        comp_name = blk.get("composant")
        if comp_name and comp_name not in composants:
            raise ParseError("COMPOSANT_INCONNU", f"Composant '@{comp_name}' inconnu.", champ=comp_name, ligne=lineno)

        # Validation sécurité URLs (anti javascript: / data: / vbscript:)
        for ukey in ("bouton_lien", "bouton_secondaire_lien", "lien", "url", "photo", "image", "src", "logo", "linkedin"):
            uval = props.get(ukey)
            if isinstance(uval, str) and uval.strip() and not is_safe_url(uval):
                raise ParseError(
                    code="URL_INVALIDE",
                    message=f"URL non autorisée sur '{ukey}' (protocole dangereux).",
                    champ=ukey,
                    ligne=lineno,
                )

        # Validation photo si un catalogue est déclaré
        if catalogue:
            for pkey in ("photo",):
                pval = props.get(pkey)
                if isinstance(pval, str) and pval and not pval.startswith(("http://", "https://", "/")):
                    if pval not in catalogue:
                        raise ParseError(
                            code="PHOTO_INCONNU",
                            message=f"Photo '{pval}' absente de CataloguePhotos.",
                            champ=pkey,
                            ligne=lineno,
                        )
            for pval in props.get("photos", []) or []:
                if isinstance(pval, str) and not pval.startswith(("http://", "https://", "/")):
                    if pval not in catalogue:
                        raise ParseError(
                            code="PHOTO_INCONNU",
                            message=f"Photo '{pval}' absente de CataloguePhotos.",
                            champ="photos",
                            ligne=lineno,
                        )

        # Validation variables dans formule
        champ_names = set(inherited_fields or set())
        if btype == "Devis":
            for child in blk.get("enfants", []):
                if child.get("type") == "Champ":
                    cname = child.get("props", {}).get("nom") or child.get("nom")
                    if cname:
                        champ_names.add(str(cname))

        formule = props.get("formule")
        if isinstance(formule, str) and formule.strip():
            for var_name in extraire_variables_formule(formule):
                if var_name not in variables and var_name not in champ_names:
                    raise ParseError(
                        code="VARIABLE_INCONNUE",
                        message=f"Variable '{{{var_name}}}' utilisée dans la formule mais absente de Variables/Champs.",
                        champ=var_name,
                        ligne=lineno,
                    )

        # Validation variables dans champs texte
        for txt_key in ("titre", "sous_titre", "contenu", "texte", "description", "detail", "valeur", "commentaire"):
            tval = props.get(txt_key)
            if isinstance(tval, str) and "{" in tval:
                for var_name in extraire_variables_formule(tval):
                    if var_name not in variables:
                        raise ParseError(
                            code="VARIABLE_INCONNUE",
                            message=f"Variable '{{{var_name}}}' utilisée dans '{txt_key}' mais absente de Variables.",
                            champ=var_name,
                            ligne=lineno,
                        )

        for child in blk.get("enfants", []):
            _walk_block(child, champ_names if btype == "Devis" else inherited_fields)

    def _walk_page(page: dict[str, Any]) -> None:
        for blk in page.get("blocs", []):
            _walk_block(blk)
        for sp in page.get("sous_pages", []):
            _walk_page(sp)

    for page in bundle.get("pages", []):
        _walk_page(page)
    return bundle


def parse_kivy(source: str) -> dict[str, Any]:
    """Parse une description imbriquée Kivy-like en bundle canonique validé."""
    tokens = _tokenize_lines(source)
    if not tokens:
        raise ParseError("STRUCTURE_INVALIDE", "Le fichier source est vide.", ligne=1)

    bundle = make_empty_bundle()
    idx = 0
    while idx < len(tokens):
        lineno, level, _ = tokens[idx]
        if level != 0:
            raise ParseError("INDENTATION_INVALIDE", "Les sections racine doivent être à la colonne 0.", ligne=lineno)
        node, idx = _parse_block_tree(tokens, idx, 0)
        kind = node["_kind"]
        name = node["_name"]

        if kind not in ROOT_SECTIONS:
            raise ParseError("TYPE_INCONNU", f"Section racine inconnue: '{kind}'.", champ=kind, ligne=lineno)

        if kind == "Theme":
            if name:
                bundle["theme"]["nom"] = name
            bundle["theme"].update(_extract_props_dict(node))
        elif kind == "Composant":
            comp_name = name or node["_ref"]
            if not comp_name:
                raise ParseError("STRUCTURE_INVALIDE", "Un Composant doit avoir un nom (ex: Composant Carte@Produit:).", ligne=lineno)
            props = _extract_props_dict(node)
            for k in props:
                if k not in STYLE_ALLOWED_PROPS and k not in {"variante", "badge", "classe"}:
                    raise ParseError("PROPRIETE_INTERDITE", f"Propriété '{k}' non autorisée sur Composant.", champ=k, ligne=lineno)
            bundle["composants"][comp_name] = {
                "type_base": node["_ref"] or "Generique",
                "style": props,
            }
        elif kind == "Site":
            if name:
                bundle["site"]["nom"] = name
            bundle["site"].update(_extract_props_dict(node))
        elif kind == "Variables":
            for k, (_, v) in node["props"].items():
                bundle["variables"][k] = {"valeur": str(v), "unite": "", "description": ""}
            for child in node["children"]:
                if child["_kind"] != "Variable":
                    raise ParseError("NESTING_INVALIDE", "Seuls des blocs 'Variable' sont autorisés sous 'Variables:'.", ligne=child["_line"])
                vname = child["_name"] or _extract_props_dict(child).get("nom")
                if not vname:
                    raise ParseError("STRUCTURE_INVALIDE", "Variable sans nom.", ligne=child["_line"])
                cprops = _extract_props_dict(child)
                bundle["variables"][vname] = {
                    "valeur": str(cprops.get("valeur", "0")),
                    "unite": str(cprops.get("unite", "")),
                    "description": str(cprops.get("description", "")),
                }
        elif kind == "CataloguePhotos":
            for k, (_, v) in node["props"].items():
                bundle["catalogue_photos"][k] = {"url": str(v), "alt": k}
            for child in node["children"]:
                cprops = _extract_props_dict(child)
                pid = child["_name"] or cprops.get("id")
                if pid:
                    bundle["catalogue_photos"][str(pid)] = {
                        "url": str(cprops.get("url", "")),
                        "alt": str(cprops.get("alt", pid)),
                    }
        elif kind == "BaseConnaissance":
            for _, item in node["list_items"]:
                bundle["base_connaissance"].append({"titre": "Info", "contenu": str(item)})
            for k, (_, v) in node["props"].items():
                bundle["base_connaissance"].append({"titre": k, "contenu": str(v)})
            for child in node["children"]:
                cprops = _extract_props_dict(child)
                bundle["base_connaissance"].append({
                    "titre": child["_name"] or cprops.get("titre", child["_kind"]),
                    "contenu": str(cprops.get("contenu") or cprops.get("reponse") or cprops.get("texte") or ""),
                    "categorie": str(cprops.get("categorie", "general")),
                })
        elif kind == "SEO":
            bundle["seo"].update(_extract_props_dict(node))
        elif kind == "Analytics":
            bundle["analytics"].update(_extract_props_dict(node))
        elif kind == "ReseauxSociaux":
            bundle["reseaux_sociaux"].update(_extract_props_dict(node))
        elif kind == "Chatbot":
            props = _extract_props_dict(node)
            if node["list_items"]:
                props["suggestions"] = [str(v) for _, v in node["list_items"]]
            bundle["chatbot"].update(props)
        elif kind == "BulleDiscussion":
            bundle["bulle_discussion"].update(_extract_props_dict(node))
        elif kind == "Dashboard":
            bundle["dashboard"].update(_extract_props_dict(node))
        elif kind == "Legales":
            bundle["legales"].update(_extract_props_dict(node))
        elif kind == "Securite":
            bundle["securite"].update(_extract_props_dict(node))
        elif kind == "Integrations":
            bundle["integrations"].update(_extract_props_dict(node))
        elif kind in ("Langues", "Traductions"):
            lprops = _extract_props_dict(node)
            if "actif" in lprops:
                bundle["i18n"]["actif"] = bool(lprops["actif"])
            if "defaut" in lprops or "langue_defaut" in lprops:
                bundle["i18n"]["langue_defaut"] = str(lprops.get("defaut") or lprops.get("langue_defaut"))
            if "fichier_csv" in lprops:
                bundle["i18n"]["fichier_csv"] = str(lprops["fichier_csv"])
            if isinstance(lprops.get("langues"), list):
                from ..i18n import normaliser_colonne_langue
                bundle["i18n"]["langues"] = [
                    {"code": normaliser_colonne_langue(str(x))[0], "nom": normaliser_colonne_langue(str(x))[1]}
                    for x in lprops["langues"]
                ]
                bundle["i18n"]["actif"] = True
            for child in node["children"]:
                cprops = _extract_props_dict(child)
                cid = child["_name"] or cprops.get("id")
                if cid:
                    bundle["i18n"].setdefault("entrees", {})[str(cid)] = {
                        str(k): str(v) for k, v in cprops.items() if k != "id"
                    }
                    bundle["i18n"]["actif"] = True
        elif kind == "Page":
            bundle["pages"].append(_build_block(node, bundle["composants"], parent_type=None))

    return validate_bundle(bundle)
