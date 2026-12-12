"""Templates complets d'un projet Django autonome (ORM, Auth 2FA, /admin, /dashboard Notion, SEO/AEO, Agent IA, Vercel)."""

DJANGO_MANAGE_PY = r'''#!/usr/bin/env python
"""Utilitaire en ligne de commande Django généré par SiteGenAI."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "site_project.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django est requis pour exécuter ce projet. Installez-le avec `pip install -r requirements.txt`."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
'''

DJANGO_SETTINGS_PY = r'''"""Configuration Django générée par SiteGenAI (prête pour local et Vercel Serverless)."""

from __future__ import annotations

import json
import os
import secrets
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() in ("1", "true", "yes")
_IS_PROD = bool(os.environ.get("VERCEL") or os.environ.get("DJANGO_ENV", "").lower() == "production")
_ENV_SECRET = (os.environ.get("DJANGO_SECRET_KEY") or os.environ.get("SESSION_SECRET") or "").strip()
if _IS_PROD and not _ENV_SECRET:
    raise RuntimeError("DJANGO_SECRET_KEY ou SESSION_SECRET requis en production.")
SECRET_KEY = _ENV_SECRET or secrets.token_hex(32)


def _default_allowed_hosts() -> list[str]:
    hosts = ["127.0.0.1", "localhost", ".vercel.app"]
    try:
        bundle_path = BASE_DIR / "site_bundle.json"
        if bundle_path.exists():
            data = json.loads(bundle_path.read_text(encoding="utf-8"))
            dom = str((data.get("site") or {}).get("domaine", "")).strip()
            if dom:
                parsed = urlparse(dom if "://" in dom else f"https://{dom}")
                if parsed.hostname:
                    hosts.append(parsed.hostname.lower())
    except Exception:
        pass
    return list(dict.fromkeys(hosts))


_ENV_ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "").strip()
ALLOWED_HOSTS = (
    [h.strip() for h in _ENV_ALLOWED_HOSTS.split(",") if h.strip()]
    if _ENV_ALLOWED_HOSTS
    else _default_allowed_hosts()
)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "core.middleware.SecurityHeadersMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "site_project.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "site_project.wsgi.application"

# Base de données : PostgreSQL via DATABASE_URL en production (recommandé sur Vercel), sinon SQLite local
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
_ALLOW_EPHEMERAL = os.environ.get("SITEGENAI_ALLOW_EPHEMERAL_DB", "").strip() == "1"
if DATABASE_URL:
    try:
        import dj_database_url
        DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)}
    except ImportError:
        if os.environ.get("VERCEL") and not _ALLOW_EPHEMERAL:
            raise RuntimeError("dj-database-url et DATABASE_URL (PostgreSQL) requis sur Vercel.")
        sqlite_path = Path("/tmp/sitegenai_django.sqlite3") if os.environ.get("VERCEL") else BASE_DIR / "data" / "db.sqlite3"
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": str(sqlite_path),
            }
        }
else:
    if os.environ.get("VERCEL") and not _ALLOW_EPHEMERAL:
        raise RuntimeError(
            "DATABASE_URL (PostgreSQL) requise sur Vercel pour éviter la perte de données. "
            "Définissez SITEGENAI_ALLOW_EPHEMERAL_DB=1 uniquement pour une démonstration éphémère."
        )
    sqlite_path = Path("/tmp/sitegenai_django.sqlite3") if os.environ.get("VERCEL") else BASE_DIR / "data" / "db.sqlite3"
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(sqlite_path),
        }
    }

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
DATA_UPLOAD_MAX_MEMORY_SIZE = 3145728

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
'''

DJANGO_CORE_MIDDLEWARE_PY = r'''"""Middleware de durcissement HTTP (CSP sans inline public, HSTS, anti-clickjacking, nosniff)."""

from __future__ import annotations

from django.conf import settings


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("X-Frame-Options", "DENY")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if request.path.startswith("/admin"):
            csp = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; "
                "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
            )
        else:
            csp = (
                "default-src 'self'; "
                "script-src 'self' https://www.googletagmanager.com; "
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                "font-src 'self' https://fonts.gstatic.com data:; "
                "img-src 'self' https: data:; "
                "connect-src 'self' https://www.google-analytics.com https://region1.google-analytics.com; "
                "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
            )
        response.setdefault("Content-Security-Policy", csp)
        if not settings.DEBUG and (request.is_secure() or request.META.get("HTTP_X_FORWARDED_PROTO") == "https"):
            response.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response
'''

DJANGO_PROJECT_URLS_PY = r'''"""Routage principal Django : Admin natif + Site public + Dashboard Notion + APIs."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
]
'''

DJANGO_WSGI_PY = r'''"""Entrée WSGI Django pour Vercel et serveurs WSGI."""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "site_project.settings")

application = get_wsgi_application()
app = application
'''

DJANGO_API_INDEX_PY = r'''"""Point d'entrée Vercel Serverless pour Django."""

from site_project.wsgi import application

app = application
'''

DJANGO_VERCEL_JSON = '''{
  "version": 2,
  "builds": [
    {
      "src": "api/index.py",
      "use": "@vercel/python"
    }
  ],
  "routes": [
    {
      "src": "/static/(.*)",
      "dest": "/static/$1"
    },
    {
      "src": "/(.*)",
      "dest": "/api/index.py"
    }
  ]
}
'''

DJANGO_REQUIREMENTS_TXT = """Django>=5.0,<6.0
whitenoise>=6.6.0
dj-database-url>=2.1.0
psycopg[binary]>=3.1.0
python-dotenv>=1.0.0
"""

DJANGO_CORE_MODELS_PY = r'''"""Modèles ORM Django pour le site, la sécurité 2FA, les produits, les leads et la supervision IA."""

from __future__ import annotations

from django.db import models


class SiteState(models.Model):
    bundle_json = models.TextField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuration du site"
        verbose_name_plural = "Configurations du site"

    def __str__(self) -> str:
        return f"SiteState (#{self.pk})"


class AdminUser(models.Model):
    email = models.EmailField(max_length=200, unique=True)
    nom = models.CharField(max_length=160, default="Administrateur")
    role = models.CharField(max_length=40, default="super_admin")
    password_hash = models.TextField()
    totp_secret = models.CharField(max_length=128, blank=True, default="")
    totp_enabled = models.BooleanField(default=False)
    last_totp_step = models.BigIntegerField(default=-1)
    recovery_code_hash = models.TextField(blank=True, default="")
    recovery_expires_at = models.BigIntegerField(default=0)
    token_version = models.IntegerField(default=1)
    last_login_at = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Administrateur"
        verbose_name_plural = "Administrateurs"

    def __str__(self) -> str:
        return f"{self.email} ({self.role})"


class LoginAttempt(models.Model):
    ip_addr = models.CharField(max_length=64)
    email = models.CharField(max_length=200, blank=True, default="")
    success = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Tentative de connexion"
        verbose_name_plural = "Tentatives de connexion"


class PublicRateLimit(models.Model):
    bucket = models.CharField(max_length=160, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Limitation de débit"
        verbose_name_plural = "Limitations de débit"


class ActivityEvent(models.Model):
    event_type = models.CharField(max_length=40)
    page_path = models.CharField(max_length=200, default="/")
    visitor_id = models.CharField(max_length=80, blank=True, default="")
    source = models.CharField(max_length=80, default="direct")
    detail = models.CharField(max_length=240, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Événement d'activité"
        verbose_name_plural = "Événements d'activité"


class Produit(models.Model):
    """Permet au client d'ajouter et gérer ses produits directement depuis /admin ou /dashboard."""

    nom = models.CharField(max_length=200)
    page_slug = models.CharField(max_length=120, default="accueil", help_text="Slug de la page où afficher le produit")
    categorie = models.CharField(max_length=120, blank=True, default="")
    prix = models.DecimalField(max_digits=12, decimal_places=2, default="0.00")
    formule = models.CharField(max_length=300, blank=True, default="", help_text="Optionnel : formule ex: {tarif_base} * 2")
    unite = models.CharField(max_length=60, blank=True, default="")
    description = models.TextField(blank=True, default="")
    photo_url = models.CharField(max_length=500, blank=True, default="")
    badge = models.CharField(max_length=80, blank=True, default="")
    animation = models.CharField(max_length=50, default="inclinaison-souris")
    disponible = models.BooleanField(default=True)
    ordre = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["ordre", "id"]
        verbose_name = "Produit"
        verbose_name_plural = "Produits"

    def __str__(self) -> str:
        return f"{self.nom} ({self.prix})"


class PageSite(models.Model):
    """Référentiel des pages pour édition page par page dans /admin et /dashboard."""

    slug = models.SlugField(max_length=120, unique=True)
    titre = models.CharField(max_length=200)
    description_seo = models.TextField(blank=True, default="")
    mots_cles = models.CharField(max_length=400, blank=True, default="")
    visible_menu = models.BooleanField(default=True)
    ordre = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordre", "id"]
        verbose_name = "Page du site"
        verbose_name_plural = "Pages du site"

    def __str__(self) -> str:
        return f"{self.titre} (/{self.slug})"


class Traduction(models.Model):
    """Table CSV multilingue éditable directement depuis Django /admin et le Dashboard."""

    cle_id = models.CharField(max_length=160, unique=True, help_text="Identifiant CSV (colonne ID)")
    traductions_json = models.TextField(default="{}", help_text='JSON {"en": "...", "fr": "...", "es": "...", "pt": "..."}')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["cle_id"]
        verbose_name = "Traduction CSV"
        verbose_name_plural = "Traductions CSV"

    def __str__(self) -> str:
        return self.cle_id


class SettingSecret(models.Model):
    key = models.CharField(max_length=120, unique=True)
    value = models.TextField()

    class Meta:
        verbose_name = "Paramètre interne"
        verbose_name_plural = "Paramètres internes"


class VersionSnapshot(models.Model):
    label = models.CharField(max_length=200)
    bundle_json = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Version sauvegardée"
        verbose_name_plural = "Historique des versions"


class BackupSnapshot(models.Model):
    label = models.CharField(max_length=200)
    payload_json = models.TextField()
    size_bytes = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Sauvegarde complète"
        verbose_name_plural = "Sauvegardes complètes"


class AIReport(models.Model):
    periode = models.CharField(max_length=40)
    resume_markdown = models.TextField()
    metrics_json = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Rapport IA"
        verbose_name_plural = "Rapports IA"


class TrashItem(models.Model):
    page_slug = models.CharField(max_length=120)
    bloc_json = models.TextField()
    deleted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Élément supprimé"
        verbose_name_plural = "Corbeille"


class QuoteRecord(models.Model):
    titre = models.CharField(max_length=200)
    formule = models.CharField(max_length=400)
    snapshot_json = models.TextField()
    resultat = models.CharField(max_length=40)
    devise = models.CharField(max_length=12, default="EUR")
    client_nom = models.CharField(max_length=160, blank=True, default="")
    client_email = models.CharField(max_length=200, blank=True, default="")
    statut = models.CharField(max_length=32, default="nouveau")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Devis client"
        verbose_name_plural = "Devis clients"


class ContactMessage(models.Model):
    nom = models.CharField(max_length=160)
    email = models.CharField(max_length=200)
    sujet = models.CharField(max_length=200, blank=True, default="")
    message = models.TextField()
    statut = models.CharField(max_length=32, default="nouveau")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Message client"
        verbose_name_plural = "Messages clients"


class SocialPost(models.Model):
    plateforme = models.CharField(max_length=40)
    contenu = models.TextField()
    lien_utm = models.CharField(max_length=500)
    statut = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Publication sociale"
        verbose_name_plural = "Publications sociales"
'''

