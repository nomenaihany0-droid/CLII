"""Générateur complet de projet web autonome Python (Django par défaut ou Flask) + CSS statique 3D + Vanilla JS + Vercel."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from .errors import SiteGenError
from .i18n import parser_csv_traductions
from .parsers import export_kivy, parse_file
from .seo_aeo import (
    analyser_seo_aeo,
    generer_llms_txt,
    generer_robots_txt,
    generer_sitemap_xml,
)
from .styles import ANIMATIONS_3D_CSS, compiler_css_statique
from .templates import (
    DASHBOARD_HTML_TEMPLATE,
    DASHBOARD_JS_TEMPLATE,
    DJANGO_API_INDEX_PY,
    DJANGO_CORE_ADMIN_PY,
    DJANGO_CORE_MIDDLEWARE_PY,
    DJANGO_CORE_MIGRATION_0001,
    DJANGO_CORE_MODELS_PY,
    DJANGO_CORE_URLS_PY,
    DJANGO_CORE_VIEWS_PY,
    DJANGO_MANAGE_PY,
    DJANGO_PROJECT_URLS_PY,
    DJANGO_REQUIREMENTS_TXT,
    DJANGO_SETTINGS_PY,
    DJANGO_VERCEL_JSON,
    DJANGO_WSGI_PY,
    FLASK_APP_TEMPLATE,
    SITE_DJANGO_HTML_TEMPLATE,
    SITE_HTML_TEMPLATE,
    SITE_JS_TEMPLATE,
)

MANIFEST_FILENAME = ".sitegenai-manifest.json"
BACKUP_DIRNAME = ".sitegenai-backups"

RUNTIME_MODULES = (
    "errors.py",
    "models.py",
    "formules.py",
    "styles.py",
    "seo_aeo.py",
    "monitoring.py",
    "chatbot.py",
    "i18n.py",
    "security.py",
)

VERCEL_JSON_CONTENT = json.dumps(
    {
        "version": 2,
        "builds": [
            {"src": "api/index.py", "use": "@vercel/python"},
        ],
        "routes": [
            {"src": "/static/(.*)", "dest": "/static/$1"},
            {"src": "/(.*)", "dest": "/api/index.py"},
        ],
    },
    indent=2,
) + "\n"

API_INDEX_PY = '''"""Point d'entrée WSGI Vercel pour l'application Flask générée par SiteGenAI."""

from app import app
'''

REQUIREMENTS_TXT = """Flask>=3.0.0
Werkzeug>=3.0.0
python-dotenv>=1.0.0
"""

ENV_EXAMPLE = """# Clé API Gemini (côté serveur uniquement, pour Chatbot SEO/AEO & Assistant Propriétaire)
GEMINI_API_KEY=
SITEGENAI_GEMINI_MODEL=gemini-2.5-flash

# Jeton requis pour /api/auth/bootstrap (ou utilisez `sitegenai create-admin .`)
SITEGENAI_SETUP_TOKEN=

# Secret Django / Session HMAC (requis en production sur Vercel)
DJANGO_SECRET_KEY=
SESSION_SECRET=

# Hôtes autorisés en production (séparés par des virgules, ex: monsite.fr,www.monsite.fr)
ALLOWED_HOSTS=
TRUSTED_PROXY=0

# Base de données persistante pour Vercel (PostgreSQL requis en production Django)
DATABASE_URL=

# Google Analytics 4, Emailing & Pixels de suivi (optionnels, pour le suivi réel avec consentement RGPD)
GA4_MEASUREMENT_ID=
GA4_API_SECRET=
GA4_PROPERTY_ID=
GSC_SITE_URL=
GOOGLE_ACCESS_TOKEN=
EMAILING_API_KEY=
TRACKING_PIXEL_ID=

