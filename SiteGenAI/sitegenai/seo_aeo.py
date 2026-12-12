"""Indexation complète du site, audit SEO & AEO, Schema.org JSON-LD, sitemap.xml, robots.txt et llms.txt."""

from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any
from xml.sax.saxutils import escape

from .formules import evaluer_formule, interpoler_variables_texte


def _walk_pages(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    flat: list[dict[str, Any]] = []
    for p in pages or []:
        flat.append(p)
        flat.extend(_walk_pages(p.get("sous_pages", [])))
    return flat


def indexer_contenu_site(bundle: dict[str, Any]) -> dict[str, Any]:
    """Lit et indexe l'intégralité du contenu du site pour le Chatbot, le SEO et l'AEO."""
    site = bundle.get("site", {})
    variables = bundle.get("variables", {})
    seo_cfg = bundle.get("seo", {})
    kb = bundle.get("base_connaissance", [])
    pages = _walk_pages(bundle.get("pages", []))

    pages_indexees: list[dict[str, Any]] = []
    produits_indexes: list[dict[str, Any]] = []
    faq_indexees: list[dict[str, Any]] = []
    devis_indexes: list[dict[str, Any]] = []
    avis_indexes: list[dict[str, Any]] = []
    tous_textes: list[str] = []
    images_audit: list[dict[str, Any]] = []

    def _collect_blocks(page_slug: str, blocks: list[dict[str, Any]], p_idx: dict[str, Any]) -> None:
        for blk in blocks or []:
            btype = blk.get("type", "")
            props = blk.get("props", {}) or {}

            if btype == "Hero":
                t = interpoler_variables_texte(str(props.get("titre", "")), variables)
                st = interpoler_variables_texte(str(props.get("sous_titre", "")), variables)
                tx = interpoler_variables_texte(str(props.get("texte", "")), variables)
                p_idx["titres"].append(t)
                for s in (t, st, tx):
                    if s:
                        p_idx["extraits"].append(s)
                        tous_textes.append(s)
                if props.get("photo") or props.get("image"):
                    images_audit.append({"page": page_slug, "bloc": "Hero", "alt": t})

            elif btype == "Titre":
                t = interpoler_variables_texte(str(props.get("texte", "")), variables)
                if t:
                    p_idx["titres"].append(t)
                    tous_textes.append(t)

            elif btype == "Texte":
                c = interpoler_variables_texte(str(props.get("contenu") or props.get("texte") or ""), variables)
                if c:
                    p_idx["extraits"].append(c)
                    tous_textes.append(c)

            elif btype == "Callout":
                t = str(props.get("titre", ""))
                c = interpoler_variables_texte(str(props.get("texte") or props.get("contenu") or ""), variables)
                for s in (t, c):
                    if s:
                        p_idx["extraits"].append(s)
                        tous_textes.append(s)

            elif btype == "Liste":
                for el in props.get("elements") or props.get("items") or []:
                    s = interpoler_variables_texte(str(el), variables)
                    p_idx["extraits"].append(s)
                    tous_textes.append(s)

            elif btype == "Image":
                images_audit.append({
                    "page": page_slug,
                    "bloc": "Image",
                    "alt": str(props.get("alt") or props.get("legende") or ""),
                })

            elif btype == "Produit":
                nom = str(props.get("nom") or blk.get("nom") or "Produit")
                desc = interpoler_variables_texte(str(props.get("description", "")), variables)
                prix_str = str(props.get("prix", ""))
                formule = props.get("formule")
                if formule:
                    try:
                        prix_val = evaluer_formule(str(formule), variables=variables)
                        prix_str = str(prix_val)
                    except Exception:
                        prix_str = str(props.get("prix", ""))
                prod_item = {
                    "page": page_slug,
                    "nom": nom,
                    "description": desc,
                    "prix": prix_str,
                    "devise": site.get("devise", "EUR"),
                    "unite": props.get("unite", ""),
                    "categorie": props.get("categorie", ""),
                    "disponible": props.get("disponible", True),
                }
                produits_indexes.append(prod_item)
                tous_textes.append(f"{nom} {desc} {prix_str}")

            elif btype == "Question":
                q = str(props.get("question") or blk.get("nom") or "")
                r = interpoler_variables_texte(str(props.get("reponse", "")), variables)
                if q and r:
                    faq_indexees.append({"page": page_slug, "question": q, "reponse": r})
                    tous_textes.append(f"{q} {r}")

            elif btype == "Devis":
                champs = [
                    {
                        "nom": c.get("props", {}).get("nom") or c.get("nom"),
                        "label": c.get("props", {}).get("label", ""),
                        "type": c.get("props", {}).get("type", "nombre"),
                        "defaut": c.get("props", {}).get("defaut", 1),
                    }
                    for c in blk.get("enfants", [])
                    if c.get("type") == "Champ"
                ]
                devis_indexes.append({
                    "page": page_slug,
                    "titre": props.get("titre", "Simulateur de devis"),
                    "formule": props.get("formule", ""),
                    "champs": champs,
                })

            elif btype == "Avis":
                avis_indexes.append({
                    "auteur": props.get("auteur", ""),
                    "role": props.get("role", ""),
                    "entreprise": props.get("entreprise", ""),
                    "note": props.get("note", 5),
                    "commentaire": props.get("commentaire") or props.get("texte", ""),
                    "resultat": props.get("resultat", ""),
                })
                tous_textes.append(str(props.get("commentaire") or props.get("texte") or ""))

            elif btype in ("Cartes", "Grille"):
                for k in ("titre", "sous_titre", "description"):
                    val = interpoler_variables_texte(str(props.get(k, "")), variables)
                    if val:
                        if k == "titre":
                            p_idx["titres"].append(val)
                        else:
                            p_idx["extraits"].append(val)
                        tous_textes.append(val)

            elif btype == "Carte":
                t = interpoler_variables_texte(str(props.get("titre") or blk.get("nom") or ""), variables)
                st = interpoler_variables_texte(str(props.get("sous_titre", "")), variables)
                desc = interpoler_variables_texte(str(props.get("description") or props.get("texte") or props.get("contenu") or ""), variables)
                if t:
                    p_idx["titres"].append(t)
                for s in (t, st, desc, str(props.get("badge", ""))):
                    if s:
                        p_idx["extraits"].append(s)
                        tous_textes.append(s)
                for el in props.get("elements") or props.get("items") or props.get("points") or []:
                    s = interpoler_variables_texte(str(el), variables)
                    if s:
                        p_idx["extraits"].append(s)
                        tous_textes.append(s)
                if props.get("photo") or props.get("image"):
                    images_audit.append({"page": page_slug, "bloc": "Carte", "alt": t or "Carte"})

            elif btype == "Contact":
                contact_txt = " ".join(
                    str(props.get(k, "")) for k in ("titre", "description", "email", "telephone", "adresse", "horaires") if props.get(k)
                )
                if contact_txt:
                    p_idx["extraits"].append(contact_txt)
                    tous_textes.append(contact_txt)

            elif btype in ("Tarifs", "Plan"):
                if btype == "Tarifs":
                    t = interpoler_variables_texte(str(props.get("titre", "")), variables)
                    if t:
                        p_idx["titres"].append(t)
                        tous_textes.append(t)
                else:
                    nom_p = str(props.get("nom") or blk.get("nom") or "Offre")
                    desc_p = interpoler_variables_texte(str(props.get("description") or props.get("cible") or ""), variables)
                    pm = str(props.get("prix_mensuel") or props.get("prix") or "")
                    pa = str(props.get("prix_annuel") or "")
                    pts = " ".join(str(x) for x in (props.get("elements") or props.get("items") or []))
                    txt_plan = f"{nom_p} {pm} {pa} {desc_p} {pts}".strip()
                    p_idx["extraits"].append(txt_plan)
                    tous_textes.append(txt_plan)
                    produits_indexes.append({
                        "page": page_slug,
                        "nom": nom_p,
                        "description": desc_p,
                        "prix": pm,
                        "devise": site.get("devise", "EUR"),
                        "unite": props.get("unite", "mois"),
                        "categorie": "Tarif",
                        "disponible": True,
                    })

            elif btype in ("Comparatif", "Critere", "Statistiques", "Metrique", "Equipe", "Membre", "Partenaires", "Partenaire", "Temoignages", "Legales"):
                parts = []
                for pk in ("titre", "sous_titre", "description", "nom", "role", "bio", "label", "valeur", "unite", "detail", "nous", "autre", "secteur", "citation", "contenu", "editeur"):
                    pv = props.get(pk)
                    if pv:
                        parts.append(interpoler_variables_texte(str(pv), variables))
                if parts:
                    joined = " ".join(parts)
                    p_idx["extraits"].append(joined)
                    tous_textes.append(joined)

            _collect_blocks(page_slug, blk.get("enfants", []), p_idx)

    for page in pages:
        slug = page.get("slug", "accueil")
        p_idx = {
            "slug": slug,
            "titre": page.get("titre", slug),
            "description": page.get("description", ""),
            "mots_cles": page.get("mots_cles", []),
            "titres": [],
            "extraits": [],
        }
        _collect_blocks(slug, page.get("blocs", []), p_idx)
        pages_indexees.append(p_idx)

    # Extraire aussi les Q&A implicites de BaseConnaissance
    for entry in kb:
        titre = str(entry.get("titre", ""))
        contenu = interpoler_variables_texte(str(entry.get("contenu", "")), variables)
        if contenu:
            tous_textes.append(f"{titre} {contenu}")
        if titre.endswith("?") or entry.get("categorie", "").lower() == "faq":
            faq_indexees.append({"page": "base_connaissance", "question": titre, "reponse": contenu})

    corpus = "\n".join(tous_textes)
    mots = re.findall(r"\b\w+\b", corpus.lower())

    return {
        "site": site,
        "seo_config": seo_cfg,
        "pages": pages_indexees,
        "produits": produits_indexes,
        "faq": faq_indexees,
        "devis": devis_indexes,
        "avis": avis_indexes,
        "variables": variables,
        "base_connaissance": kb,
        "images": images_audit,
        "mots_totaux": len(mots),
        "corpus": corpus,
    }


def analyser_seo_aeo(bundle: dict[str, Any]) -> dict[str, Any]:
    """Évalue la qualité SEO & AEO sur l'ensemble du site et génère des actions concrètes."""
    index = indexer_contenu_site(bundle)
    site = index["site"]
    seo_cfg = index["seo_config"]
    pages = index["pages"]
    faq = index["faq"]
    mots_cles = [str(m).strip().lower() for m in seo_cfg.get("mots_cles_cibles", []) if str(m).strip()]

    seo_checks: list[dict[str, Any]] = []
    aeo_checks: list[dict[str, Any]] = []
    recommandations: list[dict[str, Any]] = []

    seo_points = 0
    seo_max = 0
    aeo_points = 0
    aeo_max = 0

    # 1. Description globale et domaine
    seo_max += 20
    site_desc = str(site.get("description", "")).strip()
    if 80 <= len(site_desc) <= 165:
        seo_points += 20
        seo_checks.append({"critere": "Meta description globale", "statut": "ok", "detail": f"{len(site_desc)} caractères"})
    else:
        seo_points += 8 if site_desc else 0
        seo_checks.append({"critere": "Meta description globale", "statut": "attention", "detail": f"Longueur actuelle: {len(site_desc)} car. (idéal: 110–160)"})
        recommandations.append({
            "type": "seo",
            "priorite": "haute",
            "action": "optimiser_meta",
            "cible": "site",
            "message": "Ajustez la description globale du site entre 110 et 160 caractères avec votre proposition de valeur et localisation.",
        })

    # 2. Couverture des pages (titre, description, H1/Hero)
    seo_max += 30
    if pages:
        pages_ok = 0
        for p in pages:
            has_h1 = len(p["titres"]) > 0
            has_desc = len(str(p.get("description", "")).strip()) >= 50
            if has_h1 and has_desc:
                pages_ok += 1
            elif not has_desc:
                recommandations.append({
                    "type": "seo",
                    "priorite": "moyenne",
                    "action": "optimiser_seo_page",
                    "cible": p["slug"],
                    "message": f"La page '{p['titre']}' n'a pas de meta description dédiée (>= 50 caractères).",
                })
        ratio = pages_ok / len(pages)
        seo_points += round(30 * ratio)
        seo_checks.append({
            "critere": "Structure & balises des pages",
            "statut": "ok" if ratio == 1 else "attention",
            "detail": f"{pages_ok}/{len(pages)} pages avec H1 et meta description",
        })
    else:
        seo_checks.append({"critere": "Pages publiées", "statut": "erreur", "detail": "Aucune page détectée"})

    # 3. Images & attributs alt
    seo_max += 15
    imgs = index["images"]
    if not imgs:
        seo_points += 10
        seo_checks.append({"critere": "Textes alternatifs images", "statut": "ok", "detail": "Aucune image sans alt"})
    else:
        imgs_ok = sum(1 for im in imgs if im.get("alt"))
        seo_points += round(15 * (imgs_ok / len(imgs)))
        seo_checks.append({
            "critere": "Textes alternatifs images",
            "statut": "ok" if imgs_ok == len(imgs) else "attention",
            "detail": f"{imgs_ok}/{len(imgs)} images ont un attribut alt descriptif",
        })

    # 4. Profondeur éditoriale & mots-clés
    seo_max += 20
    word_count = index["mots_totaux"]
    if word_count >= 250:
        seo_points += 20
        seo_checks.append({"critere": "Richesse sémantique", "statut": "ok", "detail": f"{word_count} mots indexés sur le site"})
    else:
        seo_points += round(20 * min(1.0, word_count / 250))
        seo_checks.append({"critere": "Richesse sémantique", "statut": "attention", "detail": f"{word_count} mots indexés (recommandé >= 250)"})
        recommandations.append({
            "type": "seo",
            "priorite": "moyenne",
            "action": "enrichir_contenu",
            "cible": "accueil",
            "message": "Enrichissez les sections avec des réponses détaillées sur vos procédés, garanties et zones d'intervention.",
        })

    # 5. Mots-clés cibles présents
    seo_max += 15
    corpus_low = index["corpus"].lower()
    if mots_cles:
        hits = [kw for kw in mots_cles if kw in corpus_low]
        seo_points += round(15 * (len(hits) / len(mots_cles)))
        seo_checks.append({
            "critere": "Présence des mots-clés cibles",
            "statut": "ok" if len(hits) == len(mots_cles) else "attention",
            "detail": f"{len(hits)}/{len(mots_cles)} mots-clés présents ({', '.join(hits) or 'aucun'})",
        })
    else:
        seo_points += 10
        seo_checks.append({"critere": "Mots-clés cibles", "statut": "attention", "detail": "Définissez SEO.mots_cles_cibles pour suivre le positionnement"})

    # AEO Checks (Answer Engine Optimization)
    # A. FAQ structurées pour moteurs de réponse & JSON-LD FAQPage
    aeo_max += 35
    if len(faq) >= 3:
        aeo_points += 35
        aeo_checks.append({"critere": "Questions/Réponses conversationnelles (FAQPage)", "statut": "ok", "detail": f"{len(faq)} Q&A prêtes pour les LLM & extraits enrichis"})
    else:
        aeo_points += min(25, len(faq) * 10)
        aeo_checks.append({"critere": "Questions/Réponses conversationnelles (FAQPage)", "statut": "attention", "detail": f"{len(faq)} Q&A détectées (recommandé >= 3)"})
        recommandations.append({
            "type": "aeo",
            "priorite": "haute",
            "action": "ajouter_faq",
            "cible": "faq",
            "message": "Ajoutez au moins 3 paires Question/Réponse directes (tarifs, délais, zone) pour apparaître dans les moteurs de réponse IA.",
        })

    # B. Données structurées Schema.org & prix explicites
    aeo_max += 25
    has_org = bool(site.get("nom") and (site.get("email") or site.get("adresse") or site.get("telephone")))
    has_offers = len(index["produits"]) > 0 or len(index["devis"]) > 0
    aeo_points += (15 if has_org else 5) + (10 if has_offers else 0)
    aeo_checks.append({
        "critere": "Entités & Offres structurées (Schema.org)",
        "statut": "ok" if (has_org and has_offers) else "attention",
        "detail": f"Organisation identifiée: {'oui' if has_org else 'incomplète'} · Offres/Devis: {len(index['produits'])} produits, {len(index['devis'])} simulateurs",
    })

    # C. Base de connaissance & llms.txt activé
    aeo_max += 25
    kb_count = len(index["base_connaissance"])
    llms_ok = bool(seo_cfg.get("generer_llms_txt", True))
    aeo_points += (15 if kb_count >= 2 else min(10, kb_count * 5)) + (10 if llms_ok else 0)
    aeo_checks.append({
        "critere": "Manifeste IA (llms.txt) & Base de connaissance",
        "statut": "ok" if (kb_count >= 2 and llms_ok) else "attention",
        "detail": f"llms.txt actif · {kb_count} fiches dans BaseConnaissance",
    })

    # D. Clarté conversationnelle (avis / preuves chiffrées)
    aeo_max += 15
    if index["avis"]:
        aeo_points += 15
        aeo_checks.append({"critere": "Preuves & Avis clients citables", "statut": "ok", "detail": f"{len(index['avis'])} avis vérifiables"})
    else:
        aeo_points += 5
        aeo_checks.append({"critere": "Preuves & Avis clients citables", "statut": "attention", "detail": "Ajoutez des avis clients avec résultats concrets"})

    score_seo = round((seo_points / seo_max) * 100) if seo_max else 0
    score_aeo = round((aeo_points / aeo_max) * 100) if aeo_max else 0

    return {
        "score_seo": score_seo,
        "score_aeo": score_aeo,
        "score_global": round((score_seo + score_aeo) / 2),
        "mots_indexes": word_count,
        "pages_count": len(pages),
        "produits_count": len(index["produits"]),
        "faq_count": len(faq),
        "seo_checks": seo_checks,
        "aeo_checks": aeo_checks,
        "recommandations": recommandations,
    }


def generer_json_ld(bundle: dict[str, Any], page: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Génère les blocs Schema.org JSON-LD complets (Organisation, WebSite, Produits, FAQPage)."""
    index = indexer_contenu_site(bundle)
    site = index["site"]
    domaine = str(site.get("domaine", "https://example.com")).rstrip("/")

    schemas: list[dict[str, Any]] = [
        {
            "@context": "https://schema.org",
            "@type": site.get("type_organisation", "LocalBusiness"),
            "name": site.get("nom", "Entreprise"),
            "description": site.get("description", ""),
            "url": domaine,
            **({"email": site["email"]} if site.get("email") else {}),
            **({"telephone": site["telephone"]} if site.get("telephone") else {}),
            **({"address": site["adresse"]} if site.get("adresse") else {}),
        },
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": site.get("nom", "Site"),
            "url": domaine,
            "inLanguage": site.get("langue", "fr"),
        },
    ]

    if page:
        schemas.append({
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": page.get("titre", site.get("nom", "")),
            "description": page.get("description") or site.get("description", ""),
            "url": f"{domaine}/" if page.get("slug") == "accueil" else f"{domaine}/{page.get('slug', '')}",
        })

    for prod in index["produits"]:
        offer: dict[str, Any] = {
            "@type": "Offer",
            "priceCurrency": prod.get("devise", "EUR"),
            "availability": "https://schema.org/InStock" if prod.get("disponible", True) else "https://schema.org/OutOfStock",
        }
        if prod.get("prix"):
            offer["price"] = str(prod["prix"])
        schemas.append({
            "@context": "https://schema.org",
            "@type": "Product",
            "name": prod["nom"],
            "description": prod["description"],
            "offers": offer,
        })

    if index["faq"]:
        schemas.append({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": item["question"],
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": item["reponse"],
                    },
                }
                for item in index["faq"]
            ],
        })

    return schemas


def generer_sitemap_xml(bundle: dict[str, Any], base_url: str | None = None) -> str:
    """Génère le fichier sitemap.xml pour l'indexation Google Search Console."""
    domaine = (base_url or bundle.get("site", {}).get("domaine") or "https://example.com").rstrip("/")
    pages = _walk_pages(bundle.get("pages", []))
    urls = [f"{domaine}/"]
    existing_slugs = {p.get("slug", "") for p in pages}
    for idx, p in enumerate(pages):
        slug = p.get("slug", "")
        if idx == 0 or slug == "accueil":
            continue
        urls.append(f"{domaine}/{slug}")
    for legal_slug in ("mentions-legales", "confidentialite", "cgu-cgv"):
        if legal_slug not in existing_slugs:
            urls.append(f"{domaine}/{legal_slug}")

    entries = "\n".join(
        f"  <url>\n    <loc>{escape(u)}</loc>\n    <changefreq>weekly</changefreq>\n    <priority>{'1.0' if i == 0 else '0.8'}</priority>\n  </url>"
        for i, u in enumerate(dict.fromkeys(urls))
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries}
</urlset>
"""


def generer_robots_txt(bundle: dict[str, Any], base_url: str | None = None) -> str:
    """Génère robots.txt autorisant les moteurs classiques et les crawlers IA (AEO)."""
    domaine = (base_url or bundle.get("site", {}).get("domaine") or "https://example.com").rstrip("/")
    return f"""User-agent: *
Allow: /
Disallow: /dashboard
Disallow: /api/dashboard

Sitemap: {domaine}/sitemap.xml
# AI / AEO Content Manifest
# {domaine}/llms.txt
"""


def generer_llms_txt(bundle: dict[str, Any]) -> str:
    """Génère le fichier llms.txt structuré en Markdown pour l'Answer Engine Optimization (AEO)."""
    index = indexer_contenu_site(bundle)
    site = index["site"]
    domaine = str(site.get("domaine", "https://example.com")).rstrip("/")

    lines = [
        f"# {site.get('nom', 'Site')}",
        "",
        f"> {site.get('description', '')}",
        "",
        f"- Site web: {domaine}",
    ]
    if site.get("email"):
        lines.append(f"- Contact: {site['email']}")
    if site.get("telephone"):
        lines.append(f"- Téléphone: {site['telephone']}")
    if site.get("adresse"):
        lines.append(f"- Adresse: {site['adresse']}")

    lines.extend(["", "## Pages"])
    for idx, p in enumerate(index["pages"]):
        url = f"{domaine}/" if idx == 0 or p["slug"] == "accueil" else f"{domaine}/{p['slug']}"
        lines.append(f"- [{p['titre']}]({url}): {p.get('description') or ' / '.join(p['titres'][:2])}")

    if index["produits"]:
        lines.extend(["", "## Produits & Tarifs"])
        for prod in index["produits"]:
            prix = f"{prod['prix']} {prod['devise']}" if prod.get("prix") else "Sur devis"
            lines.append(f"- **{prod['nom']}** ({prix}): {prod['description']}")

    if index["faq"]:
        lines.extend(["", "## Questions Fréquentes (AEO)"])
        for item in index["faq"]:
            lines.append(f"### {item['question']}")
            lines.append(item["reponse"])
            lines.append("")

    if index["base_connaissance"]:
        lines.extend(["", "## Informations Clés"])
        for kb in index["base_connaissance"]:
            lines.append(f"- **{kb.get('titre', 'Info')}**: {kb.get('contenu', '')}")

    return "\n".join(lines).strip() + "\n"
