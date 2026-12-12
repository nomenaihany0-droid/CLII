"""Intégrations réelles Google Analytics 4 (GA4), Google Search Console (GSC) et Réseaux Sociaux."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any


def _http_post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None, timeout: int = 12) -> tuple[int, dict[str, Any]]:
    data = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            err_json = json.loads(body)
        except Exception:
            err_json = {"error": body}
        return exc.code, err_json
    except Exception as exc:
        return 0, {"error": str(exc)}


def envoyer_evenement_ga4(
    measurement_id: str,
    api_secret: str,
    client_id: str,
    event_name: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Envoie un événement réel vers Google Analytics 4 via Measurement Protocol."""
    if not measurement_id or not api_secret:
        return {
            "configured": False,
            "sent": False,
            "message": "GA4 Measurement ID ou API Secret manquant.",
        }
    qs = urllib.parse.urlencode({"measurement_id": measurement_id, "api_secret": api_secret})
    url = f"https://www.google-analytics.com/mp/collect?{qs}"
    payload = {
        "client_id": client_id,
        "events": [{"name": event_name, "params": params or {}}],
    }
    status, resp = _http_post_json(url, payload)
    return {
        "configured": True,
        "sent": 200 <= status < 300,
        "status": status,
        "response": resp,
    }


def recuperer_rapport_ga4(
    property_id: str | None = None,
    access_token: str | None = None,
    days: int = 28,
) -> dict[str, Any]:
    """Interroge Google Analytics Data API v1beta (aucune donnée simulée)."""
    prop = (property_id or os.environ.get("GA4_PROPERTY_ID", "")).strip()
    token = (access_token or os.environ.get("GOOGLE_ACCESS_TOKEN", "")).strip()

    if not prop or not token:
        return {
            "configured": False,
            "source": "google_analytics_4",
            "required": ["GA4_PROPERTY_ID", "GOOGLE_ACCESS_TOKEN"],
            "message": "Connectez votre identifiant de propriété GA4 et un jeton OAuth Google Analytics pour lire le trafic réel.",
        }

    end_d = date.today()
    start_d = end_d - timedelta(days=max(1, days))
    url = f"https://analyticsdata.googleapis.com/v1beta/properties/{prop}:runReport"
    payload = {
        "dateRanges": [{"startDate": start_d.isoformat(), "endDate": end_d.isoformat()}],
        "dimensions": [{"name": "pagePath"}],
        "metrics": [
            {"name": "activeUsers"},
            {"name": "sessions"},
            {"name": "screenPageViews"},
            {"name": "engagementRate"},
        ],
        "limit": 20,
    }
    status, data = _http_post_json(url, payload, headers={"Authorization": f"Bearer {token}"})
    if status != 200:
        return {
            "configured": True,
            "ok": False,
            "source": "google_analytics_4",
            "status": status,
            "error": data,
        }

    rows = []
    tot_users = 0
    tot_sessions = 0
    tot_views = 0
    for row in data.get("rows", []):
        dims = row.get("dimensionValues", [])
        mets = row.get("metricValues", [])
        path = dims[0].get("value", "/") if dims else "/"
        users = int(float(mets[0].get("value", 0))) if len(mets) > 0 else 0
        sessions = int(float(mets[1].get("value", 0))) if len(mets) > 1 else 0
        views = int(float(mets[2].get("value", 0))) if len(mets) > 2 else 0
        eng = float(mets[3].get("value", 0)) if len(mets) > 3 else 0.0
        tot_users += users
        tot_sessions += sessions
        tot_views += views
        rows.append({
            "page": path,
            "utilisateurs": users,
            "sessions": sessions,
            "vues": views,
            "taux_engagement": round(eng * 100, 1),
        })

    return {
        "configured": True,
        "ok": True,
        "source": "google_analytics_4",
        "periode_jours": days,
        "totaux": {
            "utilisateurs": tot_users,
            "sessions": tot_sessions,
            "vues": tot_views,
        },
        "pages": rows,
    }


