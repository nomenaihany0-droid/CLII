"""Template du serveur Flask complet (autonome, sécurisé & prêt pour Vercel)."""

FLASK_APP_TEMPLATE = r'''"""Application web Flask générée par SiteGenAI (Multipage 3D, Auth 2FA, Agent IA & Vercel)."""

from __future__ import annotations

import base64
import csv
import datetime
import html
import io
import json
import os
import secrets
import sqlite3
import time
from functools import wraps
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from flask import Flask, Response, g, jsonify, render_template, request

from site_engine.chatbot import repondre_assistant_proprietaire, repondre_visiteur
from site_engine.errors import FormulaError
from site_engine.formules import creer_snapshot_devis, evaluer_formule, interpoler_variables_texte
from site_engine.i18n import (
    exporter_csv_traductions,
    obtenir_libelles_ui,
    parser_csv_traductions,
    traduire_bundle,
)
from site_engine.monitoring import (
    analyser_strategie_croisee,
    calculer_resume_activite,
    construire_lien_utm,
    detecter_alertes_intelligentes,
    envoyer_evenement_ga4,
    generer_rapport_automatise,
    publier_webhook_social,
    recuperer_rapport_ga4,
    recuperer_rapport_gsc,
)
from site_engine.security import (
    MIN_ADMIN_PASSWORD_LENGTH,
    build_otpauth_uri,
    constant_time_equals,
    enforce_password_strength,
    generate_totp_secret,
    get_trusted_client_ip,
    hash_password,
    is_honeypot_triggered,
    is_safe_url,
    is_valid_email,
    issue_session_token,
    safe_upload_target,
    validate_uploaded_image,
    verify_password,
    verify_session_token,
    verify_totp_step,
)
from site_engine.seo_aeo import (
    analyser_seo_aeo,
    generer_json_ld,
    generer_llms_txt,
    generer_robots_txt,
    generer_sitemap_xml,
)
from site_engine.styles import (
    classes_animation_bloc,
    generer_css_variables,
    generer_google_fonts_url,
    resoudre_style_bloc,
)

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
BUNDLE_SEED_PATH = BASE_DIR / "site_bundle.json"

if os.environ.get("DATABASE_PATH"):
    DB_PATH = Path(os.environ["DATABASE_PATH"])
elif os.environ.get("VERCEL"):
    if os.environ.get("SITEGENAI_ALLOW_EPHEMERAL_DB", "").strip() != "1":
        raise RuntimeError(
            "Base de données SQLite éphémère bloquée sur Vercel. Utilisez Django avec DATABASE_URL (PostgreSQL) ou SITEGENAI_ALLOW_EPHEMERAL_DB=1 pour une démo."
        )
    DB_PATH = Path("/tmp/sitegenai_runtime.db")
else:
    DB_PATH = BASE_DIR / "data" / "sitegenai.db"

_EPHEMERAL_SECRET = secrets.token_bytes(32)
_MAX_PUBLIC_JSON_BYTES = 65536


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _session_secret() -> bytes:
    env_sec = os.environ.get("SESSION_SECRET", "").strip()
    if os.environ.get("VERCEL") and not env_sec:
        raise RuntimeError("SESSION_SECRET requis sur Vercel.")
    return env_sec.encode("utf-8") if env_sec else _EPHEMERAL_SECRET


def _get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _init_db() -> None:
    seed_json = BUNDLE_SEED_PATH.read_text(encoding="utf-8")
    with _get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS site_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                bundle_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS admin_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                nom TEXT NOT NULL DEFAULT 'Administrateur',
                role TEXT NOT NULL DEFAULT 'super_admin',
                password_hash TEXT NOT NULL,
                totp_secret TEXT NOT NULL DEFAULT '',
                totp_enabled INTEGER NOT NULL DEFAULT 0,
                last_totp_step INTEGER NOT NULL DEFAULT -1,
                recovery_code_hash TEXT NOT NULL DEFAULT '',
                recovery_expires_at INTEGER NOT NULL DEFAULT 0,
                token_version INTEGER NOT NULL DEFAULT 1,
                last_login_at TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS login_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip_addr TEXT NOT NULL,
                email TEXT NOT NULL DEFAULT '',
                success INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS public_rate_limits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bucket TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS activity_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                page_path TEXT NOT NULL DEFAULT '/',
                visitor_id TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'direct',
                detail TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT NOT NULL,
                bundle_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS trash (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_slug TEXT NOT NULL,
                bloc_json TEXT NOT NULL,
                deleted_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titre TEXT NOT NULL,
                formule TEXT NOT NULL,
                snapshot_json TEXT NOT NULL,
                resultat TEXT NOT NULL,
                devise TEXT NOT NULL,
                client_nom TEXT NOT NULL DEFAULT '',
                client_email TEXT NOT NULL DEFAULT '',
                statut TEXT NOT NULL DEFAULT 'nouveau',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS contact_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                email TEXT NOT NULL,
                sujet TEXT NOT NULL DEFAULT '',
                message TEXT NOT NULL,
                statut TEXT NOT NULL DEFAULT 'nouveau',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS social_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plateforme TEXT NOT NULL,
                contenu TEXT NOT NULL,
                lien_utm TEXT NOT NULL,
                statut TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS backup_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                size_bytes INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS ai_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                periode TEXT NOT NULL,
                resume_markdown TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        _ensure_column(conn, "admin_users", "last_totp_step", "INTEGER NOT NULL DEFAULT -1")
        _ensure_column(conn, "quotes", "statut", "TEXT NOT NULL DEFAULT 'nouveau'")
        _ensure_column(conn, "quotes", "notes", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "contact_messages", "statut", "TEXT NOT NULL DEFAULT 'nouveau'")
        _ensure_column(conn, "contact_messages", "notes", "TEXT NOT NULL DEFAULT ''")

        row = conn.execute("SELECT id FROM site_state WHERE id = 1").fetchone()
        if not row:
            now = _now_iso()
            conn.execute(
                "INSERT INTO site_state (id, bundle_json, updated_at) VALUES (1, ?, ?)",
                (seed_json, now),
            )
            conn.execute(
                "INSERT INTO versions (label, bundle_json, created_at) VALUES (?, ?, ?)",
                ("Version initiale", seed_json, now),
            )
        conn.commit()


def _load_bundle() -> dict[str, Any]:
    with _get_db() as conn:
        row = conn.execute("SELECT bundle_json FROM site_state WHERE id = 1").fetchone()
        if row:
            return json.loads(row["bundle_json"])
    return json.loads(BUNDLE_SEED_PATH.read_text(encoding="utf-8"))


def _save_bundle(bundle: dict[str, Any]) -> None:
    now = _now_iso()
    raw = json.dumps(bundle, ensure_ascii=False)
    with _get_db() as conn:
        conn.execute(
            "UPDATE site_state SET bundle_json = ?, updated_at = ? WHERE id = 1",
            (raw, now),
        )
        conn.commit()


def _get_setting(key: str, default: str = "") -> str:
    with _get_db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default


def _set_setting(key: str, value: str) -> None:
    with _get_db() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        conn.commit()


def _resolve_llm_key(provider: str) -> str | None:
    p = (provider or "gemini").lower().strip()
    stored = _get_setting(f"secret_api_key_{p}", "").strip()
    if stored:
        return stored
    env_map = {
        "gemini": os.environ.get("GEMINI_API_KEY", ""),
        "openai": os.environ.get("OPENAI_API_KEY", ""),
        "anthropic": os.environ.get("ANTHROPIC_API_KEY", ""),
    }
    val = env_map.get(p, "").strip()
    return val if val else None


def _client_ip() -> str:
    return get_trusted_client_ip(request.remote_addr, request.headers.get("X-Forwarded-For"))


def _check_rate_limit(conn: sqlite3.Connection, ip_addr: str, email: str = "") -> bool:
    cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=15)).isoformat(timespec="seconds").replace("+00:00", "Z")
    row_ip = conn.execute(
        "SELECT COUNT(*) AS cnt FROM login_attempts WHERE ip_addr = ? AND success = 0 AND created_at >= ?",
        (ip_addr, cutoff),
    ).fetchone()
    if int(row_ip["cnt"] if row_ip else 0) >= 8:
        return False
    norm_email = (email or "").strip().lower()
    if norm_email:
        row_em = conn.execute(
            "SELECT COUNT(*) AS cnt FROM login_attempts WHERE email = ? AND success = 0 AND created_at >= ?",
            (norm_email, cutoff),
        ).fetchone()
        if int(row_em["cnt"] if row_em else 0) >= 8:
            return False
    return True


def _check_public_rate_limit(conn: sqlite3.Connection, bucket: str, ip_addr: str, limit: int, window_seconds: int = 60) -> bool:
    now_dt = datetime.datetime.now(datetime.timezone.utc)
    cutoff = (now_dt - datetime.timedelta(seconds=window_seconds)).isoformat(timespec="seconds").replace("+00:00", "Z")
    old_cutoff = (now_dt - datetime.timedelta(hours=1)).isoformat(timespec="seconds").replace("+00:00", "Z")
    key = f"{bucket}:{ip_addr}"[:160]
    conn.execute("DELETE FROM public_rate_limits WHERE created_at < ?", (old_cutoff,))
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM public_rate_limits WHERE bucket = ? AND created_at >= ?",
        (key, cutoff),
    ).fetchone()
    if int(row["cnt"] if row else 0) >= limit:
        return False
    conn.execute("INSERT INTO public_rate_limits (bucket, created_at) VALUES (?, ?)", (key, _now_iso()))
    conn.commit()
    return True


def _parse_public_json(max_bytes: int = _MAX_PUBLIC_JSON_BYTES) -> tuple[dict[str, Any] | None, Any]:
    raw = getattr(request, "data", b"") or b""
    if len(raw) > max_bytes:
        return None, (jsonify({"erreur": "Charge utile trop volumineuse."}), 413)
    data = request.get_json(silent=True)
    return (data if isinstance(data, dict) else {}), None


def _auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"erreur": "Authentification administrateur requise."}), 401
        token = header[7:].strip()
        payload = verify_session_token(_session_secret(), token)
        if not payload:
            return jsonify({"erreur": "Session expirée ou invalide."}), 401
        uid = int(payload.get("uid", 0))
        if uid > 0:
            with _get_db() as conn:
                user = conn.execute("SELECT * FROM admin_users WHERE id = ?", (uid,)).fetchone()
                if not user or int(user["token_version"]) != int(payload.get("ver", 1)):
                    return jsonify({"erreur": "Session révoquée ou utilisateur introuvable."}), 401
                g.admin_user = dict(user)
        else:
            g.admin_user = {"id": 0, "email": "admin@site.local", "nom": "Propriétaire", "role": "super_admin", "totp_enabled": 0}
        return fn(*args, **kwargs)

    return wrapper


def _resolve_image_url(props: dict[str, Any], catalogue: dict[str, Any]) -> str:
    ref = props.get("photo") or props.get("image") or props.get("src") or ""
    if not ref:
        return ""
    s = str(ref).strip()
    if s.startswith(("http://", "https://", "/")):
        return s
    if s in catalogue:
        cand = str(catalogue[s].get("url", "")).strip()
        if cand.startswith(("http://", "https://", "/")):
            return cand
    return ""


def _prepare_blocks_for_render(page: dict[str, Any], bundle: dict[str, Any]) -> list[dict[str, Any]]:
    variables = bundle.get("variables", {})
    catalogue = bundle.get("catalogue_photos", {})
    composants = bundle.get("composants", {})
    theme = bundle.get("theme", {})
    site_url = str((bundle.get("site") or {}).get("url") or "/")
    reseaux_cfg = bundle.get("reseaux_sociaux") or {}
    rendered = []

    for blk in page.get("blocs", []):
        b = dict(blk)
        props = dict(blk.get("props", {}) or {})
        style = resoudre_style_bloc(blk, composants=composants, theme=theme)
        b["style"] = style
        b["anim_class"] = classes_animation_bloc(style)
        b["image_url"] = _resolve_image_url(props, catalogue)
        btype = b.get("type")

        if btype == "Hero":
            for key in ("titre", "sous_titre", "texte", "bouton_texte", "bouton_secondaire_texte"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
        elif btype == "Titre":
            for key in ("texte", "sous_titre"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
        elif btype == "Texte":
            raw = str(props.get("contenu") or props.get("texte") or "")
            props["contenu_resolu"] = interpoler_variables_texte(raw, variables)
        elif btype == "Liste":
            if props.get("titre"):
                props["titre"] = interpoler_variables_texte(str(props["titre"]), variables)
            raw_items = props.get("elements") or props.get("items") or []
            props["elements_resolus"] = [interpoler_variables_texte(str(x), variables) for x in raw_items]
        elif btype == "Callout":
            for key in ("titre", "texte", "contenu"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
        elif btype == "Avis":
            for key in ("commentaire", "texte", "resultat"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
        elif btype == "FAQ":
            if props.get("titre"):
                props["titre"] = interpoler_variables_texte(str(props["titre"]), variables)
            faq_enfants = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                cp["question"] = interpoler_variables_texte(str(cp.get("question") or child.get("nom") or ""), variables)
                cp["reponse"] = interpoler_variables_texte(str(cp.get("reponse", "")), variables)
                cb["props"] = cp
                faq_enfants.append(cb)
            b["enfants_resolus"] = faq_enfants
        elif btype == "Devis":
            for key in ("titre", "description"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
            devis_enfants = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                cp["nom_resolu"] = str(cp.get("nom") or child.get("nom") or "")
                cp["label_resolu"] = str(cp.get("label") or cp["nom_resolu"])
                cp["has_min"] = cp.get("min") is not None
                cp["has_max"] = cp.get("max") is not None
                opts_raw = cp.get("options") or []
                opts_norm = []
                for opt in opts_raw:
                    if isinstance(opt, dict):
                        opts_norm.append({
                            "valeur": str(opt.get("valeur", "")),
                            "label": str(opt.get("label", opt.get("valeur", ""))),
                        })
                    else:
                        opts_norm.append({"valeur": str(opt), "label": str(opt)})
                cp["options_resolues"] = opts_norm
                cb["props"] = cp
                devis_enfants.append(cb)
            b["enfants_resolus"] = devis_enfants
        elif btype == "Produits":
            for key in ("titre", "sous_titre", "description"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
            try:
                pcols = int(props.get("colonnes", 3))
            except Exception:
                pcols = 3
            b["colonnes_grid"] = pcols if pcols in (1, 2, 3, 4) else 3
            enfants_resolus = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                cstyle = resoudre_style_bloc(child, composants=composants, theme=theme)
                cb["style"] = cstyle
                cb["anim_class"] = classes_animation_bloc(cstyle)
                cb["image_url"] = _resolve_image_url(cp, catalogue)
                cp["description_resolue"] = interpoler_variables_texte(str(cp.get("description", "")), variables)
                prix_resolu = str(cp.get("prix", "0"))
                if cp.get("formule"):
                    try:
                        prix_resolu = str(evaluer_formule(str(cp["formule"]), variables=variables))
                    except Exception:
                        pass
                cb["prix_resolu"] = prix_resolu
                cb["props"] = cp
                enfants_resolus.append(cb)
            b["enfants_resolus"] = enfants_resolus
        elif btype in ("Cartes", "Grille"):
            if props.get("titre"):
                props["titre"] = interpoler_variables_texte(str(props["titre"]), variables)
            try:
                cols = int(props.get("colonnes", 3))
            except Exception:
                cols = 3
            b["colonnes_grid"] = cols if cols in (1, 2, 3, 4) else 3
            props["sous_titre_resolu"] = interpoler_variables_texte(str(props.get("sous_titre", "")), variables)
            props["description_resolue"] = interpoler_variables_texte(str(props.get("description", "")), variables)
            cartes_resolues = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                cstyle = resoudre_style_bloc(child, composants=composants, theme=theme)
                cb["style"] = cstyle
                cb["anim_class"] = classes_animation_bloc(cstyle)
                cb["image_url"] = _resolve_image_url(cp, catalogue)
                cp["titre_resolu"] = interpoler_variables_texte(str(cp.get("titre") or child.get("nom") or ""), variables)
                cp["sous_titre_resolu"] = interpoler_variables_texte(str(cp.get("sous_titre", "")), variables)
                cp["description_resolue"] = interpoler_variables_texte(
                    str(cp.get("description") or cp.get("texte") or cp.get("contenu") or ""),
                    variables,
                )
                raw_pts = cp.get("elements") or cp.get("items") or cp.get("points") or []
                cp["elements_resolus"] = [interpoler_variables_texte(str(x), variables) for x in raw_pts]
                cb["props"] = cp
                cartes_resolues.append(cb)
            b["enfants_resolus"] = cartes_resolues
        elif btype == "Tarifs":
            for key in ("titre", "sous_titre", "description"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
            try:
                tcols = int(props.get("colonnes", 3))
            except Exception:
                tcols = 3
            b["colonnes_grid"] = tcols if tcols in (1, 2, 3, 4) else 3
            plans_resolus = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                cstyle = resoudre_style_bloc(child, composants=composants, theme=theme)
                cb["style"] = cstyle
                cb["anim_class"] = classes_animation_bloc(cstyle)
                for pkey in ("nom", "description", "cible", "bouton_texte", "badge"):
                    if pkey in cp and cp[pkey] is not None:
                        cp[pkey] = interpoler_variables_texte(str(cp[pkey]), variables)
                raw_feats = cp.get("elements") or cp.get("items") or []
                cp["elements_resolus"] = [interpoler_variables_texte(str(x), variables) for x in raw_feats]
                cb["props"] = cp
                plans_resolus.append(cb)
            b["enfants_resolus"] = plans_resolus
        elif btype == "Comparatif":
            for key in ("titre", "sous_titre", "description", "colonne_nous", "colonne_autre"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
            criteres = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                for ckey in ("nom", "detail", "nous", "autre"):
                    if ckey in cp and cp[ckey] is not None:
                        cp[ckey] = interpoler_variables_texte(str(cp[ckey]), variables)
                cb["props"] = cp
                criteres.append(cb)
            b["enfants_resolus"] = criteres
        elif btype == "Equipe":
            for key in ("titre", "sous_titre", "description"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
            try:
                ecols = int(props.get("colonnes", 3))
            except Exception:
                ecols = 3
            b["colonnes_grid"] = ecols if ecols in (1, 2, 3, 4) else 3
            membres = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                cstyle = resoudre_style_bloc(child, composants=composants, theme=theme)
                cb["style"] = cstyle
                cb["anim_class"] = classes_animation_bloc(cstyle)
                cb["image_url"] = _resolve_image_url(cp, catalogue)
                for mkey in ("nom", "role", "bio", "specialite"):
                    if mkey in cp and cp[mkey] is not None:
                        cp[mkey] = interpoler_variables_texte(str(cp[mkey]), variables)
                cb["props"] = cp
                membres.append(cb)
            b["enfants_resolus"] = membres
        elif btype == "Temoignages":
            for key in ("titre", "sous_titre"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
            try:
                avcols = int(props.get("colonnes", 3))
            except Exception:
                avcols = 3
            b["colonnes_grid"] = avcols if avcols in (1, 2, 3, 4) else 3
            avis_list = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                cstyle = resoudre_style_bloc(child, composants=composants, theme=theme)
                cb["style"] = cstyle
                cb["anim_class"] = classes_animation_bloc(cstyle)
                for akey in ("commentaire", "texte", "resultat", "auteur", "role", "entreprise"):
                    if akey in cp and cp[akey] is not None:
                        cp[akey] = interpoler_variables_texte(str(cp[akey]), variables)
                cb["props"] = cp
                avis_list.append(cb)
            b["enfants_resolus"] = avis_list
        elif btype == "Statistiques":
            for key in ("titre", "sous_titre"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
            try:
                scols = int(props.get("colonnes", 4))
            except Exception:
                scols = 4
            b["colonnes_grid"] = scols if scols in (1, 2, 3, 4) else 4
            mets = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                for skey in ("valeur", "label", "detail", "unite"):
                    if skey in cp and cp[skey] is not None:
                        cp[skey] = interpoler_variables_texte(str(cp[skey]), variables)
                cb["props"] = cp
                mets.append(cb)
            b["enfants_resolus"] = mets
        elif btype == "Partenaires":
            if props.get("titre"):
                props["titre"] = interpoler_variables_texte(str(props["titre"]), variables)
            if not props.get("logos") and props.get("elements"):
                props["logos"] = [interpoler_variables_texte(str(x), variables) for x in props.get("elements", [])]
            parts = []
            for child in blk.get("enfants", []):
                cb = dict(child)
                cp = dict(child.get("props", {}) or {})
                cb["image_url"] = _resolve_image_url(cp, catalogue)
                parts.append(cb)
            b["enfants_resolus"] = parts
        elif btype == "Legales":
            for key in ("titre", "contenu", "editeur", "hebergeur"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
        elif btype == "Galerie":
            if props.get("titre"):
                props["titre"] = interpoler_variables_texte(str(props["titre"]), variables)
            try:
                cols = int(props.get("colonnes", 3))
            except Exception:
                cols = 3
            b["colonnes_grid"] = cols if cols in (1, 2, 3, 4) else 3
            photos_resolues = []
            for item in props.get("photos") or []:
                if isinstance(item, dict):
                    url = _resolve_image_url(item, catalogue)
                    leg = str(item.get("legende") or item.get("alt") or "")
                else:
                    url = _resolve_image_url({"photo": str(item)}, catalogue)
                    leg = str(item) if not str(item).startswith(("http://", "https://", "/")) else ""
                if url:
                    photos_resolues.append({"url": url, "legende": leg, "alt": leg or str(props.get("titre", "Galerie"))})
            for child in blk.get("enfants", []):
                cp = dict(child.get("props", {}) or {})
                url = _resolve_image_url(cp, catalogue)
                if url:
                    leg = str(cp.get("legende") or cp.get("alt") or child.get("nom") or "")
                    photos_resolues.append({"url": url, "legende": leg, "alt": leg or str(props.get("titre", "Galerie"))})
            b["photos_resolues"] = photos_resolues
        elif btype == "SocialFeed":
            for key in ("titre", "description", "cta_texte"):
                if key in props and props[key] is not None:
                    props[key] = interpoler_variables_texte(str(props[key]), variables)
            plateformes = props.get("plateformes") or reseaux_cfg.get("plateformes") or []
            liens_cfg = reseaux_cfg.get("liens") or {}
            plateformes_resolues = []
            for plat in plateformes:
                if isinstance(plat, dict):
                    p_nom = str(plat.get("nom") or plat.get("plateforme") or "")
                    p_base = str(plat.get("url") or liens_cfg.get(p_nom) or site_url or "/")
                else:
                    p_nom = str(plat)
                    p_base = str(liens_cfg.get(p_nom) or site_url or "/")
                if p_nom:
                    plateformes_resolues.append({
                        "nom": p_nom,
                        "url": construire_lien_utm(p_base, p_nom, campagne="social_feed"),
                    })
            b["plateformes_resolues"] = plateformes_resolues

        b["props"] = props
        rendered.append(b)
    return rendered


def _build_legal_virtual_page(bundle: dict[str, Any], slug: str) -> dict[str, Any] | None:
    site = bundle.get("site", {}) or {}
    leg = bundle.get("legales", {}) or {}
    nom = site.get("nom", "Entreprise")
    raison = site.get("raison_sociale") or nom
    siret = site.get("siret") or "En cours d'immatriculation"
    adresse = site.get("adresse") or "Siège social sur demande"
    email = site.get("dpo_email") or site.get("email") or "contact@exemple.fr"
    hebergeur = site.get("hebergeur") or "Vercel Inc. / Infrastructure Cloud UE"

    if slug == "mentions-legales":
        contenu = leg.get("mentions_legales") or (
            f"Éditeur du site : {raison} — SIRET : {siret}\n"
            f"Adresse : {adresse}\n"
            f"Contact : {email}\n"
            f"Directeur de publication : Direction générale de {nom}\n"
            f"Hébergement : {hebergeur}\n\n"
            "Propriété intellectuelle : Tous les textes, visuels, marques et architectures présentés sur ce site restent la propriété exclusive de l'éditeur."
        )
        return {
            "slug": "mentions-legales",
            "titre": "Mentions légales",
            "description": f"Mentions légales et informations réglementaires de {nom}.",
            "mots_cles": ["mentions légales", nom],
            "visible_menu": False,
            "blocs": [
                {"type": "Hero", "props": {"titre": "Mentions légales", "sous_titre": f"Informations légales, éditeur et hébergement de {nom}."}, "style": {"animation": "apparition"}, "enfants": []},
                {"type": "Legales", "props": {"titre": "Éditeur & Hébergement", "contenu": contenu, "editeur": raison, "siret": siret, "hebergeur": hebergeur, "dpo_email": email}, "style": {"animation": "glisse-haut"}, "enfants": []},
            ],
        }
    if slug == "confidentialite":
        contenu = leg.get("confidentialite") or (
            f"{raison} traite les données soumises via ses formulaires (nom, email, message, demande de devis) uniquement pour répondre à vos sollicitations commerciales, conformément au RGPD (Règlement UE 2016/679).\n\n"
            "Durée de conservation : 36 mois maximum après le dernier échange.\n"
            "Sécurité : chiffrement HTTPS/TLS, journalisation protégée et absence totale de revente à des tiers.\n"
            f"Exercice de vos droits (accès, rectification, effacement, opposition) : écrivez à {email}."
        )
        return {
            "slug": "confidentialite",
            "titre": "Politique de confidentialité",
            "description": f"Politique de confidentialité et protection des données personnelles (RGPD) de {nom}.",
            "mots_cles": ["confidentialité", "RGPD", nom],
            "visible_menu": False,
            "blocs": [
                {"type": "Hero", "props": {"titre": "Politique de confidentialité (RGPD)", "sous_titre": "Transparence complète sur la collecte, la sécurité et vos droits sur vos données."}, "style": {"animation": "apparition"}, "enfants": []},
                {"type": "Legales", "props": {"titre": "Protection des données personnelles", "contenu": contenu, "editeur": raison, "dpo_email": email}, "style": {"animation": "glisse-haut"}, "enfants": []},
            ],
        }
    if slug == "cgu-cgv":
        contenu = leg.get("cgv") or (
            f"Les présentes Conditions Générales d'Utilisation et de Vente régissent l'accès au site de {raison} ainsi que les prestations proposées.\n\n"
            "1. Devis & Commandes : Les estimations générées en ligne constituent une indication transparente ; toute commande est confirmée par validation écrite.\n"
            "2. Tarifs & Facturation : Les prix sont exprimés dans la devise affichée sur le site selon la périodicité choisie (mensuelle ou annuelle).\n"
            "3. Responsabilité & Droit applicable : Droit français ; tout litige relève des juridictions compétentes du siège de l'éditeur."
        )
        return {
            "slug": "cgu-cgv",
            "titre": "CGU / CGV",
            "description": f"Conditions générales d'utilisation et de vente de {nom}.",
            "mots_cles": ["CGU", "CGV", nom],
            "visible_menu": False,
            "blocs": [
                {"type": "Hero", "props": {"titre": "Conditions Générales (CGU / CGV)", "sous_titre": f"Cadre contractuel d'utilisation et de vente des prestations {nom}."}, "style": {"animation": "apparition"}, "enfants": []},
                {"type": "Legales", "props": {"titre": "Conditions Générales d'Utilisation et de Vente", "contenu": contenu, "editeur": raison, "siret": siret, "dpo_email": email}, "style": {"animation": "glisse-haut"}, "enfants": []},
            ],
        }
    return None


def _find_page(bundle: dict[str, Any], slug: str | None = None) -> tuple[dict[str, Any], list[dict[str, Any]], bool]:
    pages = bundle.get("pages", [])
    flat: list[dict[str, Any]] = []

    def _collect(lst: list[dict[str, Any]]) -> None:
        for p in lst:
            flat.append(p)
            _collect(p.get("sous_pages", []))

    _collect(pages)
    if not flat:
        empty = {"slug": "accueil", "titre": "Accueil", "description": "", "blocs": [], "visible_menu": True}
        return empty, [empty], not bool(slug)

    nav_pages = [p for p in pages if p.get("visible_menu", True)]
    if not slug:
        return flat[0], nav_pages, True
    for p in flat:
        if p.get("slug") == slug:
            return p, nav_pages, True
    legal_page = _build_legal_virtual_page(bundle, slug)
    if legal_page:
        return legal_page, nav_pages, True
    return flat[0], nav_pages, False


def _resolve_contact_cta_href(current_page: dict[str, Any], bundle: dict[str, Any]) -> str:
    if any(b.get("type") in ("Contact", "Devis") for b in current_page.get("blocs", [])):
        return "#contact"
    pages = bundle.get("pages", [])
    first_slug = pages[0].get("slug", "accueil") if pages else "accueil"
    for p in pages:
        if any(b.get("type") in ("Contact", "Devis") for b in p.get("blocs", [])):
            pslug = p.get("slug", "")
            return "#contact" if pslug == first_slug else f"/{pslug}#contact"
    email = (bundle.get("site") or {}).get("email", "")
    return f"mailto:{email}" if email else "#contact"


def _collect_supervision_context(bundle: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    with _get_db() as conn:
        events = [dict(r) for r in conn.execute("SELECT * FROM activity_events ORDER BY id DESC LIMIT 500").fetchall()]
        quotes = [dict(r) for r in conn.execute("SELECT id, titre, resultat, devise, client_nom, client_email, statut, notes, created_at FROM quotes ORDER BY id DESC LIMIT 100").fetchall()]
        msgs = [dict(r) for r in conn.execute("SELECT id, nom, email, sujet, message, statut, notes, created_at FROM contact_messages ORDER BY id DESC LIMIT 100").fetchall()]
        cutoff_24h = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=24)).isoformat(timespec="seconds").replace("+00:00", "Z")
        failed = [dict(r) for r in conn.execute("SELECT * FROM login_attempts WHERE success = 0 AND created_at >= ?", (cutoff_24h,)).fetchall()]
    summary = calculer_resume_activite(events, quotes, msgs, days=7)
    alerts = detecter_alertes_intelligentes(summary, failed, bundle)
    return summary, alerts, {"quotes": quotes[:10], "messages": msgs[:10]}


app = Flask(__name__, template_folder="templates", static_folder="static")
if hasattr(app, "config"):
    app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024
_init_db()


@app.after_request
def _apply_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        (
            "default-src 'self'; "
            "script-src 'self' https://www.googletagmanager.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "img-src 'self' https: data:; "
            "connect-src 'self' https://www.google-analytics.com https://region1.google-analytics.com; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        ),
    )
    if os.environ.get("FLASK_DEBUG", "false").lower() not in ("1", "true", "yes"):
        proto = request.headers.get("X-Forwarded-Proto", "")
        if proto == "https" or str(getattr(request, "url_root", "")).startswith("https://"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.route("/favicon.svg")
def serve_favicon_svg():
    bundle = _load_bundle()
    site = bundle.get("site", {})
    theme = bundle.get("theme", {})
    initial = html.escape(str(site.get("nom", "S") or "S").strip()[:1].upper())
    primary = html.escape(str(theme.get("couleur_primaire", "#2563eb") or "#2563eb"))
    secondary = html.escape(str(theme.get("couleur_secondaire", "#7c3aed") or "#7c3aed"))
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{primary}"/><stop offset="100%" stop-color="{secondary}"/>'
        f'</linearGradient></defs>'
        f'<rect width="64" height="64" rx="16" fill="url(#g)"/>'
        f'<text x="50%" y="54%" dominant-baseline="middle" text-anchor="middle" '
        f'fill="#ffffff" font-family="system-ui,sans-serif" font-size="32" font-weight="800">{initial}</text>'
        f'</svg>'
    )
    return Response(svg, mimetype="image/svg+xml")


@app.route("/manifest.webmanifest")
def serve_manifest():
    bundle = _load_bundle()
    site = bundle.get("site", {})
    theme = bundle.get("theme", {})
    manifest = {
        "name": site.get("nom", "SiteGenAI"),
        "short_name": str(site.get("nom", "Site"))[:18],
        "description": site.get("description", ""),
        "start_url": "/",
        "display": "standalone",
        "theme_color": theme.get("couleur_primaire", "#2563eb"),
        "background_color": theme.get("couleur_fond", "#ffffff"),
        "icons": [{"src": "/favicon.svg", "sizes": "any", "type": "image/svg+xml"}],
    }
    return Response(json.dumps(manifest, ensure_ascii=False), mimetype="application/manifest+json; charset=utf-8")


@app.route("/.well-known/security.txt")
def serve_security_txt():
    bundle = _load_bundle()
    email = str((bundle.get("site") or {}).get("email") or "security@exemple.fr").strip()
    expires = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = f"Contact: mailto:{email}\nExpires: {expires}\nPreferred-Languages: fr, en\n"
    return Response(body, mimetype="text/plain; charset=utf-8")


@app.route("/")
@app.route("/<slug>")
def render_public_page(slug: str | None = None):
    if slug in ("favicon.ico",):
        return serve_favicon_svg()
    raw_bundle = _load_bundle()
    requested_lang = (request.args.get("lang") or "").strip() or None
    bundle, active_lang = traduire_bundle(raw_bundle, lang_code=requested_lang)
    i18n_cfg = bundle.get("i18n") or {}
    langues = i18n_cfg.get("langues") or []
    i18n_actif = bool(i18n_cfg.get("actif") and langues)
    ui_labels = obtenir_libelles_ui(active_lang, i18n_cfg)

    site = bundle.get("site", {})
    theme = bundle.get("theme", {})
    current_page, nav_pages, found = _find_page(bundle, slug=slug)
    if not found:
        not_found_page = {
            "slug": slug or "404",
            "titre": "Page introuvable (404)",
            "description": f"La page demandée est introuvable sur {site.get('nom', 'ce site')}.",
            "blocs": [
                {
                    "type": "Hero",
                    "props": {
                        "badge": "Erreur 404",
                        "titre": "Cette page est introuvable",
                        "sous_titre": "L'adresse demandée n'existe pas ou a été déplacée. Revenez vers l'accueil pour continuer votre visite.",
                        "bouton_texte": "Retour à l'accueil",
                        "bouton_lien": "/",
                    },
                    "style": {"animation": "apparition"},
                    "enfants": [],
                }
            ],
        }
        rendered_blocks = _prepare_blocks_for_render(not_found_page, bundle)
        html_404 = render_template(
            "site.html",
            site=site,
            theme=theme,
            analytics=bundle.get("analytics", {}),
            integrations=bundle.get("integrations", {}),
            chatbot=bundle.get("chatbot", {}),
            bulle=bundle.get("bulle_discussion", {}),
            current_page=not_found_page,
            nav_pages=nav_pages,
            rendered_blocks=rendered_blocks,
            contact_cta_href="/",
            css_variables=generer_css_variables(theme),
            fonts_url=generer_google_fonts_url(theme),
            json_ld_list=[],
            page_title=f"404 — Page introuvable — {site.get('nom', 'Site')}",
            page_description=not_found_page["description"],
            page_keywords="",
            canonical_url=request.url_root,
            current_path=request.path,
            active_lang=active_lang,
            langues=langues,
            i18n_actif=i18n_actif,
            ui=ui_labels,
            current_year=datetime.datetime.now(datetime.timezone.utc).year,
        )
        return html_404, 404

    rendered_blocks = _prepare_blocks_for_render(current_page, bundle)
    contact_cta_href = _resolve_contact_cta_href(current_page, bundle)
    domaine = str(site.get("domaine", request.url_root)).rstrip("/")
    first_slug = (bundle.get("pages") or [{}])[0].get("slug")
    current_path = "/" if not slug or slug == first_slug else f"/{current_page.get('slug', '')}"
    canonical = f"{domaine}{current_path}"

    page_title = f"{current_page.get('titre', '')} — {site.get('nom', 'Site')}" if slug else f"{site.get('nom', 'Site')} — {current_page.get('titre', '')}"
    page_desc = current_page.get("description") or site.get("description", "")
    keywords = ", ".join(current_page.get("mots_cles") or bundle.get("seo", {}).get("mots_cles_cibles") or [])

    return render_template(
        "site.html",
        site=site,
        theme=theme,
        analytics=bundle.get("analytics", {}),
        integrations=bundle.get("integrations", {}),
        chatbot=bundle.get("chatbot", {}),
        bulle=bundle.get("bulle_discussion", {}),
        current_page=current_page,
        nav_pages=nav_pages,
        rendered_blocks=rendered_blocks,
        contact_cta_href=contact_cta_href,
        css_variables=generer_css_variables(theme),
        fonts_url=generer_google_fonts_url(theme),
        json_ld_list=generer_json_ld(bundle, page=current_page),
        page_title=page_title,
        page_description=page_desc,
        page_keywords=keywords,
        canonical_url=canonical,
        current_path=current_path,
        active_lang=active_lang,
        langues=langues,
        i18n_actif=i18n_actif,
        ui=ui_labels,
        current_year=datetime.datetime.now(datetime.timezone.utc).year,
    )


@app.route("/dashboard")
def render_dashboard():
    bundle = _load_bundle()
    return render_template("dashboard.html", site=bundle.get("site", {}), backend="flask")


@app.route("/sitemap.xml")
def serve_sitemap():
    bundle = _load_bundle()
    xml = generer_sitemap_xml(bundle, base_url=request.url_root.rstrip("/"))
    return Response(xml, mimetype="application/xml")


@app.route("/robots.txt")
def serve_robots():
    bundle = _load_bundle()
    txt = generer_robots_txt(bundle, base_url=request.url_root.rstrip("/"))
    return Response(txt, mimetype="text/plain")


@app.route("/llms.txt")
def serve_llms_txt():
    bundle = _load_bundle()
    txt = generer_llms_txt(bundle)
    return Response(txt, mimetype="text/markdown; charset=utf-8")


# --- API Publiques & Télémétrie ---

@app.route("/api/track", methods=["POST"])
def api_track_event():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    ip_addr = _client_ip()
    with _get_db() as conn:
        if not _check_public_rate_limit(conn, "track", ip_addr, limit=60, window_seconds=60):
            return jsonify({"ok": False, "erreur": "Trop de requêtes."}), 429
    etype = str(data.get("event_type", "page_view")).strip()[:40]
    allowed_events = {"page_view", "cta_click", "form_start", "form_submit", "form_abandon", "js_error"}
    if etype not in allowed_events:
        return jsonify({"ok": False}), 400
    page_path = str(data.get("page_path", "/"))[:200]
    visitor_id = str(data.get("visitor_id", ""))[:80]
    source = str(data.get("source", "direct"))[:80]
    detail = str(data.get("detail", ""))[:240]
    with _get_db() as conn:
        conn.execute(
            "INSERT INTO activity_events (event_type, page_path, visitor_id, source, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (etype, page_path, visitor_id, source, detail, _now_iso()),
        )
        conn.commit()
    return jsonify({"ok": True}), 201


@app.route("/api/devis/calculer", methods=["POST"])
def api_devis_preview():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    with _get_db() as conn:
        if not _check_public_rate_limit(conn, "devis_calc", _client_ip(), limit=30, window_seconds=60):
            return jsonify({"erreur": "Trop de requêtes."}), 429
    formule = str(data.get("formule", "")).strip()[:400]
    champs = data.get("champs") or {}
    bundle = _load_bundle()
    try:
        res = evaluer_formule(formule, variables=bundle.get("variables", {}), champs=champs)
        return jsonify({
            "ok": True,
            "resultat": str(res),
            "symbole": bundle.get("site", {}).get("symbole_devise", "€"),
        })
    except FormulaError as exc:
        return jsonify(exc.to_dict()), 400


@app.route("/api/devis", methods=["POST"])
def api_devis_create():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    with _get_db() as conn:
        if not _check_public_rate_limit(conn, "devis", _client_ip(), limit=10, window_seconds=60):
            return jsonify({"erreur": "Trop de devis soumis."}), 429
    if is_honeypot_triggered(data):
        with _get_db() as conn:
            conn.execute(
                "INSERT INTO activity_events (event_type, page_path, source, detail, created_at) VALUES ('spam_blocked', '/devis', 'bot', 'honeypot', ?)",
                (_now_iso(),),
            )
            conn.commit()
        return jsonify({"ok": True}), 201
    titre = str(data.get("titre", "Devis")).strip()[:200]
    formule = str(data.get("formule", "")).strip()[:400]
    champs = data.get("champs") or {}
    client_nom = str(data.get("client_nom", "")).strip()[:160]
    client_email = str(data.get("client_email", "")).strip()[:200]
    bundle = _load_bundle()
    devise = bundle.get("site", {}).get("devise", "EUR")
    try:
        snapshot = creer_snapshot_devis(titre, formule, bundle.get("variables", {}), champs, devise=devise)
    except FormulaError as exc:
        return jsonify(exc.to_dict()), 400

    now = _now_iso()
    with _get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO quotes (titre, formule, snapshot_json, resultat, devise, client_nom, client_email, statut, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'nouveau', ?)
            """,
            (titre, formule, json.dumps(snapshot, ensure_ascii=False), snapshot["resultat"], devise, client_nom, client_email, now),
        )
        qid = cur.lastrowid
        conn.execute(
            "INSERT INTO activity_events (event_type, page_path, source, detail, created_at) VALUES ('form_submit', '/devis', 'web', ?, ?)",
            (titre[:120], now),
        )
        conn.commit()

    return jsonify({
        "ok": True,
        "id": qid,
        "snapshot": snapshot,
        "symbole": bundle.get("site", {}).get("symbole_devise", "€"),
    }), 201


@app.route("/api/contact", methods=["POST"])
def api_contact_create():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    with _get_db() as conn:
        if not _check_public_rate_limit(conn, "contact", _client_ip(), limit=5, window_seconds=60):
            return jsonify({"ok": False, "erreur": "Trop de messages envoyés. Réessayez dans une minute."}), 429
    if is_honeypot_triggered(data):
        with _get_db() as conn:
            conn.execute(
                "INSERT INTO activity_events (event_type, page_path, source, detail, created_at) VALUES ('spam_blocked', '/contact', 'bot', 'honeypot', ?)",
                (_now_iso(),),
            )
            conn.commit()
        return jsonify({"ok": True}), 201

    nom = str(data.get("nom", "")).strip()[:160]
    email = str(data.get("email", "")).strip()[:200]
    sujet = str(data.get("sujet", "")).strip()[:200]
    message = str(data.get("message", "")).strip()[:4000]
    if not nom or not is_valid_email(email) or not message:
        return jsonify({"ok": False, "erreur": "Nom, email valide et message requis."}), 400

    now = _now_iso()
    with _get_db() as conn:
        conn.execute(
            "INSERT INTO contact_messages (nom, email, sujet, message, statut, created_at) VALUES (?, ?, ?, ?, 'nouveau', ?)",
            (nom, email, sujet, message, now),
        )
        conn.execute(
            "INSERT INTO activity_events (event_type, page_path, source, detail, created_at) VALUES ('form_submit', '/contact', 'web', ?, ?)",
            (sujet[:120] or "Contact", now),
        )
        conn.commit()

    bundle = _load_bundle()
    ga_id = bundle.get("analytics", {}).get("ga4_measurement_id") or os.environ.get("GA4_MEASUREMENT_ID", "")
    ga_sec = os.environ.get("GA4_API_SECRET", "")
    if ga_id and ga_sec:
        envoyer_evenement_ga4(ga_id, ga_sec, client_id=f"web-{int(time.time())}", event_name="generate_lead")

    webhook_url = _get_setting("secret_webhook_leads_url", "").strip()
    if webhook_url and is_safe_url(webhook_url):
        publier_webhook_social(webhook_url, plateforme="crm_lead", contenu=f"{nom} ({email}) : {message[:200]}", lien_utm="")

    return jsonify({"ok": True}), 201


@app.route("/api/chat", methods=["POST"])
def api_chat_visiteur():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    with _get_db() as conn:
        if not _check_public_rate_limit(conn, "chat", _client_ip(), limit=15, window_seconds=60):
            return jsonify({"ok": False, "erreur": "Trop de messages au chatbot. Réessayez dans une minute."}), 429
    question = str(data.get("question", "")).strip()[:1000]
    historique = (data.get("historique") or [])[-10:] if isinstance(data.get("historique"), list) else []
    lang = str(data.get("lang", "")).strip()[:12] or None
    if not question:
        return jsonify({"ok": False, "erreur": "Question vide."}), 400
    bundle = _load_bundle()
    provider = (bundle.get("chatbot") or {}).get("fournisseur", "gemini")
    res = repondre_visiteur(
        bundle,
        question=question,
        historique=historique,
        api_key=_resolve_llm_key(provider),
        lang=lang,
        visitor_id=_client_ip(),
    )
    if res.get("bloque_securite"):
        status = 400
    elif res.get("quota_depasse"):
        status = 429
    else:
        status = 200 if res.get("ok") else 503
    return jsonify(res), status


# --- Auth Administrateur (Email + Mot de passe + 2FA TOTP + Récupération + Protection Brute-force) ---

@app.route("/api/auth/status", methods=["GET"])
def api_auth_status():
    with _get_db() as conn:
        user_count = conn.execute("SELECT COUNT(*) AS cnt FROM admin_users").fetchone()["cnt"]
        legacy = conn.execute("SELECT value FROM settings WHERE key = 'owner_passcode_hash'").fetchone()
        env_pass = bool(os.environ.get("DASHBOARD_ADMIN_PASSCODE", "").strip())
        has_any = int(user_count) > 0 or legacy is not None or env_pass
        totp_any = conn.execute("SELECT COUNT(*) AS cnt FROM admin_users WHERE totp_enabled = 1").fetchone()["cnt"]
        return jsonify({
            "needs_bootstrap": not has_any,
            "has_admin_users": int(user_count) > 0,
            "has_2fa": int(totp_any) > 0,
            "bootstrap_requires_token": True,
            "setup_token_configured": bool(os.environ.get("SITEGENAI_SETUP_TOKEN", "").strip()),
        })


@app.route("/api/auth/bootstrap", methods=["POST"])
def api_auth_bootstrap():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    expected_token = os.environ.get("SITEGENAI_SETUP_TOKEN", "").strip()
    provided_token = str(data.get("setup_token") or request.headers.get("X-Setup-Token") or "").strip()
    with _get_db() as conn:
        user_count = conn.execute("SELECT COUNT(*) AS cnt FROM admin_users").fetchone()["cnt"]
        legacy = conn.execute("SELECT value FROM settings WHERE key = 'owner_passcode_hash'").fetchone()
        if int(user_count) > 0 or legacy or os.environ.get("DASHBOARD_ADMIN_PASSCODE", "").strip():
            return jsonify({"erreur": "L'espace administrateur est déjà initialisé."}), 403
        if not expected_token or not constant_time_equals(provided_token, expected_token):
            return jsonify({"erreur": "Jeton d'initialisation requis ou invalide. Définissez SITEGENAI_SETUP_TOKEN ou utilisez `sitegenai create-admin`."}), 403
        password = str(data.get("password") or data.get("passcode") or "").strip()
        email = str(data.get("email") or "admin@site.local").strip().lower()[:200]
        nom = str(data.get("nom") or "Administrateur principal").strip()[:160]
        pw_err = enforce_password_strength(password, MIN_ADMIN_PASSWORD_LENGTH)
        if pw_err:
            return jsonify({"erreur": pw_err}), 400
        if not is_valid_email(email):
            return jsonify({"erreur": "Adresse email administrateur invalide."}), 400
        hashed = hash_password(password)
        now = _now_iso()
        cur = conn.execute(
            "INSERT INTO admin_users (email, nom, role, password_hash, token_version, last_login_at, created_at) VALUES (?, ?, 'super_admin', ?, 1, ?, ?)",
            (email, nom, hashed, now, now),
        )
        uid = int(cur.lastrowid)
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('owner_passcode_hash', ?)", (hashed,))
        conn.commit()
    token = issue_session_token(_session_secret(), user_id=uid, token_version=1)
    return jsonify({
        "ok": True,
        "token": token,
        "user": {"id": uid, "email": email, "nom": nom, "role": "super_admin", "totp_enabled": False},
    }), 201


@app.route("/api/auth/login", methods=["POST"])
def api_auth_login():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    email = str(data.get("email", "")).strip().lower()[:200]
    password = str(data.get("password") or data.get("passcode") or "").strip()
    totp_code = str(data.get("totp_code", "")).strip()
    challenge_token = str(data.get("challenge_token", "")).strip()
    ip_addr = _client_ip()

    with _get_db() as conn:
        if not _check_rate_limit(conn, ip_addr, email=email):
            return jsonify({"erreur": "Trop de tentatives échouées. Réessayez dans 15 minutes."}), 429

        # Étape 2 du flux 2FA (via challenge_token)
        if challenge_token and totp_code:
            c_payload = verify_session_token(_session_secret(), challenge_token)
            if not c_payload or c_payload.get("ver") != -2:
                return jsonify({"erreur": "Jeton de défi 2FA expiré. Reconnectez-vous."}), 401
            user = conn.execute("SELECT * FROM admin_users WHERE id = ?", (int(c_payload["uid"]),)).fetchone()
            ok_totp, used_step = (False, -1)
            if user:
                last_step = int(user["last_totp_step"]) if "last_totp_step" in user.keys() else -1
                ok_totp, used_step = verify_totp_step(user["totp_secret"], totp_code, last_used_step=last_step)
            if not user or not ok_totp:
                conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 0, ?)", (ip_addr, user["email"] if user else email, _now_iso()))
                conn.commit()
                return jsonify({"erreur": "Code 2FA invalide ou déjà utilisé."}), 401
            now = _now_iso()
            conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 1, ?)", (ip_addr, user["email"], now))
            conn.execute("UPDATE admin_users SET last_login_at = ?, last_totp_step = ? WHERE id = ?", (now, used_step, user["id"]))
            conn.commit()
            token = issue_session_token(_session_secret(), user_id=user["id"], token_version=user["token_version"])
            return jsonify({
                "ok": True,
                "token": token,
                "user": {"id": user["id"], "email": user["email"], "nom": user["nom"], "role": user["role"], "totp_enabled": bool(user["totp_enabled"])},
            })

        env_pass = os.environ.get("DASHBOARD_ADMIN_PASSCODE", "").strip()
        if env_pass and constant_time_equals(password, env_pass):
            conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 1, ?)", (ip_addr, email or "env", _now_iso()))
            conn.commit()
            return jsonify({"ok": True, "token": issue_session_token(_session_secret(), user_id=0, token_version=1), "user": {"id": 0, "email": email or "admin@site.local", "nom": "Propriétaire", "role": "super_admin", "totp_enabled": False}})

        user = None
        if email:
            user = conn.execute("SELECT * FROM admin_users WHERE email = ?", (email,)).fetchone()
        else:
            user = conn.execute("SELECT * FROM admin_users ORDER BY id ASC LIMIT 1").fetchone()

        if user:
            if not verify_password(password, user["password_hash"]):
                conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 0, ?)", (ip_addr, user["email"], _now_iso()))
                conn.commit()
                return jsonify({"erreur": "Identifiants incorrects."}), 401
            used_step = int(user["last_totp_step"]) if "last_totp_step" in user.keys() else -1
            if int(user["totp_enabled"]):
                if not totp_code:
                    ctok = issue_session_token(_session_secret(), user_id=user["id"], token_version=-2, ttl_seconds=300)
                    return jsonify({"ok": False, "requires_2fa": True, "challenge_token": ctok})
                ok_totp, used_step = verify_totp_step(user["totp_secret"], totp_code, last_used_step=used_step)
                if not ok_totp:
                    conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 0, ?)", (ip_addr, user["email"], _now_iso()))
                    conn.commit()
                    return jsonify({"erreur": "Code 2FA incorrect ou déjà utilisé."}), 401
            now = _now_iso()
            conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 1, ?)", (ip_addr, user["email"], now))
            conn.execute("UPDATE admin_users SET last_login_at = ?, last_totp_step = ? WHERE id = ?", (now, used_step, user["id"]))
            conn.commit()
            token = issue_session_token(_session_secret(), user_id=user["id"], token_version=user["token_version"])
            return jsonify({
                "ok": True,
                "token": token,
                "user": {"id": user["id"], "email": user["email"], "nom": user["nom"], "role": user["role"], "totp_enabled": bool(user["totp_enabled"])},
            })

        # Fallback legacy setting hash
        legacy = conn.execute("SELECT value FROM settings WHERE key = 'owner_passcode_hash'").fetchone()
        if legacy and verify_password(password, legacy["value"]):
            conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 1, ?)", (ip_addr, email or "legacy", _now_iso()))
            conn.commit()
            return jsonify({"ok": True, "token": issue_session_token(_session_secret(), user_id=0, token_version=1), "user": {"id": 0, "email": "admin@site.local", "nom": "Propriétaire", "role": "super_admin", "totp_enabled": False}})

        conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 0, ?)", (ip_addr, email, _now_iso()))
        conn.commit()
        return jsonify({"erreur": "Identifiants incorrects."}), 401


@app.route("/api/auth/recover/request", methods=["POST"])
def api_auth_recover_request():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    ip_addr = _client_ip()
    email = str(data.get("email", "")).strip().lower()[:200]
    if not is_valid_email(email):
        return jsonify({"erreur": "Email valide requis."}), 400
    with _get_db() as conn:
        if not _check_public_rate_limit(conn, "recover", ip_addr, limit=5, window_seconds=900):
            return jsonify({"erreur": "Trop de demandes de récupération. Réessayez plus tard."}), 429
        user = conn.execute("SELECT * FROM admin_users WHERE email = ?", (email,)).fetchone()
        if user:
            code = f"{secrets.randbelow(900000) + 100000}"
            exp = int(time.time()) + 900
            conn.execute(
                "UPDATE admin_users SET recovery_code_hash = ?, recovery_expires_at = ? WHERE id = ?",
                (hash_password(code), exp, user["id"]),
            )
            conn.commit()
            webhook_url = _get_setting("secret_webhook_leads_url", "").strip()
            if webhook_url and is_safe_url(webhook_url):
                publier_webhook_social(webhook_url, plateforme="security_recovery", contenu=f"Code de récupération pour {email} valide 15 min.", lien_utm="")
            is_local = request.host.startswith(("127.0.0.1", "localhost")) and not os.environ.get("VERCEL")
            resp: dict[str, Any] = {"ok": True, "message": "Si cet email correspond à un compte administrateur, un code de récupération à usage unique vient d'être émis (validité 15 min)."}
            if is_local and not webhook_url:
                resp["dev_code"] = code
            return jsonify(resp)
    return jsonify({"ok": True, "message": "Si cet email correspond à un compte administrateur, un code de récupération a été émis."})


@app.route("/api/auth/recover/reset", methods=["POST"])
def api_auth_recover_reset():
    data, err_resp = _parse_public_json()
    if err_resp is not None:
        return err_resp
    assert data is not None
    ip_addr = _client_ip()
    email = str(data.get("email", "")).strip().lower()[:200]
    code = str(data.get("code", "")).strip()
    new_password = str(data.get("new_password", "")).strip()
    pw_err = enforce_password_strength(new_password, MIN_ADMIN_PASSWORD_LENGTH)
    if pw_err:
        return jsonify({"erreur": pw_err}), 400
    with _get_db() as conn:
        if not _check_rate_limit(conn, ip_addr, email=email):
            return jsonify({"erreur": "Trop de tentatives échouées. Réessayez plus tard."}), 429
        user = conn.execute("SELECT * FROM admin_users WHERE email = ?", (email,)).fetchone()
        if not user or not user["recovery_code_hash"] or int(time.time()) > int(user["recovery_expires_at"]):
            conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 0, ?)", (ip_addr, email, _now_iso()))
            conn.commit()
            return jsonify({"erreur": "Code de récupération invalide ou expiré."}), 400
        if not verify_password(code, user["recovery_code_hash"]):
            conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 0, ?)", (ip_addr, email, _now_iso()))
            conn.commit()
            return jsonify({"erreur": "Code de récupération invalide."}), 400
        new_ver = int(user["token_version"]) + 1
        conn.execute(
            "UPDATE admin_users SET password_hash = ?, recovery_code_hash = '', recovery_expires_at = 0, token_version = ? WHERE id = ?",
            (hash_password(new_password), new_ver, user["id"]),
        )
        conn.execute("INSERT INTO login_attempts (ip_addr, email, success, created_at) VALUES (?, ?, 1, ?)", (ip_addr, email, _now_iso()))
        conn.commit()
    return jsonify({"ok": True, "message": "Mot de passe réinitialisé. Connectez-vous avec vos nouveaux identifiants."})


@app.route("/api/auth/2fa/setup", methods=["POST"])
@_auth_required
def api_auth_2fa_setup():
    uid = int(g.admin_user.get("id", 0))
    if uid <= 0:
        return jsonify({"erreur": "Créez d'abord un compte administrateur nommé dans Paramètres."}), 400
    secret = generate_totp_secret()
    bundle = _load_bundle()
    issuer = bundle.get("site", {}).get("nom", "SiteGenAI")
    uri = build_otpauth_uri(secret, email=g.admin_user["email"], issuer=issuer)
    with _get_db() as conn:
        conn.execute("UPDATE admin_users SET totp_secret = ?, last_totp_step = -1 WHERE id = ?", (secret, uid))
        conn.commit()
    return jsonify({"ok": True, "secret": secret, "otpauth_uri": uri})


@app.route("/api/auth/2fa/enable", methods=["POST"])
@_auth_required
def api_auth_2fa_enable():
    uid = int(g.admin_user.get("id", 0))
    if uid <= 0:
        return jsonify({"erreur": "Compte administrateur requis."}), 400
    data = request.get_json(silent=True) or {}
    code = str(data.get("totp_code", "")).strip()
    with _get_db() as conn:
        user = conn.execute("SELECT * FROM admin_users WHERE id = ?", (uid,)).fetchone()
        if not user or not user["totp_secret"]:
            return jsonify({"erreur": "Initialisez d'abord le secret 2FA."}), 400
        last_step = int(user["last_totp_step"]) if "last_totp_step" in user.keys() else -1
        ok_totp, used_step = verify_totp_step(user["totp_secret"], code, last_used_step=last_step)
        if not ok_totp:
            return jsonify({"erreur": "Code TOTP invalide ou déjà utilisé. Vérifiez l'heure de votre appareil."}), 400
        conn.execute("UPDATE admin_users SET totp_enabled = 1, last_totp_step = ? WHERE id = ?", (used_step, uid))
        conn.commit()
    bundle = _load_bundle()
    bundle.setdefault("securite", {})["two_factor_enabled"] = True
    _save_bundle(bundle)
    return jsonify({"ok": True, "totp_enabled": True})


@app.route("/api/dashboard/media", methods=["GET", "POST"])
@_auth_required
def api_dashboard_media():
    uploads_root = BASE_DIR / "static" / "uploads"
    uploads_root.mkdir(parents=True, exist_ok=True)
    if request.method == "GET":
        files = []
        for p in sorted(uploads_root.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
                files.append({"name": p.name, "url": f"/static/uploads/{p.name}", "size": p.stat().st_size})
        return jsonify({"ok": True, "files": files[:50]})
    data, err_resp = _parse_public_json(max_bytes=3_000_000)
    if err_resp is not None:
        return err_resp
    assert data is not None
    raw_b64 = str(data.get("data_base64") or data.get("data_url") or "").strip()
    if "," in raw_b64 and raw_b64.startswith("data:"):
        raw_b64 = raw_b64.split(",", 1)[1]
    try:
        img_bytes = base64.b64decode(raw_b64, validate=True)
    except Exception:
        return jsonify({"erreur": "Image base64 invalide."}), 400
    try:
        ext, _mime = validate_uploaded_image(img_bytes)
    except ValueError as exc:
        return jsonify({"erreur": str(exc)}), 400
    orig_name = str(data.get("filename") or f"media{ext}").strip()
    raw_stem = Path(orig_name).stem
    stem = "".join(c if c.isalnum() or c in "-_" else "-" for c in raw_stem).strip("-") or "media"
    unique_name = f"{stem[:40]}-{secrets.token_hex(4)}{ext}"
    try:
        target = Path(safe_upload_target(uploads_root, unique_name))
    except ValueError as exc:
        return jsonify({"erreur": str(exc)}), 400
    target.write_bytes(img_bytes)
    return jsonify({"ok": True, "name": target.name, "url": f"/static/uploads/{target.name}"}), 201


@app.route("/api/auth/2fa/disable", methods=["POST"])
@_auth_required
def api_auth_2fa_disable():
    uid = int(g.admin_user.get("id", 0))
    data = request.get_json(silent=True) or {}
    password = str(data.get("password", "")).strip()
    with _get_db() as conn:
        user = conn.execute("SELECT * FROM admin_users WHERE id = ?", (uid,)).fetchone()
        if not user or not verify_password(password, user["password_hash"]):
            return jsonify({"erreur": "Mot de passe requis pour désactiver la 2FA."}), 403
        conn.execute("UPDATE admin_users SET totp_enabled = 0, totp_secret = '' WHERE id = ?", (uid,))
        conn.commit()
    bundle = _load_bundle()
    bundle.setdefault("securite", {})["two_factor_enabled"] = False
    _save_bundle(bundle)
    return jsonify({"ok": True, "totp_enabled": False})


@app.route("/api/auth/sessions/revoke", methods=["POST"])
@_auth_required
def api_auth_sessions_revoke():
    uid = int(g.admin_user.get("id", 0))
    if uid <= 0:
        return jsonify({"ok": True})
    with _get_db() as conn:
        user = conn.execute("SELECT token_version FROM admin_users WHERE id = ?", (uid,)).fetchone()
        new_ver = int(user["token_version"]) + 1 if user else 2
        conn.execute("UPDATE admin_users SET token_version = ? WHERE id = ?", (new_ver, uid))
        conn.commit()
    new_tok = issue_session_token(_session_secret(), user_id=uid, token_version=new_ver)
    return jsonify({"ok": True, "token": new_tok})


# --- API Dashboard Protégées ---

@app.route("/api/dashboard/overview", methods=["GET"])
@_auth_required
def api_dashboard_overview():
    bundle = _load_bundle()
    summary, alerts, recent = _collect_supervision_context(bundle)
    audit = analyser_seo_aeo(bundle)
    report = generer_rapport_automatise(bundle, summary, alerts, periode="hebdomadaire")
    with _get_db() as conn:
        reports = [dict(r) for r in conn.execute("SELECT id, periode, resume_markdown, created_at FROM ai_reports ORDER BY id DESC LIMIT 10").fetchall()]
    return jsonify({
        "ok": True,
        "summary": summary,
        "alerts": alerts,
        "report": report,
        "saved_reports": reports,
        "seo_score": audit["score_seo"],
        "aeo_score": audit["score_aeo"],
        "recent_leads": recent,
        "user": {
            "id": g.admin_user.get("id", 0),
            "email": g.admin_user.get("email", ""),
            "nom": g.admin_user.get("nom", "Administrateur"),
            "role": g.admin_user.get("role", "super_admin"),
            "totp_enabled": bool(g.admin_user.get("totp_enabled", 0)),
        },
    })


@app.route("/api/dashboard/reports", methods=["GET", "POST"])
@_auth_required
def api_dashboard_reports():
    if request.method == "GET":
        with _get_db() as conn:
            rows = [dict(r) for r in conn.execute("SELECT id, periode, resume_markdown, created_at FROM ai_reports ORDER BY id DESC LIMIT 20").fetchall()]
        return jsonify({"ok": True, "reports": rows})
    data = request.get_json(silent=True) or {}
    periode = "quotidien" if data.get("periode") == "quotidien" else "hebdomadaire"
    bundle = _load_bundle()
    summary, alerts, _ = _collect_supervision_context(bundle)
    rep = generer_rapport_automatise(bundle, summary, alerts, periode=periode)
    now = _now_iso()
    with _get_db() as conn:
        cur = conn.execute(
            "INSERT INTO ai_reports (periode, resume_markdown, metrics_json, created_at) VALUES (?, ?, ?, ?)",
            (periode, rep["resume_markdown"], json.dumps(rep["indicateurs"], ensure_ascii=False), now),
        )
        rid = cur.lastrowid
        conn.commit()
    rep["id"] = rid
    rep["created_at"] = now
    return jsonify({"ok": True, "report": rep}), 201


@app.route("/api/dashboard/bundle", methods=["GET", "PUT"])
@_auth_required
def api_dashboard_bundle():
    if request.method == "GET":
        return jsonify({"ok": True, "bundle": _load_bundle()})
    data = request.get_json(silent=True) or {}
    new_bundle = data.get("bundle")
    if not isinstance(new_bundle, dict):
        return jsonify({"erreur": "Bundle JSON invalide."}), 400
    _save_bundle(new_bundle)
    return jsonify({"ok": True})


@app.route("/api/dashboard/products", methods=["GET", "POST"])
@_auth_required
def api_dashboard_products():
    bundle = _load_bundle()
    pages = bundle.get("pages", [])
    if request.method == "GET":
        items = []
        idx = 0
        for p in pages:
            pslug = p.get("slug", "accueil")
            for blk in p.get("blocs", []):
                if blk.get("type") == "Produits":
                    for prod in blk.get("enfants", []):
                        pp = prod.get("props", {}) or {}
                        items.append({
                            "index": idx,
                            "page_slug": pslug,
                            "nom": pp.get("nom") or prod.get("nom") or "",
                            "prix": pp.get("prix", "0.00"),
                            "formule": pp.get("formule", ""),
                            "unite": pp.get("unite", ""),
                            "categorie": pp.get("categorie", ""),
                            "description": pp.get("description", ""),
                            "photo": pp.get("photo", ""),
                            "animation": (prod.get("style") or {}).get("animation", "inclinaison-souris"),
                            "disponible": pp.get("disponible", True),
                        })
                        idx += 1
        return jsonify({"ok": True, "products": items})

    data = request.get_json(silent=True) or {}
    nom = str(data.get("nom", "")).strip()
    if not nom:
        return jsonify({"erreur": "Nom du produit requis."}), 400
    target_slug = str(data.get("page_slug") or (pages[0]["slug"] if pages else "accueil"))
    target_page = next((p for p in pages if p.get("slug") == target_slug), pages[0] if pages else None)
    if not target_page:
        return jsonify({"erreur": "Aucune page disponible."}), 400
    prod_blk = next((b for b in target_page.get("blocs", []) if b.get("type") == "Produits"), None)
    if prod_blk is None:
        prod_blk = {
            "type": "Produits",
            "nom": "Catalogue",
            "props": {"titre": "Nos produits & services", "colonnes": 3},
            "style": {},
            "enfants": [],
        }
        target_page.setdefault("blocs", []).append(prod_blk)
    prod_blk.setdefault("enfants", []).append({
        "type": "Produit",
        "nom": nom,
        "composant": None,
        "props": {
            "nom": nom,
            "prix": str(data.get("prix", "0.00")),
            "formule": str(data.get("formule", "")),
            "unite": str(data.get("unite", "")),
            "categorie": str(data.get("categorie", "")),
            "description": str(data.get("description", "")),
            "photo": str(data.get("photo", "")),
            "disponible": bool(data.get("disponible", True)),
        },
        "style": {"animation": str(data.get("animation", "inclinaison-souris"))},
        "enfants": [],
    })
    _save_bundle(bundle)
    return jsonify({"ok": True})


@app.route("/api/dashboard/i18n", methods=["GET", "PUT"])
@_auth_required
def api_dashboard_i18n():
    bundle = _load_bundle()
    if request.method == "GET":
        i18n = bundle.get("i18n") or {"actif": False, "langue_defaut": "fr", "langues": [], "entrees": {}}
        return jsonify({"ok": True, "i18n": i18n})
    data = request.get_json(silent=True) or {}
    new_i18n = data.get("i18n")
    if not isinstance(new_i18n, dict):
        return jsonify({"erreur": "Objet i18n invalide."}), 400
    bundle["i18n"] = {
        "actif": bool(new_i18n.get("actif", False)),
        "langue_defaut": str(new_i18n.get("langue_defaut", "fr")),
        "langues": list(new_i18n.get("langues") or []),
        "entrees": dict(new_i18n.get("entrees") or {}),
    }
    _save_bundle(bundle)
    return jsonify({"ok": True, "i18n": bundle["i18n"]})


@app.route("/api/dashboard/i18n/csv", methods=["GET", "POST"])
@_auth_required
def api_dashboard_i18n_csv():
    bundle = _load_bundle()
    if request.method == "GET":
        i18n = bundle.get("i18n") or {"actif": False, "langue_defaut": "fr", "langues": [], "entrees": {}}
        csv_text = exporter_csv_traductions(i18n)
        return Response(csv_text, mimetype="text/csv; charset=utf-8")
    data = request.get_json(silent=True) or {}
    csv_text = str(data.get("csv", "")).strip()
    if not csv_text:
        return jsonify({"erreur": "Contenu CSV vide."}), 400
    try:
        parsed = parser_csv_traductions(csv_text, existing_i18n=bundle.get("i18n"))
    except ValueError as exc:
        return jsonify({"erreur": str(exc)}), 400
    bundle["i18n"] = parsed
    _save_bundle(bundle)
    return jsonify({"ok": True, "i18n": parsed}), 201


@app.route("/api/dashboard/products/<int:product_idx>", methods=["PUT", "DELETE"])
@_auth_required
def api_dashboard_product_detail(product_idx: int):
    bundle = _load_bundle()
    flat_refs = []
    for p in bundle.get("pages", []):
        for blk in p.get("blocs", []):
            if blk.get("type") == "Produits":
                for i, prod in enumerate(blk.get("enfants", [])):
                    flat_refs.append((blk["enfants"], i, prod))
    if product_idx < 0 or product_idx >= len(flat_refs):
        return jsonify({"erreur": "Produit introuvable."}), 404
    parent_list, pos, prod = flat_refs[product_idx]

    if request.method == "DELETE":
        parent_list.pop(pos)
        _save_bundle(bundle)
        return jsonify({"ok": True})

    data = request.get_json(silent=True) or {}
    pp = prod.setdefault("props", {})
    for field in ("nom", "prix", "formule", "unite", "categorie", "description", "photo"):
        if field in data:
            pp[field] = str(data[field])
    if "disponible" in data:
        pp["disponible"] = bool(data["disponible"])
    if "animation" in data:
        prod.setdefault("style", {})["animation"] = str(data["animation"])
    _save_bundle(bundle)
    return jsonify({"ok": True})


@app.route("/api/dashboard/versions", methods=["GET", "POST"])
@_auth_required
def api_dashboard_versions():
    if request.method == "GET":
        with _get_db() as conn:
            rows = conn.execute("SELECT id, label, created_at FROM versions ORDER BY id DESC LIMIT 20").fetchall()
            return jsonify({"versions": [dict(r) for r in rows]})
    data = request.get_json(silent=True) or {}
    label = str(data.get("label", "Sauvegarde manuelle")).strip()
    bundle = _load_bundle()
    now = _now_iso()
    with _get_db() as conn:
        conn.execute(
            "INSERT INTO versions (label, bundle_json, created_at) VALUES (?, ?, ?)",
            (label, json.dumps(bundle, ensure_ascii=False), now),
        )
        conn.commit()
    return jsonify({"ok": True}), 201


@app.route("/api/dashboard/versions/<int:version_id>/restore", methods=["POST"])
@_auth_required
def api_dashboard_version_restore(version_id: int):
    with _get_db() as conn:
        row = conn.execute("SELECT bundle_json FROM versions WHERE id = ?", (version_id,)).fetchone()
        if not row:
            return jsonify({"erreur": "Version introuvable."}), 404
        bundle = json.loads(row["bundle_json"])
    _save_bundle(bundle)
    return jsonify({"ok": True})


@app.route("/api/dashboard/trash", methods=["GET", "POST"])
@_auth_required
def api_dashboard_trash():
    if request.method == "GET":
        with _get_db() as conn:
            rows = conn.execute("SELECT id, page_slug, bloc_json, deleted_at FROM trash ORDER BY id DESC LIMIT 20").fetchall()
            items = [
                {"id": r["id"], "page_slug": r["page_slug"], "bloc": json.loads(r["bloc_json"]), "deleted_at": r["deleted_at"]}
                for r in rows
            ]
            return jsonify({"items": items})
    data = request.get_json(silent=True) or {}
    page_slug = str(data.get("page_slug", "accueil"))
    bloc = data.get("bloc") or {}
    now = _now_iso()
    with _get_db() as conn:
        conn.execute(
            "INSERT INTO trash (page_slug, bloc_json, deleted_at) VALUES (?, ?, ?)",
            (page_slug, json.dumps(bloc, ensure_ascii=False), now),
        )
        conn.commit()
    return jsonify({"ok": True}), 201


@app.route("/api/dashboard/trash/<int:item_id>/restore", methods=["POST"])
@_auth_required
def api_dashboard_trash_restore(item_id: int):
    with _get_db() as conn:
        row = conn.execute("SELECT page_slug, bloc_json FROM trash WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return jsonify({"erreur": "Élément introuvable."}), 404
        bloc = json.loads(row["bloc_json"])
        slug = row["page_slug"]
        conn.execute("DELETE FROM trash WHERE id = ?", (item_id,))
        conn.commit()

    bundle = _load_bundle()
    pages = bundle.get("pages", [])
    target = next((p for p in pages if p.get("slug") == slug), pages[0] if pages else None)
    if target is not None:
        target.setdefault("blocs", []).append(bloc)
        _save_bundle(bundle)
    return jsonify({"ok": True})


@app.route("/api/dashboard/seo-audit", methods=["GET"])
@_auth_required
def api_dashboard_seo_audit():
    bundle = _load_bundle()
    return jsonify(analyser_seo_aeo(bundle))


@app.route("/api/dashboard/monitoring", methods=["GET"])
@_auth_required
def api_dashboard_monitoring():
    bundle = _load_bundle()
    analytics_cfg = bundle.get("analytics", {})
    ga4 = recuperer_rapport_ga4(property_id=analytics_cfg.get("ga4_property_id"))
    gsc = recuperer_rapport_gsc(site_url=analytics_cfg.get("gsc_site_url"))
    seo_audit = analyser_seo_aeo(bundle)
    strategie = analyser_strategie_croisee(seo_audit, ga4, gsc)

    with _get_db() as conn:
        rows = conn.execute("SELECT id, plateforme, contenu, lien_utm, statut, created_at FROM social_posts ORDER BY id DESC LIMIT 20").fetchall()
        posts = [dict(r) for r in rows]

    return jsonify({"ga4": ga4, "gsc": gsc, "strategie": strategie, "social_posts": posts})


@app.route("/api/dashboard/social", methods=["POST"])
@_auth_required
def api_dashboard_social():
    data = request.get_json(silent=True) or {}
    plateforme = str(data.get("plateforme", "linkedin")).strip()
    contenu = str(data.get("contenu", "")).strip()
    if not contenu:
        return jsonify({"erreur": "Contenu requis."}), 400
    bundle = _load_bundle()
    base_url = bundle.get("site", {}).get("domaine") or request.url_root.rstrip("/")
    lien_utm = construire_lien_utm(base_url, plateforme=plateforme)
    webhook_url = os.environ.get("SOCIAL_WEBHOOK_URL", "").strip()
    dispatch = publier_webhook_social(webhook_url, plateforme=plateforme, contenu=contenu, lien_utm=lien_utm)
    statut = "publié" if dispatch.get("sent") else "planifié (brouillon prêt)"
    now = _now_iso()
    with _get_db() as conn:
        conn.execute(
            "INSERT INTO social_posts (plateforme, contenu, lien_utm, statut, created_at) VALUES (?, ?, ?, ?, ?)",
            (plateforme, contenu, lien_utm, statut, now),
        )
        conn.commit()
    return jsonify({"ok": True, "statut": statut, "lien_utm": lien_utm}), 201


@app.route("/api/chat/dashboard", methods=["POST"])
@_auth_required
def api_chat_dashboard():
    data = request.get_json(silent=True) or {}
    instruction = str(data.get("instruction", "")).strip()
    historique = data.get("historique") or []
    if not instruction:
        return jsonify({"ok": False, "erreur": "Instruction vide."}), 400

    bundle = _load_bundle()
    analytics_cfg = bundle.get("analytics", {})
    summary, alerts, recent = _collect_supervision_context(bundle)
    monitoring_data = {
        "summary": summary,
        "alerts": alerts,
        "recent_leads": recent,
        "ga4": recuperer_rapport_ga4(property_id=analytics_cfg.get("ga4_property_id")),
        "gsc": recuperer_rapport_gsc(site_url=analytics_cfg.get("gsc_site_url")),
    }
    provider = (bundle.get("chatbot") or {}).get("fournisseur", "gemini")
    role = str((getattr(g, "admin_user", None) or {}).get("role", "super_admin"))
    res = repondre_assistant_proprietaire(
        bundle,
        instruction=instruction,
        historique=historique,
        monitoring_data=monitoring_data,
        api_key=_resolve_llm_key(provider),
        role=role,
    )
    status = 200 if res.get("ok") else (403 if "Accès refusé" in str(res.get("erreur", "")) else 503)
    return jsonify(res), status


@app.route("/api/dashboard/actions", methods=["POST"])
@_auth_required
def api_dashboard_execute_action():
    data = request.get_json(silent=True) or {}
    action = data.get("action") or {}
    atype = action.get("type", "")
    payload = action.get("payload") or {}
    bundle = _load_bundle()

    if atype == "ajouter_faq":
        pages = bundle.get("pages", [])
        if pages:
            faq_blk = next((b for b in pages[0].get("blocs", []) if b.get("type") == "FAQ"), None)
            if faq_blk is None:
                faq_blk = {"type": "FAQ", "props": {"titre": "Questions fréquentes"}, "style": {}, "enfants": []}
                pages[0].setdefault("blocs", []).append(faq_blk)
            faq_blk.setdefault("enfants", []).append({
                "type": "Question",
                "props": {
                    "question": payload.get("question", "Question"),
                    "reponse": payload.get("reponse", ""),
                },
                "style": {},
                "enfants": [],
            })
            _save_bundle(bundle)
            return jsonify({"ok": True})

    elif atype == "optimiser_seo_page":
        slug = payload.get("slug", "accueil")
        for p in bundle.get("pages", []):
            if p.get("slug") == slug or slug == "accueil":
                if payload.get("description"):
                    p["description"] = str(payload["description"])
                if payload.get("mots_cles"):
                    p["mots_cles"] = list(payload["mots_cles"])
                _save_bundle(bundle)
                return jsonify({"ok": True})

    elif atype == "mettre_a_jour_variable":
        nom = payload.get("nom")
        if nom:
            bundle.setdefault("variables", {})[nom] = {
                "valeur": str(payload.get("valeur", "0")),
                "unite": str(payload.get("unite", "")),
                "description": str(payload.get("description", "")),
            }
            _save_bundle(bundle)
            return jsonify({"ok": True})

    elif atype == "ajouter_connaissance":
        bundle.setdefault("base_connaissance", []).append({
            "titre": str(payload.get("titre", "Information")),
            "contenu": str(payload.get("contenu", "")),
            "categorie": "aeo",
        })
        _save_bundle(bundle)
        return jsonify({"ok": True})

    elif atype == "brouillon_social":
        plateforme = str(payload.get("plateforme", "linkedin"))
        contenu = str(payload.get("contenu", ""))
        base_url = bundle.get("site", {}).get("domaine") or request.url_root.rstrip("/")
        lien_utm = construire_lien_utm(base_url, plateforme=plateforme)
        now = _now_iso()
        with _get_db() as conn:
            conn.execute(
                "INSERT INTO social_posts (plateforme, contenu, lien_utm, statut, created_at) VALUES (?, ?, ?, ?, ?)",
                (plateforme, contenu, lien_utm, "suggéré par IA", now),
            )
            conn.commit()
        return jsonify({"ok": True})

    return jsonify({"erreur": f"Type d'action non supporté: {atype}"}), 400


@app.route("/api/dashboard/inbox", methods=["GET"])
@_auth_required
def api_dashboard_inbox():
    with _get_db() as conn:
        quotes = [dict(r) for r in conn.execute("SELECT id, titre, resultat, devise, client_nom, client_email, statut, notes, created_at FROM quotes ORDER BY id DESC LIMIT 100").fetchall()]
        msgs = [dict(r) for r in conn.execute("SELECT id, nom, email, sujet, message, statut, notes, created_at FROM contact_messages ORDER BY id DESC LIMIT 100").fetchall()]
    return jsonify({"quotes": quotes, "messages": msgs})


@app.route("/api/dashboard/leads/<lead_type>/<int:lead_id>", methods=["PATCH"])
@_auth_required
def api_dashboard_lead_update(lead_type: str, lead_id: int):
    if lead_type not in ("message", "quote"):
        return jsonify({"erreur": "Type de lead invalide."}), 400
    data = request.get_json(silent=True) or {}
    statut = str(data.get("statut", "nouveau")).strip()
    if statut not in ("nouveau", "contacté", "converti"):
        return jsonify({"erreur": "Statut invalide."}), 400
    notes = str(data.get("notes", ""))[:1000]
    table = "contact_messages" if lead_type == "message" else "quotes"
    with _get_db() as conn:
        cur = conn.execute(f"UPDATE {table} SET statut = ?, notes = ? WHERE id = ?", (statut, notes, lead_id))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"erreur": "Lead introuvable."}), 404
    return jsonify({"ok": True})


@app.route("/api/dashboard/leads/export.csv", methods=["GET"])
@_auth_required
def api_dashboard_leads_csv():
    def _safe_cell(val: Any) -> str:
        s = str(val or "")
        return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Type", "ID", "Nom", "Email", "Sujet / Offre", "Montant / Message", "Statut", "Notes", "Date"])
    with _get_db() as conn:
        for m in conn.execute("SELECT * FROM contact_messages ORDER BY id DESC").fetchall():
            writer.writerow(["Message", m["id"], _safe_cell(m["nom"]), _safe_cell(m["email"]), _safe_cell(m["sujet"]), _safe_cell(m["message"]), _safe_cell(m["statut"]), _safe_cell(m["notes"]), _safe_cell(m["created_at"])])
        for q in conn.execute("SELECT * FROM quotes ORDER BY id DESC").fetchall():
            writer.writerow(["Devis", q["id"], _safe_cell(q["client_nom"]), _safe_cell(q["client_email"]), _safe_cell(q["titre"]), _safe_cell(f"{q['resultat']} {q['devise']}"), _safe_cell(q["statut"]), _safe_cell(q["notes"]), _safe_cell(q["created_at"])])
    return Response(
        buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="leads_sitegenai.csv"'},
    )


@app.route("/api/dashboard/settings", methods=["GET", "PUT"])
@_auth_required
def api_dashboard_settings():
    bundle = _load_bundle()
    if request.method == "GET":
        return jsonify({
            "ok": True,
            "chatbot": bundle.get("chatbot", {}),
            "analytics": bundle.get("analytics", {}),
            "integrations": bundle.get("integrations", {}),
            "securite": bundle.get("securite", {}),
            "secrets_status": {
                "has_gemini_key": bool(_resolve_llm_key("gemini")),
                "has_openai_key": bool(_resolve_llm_key("openai")),
                "has_anthropic_key": bool(_resolve_llm_key("anthropic")),
                "has_emailing_key": bool(_get_setting("secret_emailing_api_key")),
                "has_webhook_leads": bool(_get_setting("secret_webhook_leads_url")),
            },
        })

    data = request.get_json(silent=True) or {}
    if isinstance(data.get("chatbot"), dict):
        cb = bundle.setdefault("chatbot", {})
        for k in ("nom_assistant", "fournisseur", "modele", "ton"):
            if k in data["chatbot"]:
                cb[k] = str(data["chatbot"][k])
    if isinstance(data.get("analytics"), dict):
        an = bundle.setdefault("analytics", {})
        for k in ("ga4_measurement_id", "ga4_property_id", "gsc_site_url"):
            if k in data["analytics"]:
                an[k] = str(data["analytics"][k])
    if isinstance(data.get("integrations"), dict):
        itg = bundle.setdefault("integrations", {})
        for k in ("emailing_provider", "emailing_list_id", "meta_pixel_id", "linkedin_partner_id", "tag_manager_id"):
            if k in data["integrations"]:
                itg[k] = str(data["integrations"][k])
    if isinstance(data.get("securite"), dict):
        sec = bundle.setdefault("securite", {})
        for k in ("auto_backup", "backup_frequency", "honeypot_enabled"):
            if k in data["securite"]:
                sec[k] = bool(data["securite"][k]) if k != "backup_frequency" else str(data["securite"][k])

    for skey, sfield in (
        ("secret_api_key_gemini", "gemini_api_key"),
        ("secret_api_key_openai", "openai_api_key"),
        ("secret_api_key_anthropic", "anthropic_api_key"),
        ("secret_emailing_api_key", "emailing_api_key"),
        ("secret_webhook_leads_url", "webhook_leads_url"),
    ):
        val = str(data.get(sfield, "")).strip()
        if val:
            _set_setting(skey, val)

    _save_bundle(bundle)
    return jsonify({"ok": True})


@app.route("/api/dashboard/admins", methods=["GET", "POST"])
@_auth_required
def api_dashboard_admins():
    with _get_db() as conn:
        if request.method == "GET":
            rows = conn.execute("SELECT id, email, nom, role, totp_enabled, last_login_at, created_at FROM admin_users ORDER BY id ASC").fetchall()
            return jsonify({"ok": True, "admins": [dict(r) for r in rows]})
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        nom = str(data.get("nom", "Éditeur")).strip()
        role = str(data.get("role", "admin")).strip()
        if role not in ("super_admin", "admin", "editeur"):
            role = "admin"
        password = str(data.get("password", "")).strip()
        pw_err = enforce_password_strength(password, MIN_ADMIN_PASSWORD_LENGTH)
        if not is_valid_email(email) or pw_err:
            return jsonify({"erreur": pw_err or "Adresse email invalide."}), 400
        if conn.execute("SELECT id FROM admin_users WHERE email = ?", (email,)).fetchone():
            return jsonify({"erreur": "Un administrateur avec cet email existe déjà."}), 409
        conn.execute(
            "INSERT INTO admin_users (email, nom, role, password_hash, token_version, created_at) VALUES (?, ?, ?, ?, 1, ?)",
            (email, nom, role, hash_password(password), _now_iso()),
        )
        conn.commit()
    return jsonify({"ok": True}), 201


@app.route("/api/dashboard/admins/<int:admin_id>", methods=["DELETE"])
@_auth_required
def api_dashboard_admin_delete(admin_id: int):
    if int(g.admin_user.get("id", 0)) == admin_id:
        return jsonify({"erreur": "Vous ne pouvez pas supprimer votre propre compte actif."}), 400
    with _get_db() as conn:
        cnt = conn.execute("SELECT COUNT(*) AS cnt FROM admin_users").fetchone()["cnt"]
        if int(cnt) <= 1:
            return jsonify({"erreur": "Impossible de supprimer le dernier administrateur."}), 400
        conn.execute("DELETE FROM admin_users WHERE id = ?", (admin_id,))
        conn.commit()
    return jsonify({"ok": True})


@app.route("/api/dashboard/backups", methods=["GET", "POST"])
@_auth_required
def api_dashboard_backups():
    if request.method == "GET":
        with _get_db() as conn:
            rows = conn.execute("SELECT id, label, size_bytes, created_at FROM backup_snapshots ORDER BY id DESC LIMIT 20").fetchall()
            return jsonify({"ok": True, "backups": [dict(r) for r in rows]})
    data = request.get_json(silent=True) or {}
    label = str(data.get("label", "")).strip() or f"Sauvegarde complète ({_now_iso()[:10]})"
    bundle = _load_bundle()
    with _get_db() as conn:
        quotes = [dict(r) for r in conn.execute("SELECT * FROM quotes").fetchall()]
        msgs = [dict(r) for r in conn.execute("SELECT * FROM contact_messages").fetchall()]
        posts = [dict(r) for r in conn.execute("SELECT * FROM social_posts").fetchall()]
        reports = [dict(r) for r in conn.execute("SELECT * FROM ai_reports").fetchall()]
        payload = json.dumps({
            "exported_at": _now_iso(),
            "bundle": bundle,
            "quotes": quotes,
            "contact_messages": msgs,
            "social_posts": posts,
            "ai_reports": reports,
        }, ensure_ascii=False)
        now = _now_iso()
        cur = conn.execute(
            "INSERT INTO backup_snapshots (label, payload_json, size_bytes, created_at) VALUES (?, ?, ?, ?)",
            (label, payload, len(payload.encode("utf-8")), now),
        )
        conn.commit()
        bid = cur.lastrowid
    return jsonify({"ok": True, "id": bid, "label": label, "size_bytes": len(payload.encode("utf-8")), "created_at": now}), 201


@app.route("/api/dashboard/backups/<int:backup_id>/restore", methods=["POST"])
@_auth_required
def api_dashboard_backup_restore(backup_id: int):
    with _get_db() as conn:
        row = conn.execute("SELECT payload_json FROM backup_snapshots WHERE id = ?", (backup_id,)).fetchone()
        if not row:
            return jsonify({"erreur": "Sauvegarde introuvable."}), 404
        snap = json.loads(row["payload_json"])
    if isinstance(snap.get("bundle"), dict):
        _save_bundle(snap["bundle"])
    return jsonify({"ok": True})


@app.route("/api/dashboard/backups/<int:backup_id>/download", methods=["GET"])
@_auth_required
def api_dashboard_backup_download(backup_id: int):
    with _get_db() as conn:
        row = conn.execute("SELECT label, payload_json FROM backup_snapshots WHERE id = ?", (backup_id,)).fetchone()
        if not row:
            return jsonify({"erreur": "Sauvegarde introuvable."}), 404
    return Response(
        row["payload_json"],
        mimetype="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="sitegenai_backup_{backup_id}.json"'},
    )


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "false").lower() in ("1", "true", "yes"),
    )
'''