DJANGO_CORE_ADMIN_PY = r'''"""Configuration complète de l'interface d'administration Django (/admin)."""

from __future__ import annotations

import json
from django.contrib import admin
from .models import (
    AIReport,
    ActivityEvent,
    AdminUser,
    BackupSnapshot,
    ContactMessage,
    PageSite,
    Produit,
    QuoteRecord,
    SiteState,
    SocialPost,
    Traduction,
    TrashItem,
    VersionSnapshot,
)


def _sync_products_to_bundle() -> None:
    """Synchronise les produits modifiés dans Django /admin vers le bundle du site."""
    state = SiteState.objects.order_by("id").first()
    if not state:
        return
    bundle = json.loads(state.bundle_json)
    pages = bundle.get("pages", [])
    if not pages:
        return

    all_products = list(Produit.objects.all())
    by_page: dict[str, list[dict]] = {}
    for p in all_products:
        by_page.setdefault(p.page_slug or "accueil", []).append({
            "type": "Produit",
            "nom": p.nom,
            "composant": None,
            "props": {
                "nom": p.nom,
                "categorie": p.categorie,
                "prix": str(p.prix),
                "formule": p.formule,
                "unite": p.unite,
                "description": p.description,
                "photo": p.photo_url,
                "badge": p.badge,
                "disponible": p.disponible,
            },
            "style": {"animation": p.animation or "inclinaison-souris"},
            "enfants": [],
        })

    for page in pages:
        slug = page.get("slug", "accueil")
        blocs = page.get("blocs", [])
        prod_blk = next((b for b in blocs if b.get("type") == "Produits"), None)
        if slug in by_page:
            if prod_blk is None:
                prod_blk = {
                    "type": "Produits",
                    "nom": "Catalogue",
                    "props": {"titre": "Nos produits & offres", "colonnes": 3},
                    "style": {},
                    "enfants": [],
                }
                blocs.append(prod_blk)
            prod_blk["enfants"] = by_page[slug]
        elif prod_blk is not None:
            prod_blk["enfants"] = []

    state.bundle_json = json.dumps(bundle, ensure_ascii=False)
    state.save(update_fields=["bundle_json", "updated_at"])


def _sync_i18n_to_bundle() -> None:
    """Synchronise les traductions CSV modifiées dans Django /admin vers le bundle du site."""
    state = SiteState.objects.order_by("id").first()
    if not state:
        return
    bundle = json.loads(state.bundle_json)
    i18n = bundle.setdefault("i18n", {"actif": False, "langue_defaut": "fr", "langues": [], "entrees": {}})
    entrees = {}
    for tr in Traduction.objects.all():
        try:
            vals = json.loads(tr.traductions_json or "{}")
            if isinstance(vals, dict):
                entrees[tr.cle_id] = {str(k): str(v) for k, v in vals.items()}
        except Exception:
            pass
    i18n["entrees"] = entrees
    state.bundle_json = json.dumps(bundle, ensure_ascii=False)
    state.save(update_fields=["bundle_json", "updated_at"])


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ("nom", "categorie", "prix", "unite", "page_slug", "disponible", "ordre")
    list_filter = ("disponible", "categorie", "page_slug")
    list_editable = ("prix", "disponible", "ordre")
    search_fields = ("nom", "description", "categorie")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        _sync_products_to_bundle()

    def delete_model(self, request, obj):
        super().delete_model(request, obj)
        _sync_products_to_bundle()


@admin.register(PageSite)
class PageSiteAdmin(admin.ModelAdmin):
    list_display = ("titre", "slug", "visible_menu", "ordre")
    list_editable = ("visible_menu", "ordre")
    search_fields = ("titre", "slug", "description_seo")


@admin.register(Traduction)
class TraductionAdmin(admin.ModelAdmin):
    list_display = ("cle_id", "traductions_json", "updated_at")
    search_fields = ("cle_id", "traductions_json")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        _sync_i18n_to_bundle()

    def delete_model(self, request, obj):
        super().delete_model(request, obj)
        _sync_i18n_to_bundle()


@admin.register(QuoteRecord)
class QuoteRecordAdmin(admin.ModelAdmin):
    list_display = ("id", "titre", "resultat", "devise", "client_nom", "client_email", "statut", "created_at")
    list_filter = ("statut",)
    search_fields = ("titre", "client_nom", "client_email")
    readonly_fields = ("titre", "formule", "snapshot_json", "resultat", "devise", "created_at")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("nom", "email", "sujet", "statut", "created_at")
    list_filter = ("statut",)
    search_fields = ("nom", "email", "sujet", "message")


@admin.register(SocialPost)
class SocialPostAdmin(admin.ModelAdmin):
    list_display = ("plateforme", "statut", "lien_utm", "created_at")
    list_filter = ("plateforme", "statut")


@admin.register(AdminUser)
class AdminUserAdmin(admin.ModelAdmin):
    list_display = ("email", "nom", "role", "totp_enabled", "last_login_at", "created_at")
    exclude = ("password_hash", "totp_secret", "recovery_code_hash")


admin.site.register(SiteState)
admin.site.register(ActivityEvent)
admin.site.register(BackupSnapshot)
admin.site.register(AIReport)
admin.site.register(VersionSnapshot)
admin.site.register(TrashItem)
admin.site.site_header = "Administration du Site"
admin.site.site_title = "Espace Admin"
'''

DJANGO_CORE_MIGRATION_0001 = r'''"""Migration initiale générée par SiteGenAI."""

from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name="AIReport",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("periode", models.CharField(max_length=40)),
                ("resume_markdown", models.TextField()),
                ("metrics_json", models.TextField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Rapport IA", "verbose_name_plural": "Rapports IA", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="ActivityEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_type", models.CharField(max_length=40)),
                ("page_path", models.CharField(default="/", max_length=200)),
                ("visitor_id", models.CharField(blank=True, default="", max_length=80)),
                ("source", models.CharField(default="direct", max_length=80)),
                ("detail", models.CharField(blank=True, default="", max_length=240)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Événement d'activité", "verbose_name_plural": "Événements d'activité", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="AdminUser",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("email", models.EmailField(max_length=200, unique=True)),
                ("nom", models.CharField(default="Administrateur", max_length=160)),
                ("role", models.CharField(default="super_admin", max_length=40)),
                ("password_hash", models.TextField()),
                ("totp_secret", models.CharField(blank=True, default="", max_length=128)),
                ("totp_enabled", models.BooleanField(default=False)),
                ("last_totp_step", models.BigIntegerField(default=-1)),
                ("recovery_code_hash", models.TextField(blank=True, default="")),
                ("recovery_expires_at", models.BigIntegerField(default=0)),
                ("token_version", models.IntegerField(default=1)),
                ("last_login_at", models.CharField(blank=True, default="", max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Administrateur", "verbose_name_plural": "Administrateurs", "ordering": ["id"]},
        ),
        migrations.CreateModel(
            name="BackupSnapshot",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("label", models.CharField(max_length=200)),
                ("payload_json", models.TextField()),
                ("size_bytes", models.IntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Sauvegarde complète", "verbose_name_plural": "Sauvegardes complètes", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="ContactMessage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nom", models.CharField(max_length=160)),
                ("email", models.CharField(max_length=200)),
                ("sujet", models.CharField(blank=True, default="", max_length=200)),
                ("message", models.TextField()),
                ("statut", models.CharField(default="nouveau", max_length=32)),
                ("notes", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Message client", "verbose_name_plural": "Messages clients", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="LoginAttempt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("ip_addr", models.CharField(max_length=64)),
                ("email", models.CharField(blank=True, default="", max_length=200)),
                ("success", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Tentative de connexion", "verbose_name_plural": "Tentatives de connexion", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="PageSite",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("slug", models.SlugField(max_length=120, unique=True)),
                ("titre", models.CharField(max_length=200)),
                ("description_seo", models.TextField(blank=True, default="")),
                ("mots_cles", models.CharField(blank=True, default="", max_length=400)),
                ("visible_menu", models.BooleanField(default=True)),
                ("ordre", models.PositiveIntegerField(default=0)),
            ],
            options={"verbose_name": "Page du site", "verbose_name_plural": "Pages du site", "ordering": ["ordre", "id"]},
        ),
        migrations.CreateModel(
            name="Produit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nom", models.CharField(max_length=200)),
                ("page_slug", models.CharField(default="accueil", max_length=120)),
                ("categorie", models.CharField(blank=True, default="", max_length=120)),
                ("prix", models.DecimalField(decimal_places=2, default="0.00", max_digits=12)),
                ("formule", models.CharField(blank=True, default="", max_length=300)),
                ("unite", models.CharField(blank=True, default="", max_length=60)),
                ("description", models.TextField(blank=True, default="")),
                ("photo_url", models.CharField(blank=True, default="", max_length=500)),
                ("badge", models.CharField(blank=True, default="", max_length=80)),
                ("animation", models.CharField(default="inclinaison-souris", max_length=50)),
                ("disponible", models.BooleanField(default=True)),
                ("ordre", models.PositiveIntegerField(default=0)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"verbose_name": "Produit", "verbose_name_plural": "Produits", "ordering": ["ordre", "id"]},
        ),
        migrations.CreateModel(
            name="PublicRateLimit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("bucket", models.CharField(db_index=True, max_length=160)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Limitation de débit", "verbose_name_plural": "Limitations de débit", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="QuoteRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("titre", models.CharField(max_length=200)),
                ("formule", models.CharField(max_length=400)),
                ("snapshot_json", models.TextField()),
                ("resultat", models.CharField(max_length=40)),
                ("devise", models.CharField(default="EUR", max_length=12)),
                ("client_nom", models.CharField(blank=True, default="", max_length=160)),
                ("client_email", models.CharField(blank=True, default="", max_length=200)),
                ("statut", models.CharField(default="nouveau", max_length=32)),
                ("notes", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Devis client", "verbose_name_plural": "Devis clients", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="SettingSecret",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("key", models.CharField(max_length=120, unique=True)),
                ("value", models.TextField()),
            ],
            options={"verbose_name": "Paramètre interne", "verbose_name_plural": "Paramètres internes"},
        ),
        migrations.CreateModel(
            name="SiteState",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("bundle_json", models.TextField()),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"verbose_name": "Configuration du site", "verbose_name_plural": "Configurations du site"},
        ),
        migrations.CreateModel(
            name="SocialPost",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("plateforme", models.CharField(max_length=40)),
                ("contenu", models.TextField()),
                ("lien_utm", models.CharField(max_length=500)),
                ("statut", models.CharField(max_length=80)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Publication sociale", "verbose_name_plural": "Publications sociales", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="TrashItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("page_slug", models.CharField(max_length=120)),
                ("bloc_json", models.TextField()),
                ("deleted_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Élément supprimé", "verbose_name_plural": "Corbeille", "ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="Traduction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("cle_id", models.CharField(max_length=160, unique=True)),
                ("traductions_json", models.TextField(default="{}")),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"verbose_name": "Traduction CSV", "verbose_name_plural": "Traductions CSV", "ordering": ["cle_id"]},
        ),
        migrations.CreateModel(
            name="VersionSnapshot",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("label", models.CharField(max_length=200)),
                ("bundle_json", models.TextField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Version sauvegardée", "verbose_name_plural": "Historique des versions", "ordering": ["-id"]},
        ),
    ]
'''