# Webhook Réseaux Sociaux (optionnel : Make / Zapier / Buffer)
SOCIAL_WEBHOOK_URL=
"""

VERCEL_IGNORE = """__pycache__/
*.pyc
data/
staticfiles/
.env
.venv/
venv/
"""


def _build_static_css() -> str:
    return compiler_css_statique(
        SITE_HTML_TEMPLATE,
        SITE_DJANGO_HTML_TEMPLATE,
        DASHBOARD_HTML_TEMPLATE,
        SITE_JS_TEMPLATE,
        DASHBOARD_JS_TEMPLATE,
    )


def commit_generation_plan(
    planned: dict[str, bytes],
    output_dir: Path,
    *,
    force: bool = False,
    dry_run: bool = False,
    preserve_if_exists: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Valide les chemins, calcule le diff/conflits, sauvegarde les écrasements et écrit atomiquement."""
    out = output_dir.resolve()
    safe_planned: dict[str, bytes] = {}
    for rel, content_bytes in planned.items():
        rel_path = Path(rel)
        if rel_path.is_absolute():
            raise SiteGenError("CHEMIN_INVALIDE", f"Chemin absolu interdit dans le plan de génération : '{rel}'.")
        resolved_dest = (out / rel_path).resolve()
        try:
            resolved_dest.relative_to(out)
        except ValueError as exc:
            raise SiteGenError("CHEMIN_INVALIDE", f"Traversée de répertoire détectée : '{rel}'.") from exc
        safe_planned[rel_path.as_posix()] = content_bytes

    manifest_path = out / MANIFEST_FILENAME
    existing_manifest: dict[str, str] | None = None
    if manifest_path.exists():
        try:
            loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing_manifest = {str(k): str(v) for k, v in loaded.items()}
        except Exception:
            existing_manifest = None

    added: list[str] = []
    updated: list[str] = []
    unchanged: list[str] = []
    conflicts: list[str] = []
    preserved: list[str] = []

    effective_planned: dict[str, bytes] = {}
    for rel, content_bytes in sorted(safe_planned.items()):
        target = out / rel
        if not target.exists():
            added.append(rel)
            effective_planned[rel] = content_bytes
            continue
        if rel in preserve_if_exists:
            preserved.append(rel)
            continue
        current_sha = hashlib.sha256(target.read_bytes()).hexdigest()
        new_sha = hashlib.sha256(content_bytes).hexdigest()
        if current_sha == new_sha:
            unchanged.append(rel)
            continue
        effective_planned[rel] = content_bytes
        if existing_manifest is not None and existing_manifest.get(rel) == current_sha:
            updated.append(rel)
        else:
            conflicts.append(rel)

    diff_summary = {
        "added": added,
        "updated": updated,
        "unchanged": unchanged,
        "conflicts": conflicts,
        "preserved": preserved,
    }

    if dry_run:
        return {
            "dry_run": True,
            "planned_files": sorted(safe_planned.keys()),
            "conflicts": sorted(conflicts),
            "diff": diff_summary,
            "files_written": 0,
            "backup_dir": None,
        }

    if conflicts and not force:
        sample = ", ".join(conflicts[:5])
        raise SiteGenError(
            "FICHIERS_MODIFIES",
            f"Des fichiers ont été modifiés localement ({sample}). Utilisez --force pour écraser, --diff pour comparer ou --dry-run pour inspecter.",
        )

    out.parent.mkdir(parents=True, exist_ok=True)
    backup_dir: Path | None = None
    overwritten = [rel for rel in effective_planned if (out / rel).exists()]
    if overwritten:
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_dir = out / BACKUP_DIRNAME / stamp
        for rel in overwritten:
            src_file = out / rel
            bkp_file = backup_dir / rel
            bkp_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, bkp_file)

    new_manifest: dict[str, str] = {}
    if existing_manifest:
        new_manifest.update(existing_manifest)
    for rel, content_bytes in safe_planned.items():
        if rel in preserved and (out / rel).exists():
            new_manifest[rel] = hashlib.sha256((out / rel).read_bytes()).hexdigest()
        else:
            new_manifest[rel] = hashlib.sha256(content_bytes).hexdigest()
    manifest_bytes = (json.dumps(new_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")

    with tempfile.TemporaryDirectory(prefix=".sitegenai_stage_", dir=str(out.parent)) as stage_raw:
        stage = Path(stage_raw)
        for rel, content_bytes in effective_planned.items():
            staged_file = stage / rel
            staged_file.parent.mkdir(parents=True, exist_ok=True)
            staged_file.write_bytes(content_bytes)
        staged_manifest = stage / MANIFEST_FILENAME
        staged_manifest.write_bytes(manifest_bytes)

        out.mkdir(parents=True, exist_ok=True)
        for rel in effective_planned:
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage / rel, dest)
        os.replace(staged_manifest, manifest_path)

    return {
        "dry_run": False,
        "planned_files": sorted(safe_planned.keys()),
        "conflicts": sorted(conflicts),
        "diff": diff_summary,
        "files_written": len(safe_planned),
        "backup_dir": str(backup_dir) if backup_dir else None,
    }


def generer_projet_site(
    bundle: dict[str, Any],
    output_dir: str | Path,
    source_kivy: str | None = None,
    backend: str = "django",
    force: bool = False,
    dry_run: bool = False,
    mode: str = "dev",
    source_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Génère un projet web complet Django (par défaut), Statique ou Flask + CSS 3D + Vanilla JS + Vercel."""
    chosen_backend = backend.lower().strip()
    if chosen_backend not in ("django", "flask", "statique"):
        raise ValueError(f"Backend non supporté: '{backend}'. Choisissez 'django', 'statique' ou 'flask'.")

    chosen_mode = mode.lower().strip()
    if chosen_mode not in ("dev", "prod"):
        raise ValueError(f"Mode non supporté: '{mode}'. Choisissez 'dev' ou 'prod'.")

    src_dir_path = Path(source_dir).resolve() if source_dir else None

    if bundle.get("format_kivy") == "v7" or chosen_backend == "statique":
        from .v7_compiler import generer_v7_django, generer_v7_statique

        if chosen_backend == "statique":
            return generer_v7_statique(
                bundle,
                output_dir=output_dir,
                mode=chosen_mode,
                source_dir=src_dir_path,
                force=force,
                dry_run=dry_run,
            )
        if bundle.get("format_kivy") == "v7" and chosen_backend == "django":
            return generer_v7_django(
                bundle,
                output_dir=output_dir,
                mode=chosen_mode,
                source_kivy=source_kivy or "",
                source_dir=src_dir_path,
                force=force,
                dry_run=dry_run,
            )

    out = Path(output_dir).resolve()
    pkg_dir = Path(__file__).resolve().parent
    site_name = bundle.get("site", {}).get("nom", "Site Client")

    planned: dict[str, bytes] = {
        "site_engine/__init__.py": '"""Moteur runtime autonome SiteGenAI."""\n'.encode("utf-8"),
        "site_bundle.json": (json.dumps(bundle, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        "site.kivy": (source_kivy or export_kivy(bundle)).encode("utf-8"),
        "static/css/animations3d.css": ANIMATIONS_3D_CSS.encode("utf-8"),
        "static/css/sitegenai.css": _build_static_css().encode("utf-8"),
        "static/js/site.js": SITE_JS_TEMPLATE.encode("utf-8"),
        "static/js/dashboard.js": DASHBOARD_JS_TEMPLATE.encode("utf-8"),
        "static/uploads/.gitkeep": b"",
        "sitemap.xml": generer_sitemap_xml(bundle).encode("utf-8"),
        "robots.txt": generer_robots_txt(bundle).encode("utf-8"),
        "llms.txt": generer_llms_txt(bundle).encode("utf-8"),
        ".vercelignore": VERCEL_IGNORE.encode("utf-8"),
        ".env.example": ENV_EXAMPLE.encode("utf-8"),
    }

    for mod in RUNTIME_MODULES:
        planned[f"site_engine/{mod}"] = (pkg_dir / mod).read_bytes()

    if chosen_backend == "django":
        planned.update(
            {
                "manage.py": DJANGO_MANAGE_PY.encode("utf-8"),
                "site_project/__init__.py": b"",
                "site_project/settings.py": DJANGO_SETTINGS_PY.encode("utf-8"),
                "site_project/urls.py": DJANGO_PROJECT_URLS_PY.encode("utf-8"),
                "site_project/wsgi.py": DJANGO_WSGI_PY.encode("utf-8"),
                "core/__init__.py": b"",
                "core/models.py": DJANGO_CORE_MODELS_PY.encode("utf-8"),
                "core/middleware.py": DJANGO_CORE_MIDDLEWARE_PY.encode("utf-8"),
                "core/admin.py": DJANGO_CORE_ADMIN_PY.encode("utf-8"),
                "core/views.py": DJANGO_CORE_VIEWS_PY.encode("utf-8"),
                "core/urls.py": DJANGO_CORE_URLS_PY.encode("utf-8"),
                "core/migrations/__init__.py": b"",
                "core/migrations/0001_initial.py": DJANGO_CORE_MIGRATION_0001.encode("utf-8"),
                "templates/site_django.html": SITE_DJANGO_HTML_TEMPLATE.encode("utf-8"),
                "templates/dashboard_django.html": DASHBOARD_HTML_TEMPLATE.encode("utf-8"),
                "api/index.py": DJANGO_API_INDEX_PY.encode("utf-8"),
                "vercel.json": DJANGO_VERCEL_JSON.encode("utf-8"),
                "requirements.txt": DJANGO_REQUIREMENTS_TXT.encode("utf-8"),
            }
        )
        readme = f"""# {site_name}

Projet web complet **Django** généré automatiquement par **SiteGenAI** :
- Backend : **Python + Django** (`manage.py`, `site_project/`, `core/`, `/admin/` natif + ORM)
- Éditeur visuel : `/dashboard` façon **Notion page par page** + gestion directe des **Produits**
- Interface : **CSS statique sans CDN + Effets 3D + Vanilla JavaScript**
- SEO & AEO : `sitemap.xml`, `robots.txt`, `llms.txt`, JSON-LD Schema.org, consentement RGPD
- Chatbot IA double-mode : Visiteur (AEO) & Assistant Propriétaire
- Déploiement : **Vercel** (`vercel.json`, `api/index.py`, `whitenoise`, PostgreSQL via `DATABASE_URL`)

## Lancer en local
```bash
pip install -r requirements.txt
cp .env.example .env
python3 manage.py migrate
sitegenai create-admin . --email admin@exemple.fr --password "MotDePasseRobuste2026!"
sitegenai dev .
```

## Déployer sur Vercel
```bash
sitegenai deploy . --prod
```
"""
    else:
        planned.update(
            {
                "templates/site.html": SITE_HTML_TEMPLATE.encode("utf-8"),
                "templates/dashboard.html": DASHBOARD_HTML_TEMPLATE.encode("utf-8"),
                "app.py": FLASK_APP_TEMPLATE.encode("utf-8"),
                "api/index.py": API_INDEX_PY.encode("utf-8"),
                "vercel.json": VERCEL_JSON_CONTENT.encode("utf-8"),
                "requirements.txt": REQUIREMENTS_TXT.encode("utf-8"),
            }
        )
        readme = f"""# {site_name}

Projet web complet **Flask** (optionnel) généré par **SiteGenAI** :
- Backend : **Python + Flask** (`app.py`, `api/index.py`)
- Éditeur visuel : `/dashboard` façon **Notion page par page** + gestion directe des **Produits**
- Interface : **CSS statique sans CDN + Effets 3D + Vanilla JavaScript**
- Déploiement : **Vercel** (`vercel.json`)

## Lancer en local
```bash
pip install -r requirements.txt
cp .env.example .env
sitegenai create-admin . --email admin@exemple.fr --password "MotDePasseRobuste2026!"
sitegenai dev .
```
"""

    planned["README.md"] = readme.encode("utf-8")

    audit = analyser_seo_aeo(bundle)
    commit_res = commit_generation_plan(planned, out, force=force, dry_run=dry_run)

    return {
        "output_dir": str(out),
        "backend": chosen_backend,
        "site": site_name,
        "pages": len(bundle.get("pages", [])),
        "score_seo": audit["score_seo"],
        "score_aeo": audit["score_aeo"],
        **commit_res,
    }


def generer_depuis_fichier(
    source_path: str | Path,
    output_dir: str | Path,
    fmt: str = "auto",
    backend: str = "django",
    csv_path: str | Path | None = None,
    force: bool = False,
    dry_run: bool = False,
    mode: str = "dev",
    smart_mobile: bool = False,
) -> dict[str, Any]:
    """Parse un fichier imbriqué (Kivy/Texte/JSON) + CSV optionnel et génère le projet complet."""
    p = Path(source_path)
    if not p.exists():
        raise SiteGenError("FICHIER_INTROUVABLE", f"Fichier source introuvable : '{p}'.")
    raw = p.read_text(encoding="utf-8")
    bundle = parse_file(p, fmt=fmt, smart_mobile=smart_mobile)
    if csv_path:
        csv_file = Path(csv_path)
        if not csv_file.exists():
            raise SiteGenError("CSV_INTROUVABLE", f"Fichier CSV introuvable : '{csv_file}'.")
        parsed_i18n = parser_csv_traductions(csv_file.read_text(encoding="utf-8"), existing_i18n=bundle.get("i18n"))
        existing_i18n = bundle.get("i18n") or {}
        if existing_i18n.get("langue_defaut"):
            parsed_i18n["langue_defaut"] = existing_i18n["langue_defaut"]
        if existing_i18n.get("actif") is not None:
            parsed_i18n["actif"] = bool(existing_i18n["actif"]) or bool(parsed_i18n.get("langues"))
        bundle["i18n"] = parsed_i18n
    return generer_projet_site(
        bundle,
        output_dir=output_dir,
        source_kivy=raw if p.suffix in (".kivy", ".kv", ".sg") else None,
        backend=backend,
        force=force,
        dry_run=dry_run,
        mode=mode,
        source_dir=p.parent,
    )


def exporter_zip_projet(project_dir: str | Path, zip_path: str | Path | None = None) -> Path:
    """Empaquette le projet généré en archive .zip autonome."""
    proj = Path(project_dir).resolve()
    dest = Path(zip_path).resolve() if zip_path else proj.with_suffix(".zip")
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(proj.rglob("*")):
            if file_path.is_dir():
                continue
            rel = file_path.relative_to(proj)
            if any(part in ("__pycache__", "data", ".venv", "venv", "staticfiles", BACKUP_DIRNAME) for part in rel.parts) or file_path.name == ".env":
                continue
            zf.write(file_path, arcname=str(rel))
    return dest