def recuperer_rapport_gsc(
    site_url: str | None = None,
    access_token: str | None = None,
    days: int = 28,
) -> dict[str, Any]:
    """Interroge Google Search Console Search Analytics API (données réelles)."""
    s_url = (site_url or os.environ.get("GSC_SITE_URL", "")).strip()
    token = (access_token or os.environ.get("GOOGLE_ACCESS_TOKEN", "")).strip()

    if not s_url or not token:
        return {
            "configured": False,
            "source": "google_search_console",
            "required": ["GSC_SITE_URL", "GOOGLE_ACCESS_TOKEN"],
            "message": "Configurez GSC_SITE_URL et votre jeton OAuth Search Console pour analyser clics, impressions et requêtes.",
        }

    end_d = date.today() - timedelta(days=2)
    start_d = end_d - timedelta(days=max(1, days))
    encoded_site = urllib.parse.quote(s_url, safe="")
    url = f"https://www.googleapis.com/webmasters/v3/sites/{encoded_site}/searchAnalytics/query"
    payload = {
        "startDate": start_d.isoformat(),
        "endDate": end_d.isoformat(),
        "dimensions": ["query", "page"],
        "rowLimit": 25,
    }
    status, data = _http_post_json(url, payload, headers={"Authorization": f"Bearer {token}"})
    if status != 200:
        return {
            "configured": True,
            "ok": False,
            "source": "google_search_console",
            "status": status,
            "error": data,
        }

    requetes = []
    tot_clicks = 0
    tot_impressions = 0
    for row in data.get("rows", []):
        keys = row.get("keys", ["", ""])
        clicks = int(row.get("clicks", 0))
        impr = int(row.get("impressions", 0))
        ctr = round(float(row.get("ctr", 0)) * 100, 2)
        pos = round(float(row.get("position", 0)), 1)
        tot_clicks += clicks
        tot_impressions += impr
        requetes.append({
            "requete": keys[0] if len(keys) > 0 else "",
            "page": keys[1] if len(keys) > 1 else "",
            "clics": clicks,
            "impressions": impr,
            "ctr": ctr,
            "position": pos,
        })

    return {
        "configured": True,
        "ok": True,
        "source": "google_search_console",
        "periode_jours": days,
        "totaux": {
            "clics": tot_clicks,
            "impressions": tot_impressions,
        },
        "requetes": requetes,
    }


def construire_lien_utm(url: str, plateforme: str, campagne: str = "seo_aeo_boost") -> str:
    """Ajoute des paramètres UTM propres pour mesurer l'impact des réseaux sociaux dans GA4."""
    parsed = urllib.parse.urlparse(url)
    params = dict(urllib.parse.parse_qsl(parsed.query))
    params.update({
        "utm_source": plateforme.lower(),
        "utm_medium": "social",
        "utm_campaign": campagne,
    })
    new_query = urllib.parse.urlencode(params)
    return urllib.parse.urlunparse(parsed._replace(query=new_query))


def publier_webhook_social(
    webhook_url: str,
    plateforme: str,
    contenu: str,
    lien_utm: str,
) -> dict[str, Any]:
    """Envoie un post social vers un webhook réel (Make/Zapier/Buffer/API dédiée)."""
    if not webhook_url or not webhook_url.startswith(("https://", "http://")):
        return {
            "sent": False,
            "message": "URL de webhook social non configurée ; publication enregistrée en brouillon prêt à poster.",
        }
    status, resp = _http_post_json(
        webhook_url,
        {"plateforme": plateforme, "contenu": contenu, "lien": lien_utm},
    )
    return {
        "sent": 200 <= status < 300,
        "status": status,
        "response": resp,
    }


def analyser_strategie_croisee(
    seo_audit: dict[str, Any],
    ga4_data: dict[str, Any],
    gsc_data: dict[str, Any],
) -> list[dict[str, Any]]:
    """Croise SEO/AEO + GA4 + Search Console pour ajuster la stratégie de contenu et réseaux sociaux."""
    plan: list[dict[str, Any]] = []

    for rec in seo_audit.get("recommandations", []):
        plan.append({
            "origine": "Audit SEO/AEO",
            "priorite": rec.get("priorite", "moyenne"),
            "action": rec.get("message", ""),
            "commande_assistant": rec.get("action", ""),
        })

    if gsc_data.get("ok") and gsc_data.get("requetes"):
        for req in gsc_data["requetes"]:
            if req.get("impressions", 0) >= 50 and req.get("ctr", 0) < 2.5:
                plan.append({
                    "origine": "Search Console",
                    "priorite": "haute",
                    "action": f"Requête '{req['requete']}' ({req['impressions']} impressions, CTR {req['ctr']}%, pos. {req['position']}) : ajoutez une section FAQ/H2 dédiée pour capter ces clics.",
                    "commande_assistant": "ajouter_faq",
                })
            elif 4.0 <= req.get("position", 99) <= 15.0:
                plan.append({
                    "origine": "Search Console",
                    "priorite": "moyenne",
                    "action": f"Opportunité top 3 pour '{req['requete']}' (position {req['position']}) : renforcez le maillage interne et partagez sur LinkedIn/Instagram.",
                    "commande_assistant": "brouillon_social",
                })

    if ga4_data.get("ok") and ga4_data.get("pages"):
        top_page = max(ga4_data["pages"], key=lambda x: x.get("vues", 0))
        plan.append({
            "origine": "Google Analytics 4",
            "priorite": "moyenne",
            "action": f"Page la plus consultée : {top_page['page']} ({top_page['vues']} vues). Transformez ses points clés en carrousel social avec lien UTM.",
            "commande_assistant": "brouillon_social",
        })

    return plan