DJANGO_CORE_URLS_PY = r'''"""Routes de l'application core Django."""

from django.urls import path
from . import views

urlpatterns = [
    path("sitemap.xml", views.serve_sitemap, name="sitemap"),
    path("robots.txt", views.serve_robots, name="robots"),
    path("llms.txt", views.serve_llms_txt, name="llms_txt"),
    path("favicon.svg", views.serve_favicon_svg, name="favicon_svg"),
    path("manifest.webmanifest", views.serve_manifest, name="manifest_webmanifest"),
    path(".well-known/security.txt", views.serve_security_txt, name="security_txt"),
    path("dashboard", views.render_dashboard, name="dashboard"),
    path("dashboard/", views.render_dashboard, name="dashboard_slash"),
    # APIs Publiques & Télémétrie
    path("api/track", views.api_track_event, name="api_track_event"),
    path("api/devis/calculer", views.api_devis_preview, name="api_devis_preview"),
    path("api/devis", views.api_devis_create, name="api_devis_create"),
    path("api/contact", views.api_contact_create, name="api_contact_create"),
    path("api/chat", views.api_chat_visiteur, name="api_chat_visiteur"),
    # Auth Administrateur (Email + Mot de passe + 2FA TOTP + Récupération)
    path("api/auth/status", views.api_auth_status, name="api_auth_status"),
    path("api/auth/bootstrap", views.api_auth_bootstrap, name="api_auth_bootstrap"),
    path("api/auth/login", views.api_auth_login, name="api_auth_login"),
    path("api/auth/recover/request", views.api_auth_recover_request, name="api_auth_recover_request"),
    path("api/auth/recover/reset", views.api_auth_recover_reset, name="api_auth_recover_reset"),
    path("api/auth/2fa/setup", views.api_auth_2fa_setup, name="api_auth_2fa_setup"),
    path("api/auth/2fa/enable", views.api_auth_2fa_enable, name="api_auth_2fa_enable"),
    path("api/auth/2fa/disable", views.api_auth_2fa_disable, name="api_auth_2fa_disable"),
    path("api/auth/sessions/revoke", views.api_auth_sessions_revoke, name="api_auth_sessions_revoke"),
    # APIs Dashboard Protégées
    path("api/dashboard/overview", views.api_dashboard_overview, name="api_dashboard_overview"),
    path("api/dashboard/reports", views.api_dashboard_reports, name="api_dashboard_reports"),
    path("api/dashboard/bundle", views.api_dashboard_bundle, name="api_dashboard_bundle"),
    path("api/dashboard/media", views.api_dashboard_media, name="api_dashboard_media"),
    path("api/dashboard/products", views.api_dashboard_products, name="api_dashboard_products"),
    path("api/dashboard/products/<int:product_idx>", views.api_dashboard_product_detail, name="api_dashboard_product_detail"),
    path("api/dashboard/i18n", views.api_dashboard_i18n, name="api_dashboard_i18n"),
    path("api/dashboard/i18n/csv", views.api_dashboard_i18n_csv, name="api_dashboard_i18n_csv"),
    path("api/dashboard/versions", views.api_dashboard_versions, name="api_dashboard_versions"),
    path("api/dashboard/versions/<int:version_id>/restore", views.api_dashboard_version_restore, name="api_dashboard_version_restore"),
    path("api/dashboard/trash", views.api_dashboard_trash, name="api_dashboard_trash"),
    path("api/dashboard/trash/<int:item_id>/restore", views.api_dashboard_trash_restore, name="api_dashboard_trash_restore"),
    path("api/dashboard/seo-audit", views.api_dashboard_seo_audit, name="api_dashboard_seo_audit"),
    path("api/dashboard/monitoring", views.api_dashboard_monitoring, name="api_dashboard_monitoring"),
    path("api/dashboard/social", views.api_dashboard_social, name="api_dashboard_social"),
    path("api/dashboard/actions", views.api_dashboard_execute_action, name="api_dashboard_execute_action"),
    path("api/dashboard/inbox", views.api_dashboard_inbox, name="api_dashboard_inbox"),
    path("api/dashboard/leads/<str:lead_type>/<int:lead_id>", views.api_dashboard_lead_update, name="api_dashboard_lead_update"),
    path("api/dashboard/leads/export.csv", views.api_dashboard_leads_csv, name="api_dashboard_leads_csv"),
    path("api/dashboard/settings", views.api_dashboard_settings, name="api_dashboard_settings"),
    path("api/dashboard/admins", views.api_dashboard_admins, name="api_dashboard_admins"),
    path("api/dashboard/admins/<int:admin_id>", views.api_dashboard_admin_delete, name="api_dashboard_admin_delete"),
    path("api/dashboard/backups", views.api_dashboard_backups, name="api_dashboard_backups"),
    path("api/dashboard/backups/<int:backup_id>/restore", views.api_dashboard_backup_restore, name="api_dashboard_backup_restore"),
    path("api/dashboard/backups/<int:backup_id>/download", views.api_dashboard_backup_download, name="api_dashboard_backup_download"),
    path("api/chat/dashboard", views.api_chat_dashboard, name="api_chat_dashboard"),
    # Pages publiques multi-pages (en dernier)
    path("", views.render_public_page, name="home"),
    path("<slug:slug>", views.render_public_page, name="page"),
]
'''

DJANGO_CORE_VIEWS_PY = r'''"""Vues Django : rendu SSR SEO/AEO, Auth 2FA, Dashboard SaaS, Agent IA & CRM."""

from __future__ import annotations

import base64
import csv
import datetime
import html
import io
import json
import os
import secrets
import time
from decimal import Decimal
from functools import wraps
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management import call_command
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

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

from .models import (
    AIReport,
    ActivityEvent,
    AdminUser,
    BackupSnapshot,
    ContactMessage,
    LoginAttempt,
    PageSite,
    Produit,
    PublicRateLimit,
    QuoteRecord,
    SettingSecret,
    SiteState,
    SocialPost,
    Traduction,
    TrashItem,
    VersionSnapshot,
)

BUNDLE_SEED_PATH = Path(settings.BASE_DIR) / "site_bundle.json"
_EPHEMERAL_SECRET = secrets.token_bytes(32)
_DB_READY = False
_MAX_PUBLIC_JSON_BYTES = 65536


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _ensure_initialized() -> None:
    global _DB_READY
    if _DB_READY:
        return
    try:
        SiteState.objects.first()
    except Exception:
        call_command("migrate", interactive=False, verbosity=0)

    if not SiteState.objects.exists():
        seed_raw = BUNDLE_SEED_PATH.read_text(encoding="utf-8")
        SiteState.objects.create(bundle_json=seed_raw)
        VersionSnapshot.objects.create(label="Version initiale", bundle_json=seed_raw)
        seed_bundle = json.loads(seed_raw)
        _sync_bundle_to_orm(seed_bundle)
    _DB_READY = True


def _sync_bundle_to_orm(bundle: dict[str, Any]) -> None:
    """Maintient Produit et PageSite synchronisés avec le bundle pour Django /admin."""
    pages = bundle.get("pages", [])
    seen_slugs = set()
    for idx, p in enumerate(pages):
        slug = p.get("slug") or f"page-{idx+1}"
        seen_slugs.add(slug)
        PageSite.objects.update_or_create(
            slug=slug,
            defaults={
                "titre": p.get("titre", slug),
                "description_seo": p.get("description", ""),
                "mots_cles": ", ".join(p.get("mots_cles", []) or []),
                "visible_menu": bool(p.get("visible_menu", True)),
                "ordre": idx,
            },
        )
    PageSite.objects.exclude(slug__in=seen_slugs).delete()

    Produit.objects.all().delete()
    order_idx = 0
    for p in pages:
        pslug = p.get("slug", "accueil")
        for blk in p.get("blocs", []):
            if blk.get("type") == "Produits":
                for prod in blk.get("enfants", []):
                    pp = prod.get("props", {}) or {}
                    raw_price = str(pp.get("prix") or "0").replace(",", ".").strip()
                    try:
                        dec_price = Decimal(raw_price)
                    except Exception:
                        dec_price = Decimal("0.00")
                    Produit.objects.create(
                        nom=pp.get("nom") or prod.get("nom") or "Produit",
                        page_slug=pslug,
                        categorie=pp.get("categorie", ""),
                        prix=dec_price,
                        formule=pp.get("formule", ""),
                        unite=pp.get("unite", ""),
                        description=pp.get("description", ""),
                        photo_url=pp.get("photo") or pp.get("image") or "",
                        badge=pp.get("badge", ""),
                        animation=(prod.get("style") or {}).get("animation") or pp.get("animation") or "inclinaison-souris",
                        disponible=bool(pp.get("disponible", True)),
                        ordre=order_idx,
                    )
                    order_idx += 1

    entrees = (bundle.get("i18n") or {}).get("entrees") or {}
    seen_ids = set()
    for cle_id, vals in entrees.items():
        seen_ids.add(cle_id)
        Traduction.objects.update_or_create(
            cle_id=cle_id,
            defaults={"traductions_json": json.dumps(vals, ensure_ascii=False)},
        )
    Traduction.objects.exclude(cle_id__in=seen_ids).delete()


def _load_bundle() -> dict[str, Any]:
    _ensure_initialized()
    state = SiteState.objects.order_by("id").first()
    if state:
        return json.loads(state.bundle_json)
    return json.loads(BUNDLE_SEED_PATH.read_text(encoding="utf-8"))


def _save_bundle(bundle: dict[str, Any]) -> None:
    _ensure_initialized()
    raw = json.dumps(bundle, ensure_ascii=False)
    state = SiteState.objects.order_by("id").first()
    if state:
        state.bundle_json = raw
        state.save(update_fields=["bundle_json", "updated_at"])
    else:
        SiteState.objects.create(bundle_json=raw)
    _sync_bundle_to_orm(bundle)


def _session_secret() -> bytes:
    env_sec = (os.environ.get("SESSION_SECRET") or os.environ.get("DJANGO_SECRET_KEY") or "").strip()
    if (os.environ.get("VERCEL") or os.environ.get("DJANGO_ENV", "").lower() == "production") and not env_sec:
        raise RuntimeError("SESSION_SECRET ou DJANGO_SECRET_KEY requis en production.")
    return env_sec.encode("utf-8") if env_sec else _EPHEMERAL_SECRET


def _get_setting(key: str, default: str = "") -> str:
    row = SettingSecret.objects.filter(key=key).first()
    return str(row.value) if row else default


def _set_setting(key: str, value: str) -> None:
    SettingSecret.objects.update_or_create(key=key, defaults={"value": value})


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


def _client_ip(request: HttpRequest) -> str:
    return get_trusted_client_ip(request.META.get("REMOTE_ADDR"), request.headers.get("X-Forwarded-For"))


def _check_rate_limit(ip_addr: str, email: str = "") -> bool:
    cutoff = timezone.now() - datetime.timedelta(minutes=15)
    if LoginAttempt.objects.filter(ip_addr=ip_addr, success=False, created_at__gte=cutoff).count() >= 8:
        return False
    norm_email = (email or "").strip().lower()
    if norm_email and LoginAttempt.objects.filter(email=norm_email, success=False, created_at__gte=cutoff).count() >= 8:
        return False
    return True


def _check_public_rate_limit(bucket: str, ip_addr: str, limit: int, window_seconds: int = 60) -> bool:
    cutoff = timezone.now() - datetime.timedelta(seconds=window_seconds)
    key = f"{bucket}:{ip_addr}"[:160]
    PublicRateLimit.objects.filter(created_at__lt=timezone.now() - datetime.timedelta(hours=1)).delete()
    if PublicRateLimit.objects.filter(bucket=key, created_at__gte=cutoff).count() >= limit:
        return False
    PublicRateLimit.objects.create(bucket=key)
    return True


def _auth_required(fn):
    @wraps(fn)
    def wrapper(request: HttpRequest, *args, **kwargs):
        _ensure_initialized()
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return JsonResponse({"erreur": "Authentification administrateur requise."}, status=401)
        payload = verify_session_token(_session_secret(), header[7:].strip())
        if not payload:
            return JsonResponse({"erreur": "Session expirée ou invalide."}, status=401)
        uid = int(payload.get("uid", 0))
        if uid > 0:
            user = AdminUser.objects.filter(id=uid).first()
            if not user or user.token_version != int(payload.get("ver", 1)):
                return JsonResponse({"erreur": "Session révoquée ou utilisateur introuvable."}, status=401)
            request.admin_user = {
                "id": user.id,
                "email": user.email,
                "nom": user.nom,
                "role": user.role,
                "totp_enabled": user.totp_enabled,
            }
        else:
            request.admin_user = {"id": 0, "email": "admin@site.local", "nom": "Propriétaire", "role": "super_admin", "totp_enabled": False}
        return fn(request, *args, **kwargs)

    return wrapper


def _parse_json_body(request: HttpRequest, max_bytes: int = _MAX_PUBLIC_JSON_BYTES) -> tuple[dict[str, Any] | None, JsonResponse | None]:
    raw = request.body or b""
    if len(raw) > max_bytes:
        return None, JsonResponse({"erreur": "Charge utile trop volumineuse."}, status=413)
    try:
        parsed = json.loads(raw.decode("utf-8") or "{}")
        return (parsed if isinstance(parsed, dict) else {}), None
    except Exception:
        return {}, None


def _json_body(request: HttpRequest) -> dict[str, Any]:
    data, _ = _parse_json_body(request, max_bytes=2 * 1024 * 1024)
    return data or {}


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
            f"Adresse : {adresse}\nContact : {email}\nHébergement : {hebergeur}"
        )
        return {
            "slug": "mentions-legales",
            "titre": "Mentions légales",
            "description": f"Mentions légales de {nom}.",
            "mots_cles": ["mentions légales", nom],
            "visible_menu": False,
            "blocs": [
                {"type": "Hero", "props": {"titre": "Mentions légales", "sous_titre": f"Informations légales, éditeur et hébergement de {nom}."}, "style": {"animation": "apparition"}, "enfants": []},
                {"type": "Legales", "props": {"titre": "Éditeur & Hébergement", "contenu": contenu, "editeur": raison, "siret": siret, "hebergeur": hebergeur, "dpo_email": email}, "style": {"animation": "glisse-haut"}, "enfants": []},
            ],
        }
    if slug == "confidentialite":
        contenu = leg.get("confidentialite") or (
            f"{raison} protège vos données personnelles conformément au RGPD (UE 2016/679). Contact DPO : {email}."
        )
        return {
            "slug": "confidentialite",
            "titre": "Politique de confidentialité",
            "description": f"Politique de confidentialité et RGPD de {nom}.",
            "mots_cles": ["confidentialité", "RGPD", nom],
            "visible_menu": False,
            "blocs": [
                {"type": "Hero", "props": {"titre": "Politique de confidentialité (RGPD)", "sous_titre": "Transparence complète sur vos données personnelles."}, "style": {"animation": "apparition"}, "enfants": []},
                {"type": "Legales", "props": {"titre": "Protection des données personnelles", "contenu": contenu, "editeur": raison, "dpo_email": email}, "style": {"animation": "glisse-haut"}, "enfants": []},
            ],
        }
    if slug == "cgu-cgv":
        contenu = leg.get("cgv") or f"Conditions Générales d'Utilisation et de Vente de {raison}."
        return {
            "slug": "cgu-cgv",
            "titre": "CGU / CGV",
            "description": f"Conditions générales de {nom}.",
            "mots_cles": ["CGU", "CGV", nom],
            "visible_menu": False,
            "blocs": [
                {"type": "Hero", "props": {"titre": "Conditions Générales (CGU / CGV)", "sous_titre": f"Cadre contractuel {nom}."}, "style": {"animation": "apparition"}, "enfants": []},
                {"type": "Legales", "props": {"titre": "Conditions Générales", "contenu": contenu, "editeur": raison, "siret": siret, "dpo_email": email}, "style": {"animation": "glisse-haut"}, "enfants": []},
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
    _ensure_initialized()
    events = [
        {"event_type": e.event_type, "page_path": e.page_path, "visitor_id": e.visitor_id, "source": e.source, "detail": e.detail, "created_at": e.created_at.isoformat()}
        for e in ActivityEvent.objects.all()[:500]
    ]
    quotes = [
        {"id": q.id, "titre": q.titre, "resultat": q.resultat, "devise": q.devise, "client_nom": q.client_nom, "client_email": q.client_email, "statut": q.statut, "notes": q.notes, "created_at": q.created_at.isoformat()}
        for q in QuoteRecord.objects.all()[:100]
    ]
    msgs = [
        {"id": m.id, "nom": m.nom, "email": m.email, "sujet": m.sujet, "message": m.message, "statut": m.statut, "notes": m.notes, "created_at": m.created_at.isoformat()}
        for m in ContactMessage.objects.all()[:100]
    ]
    cutoff = timezone.now() - datetime.timedelta(hours=24)
    failed = [{"ip_addr": a.ip_addr, "email": a.email, "created_at": a.created_at.isoformat()} for a in LoginAttempt.objects.filter(success=False, created_at__gte=cutoff)]
    summary = calculer_resume_activite(events, quotes, msgs, days=7)
    alerts = detecter_alertes_intelligentes(summary, failed, bundle)
    return summary, alerts, {"quotes": quotes[:10], "messages": msgs[:10]}


def render_public_page(request: HttpRequest, slug: str | None = None) -> HttpResponse:
    if slug == "favicon.ico":
        return serve_favicon_svg(request)
    raw_bundle = _load_bundle()
    requested_lang = (request.GET.get("lang") or "").strip() or None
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
        return render(
            request,
            "site_django.html",
            {
                "site": site,
                "theme": theme,
                "analytics": bundle.get("analytics", {}),
                "integrations": bundle.get("integrations", {}),
                "chatbot": bundle.get("chatbot", {}),
                "bulle": bundle.get("bulle_discussion", {}),
                "current_page": not_found_page,
                "nav_pages": nav_pages,
                "rendered_blocks": rendered_blocks,
                "contact_cta_href": "/",
                "css_variables": generer_css_variables(theme),
                "fonts_url": generer_google_fonts_url(theme),
                "json_ld_strings": [],
                "page_title": f"404 — Page introuvable — {site.get('nom', 'Site')}",
                "page_description": not_found_page["description"],
                "page_keywords": "",
                "canonical_url": request.build_absolute_uri("/"),
                "current_path": request.path,
                "active_lang": active_lang,
                "langues": langues,
                "i18n_actif": i18n_actif,
                "ui": ui_labels,
                "current_year": datetime.datetime.now(datetime.timezone.utc).year,
            },
            status=404,
        )

    rendered_blocks = _prepare_blocks_for_render(current_page, bundle)
    contact_cta_href = _resolve_contact_cta_href(current_page, bundle)
    domaine = str(site.get("domaine", request.build_absolute_uri("/"))).rstrip("/")
    first_slug = (bundle.get("pages") or [{}])[0].get("slug")
    current_path = "/" if not slug or slug == first_slug else f"/{current_page.get('slug', '')}"
    canonical = f"{domaine}{current_path}"
    page_title = f"{current_page.get('titre', '')} — {site.get('nom', 'Site')}" if slug else f"{site.get('nom', 'Site')} — {current_page.get('titre', '')}"
    page_desc = current_page.get("description") or site.get("description", "")
    keywords = ", ".join(current_page.get("mots_cles") or bundle.get("seo", {}).get("mots_cles_cibles") or [])
    schemas = [json.dumps(s, ensure_ascii=False) for s in generer_json_ld(bundle, page=current_page)]

    return render(
        request,
        "site_django.html",
        {
            "site": site,
            "theme": theme,
            "analytics": bundle.get("analytics", {}),
            "integrations": bundle.get("integrations", {}),
            "chatbot": bundle.get("chatbot", {}),
            "bulle": bundle.get("bulle_discussion", {}),
            "current_page": current_page,
            "nav_pages": nav_pages,
            "rendered_blocks": rendered_blocks,
            "contact_cta_href": contact_cta_href,
            "css_variables": generer_css_variables(theme),
            "fonts_url": generer_google_fonts_url(theme),
            "json_ld_strings": schemas,
            "page_title": page_title,
            "page_description": page_desc,
            "page_keywords": keywords,
            "canonical_url": canonical,
            "current_path": current_path,
            "active_lang": active_lang,
            "langues": langues,
            "i18n_actif": i18n_actif,
            "ui": ui_labels,
            "current_year": datetime.datetime.now(datetime.timezone.utc).year,
        },
    )


def render_dashboard(request: HttpRequest) -> HttpResponse:
    bundle = _load_bundle()
    return render(request, "dashboard_django.html", {"site": bundle.get("site", {}), "backend": "django"})


def serve_sitemap(request: HttpRequest) -> HttpResponse:
    bundle = _load_bundle()
    base_url = request.build_absolute_uri("/").rstrip("/")
    return HttpResponse(generer_sitemap_xml(bundle, base_url=base_url), content_type="application/xml")


def serve_robots(request: HttpRequest) -> HttpResponse:
    bundle = _load_bundle()
    base_url = request.build_absolute_uri("/").rstrip("/")
    return HttpResponse(generer_robots_txt(bundle, base_url=base_url), content_type="text/plain")


def serve_llms_txt(request: HttpRequest) -> HttpResponse:
    bundle = _load_bundle()
    return HttpResponse(generer_llms_txt(bundle), content_type="text/markdown; charset=utf-8")


def serve_favicon_svg(request: HttpRequest) -> HttpResponse:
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
    return HttpResponse(svg, content_type="image/svg+xml")


def serve_manifest(request: HttpRequest) -> HttpResponse:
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
    return HttpResponse(json.dumps(manifest, ensure_ascii=False), content_type="application/manifest+json; charset=utf-8")


def serve_security_txt(request: HttpRequest) -> HttpResponse:
    bundle = _load_bundle()
    email = str((bundle.get("site") or {}).get("email") or "security@exemple.fr").strip()
    expires = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = f"Contact: mailto:{email}\nExpires: {expires}\nPreferred-Languages: fr, en\n"
    return HttpResponse(body, content_type="text/plain; charset=utf-8")


@csrf_exempt
def api_track_event(request: HttpRequest) -> JsonResponse:
    _ensure_initialized()
    if request.method != "POST":
        return JsonResponse({"ok": False}, status=405)
    ip_addr = _client_ip(request)
    if not _check_public_rate_limit("track", ip_addr, limit=60, window_seconds=60):
        return JsonResponse({"ok": False, "erreur": "Trop de requêtes."}, status=429)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    etype = str(data.get("event_type", "page_view")).strip()[:40]
    if etype not in {"page_view", "cta_click", "form_start", "form_submit", "form_abandon", "js_error"}:
        return JsonResponse({"ok": False}, status=400)
    ActivityEvent.objects.create(
        event_type=etype,
        page_path=str(data.get("page_path", "/"))[:200],
        visitor_id=str(data.get("visitor_id", ""))[:80],
        source=str(data.get("source", "direct"))[:80],
        detail=str(data.get("detail", ""))[:240],
    )
    return JsonResponse({"ok": True}, status=201)


@csrf_exempt
def api_devis_preview(request: HttpRequest) -> JsonResponse:
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    if not _check_public_rate_limit("devis_calc", _client_ip(request), limit=30, window_seconds=60):
        return JsonResponse({"erreur": "Trop de requêtes. Réessayez dans une minute."}, status=429)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    formule = str(data.get("formule", "")).strip()[:400]
    champs = data.get("champs") or {}
    bundle = _load_bundle()
    try:
        res = evaluer_formule(formule, variables=bundle.get("variables", {}), champs=champs)
        return JsonResponse({"ok": True, "resultat": str(res), "symbole": bundle.get("site", {}).get("symbole_devise", "€")})
    except FormulaError as exc:
        return JsonResponse(exc.to_dict(), status=400)


@csrf_exempt
def api_devis_create(request: HttpRequest) -> JsonResponse:
    _ensure_initialized()
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    if not _check_public_rate_limit("devis", _client_ip(request), limit=10, window_seconds=60):
        return JsonResponse({"erreur": "Trop de devis soumis. Patientez un instant."}, status=429)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    if is_honeypot_triggered(data):
        ActivityEvent.objects.create(event_type="spam_blocked", page_path="/devis", source="bot", detail="honeypot")
        return JsonResponse({"ok": True}, status=201)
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
        return JsonResponse(exc.to_dict(), status=400)

    rec = QuoteRecord.objects.create(
        titre=titre,
        formule=formule,
        snapshot_json=json.dumps(snapshot, ensure_ascii=False),
        resultat=snapshot["resultat"],
        devise=devise,
        client_nom=client_nom,
        client_email=client_email,
        statut="nouveau",
    )
    ActivityEvent.objects.create(event_type="form_submit", page_path="/devis", source="web", detail=titre[:120])
    return JsonResponse({"ok": True, "id": rec.id, "snapshot": snapshot, "symbole": bundle.get("site", {}).get("symbole_devise", "€")}, status=201)


@csrf_exempt
def api_contact_create(request: HttpRequest) -> JsonResponse:
    _ensure_initialized()
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    if not _check_public_rate_limit("contact", _client_ip(request), limit=5, window_seconds=60):
        return JsonResponse({"ok": False, "erreur": "Trop de messages envoyés. Réessayez dans une minute."}, status=429)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    if is_honeypot_triggered(data):
        ActivityEvent.objects.create(event_type="spam_blocked", page_path="/contact", source="bot", detail="honeypot")
        return JsonResponse({"ok": True}, status=201)
    nom = str(data.get("nom", "")).strip()[:160]
    email = str(data.get("email", "")).strip()[:200]
    sujet = str(data.get("sujet", "")).strip()[:200]
    message = str(data.get("message", "")).strip()[:4000]
    if not nom or not is_valid_email(email) or not message:
        return JsonResponse({"ok": False, "erreur": "Nom, email valide et message requis."}, status=400)
    ContactMessage.objects.create(nom=nom, email=email, sujet=sujet, message=message, statut="nouveau")
    ActivityEvent.objects.create(event_type="form_submit", page_path="/contact", source="web", detail=sujet[:120] or "Contact")

    bundle = _load_bundle()
    ga_id = bundle.get("analytics", {}).get("ga4_measurement_id") or os.environ.get("GA4_MEASUREMENT_ID", "")
    ga_sec = os.environ.get("GA4_API_SECRET", "")
    if ga_id and ga_sec:
        envoyer_evenement_ga4(ga_id, ga_sec, client_id=f"web-{int(time.time())}", event_name="generate_lead")
    webhook_url = _get_setting("secret_webhook_leads_url", "").strip()
    if webhook_url and is_safe_url(webhook_url):
        publier_webhook_social(webhook_url, plateforme="crm_lead", contenu=f"{nom} ({email}) : {message[:200]}", lien_utm="")
    return JsonResponse({"ok": True}, status=201)


@csrf_exempt
def api_chat_visiteur(request: HttpRequest) -> JsonResponse:
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    if not _check_public_rate_limit("chat", _client_ip(request), limit=15, window_seconds=60):
        return JsonResponse({"ok": False, "erreur": "Trop de messages au chatbot. Réessayez dans une minute."}, status=429)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    question = str(data.get("question", "")).strip()[:1000]
    historique = (data.get("historique") or [])[-10:] if isinstance(data.get("historique"), list) else []
    lang = str(data.get("lang", "")).strip()[:12] or None
    if not question:
        return JsonResponse({"ok": False, "erreur": "Question vide."}, status=400)
    bundle = _load_bundle()
    provider = (bundle.get("chatbot") or {}).get("fournisseur", "gemini")
    res = repondre_visiteur(
        bundle,
        question=question,
        historique=historique,
        api_key=_resolve_llm_key(provider),
        lang=lang,
        visitor_id=_client_ip(request),
    )
    if res.get("bloque_securite"):
        status_code = 400
    elif res.get("quota_depasse"):
        status_code = 429
    else:
        status_code = 200 if res.get("ok") else 503
    return JsonResponse(res, status=status_code)


def api_auth_status(request: HttpRequest) -> JsonResponse:
    _ensure_initialized()
    has_admins = AdminUser.objects.exists()
    legacy = SettingSecret.objects.filter(key="owner_passcode_hash").exists()
    env_pass = bool(os.environ.get("DASHBOARD_ADMIN_PASSCODE", "").strip())
    setup_token_configured = bool(os.environ.get("SITEGENAI_SETUP_TOKEN", "").strip())
    return JsonResponse({
        "needs_bootstrap": not (has_admins or legacy or env_pass),
        "has_admin_users": has_admins,
        "has_2fa": AdminUser.objects.filter(totp_enabled=True).exists(),
        "bootstrap_requires_token": True,
        "setup_token_configured": setup_token_configured,
    })


@csrf_exempt
def api_auth_bootstrap(request: HttpRequest) -> JsonResponse:
    _ensure_initialized()
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    if AdminUser.objects.exists() or SettingSecret.objects.filter(key="owner_passcode_hash").exists() or os.environ.get("DASHBOARD_ADMIN_PASSCODE", "").strip():
        return JsonResponse({"erreur": "L'espace administrateur est déjà initialisé."}, status=403)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    expected_token = os.environ.get("SITEGENAI_SETUP_TOKEN", "").strip()
    provided_token = str(data.get("setup_token") or request.headers.get("X-Setup-Token") or "").strip()
    if not expected_token or not constant_time_equals(provided_token, expected_token):
        return JsonResponse(
            {"erreur": "Jeton d'initialisation requis ou invalide. Définissez SITEGENAI_SETUP_TOKEN ou utilisez `sitegenai create-admin`."},
            status=403,
        )
    password = str(data.get("password") or data.get("passcode") or "").strip()
    email = str(data.get("email") or "admin@site.local").strip().lower()[:200]
    nom = str(data.get("nom") or "Administrateur principal").strip()[:160]
    pw_err = enforce_password_strength(password, MIN_ADMIN_PASSWORD_LENGTH)
    if pw_err:
        return JsonResponse({"erreur": pw_err}, status=400)
    if not is_valid_email(email):
        return JsonResponse({"erreur": "Email administrateur invalide."}, status=400)
    hashed = hash_password(password)
    user = AdminUser.objects.create(email=email, nom=nom, role="super_admin", password_hash=hashed, last_login_at=_now_iso())
    _set_setting("owner_passcode_hash", hashed)
    tok = issue_session_token(_session_secret(), user_id=user.id, token_version=user.token_version)
    return JsonResponse({"ok": True, "token": tok, "user": {"id": user.id, "email": user.email, "nom": user.nom, "role": user.role, "totp_enabled": False}}, status=201)


@csrf_exempt
def api_auth_login(request: HttpRequest) -> JsonResponse:
    _ensure_initialized()
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    ip_addr = _client_ip(request)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    email = str(data.get("email", "")).strip().lower()[:200]
    if not _check_rate_limit(ip_addr, email=email):
        return JsonResponse({"erreur": "Trop de tentatives échouées. Réessayez dans 15 minutes."}, status=429)
    password = str(data.get("password") or data.get("passcode") or "").strip()
    totp_code = str(data.get("totp_code", "")).strip()
    challenge_token = str(data.get("challenge_token", "")).strip()

    if challenge_token and totp_code:
        c_payload = verify_session_token(_session_secret(), challenge_token)
        if not c_payload or c_payload.get("ver") != -2:
            return JsonResponse({"erreur": "Jeton 2FA expiré. Reconnectez-vous."}, status=401)
        user = AdminUser.objects.filter(id=int(c_payload["uid"])).first()
        ok_totp, used_step = (False, -1)
        if user:
            ok_totp, used_step = verify_totp_step(user.totp_secret, totp_code, last_used_step=user.last_totp_step)
        if not user or not ok_totp:
            LoginAttempt.objects.create(ip_addr=ip_addr, email=user.email if user else email, success=False)
            return JsonResponse({"erreur": "Code 2FA invalide ou déjà utilisé."}, status=401)
        LoginAttempt.objects.create(ip_addr=ip_addr, email=user.email, success=True)
        user.last_login_at = _now_iso()
        user.last_totp_step = used_step
        user.save(update_fields=["last_login_at", "last_totp_step"])
        tok = issue_session_token(_session_secret(), user_id=user.id, token_version=user.token_version)
        return JsonResponse({"ok": True, "token": tok, "user": {"id": user.id, "email": user.email, "nom": user.nom, "role": user.role, "totp_enabled": user.totp_enabled}})

    env_pass = os.environ.get("DASHBOARD_ADMIN_PASSCODE", "").strip()
    if env_pass and constant_time_equals(password, env_pass):
        LoginAttempt.objects.create(ip_addr=ip_addr, email=email or "env", success=True)
        return JsonResponse({"ok": True, "token": issue_session_token(_session_secret(), user_id=0, token_version=1), "user": {"id": 0, "email": email or "admin@site.local", "nom": "Propriétaire", "role": "super_admin", "totp_enabled": False}})

    user = AdminUser.objects.filter(email=email).first() if email else AdminUser.objects.order_by("id").first()
    if user:
        if not verify_password(password, user.password_hash):
            LoginAttempt.objects.create(ip_addr=ip_addr, email=user.email, success=False)
            return JsonResponse({"erreur": "Identifiants incorrects."}, status=401)
        if user.totp_enabled:
            if not totp_code:
                ctok = issue_session_token(_session_secret(), user_id=user.id, token_version=-2, ttl_seconds=300)
                return JsonResponse({"ok": False, "requires_2fa": True, "challenge_token": ctok})
            ok_totp, used_step = verify_totp_step(user.totp_secret, totp_code, last_used_step=user.last_totp_step)
            if not ok_totp:
                LoginAttempt.objects.create(ip_addr=ip_addr, email=user.email, success=False)
                return JsonResponse({"erreur": "Code 2FA incorrect ou déjà utilisé."}, status=401)
            user.last_totp_step = used_step
        LoginAttempt.objects.create(ip_addr=ip_addr, email=user.email, success=True)
        user.last_login_at = _now_iso()
        user.save(update_fields=["last_login_at", "last_totp_step"])
        tok = issue_session_token(_session_secret(), user_id=user.id, token_version=user.token_version)
        return JsonResponse({"ok": True, "token": tok, "user": {"id": user.id, "email": user.email, "nom": user.nom, "role": user.role, "totp_enabled": user.totp_enabled}})

    sec = SettingSecret.objects.filter(key="owner_passcode_hash").first()
    if sec and verify_password(password, sec.value):
        LoginAttempt.objects.create(ip_addr=ip_addr, email="legacy", success=True)
        return JsonResponse({"ok": True, "token": issue_session_token(_session_secret(), user_id=0, token_version=1), "user": {"id": 0, "email": "admin@site.local", "nom": "Propriétaire", "role": "super_admin", "totp_enabled": False}})

    LoginAttempt.objects.create(ip_addr=ip_addr, email=email, success=False)
    return JsonResponse({"erreur": "Identifiants incorrects."}, status=401)


@csrf_exempt
def api_auth_recover_request(request: HttpRequest) -> JsonResponse:
    _ensure_initialized()
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    ip_addr = _client_ip(request)
    if not _check_public_rate_limit("recover", ip_addr, limit=5, window_seconds=900):
        return JsonResponse({"erreur": "Trop de demandes de récupération. Réessayez plus tard."}, status=429)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    email = str(data.get("email", "")).strip().lower()[:200]
    user = AdminUser.objects.filter(email=email).first()
    if user:
        code = f"{secrets.randbelow(900000) + 100000}"
        user.recovery_code_hash = hash_password(code)
        user.recovery_expires_at = int(time.time()) + 900
        user.save(update_fields=["recovery_code_hash", "recovery_expires_at"])
        host = request.get_host()
        resp: dict[str, Any] = {"ok": True, "message": "Un code de récupération temporaire vient d'être généré (validité 15 min)."}
        if host.startswith(("127.0.0.1", "localhost")) and not os.environ.get("VERCEL"):
            resp["dev_code"] = code
        return JsonResponse(resp)
    return JsonResponse({"ok": True, "message": "Si ce compte existe, un code de récupération a été généré."})


@csrf_exempt
def api_auth_recover_reset(request: HttpRequest) -> JsonResponse:
    _ensure_initialized()
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    ip_addr = _client_ip(request)
    data, err_resp = _parse_json_body(request, max_bytes=_MAX_PUBLIC_JSON_BYTES)
    if err_resp is not None:
        return err_resp
    assert data is not None
    email = str(data.get("email", "")).strip().lower()[:200]
    if not _check_rate_limit(ip_addr, email=email):
        return JsonResponse({"erreur": "Trop de tentatives échouées. Réessayez plus tard."}, status=429)
    code = str(data.get("code", "")).strip()
    new_pw = str(data.get("new_password", "")).strip()
    pw_err = enforce_password_strength(new_pw, MIN_ADMIN_PASSWORD_LENGTH)
    if pw_err:
        return JsonResponse({"erreur": pw_err}, status=400)
    user = AdminUser.objects.filter(email=email).first()
    if not user or not user.recovery_code_hash or int(time.time()) > user.recovery_expires_at:
        LoginAttempt.objects.create(ip_addr=ip_addr, email=email, success=False)
        return JsonResponse({"erreur": "Code expiré ou invalide."}, status=400)
    if not verify_password(code, user.recovery_code_hash):
        LoginAttempt.objects.create(ip_addr=ip_addr, email=email, success=False)
        return JsonResponse({"erreur": "Code invalide."}, status=400)
    user.password_hash = hash_password(new_pw)
    user.recovery_code_hash = ""
    user.recovery_expires_at = 0
    user.token_version += 1
    user.save()
    LoginAttempt.objects.create(ip_addr=ip_addr, email=email, success=True)
    return JsonResponse({"ok": True, "message": "Mot de passe mis à jour."})


@csrf_exempt
@_auth_required
def api_auth_2fa_setup(request: HttpRequest) -> JsonResponse:
    uid = int(request.admin_user.get("id", 0))
    user = AdminUser.objects.filter(id=uid).first()
    if not user:
        return JsonResponse({"erreur": "Compte administrateur requis."}, status=400)
    secret = generate_totp_secret()
    bundle = _load_bundle()
    uri = build_otpauth_uri(secret, email=user.email, issuer=bundle.get("site", {}).get("nom", "SiteGenAI"))
    user.totp_secret = secret
    user.last_totp_step = -1
    user.save(update_fields=["totp_secret", "last_totp_step"])
    return JsonResponse({"ok": True, "secret": secret, "otpauth_uri": uri})


@csrf_exempt
@_auth_required
def api_auth_2fa_enable(request: HttpRequest) -> JsonResponse:
    uid = int(request.admin_user.get("id", 0))
    user = AdminUser.objects.filter(id=uid).first()
    data = _json_body(request)
    ok_totp, used_step = (False, -1)
    if user and user.totp_secret:
        ok_totp, used_step = verify_totp_step(user.totp_secret, str(data.get("totp_code", "")).strip(), last_used_step=user.last_totp_step)
    if not user or not ok_totp:
        return JsonResponse({"erreur": "Code TOTP invalide ou déjà utilisé."}, status=400)
    user.totp_enabled = True
    user.last_totp_step = used_step
    user.save(update_fields=["totp_enabled", "last_totp_step"])
    bundle = _load_bundle()
    bundle.setdefault("securite", {})["two_factor_enabled"] = True
    _save_bundle(bundle)
    return JsonResponse({"ok": True, "totp_enabled": True})


@csrf_exempt
@_auth_required
def api_dashboard_media(request: HttpRequest) -> JsonResponse:
    uploads_root = Path(settings.BASE_DIR) / "static" / "uploads"
    uploads_root.mkdir(parents=True, exist_ok=True)
    if request.method == "GET":
        files = []
        for p in sorted(uploads_root.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
                files.append({"name": p.name, "url": f"/static/uploads/{p.name}", "size": p.stat().st_size})
        return JsonResponse({"ok": True, "files": files[:50]})
    if request.method == "POST":
        data, err_resp = _parse_json_body(request, max_bytes=3_000_000)
        if err_resp is not None:
            return err_resp
        assert data is not None
        raw_b64 = str(data.get("data_base64") or data.get("data_url") or "").strip()
        if "," in raw_b64 and raw_b64.startswith("data:"):
            raw_b64 = raw_b64.split(",", 1)[1]
        try:
            img_bytes = base64.b64decode(raw_b64, validate=True)
        except Exception:
            return JsonResponse({"erreur": "Image base64 invalide."}, status=400)
        try:
            ext, _mime = validate_uploaded_image(img_bytes)
        except ValueError as exc:
            return JsonResponse({"erreur": str(exc)}, status=400)
        orig_name = str(data.get("filename") or f"media{ext}").strip()
        raw_stem = Path(orig_name).stem
        stem = "".join(c if c.isalnum() or c in "-_" else "-" for c in raw_stem).strip("-") or "media"
        unique_name = f"{stem[:40]}-{secrets.token_hex(4)}{ext}"
        try:
            target = Path(safe_upload_target(uploads_root, unique_name))
        except ValueError as exc:
            return JsonResponse({"erreur": str(exc)}, status=400)
        target.write_bytes(img_bytes)
        return JsonResponse({"ok": True, "name": target.name, "url": f"/static/uploads/{target.name}"}, status=201)
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_auth_2fa_disable(request: HttpRequest) -> JsonResponse:
    uid = int(request.admin_user.get("id", 0))
    user = AdminUser.objects.filter(id=uid).first()
    data = _json_body(request)
    if not user or not verify_password(str(data.get("password", "")).strip(), user.password_hash):
        return JsonResponse({"erreur": "Mot de passe requis."}, status=403)
    user.totp_enabled = False
    user.totp_secret = ""
    user.save(update_fields=["totp_enabled", "totp_secret"])
    bundle = _load_bundle()
    bundle.setdefault("securite", {})["two_factor_enabled"] = False
    _save_bundle(bundle)
    return JsonResponse({"ok": True, "totp_enabled": False})


@csrf_exempt
@_auth_required
def api_auth_sessions_revoke(request: HttpRequest) -> JsonResponse:
    uid = int(request.admin_user.get("id", 0))
    user = AdminUser.objects.filter(id=uid).first()
    if not user:
        return JsonResponse({"ok": True})
    user.token_version += 1
    user.save(update_fields=["token_version"])
    tok = issue_session_token(_session_secret(), user_id=user.id, token_version=user.token_version)
    return JsonResponse({"ok": True, "token": tok})


@_auth_required
def api_dashboard_overview(request: HttpRequest) -> JsonResponse:
    bundle = _load_bundle()
    summary, alerts, recent = _collect_supervision_context(bundle)
    audit = analyser_seo_aeo(bundle)
    report = generer_rapport_automatise(bundle, summary, alerts, periode="hebdomadaire")
    reports = [
        {"id": r.id, "periode": r.periode, "resume_markdown": r.resume_markdown, "created_at": r.created_at.isoformat()}
        for r in AIReport.objects.all()[:10]
    ]
    return JsonResponse({
        "ok": True,
        "summary": summary,
        "alerts": alerts,
        "report": report,
        "saved_reports": reports,
        "seo_score": audit["score_seo"],
        "aeo_score": audit["score_aeo"],
        "recent_leads": recent,
        "user": request.admin_user,
    })


@csrf_exempt
@_auth_required
def api_dashboard_reports(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        rows = [{"id": r.id, "periode": r.periode, "resume_markdown": r.resume_markdown, "created_at": r.created_at.isoformat()} for r in AIReport.objects.all()[:20]]
        return JsonResponse({"ok": True, "reports": rows})
    data = _json_body(request)
    periode = "quotidien" if data.get("periode") == "quotidien" else "hebdomadaire"
    bundle = _load_bundle()
    summary, alerts, _ = _collect_supervision_context(bundle)
    rep = generer_rapport_automatise(bundle, summary, alerts, periode=periode)
    rec = AIReport.objects.create(periode=periode, resume_markdown=rep["resume_markdown"], metrics_json=json.dumps(rep["indicateurs"], ensure_ascii=False))
    rep["id"] = rec.id
    rep["created_at"] = rec.created_at.isoformat()
    return JsonResponse({"ok": True, "report": rep}, status=201)


@csrf_exempt
@_auth_required
def api_dashboard_bundle(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        return JsonResponse({"ok": True, "bundle": _load_bundle()})
    if request.method == "PUT":
        data = _json_body(request)
        new_bundle = data.get("bundle")
        if not isinstance(new_bundle, dict):
            return JsonResponse({"erreur": "Bundle JSON invalide."}, status=400)
        _save_bundle(new_bundle)
        return JsonResponse({"ok": True})
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_i18n(request: HttpRequest) -> JsonResponse:
    bundle = _load_bundle()
    if request.method == "GET":
        i18n = bundle.get("i18n") or {"actif": False, "langue_defaut": "fr", "langues": [], "entrees": {}}
        return JsonResponse({"ok": True, "i18n": i18n})
    if request.method == "PUT":
        data = _json_body(request)
        new_i18n = data.get("i18n")
        if not isinstance(new_i18n, dict):
            return JsonResponse({"erreur": "Objet i18n invalide."}, status=400)
        bundle["i18n"] = {
            "actif": bool(new_i18n.get("actif", False)),
            "langue_defaut": str(new_i18n.get("langue_defaut", "fr")),
            "langues": list(new_i18n.get("langues") or []),
            "entrees": dict(new_i18n.get("entrees") or {}),
        }
        _save_bundle(bundle)
        return JsonResponse({"ok": True, "i18n": bundle["i18n"]})
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_i18n_csv(request: HttpRequest) -> HttpResponse:
    bundle = _load_bundle()
    if request.method == "GET":
        i18n = bundle.get("i18n") or {"actif": False, "langue_defaut": "fr", "langues": [], "entrees": {}}
        return HttpResponse(exporter_csv_traductions(i18n), content_type="text/csv; charset=utf-8")
    if request.method == "POST":
        data = _json_body(request)
        csv_text = str(data.get("csv", "")).strip()
        if not csv_text:
            return JsonResponse({"erreur": "Contenu CSV vide."}, status=400)
        try:
            parsed = parser_csv_traductions(csv_text, existing_i18n=bundle.get("i18n"))
        except ValueError as exc:
            return JsonResponse({"erreur": str(exc)}, status=400)
        bundle["i18n"] = parsed
        _save_bundle(bundle)
        return JsonResponse({"ok": True, "i18n": parsed})
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_products(request: HttpRequest) -> JsonResponse:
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
        return JsonResponse({"ok": True, "products": items})

    if request.method == "POST":
        data = _json_body(request)
        nom = str(data.get("nom", "")).strip()
        if not nom:
            return JsonResponse({"erreur": "Nom du produit requis."}, status=400)
        target_slug = str(data.get("page_slug") or (pages[0]["slug"] if pages else "accueil"))
        target_page = next((p for p in pages if p.get("slug") == target_slug), pages[0] if pages else None)
        if not target_page:
            return JsonResponse({"erreur": "Aucune page disponible."}, status=400)
        prod_blk = next((b for b in target_page.get("blocs", []) if b.get("type") == "Produits"), None)
        if prod_blk is None:
            prod_blk = {"type": "Produits", "nom": "Catalogue", "props": {"titre": "Nos produits & services", "colonnes": 3}, "style": {}, "enfants": []}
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
        return JsonResponse({"ok": True}, status=201)
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_product_detail(request: HttpRequest, product_idx: int) -> JsonResponse:
    bundle = _load_bundle()
    flat_refs = []
    for p in bundle.get("pages", []):
        for blk in p.get("blocs", []):
            if blk.get("type") == "Produits":
                for i, prod in enumerate(blk.get("enfants", [])):
                    flat_refs.append((blk["enfants"], i, prod))
    if product_idx < 0 or product_idx >= len(flat_refs):
        return JsonResponse({"erreur": "Produit introuvable."}, status=404)
    parent_list, pos, prod = flat_refs[product_idx]
    if request.method == "DELETE":
        parent_list.pop(pos)
        _save_bundle(bundle)
        return JsonResponse({"ok": True})
    if request.method == "PUT":
        data = _json_body(request)
        pp = prod.setdefault("props", {})
        for field in ("nom", "prix", "formule", "unite", "categorie", "description", "photo"):
            if field in data:
                pp[field] = str(data[field])
        if "disponible" in data:
            pp["disponible"] = bool(data["disponible"])
        if "animation" in data:
            prod.setdefault("style", {})["animation"] = str(data["animation"])
        _save_bundle(bundle)
        return JsonResponse({"ok": True})
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_versions(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        rows = [{"id": v.id, "label": v.label, "created_at": v.created_at.isoformat()} for v in VersionSnapshot.objects.all()[:20]]
        return JsonResponse({"versions": rows})
    if request.method == "POST":
        data = _json_body(request)
        VersionSnapshot.objects.create(label=str(data.get("label", "Sauvegarde manuelle")).strip(), bundle_json=json.dumps(_load_bundle(), ensure_ascii=False))
        return JsonResponse({"ok": True}, status=201)
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_version_restore(request: HttpRequest, version_id: int) -> JsonResponse:
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    v = VersionSnapshot.objects.filter(id=version_id).first()
    if not v:
        return JsonResponse({"erreur": "Version introuvable."}, status=404)
    _save_bundle(json.loads(v.bundle_json))
    return JsonResponse({"ok": True})


@csrf_exempt
@_auth_required
def api_dashboard_trash(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        items = [{"id": t.id, "page_slug": t.page_slug, "bloc": json.loads(t.bloc_json), "deleted_at": t.deleted_at.isoformat()} for t in TrashItem.objects.all()[:20]]
        return JsonResponse({"items": items})
    if request.method == "POST":
        data = _json_body(request)
        TrashItem.objects.create(page_slug=str(data.get("page_slug", "accueil")), bloc_json=json.dumps(data.get("bloc") or {}, ensure_ascii=False))
        return JsonResponse({"ok": True}, status=201)
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_trash_restore(request: HttpRequest, item_id: int) -> JsonResponse:
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    t = TrashItem.objects.filter(id=item_id).first()
    if not t:
        return JsonResponse({"erreur": "Élément introuvable."}, status=404)
    bloc = json.loads(t.bloc_json)
    slug = t.page_slug
    t.delete()
    bundle = _load_bundle()
    pages = bundle.get("pages", [])
    target = next((p for p in pages if p.get("slug") == slug), pages[0] if pages else None)
    if target is not None:
        target.setdefault("blocs", []).append(bloc)
        _save_bundle(bundle)
    return JsonResponse({"ok": True})


@_auth_required
def api_dashboard_seo_audit(request: HttpRequest) -> JsonResponse:
    return JsonResponse(analyser_seo_aeo(_load_bundle()))


@_auth_required
def api_dashboard_monitoring(request: HttpRequest) -> JsonResponse:
    bundle = _load_bundle()
    analytics_cfg = bundle.get("analytics", {})
    ga4 = recuperer_rapport_ga4(property_id=analytics_cfg.get("ga4_property_id"))
    gsc = recuperer_rapport_gsc(site_url=analytics_cfg.get("gsc_site_url"))
    seo_audit = analyser_seo_aeo(bundle)
    strategie = analyser_strategie_croisee(seo_audit, ga4, gsc)
    posts = [
        {"id": p.id, "plateforme": p.plateforme, "contenu": p.contenu, "lien_utm": p.lien_utm, "statut": p.statut, "created_at": p.created_at.isoformat()}
        for p in SocialPost.objects.all()[:20]
    ]
    return JsonResponse({"ga4": ga4, "gsc": gsc, "strategie": strategie, "social_posts": posts})


@csrf_exempt
@_auth_required
def api_dashboard_social(request: HttpRequest) -> JsonResponse:
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    data = _json_body(request)
    plateforme = str(data.get("plateforme", "linkedin")).strip()
    contenu = str(data.get("contenu", "")).strip()
    if not contenu:
        return JsonResponse({"erreur": "Contenu requis."}, status=400)
    bundle = _load_bundle()
    base_url = bundle.get("site", {}).get("domaine") or request.build_absolute_uri("/").rstrip("/")
    lien_utm = construire_lien_utm(base_url, plateforme=plateforme)
    webhook_url = os.environ.get("SOCIAL_WEBHOOK_URL", "").strip()
    dispatch = publier_webhook_social(webhook_url, plateforme=plateforme, contenu=contenu, lien_utm=lien_utm)
    statut = "publié" if dispatch.get("sent") else "planifié (brouillon prêt)"
    SocialPost.objects.create(plateforme=plateforme, contenu=contenu, lien_utm=lien_utm, statut=statut)
    return JsonResponse({"ok": True, "statut": statut, "lien_utm": lien_utm}, status=201)


@csrf_exempt
@_auth_required
def api_chat_dashboard(request: HttpRequest) -> JsonResponse:
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    data = _json_body(request)
    instruction = str(data.get("instruction", "")).strip()
    historique = data.get("historique") or []
    if not instruction:
        return JsonResponse({"ok": False, "erreur": "Instruction vide."}, status=400)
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
    role = str((getattr(request, "admin_user", None) or {}).get("role", "super_admin"))
    res = repondre_assistant_proprietaire(
        bundle,
        instruction=instruction,
        historique=historique,
        monitoring_data=monitoring_data,
        api_key=_resolve_llm_key(provider),
        role=role,
    )
    status_code = 200 if res.get("ok") else (403 if "Accès refusé" in str(res.get("erreur", "")) else 503)
    return JsonResponse(res, status=status_code)


@csrf_exempt
@_auth_required
def api_dashboard_execute_action(request: HttpRequest) -> JsonResponse:
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    data = _json_body(request)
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
            faq_blk.setdefault("enfants", []).append({"type": "Question", "props": {"question": payload.get("question", "Question"), "reponse": payload.get("reponse", "")}, "style": {}, "enfants": []})
            _save_bundle(bundle)
            return JsonResponse({"ok": True})
    elif atype == "optimiser_seo_page":
        slug = payload.get("slug", "accueil")
        for p in bundle.get("pages", []):
            if p.get("slug") == slug or slug == "accueil":
                if payload.get("description"):
                    p["description"] = str(payload["description"])
                if payload.get("mots_cles"):
                    p["mots_cles"] = list(payload["mots_cles"])
                _save_bundle(bundle)
                return JsonResponse({"ok": True})
    elif atype == "mettre_a_jour_variable":
        nom = payload.get("nom")
        if nom:
            bundle.setdefault("variables", {})[nom] = {"valeur": str(payload.get("valeur", "0")), "unite": str(payload.get("unite", "")), "description": str(payload.get("description", ""))}
            _save_bundle(bundle)
            return JsonResponse({"ok": True})
    elif atype == "ajouter_connaissance":
        bundle.setdefault("base_connaissance", []).append({"titre": str(payload.get("titre", "Information")), "contenu": str(payload.get("contenu", "")), "categorie": "aeo"})
        _save_bundle(bundle)
        return JsonResponse({"ok": True})
    elif atype == "brouillon_social":
        plateforme = str(payload.get("plateforme", "linkedin"))
        contenu = str(payload.get("contenu", ""))
        base_url = bundle.get("site", {}).get("domaine") or request.build_absolute_uri("/").rstrip("/")
        lien_utm = construire_lien_utm(base_url, plateforme=plateforme)
        SocialPost.objects.create(plateforme=plateforme, contenu=contenu, lien_utm=lien_utm, statut="suggéré par IA")
        return JsonResponse({"ok": True})
    return JsonResponse({"erreur": f"Action non supportée: {atype}"}, status=400)


@_auth_required
def api_dashboard_inbox(request: HttpRequest) -> JsonResponse:
    quotes = [
        {"id": q.id, "titre": q.titre, "resultat": q.resultat, "devise": q.devise, "client_nom": q.client_nom, "client_email": q.client_email, "statut": q.statut, "notes": q.notes, "created_at": q.created_at.isoformat()}
        for q in QuoteRecord.objects.all()[:100]
    ]
    msgs = [
        {"id": m.id, "nom": m.nom, "email": m.email, "sujet": m.sujet, "message": m.message, "statut": m.statut, "notes": m.notes, "created_at": m.created_at.isoformat()}
        for m in ContactMessage.objects.all()[:100]
    ]
    return JsonResponse({"quotes": quotes, "messages": msgs})


@csrf_exempt
@_auth_required
def api_dashboard_lead_update(request: HttpRequest, lead_type: str, lead_id: int) -> JsonResponse:
    if request.method not in ("PATCH", "PUT", "POST"):
        return JsonResponse({"erreur": "Méthode non supportée"}, status=405)
    data = _json_body(request)
    statut = str(data.get("statut", "nouveau")).strip()
    if statut not in ("nouveau", "contacté", "converti"):
        return JsonResponse({"erreur": "Statut invalide."}, status=400)
    notes = str(data.get("notes", ""))[:1000]
    model_cls = ContactMessage if lead_type == "message" else QuoteRecord if lead_type == "quote" else None
    if model_cls is None:
        return JsonResponse({"erreur": "Type invalide."}, status=400)
    obj = model_cls.objects.filter(id=lead_id).first()
    if not obj:
        return JsonResponse({"erreur": "Lead introuvable."}, status=404)
    obj.statut = statut
    obj.notes = notes
    obj.save(update_fields=["statut", "notes"])
    return JsonResponse({"ok": True})


@_auth_required
def api_dashboard_leads_csv(request: HttpRequest) -> HttpResponse:
    def _safe(val: Any) -> str:
        s = str(val or "")
        return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Type", "ID", "Nom", "Email", "Sujet / Offre", "Montant / Message", "Statut", "Notes", "Date"])
    for m in ContactMessage.objects.all():
        writer.writerow(["Message", m.id, _safe(m.nom), _safe(m.email), _safe(m.sujet), _safe(m.message), _safe(m.statut), _safe(m.notes), m.created_at.isoformat()])
    for q in QuoteRecord.objects.all():
        writer.writerow(["Devis", q.id, _safe(q.client_nom), _safe(q.client_email), _safe(q.titre), _safe(f"{q.resultat} {q.devise}"), _safe(q.statut), _safe(q.notes), q.created_at.isoformat()])
    resp = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="leads_sitegenai.csv"'
    return resp


@csrf_exempt
@_auth_required
def api_dashboard_settings(request: HttpRequest) -> JsonResponse:
    bundle = _load_bundle()
    if request.method == "GET":
        return JsonResponse({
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
    data = _json_body(request)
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
    return JsonResponse({"ok": True})


@csrf_exempt
@_auth_required
def api_dashboard_admins(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        admins = [
            {"id": u.id, "email": u.email, "nom": u.nom, "role": u.role, "totp_enabled": u.totp_enabled, "last_login_at": u.last_login_at, "created_at": u.created_at.isoformat()}
            for u in AdminUser.objects.all()
        ]
        return JsonResponse({"ok": True, "admins": admins})
    if request.method == "POST":
        data = _json_body(request)
        email = str(data.get("email", "")).strip().lower()[:200]
        nom = str(data.get("nom", "Éditeur")).strip()[:160]
        role = str(data.get("role", "admin")).strip()
        if role not in ("super_admin", "admin", "editeur"):
            role = "admin"
        password = str(data.get("password", "")).strip()
        pw_err = enforce_password_strength(password, MIN_ADMIN_PASSWORD_LENGTH)
        if not is_valid_email(email) or pw_err:
            return JsonResponse({"erreur": pw_err if is_valid_email(email) else "Email valide requis."}, status=400)
        if AdminUser.objects.filter(email=email).exists():
            return JsonResponse({"erreur": "Cet administrateur existe déjà."}, status=409)
        AdminUser.objects.create(email=email, nom=nom, role=role, password_hash=hash_password(password))
        return JsonResponse({"ok": True}, status=201)
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_admin_delete(request: HttpRequest, admin_id: int) -> JsonResponse:
    if request.method != "DELETE":
        return JsonResponse({"erreur": "DELETE requis"}, status=405)
    if int(request.admin_user.get("id", 0)) == admin_id:
        return JsonResponse({"erreur": "Impossible de supprimer votre compte actif."}, status=400)
    if AdminUser.objects.count() <= 1:
        return JsonResponse({"erreur": "Dernier administrateur protégé."}, status=400)
    AdminUser.objects.filter(id=admin_id).delete()
    return JsonResponse({"ok": True})


@csrf_exempt
@_auth_required
def api_dashboard_backups(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        rows = [{"id": b.id, "label": b.label, "size_bytes": b.size_bytes, "created_at": b.created_at.isoformat()} for b in BackupSnapshot.objects.all()[:20]]
        return JsonResponse({"ok": True, "backups": rows})
    if request.method == "POST":
        data = _json_body(request)
        label = str(data.get("label", "")).strip() or f"Sauvegarde complète ({_now_iso()[:10]})"
        bundle = _load_bundle()
        payload = json.dumps({
            "exported_at": _now_iso(),
            "bundle": bundle,
            "quotes": [{"id": q.id, "titre": q.titre, "resultat": q.resultat, "devise": q.devise, "statut": q.statut} for q in QuoteRecord.objects.all()],
            "contact_messages": [{"id": m.id, "nom": m.nom, "email": m.email, "statut": m.statut} for m in ContactMessage.objects.all()],
        }, ensure_ascii=False)
        b = BackupSnapshot.objects.create(label=label, payload_json=payload, size_bytes=len(payload.encode("utf-8")))
        return JsonResponse({"ok": True, "id": b.id, "label": b.label, "size_bytes": b.size_bytes, "created_at": b.created_at.isoformat()}, status=201)
    return JsonResponse({"erreur": "Méthode non supportée"}, status=405)


@csrf_exempt
@_auth_required
def api_dashboard_backup_restore(request: HttpRequest, backup_id: int) -> JsonResponse:
    if request.method != "POST":
        return JsonResponse({"erreur": "POST requis"}, status=405)
    b = BackupSnapshot.objects.filter(id=backup_id).first()
    if not b:
        return JsonResponse({"erreur": "Sauvegarde introuvable."}, status=404)
    snap = json.loads(b.payload_json)
    if isinstance(snap.get("bundle"), dict):
        _save_bundle(snap["bundle"])
    return JsonResponse({"ok": True})


@_auth_required
def api_dashboard_backup_download(request: HttpRequest, backup_id: int) -> HttpResponse:
    b = BackupSnapshot.objects.filter(id=backup_id).first()
    if not b:
        return JsonResponse({"erreur": "Sauvegarde introuvable."}, status=404)
    resp = HttpResponse(b.payload_json, content_type="application/json; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="sitegenai_backup_{backup_id}.json"'
    return resp
'''