def _parse_iso_dt(raw: str) -> Any:
    import datetime
    s = str(raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt
    except Exception:
        return None


def calculer_resume_activite(
    events: list[dict[str, Any]],
    quotes: list[dict[str, Any]],
    messages: list[dict[str, Any]],
    days: int = 7,
) -> dict[str, Any]:
    """Calcule les indicateurs temps réel depuis les événements et leads stockés en base."""
    import datetime

    now = datetime.datetime.now(datetime.timezone.utc)
    cutoff = now - datetime.timedelta(days=max(1, days))
    prev_cutoff = cutoff - datetime.timedelta(days=max(1, days))

    cur_events = []
    prev_events = []
    for ev in events or []:
        dt = _parse_iso_dt(str(ev.get("created_at", "")))
        if dt is None or dt >= cutoff:
            cur_events.append(ev)
        elif dt >= prev_cutoff:
            prev_events.append(ev)

    cur_leads = 0
    for item in list(quotes or []) + list(messages or []):
        dt = _parse_iso_dt(str(item.get("created_at", "")))
        if dt is None or dt >= cutoff:
            cur_leads += 1

    page_views = 0
    prev_page_views = 0
    cta_clicks = 0
    form_starts = 0
    form_abandons = 0
    js_errors = 0
    spam_blocked = 0
    visitors: set[str] = set()
    by_page: dict[str, dict[str, int]] = {}
    sources: dict[str, int] = {}
    daily_series: dict[str, dict[str, int]] = {}

    for d_idx in range(max(1, days)):
        day_str = (now - datetime.timedelta(days=max(1, days) - 1 - d_idx)).date().isoformat()
        daily_series[day_str] = {"vues": 0, "clics": 0, "leads": 0}

    for ev in prev_events:
        if ev.get("event_type") == "page_view":
            prev_page_views += 1

    for ev in cur_events:
        etype = str(ev.get("event_type", "page_view"))
        path = str(ev.get("page_path", "/") or "/")
        src = str(ev.get("source", "direct") or "direct")
        vid = str(ev.get("visitor_id", "") or "")
        if vid:
            visitors.add(vid)
        p_stat = by_page.setdefault(path, {"vues": 0, "clics": 0, "abandons": 0, "leads": 0})
        dt = _parse_iso_dt(str(ev.get("created_at", "")))
        day_key = dt.date().isoformat() if dt else now.date().isoformat()
        day_bucket = daily_series.setdefault(day_key, {"vues": 0, "clics": 0, "leads": 0})

        if etype == "page_view":
            page_views += 1
            p_stat["vues"] += 1
            sources[src] = sources.get(src, 0) + 1
            day_bucket["vues"] += 1
        elif etype == "cta_click":
            cta_clicks += 1
            p_stat["clics"] += 1
            day_bucket["clics"] += 1
        elif etype == "form_start":
            form_starts += 1
        elif etype == "form_submit":
            p_stat["leads"] += 1
            day_bucket["leads"] += 1
        elif etype == "form_abandon":
            form_abandons += 1
            p_stat["abandons"] += 1
        elif etype == "js_error":
            js_errors += 1
        elif etype == "spam_blocked":
            spam_blocked += 1

    total_leads_all = len(quotes or []) + len(messages or [])
    visiteurs_uniques = len(visitors) if visitors else page_views
    taux_conversion = round((cur_leads / max(1, visiteurs_uniques)) * 100, 1) if visiteurs_uniques else 0.0

    pages_classees = []
    for path, st in by_page.items():
        conv = round((st["leads"] / max(1, st["vues"])) * 100, 1) if st["vues"] else 0.0
        pages_classees.append({
            "page": path,
            "vues": st["vues"],
            "clics_cta": st["clics"],
            "abandons": st["abandons"],
            "leads": st["leads"],
            "taux_conversion": conv,
        })
    pages_classees.sort(key=lambda x: x["vues"], reverse=True)

    sources_list = [{"source": k, "visites": v} for k, v in sorted(sources.items(), key=lambda x: x[1], reverse=True)]
    series_list = [{"date": k, **v} for k, v in sorted(daily_series.items())]

    return {
        "periode_jours": days,
        "visiteurs_uniques": visiteurs_uniques,
        "pages_vues": page_views,
        "pages_vues_precedent": prev_page_views,
        "clics_cta": cta_clicks,
        "leads_periode": cur_leads,
        "leads_totaux": total_leads_all,
        "devis_totaux": len(quotes or []),
        "messages_totaux": len(messages or []),
        "taux_conversion": taux_conversion,
        "abandons_formulaire": form_abandons,
        "demarrages_formulaire": form_starts,
        "erreurs_js": js_errors,
        "spam_bloques": spam_blocked,
        "pages": pages_classees,
        "sources": sources_list,
        "serie_quotidienne": series_list,
    }


def detecter_alertes_intelligentes(
    summary: dict[str, Any],
    failed_logins: list[dict[str, Any]] | None,
    bundle: dict[str, Any],
) -> list[dict[str, Any]]:
    """Détecte les anomalies (chute de trafic, faible conversion, spam, force brute, erreurs JS)."""
    alertes: list[dict[str, Any]] = []
    prev_vues = int(summary.get("pages_vues_precedent", 0))
    cur_vues = int(summary.get("pages_vues", 0))

    if prev_vues >= 10 and cur_vues < prev_vues * 0.6:
        drop_pct = round((1 - cur_vues / prev_vues) * 100)
        alertes.append({
            "niveau": "critique",
            "categorie": "trafic",
            "titre": f"Chute soudaine du trafic (-{drop_pct}%)",
            "detail": f"{cur_vues} vues sur la période contre {prev_vues} sur la période précédente.",
            "suggestion": "Vérifiez l'indexation SEO, les liens UTM de vos campagnes et la vitesse de chargement.",
        })

    for p in summary.get("pages", []):
        if p.get("vues", 0) >= 5 and p.get("taux_conversion", 0) < 2.0 and p.get("clics_cta", 0) == 0:
            alertes.append({
                "niveau": "attention",
                "categorie": "conversion",
                "titre": f"Faible engagement sur {p['page']}",
                "detail": f"{p['vues']} visites sans aucun clic sur les boutons d'appel à l'action.",
                "suggestion": "Placez un bouton CTA plus visible au-dessus de la ligne de flottaison et clarifiez la promesse.",
            })

    if summary.get("abandons_formulaire", 0) >= 2:
        alertes.append({
            "niveau": "attention",
            "categorie": "formulaire",
            "titre": f"{summary['abandons_formulaire']} abandon(s) de formulaire détecté(s)",
            "detail": "Des visiteurs commencent à remplir un formulaire sans le soumettre.",
            "suggestion": "Réduisez le nombre de champs obligatoires et ajoutez un indicateur de réponse sous 24h.",
        })

    if summary.get("spam_bloques", 0) >= 1:
        alertes.append({
            "niveau": "securite",
            "categorie": "spam",
            "titre": f"{summary['spam_bloques']} tentative(s) de spam bloquée(s)",
            "detail": "Le bouclier anti-bot (honeypot) a intercepté des soumissions automatisées sur le formulaire de contact.",
            "suggestion": "Protection active : aucune donnée indésirable n'a été enregistrée dans vos leads.",
        })

    if summary.get("erreurs_js", 0) >= 1:
        alertes.append({
            "niveau": "critique",
            "categorie": "technique",
            "titre": f"{summary['erreurs_js']} erreur(s) JavaScript remontée(s)",
            "detail": "Des visiteurs ont rencontré une erreur d'exécution côté navigateur.",
            "suggestion": "Consultez le journal des événements et vérifiez les scripts tiers ou intégrations.",
        })

    recent_fails = len(failed_logins or [])
    if recent_fails >= 3:
        alertes.append({
            "niveau": "critique",
            "categorie": "securite",
            "titre": f"{recent_fails} tentatives de connexion admin échouées",
            "detail": "Des essais répétés sur l'espace d'administration ont été enregistrés et limités.",
            "suggestion": "Activez la double authentification (2FA TOTP) dans l'onglet Paramètres & Sécurité.",
        })

    if not (bundle.get("securite") or {}).get("two_factor_enabled", False) and not alertes:
        alertes.append({
            "niveau": "info",
            "categorie": "securite",
            "titre": "Sécurité renforcée recommandée",
            "detail": "La double authentification (2FA) n'est pas encore activée sur l'espace administrateur.",
            "suggestion": "Activez le code TOTP 2FA dans Paramètres pour sécuriser votre back-office.",
        })

    return alertes


def generer_rapport_automatise(
    bundle: dict[str, Any],
    summary: dict[str, Any],
    alerts: list[dict[str, Any]],
    periode: str = "hebdomadaire",
) -> dict[str, Any]:
    """Génère un bilan automatisé quotidien ou hebdomadaire avec recommandations d'optimisation."""
    from .seo_aeo import analyser_seo_aeo

    site_nom = bundle.get("site", {}).get("nom", "Votre site")
    audit = analyser_seo_aeo(bundle)
    pages = summary.get("pages", [])
    top_page = pages[0] if pages else None
    low_page = min((p for p in pages if p.get("vues", 0) > 0), key=lambda x: x.get("taux_conversion", 0), default=None)

    recommandations_cro: list[dict[str, Any]] = []
    if low_page and low_page.get("taux_conversion", 0) < 3.0:
        recommandations_cro.append({
            "categorie": "CRO / Boutons CTA",
            "priorite": "haute",
            "titre": f"Optimiser la conversion sur {low_page['page']}",
            "detail": f"Cette page enregistre {low_page['vues']} vues mais seulement {low_page['taux_conversion']}% de conversion. Renforcez l'accroche Hero et ajoutez un CTA secondaire vers les tarifs.",
        })
    if summary.get("clics_cta", 0) == 0 and summary.get("pages_vues", 0) > 0:
        recommandations_cro.append({
            "categorie": "Accroche Hero",
            "priorite": "haute",
            "titre": "Rendre l'appel à l'action principal plus explicite",
            "detail": "Aucun clic CTA n'a encore été mesuré : privilégiez un verbe d'action concret (« Demander un devis en 30s ») et un contraste marqué.",
        })
    for r in audit.get("recommandations", []):
        recommandations_cro.append({
            "categorie": f"{r.get('type', 'seo').upper()}",
            "priorite": r.get("priorite", "moyenne"),
            "titre": r.get("action", "optimisation"),
            "detail": r.get("message", ""),
        })

    lignes = [
        f"# Bilan {periode} — {site_nom}",
        "",
        "## Indicateurs clés d'activité",
        f"- Visiteurs uniques : **{summary.get('visiteurs_uniques', 0)}** ({summary.get('pages_vues', 0)} pages vues)",
        f"- Prospects / Leads générés : **{summary.get('leads_periode', 0)}** sur la période ({summary.get('leads_totaux', 0)} au total)",
        f"- Taux de conversion estimé : **{summary.get('taux_conversion', 0)}%**",
        f"- Clics sur les CTA : **{summary.get('clics_cta', 0)}** | Abandons formulaire : **{summary.get('abandons_formulaire', 0)}**",
        f"- Scores techniques : SEO **{audit['score_seo']}/100** · AEO **{audit['score_aeo']}/100**",
        "",
    ]
    if top_page:
        lignes.append(f"- Page la plus consultée : `{top_page['page']}` ({top_page['vues']} vues, {top_page['clics_cta']} clics CTA)")
    if low_page:
        lignes.append(f"- Page à optimiser en priorité : `{low_page['page']}` ({low_page['taux_conversion']}% de conversion)")
    if alerts:
        lignes.extend(["", "## Alertes détectées"])
        for al in alerts:
            lignes.append(f"- [{al['niveau'].upper()}] **{al['titre']}** — {al['detail']}")
    if recommandations_cro:
        lignes.extend(["", "## Recommandations d'optimisation"])
        for rec in recommandations_cro[:5]:
            lignes.append(f"- **{rec['categorie']}** : {rec['detail']}")

    return {
        "periode": periode,
        "resume_markdown": "\n".join(lignes),
        "indicateurs": summary,
        "score_seo": audit["score_seo"],
        "score_aeo": audit["score_aeo"],
        "alertes_count": len(alerts),
        "recommandations": recommandations_cro,
    }

