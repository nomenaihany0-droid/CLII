# SiteGenAI

Package Python CLI complet pour générer de A à Z des sites web clients responsives (**Django** par défaut ou **Flask** en option) et les déployer sur **Vercel**.

## Stack des sites générés
- **Backend prioritaire : Python + Django** (`manage.py`, ORM, `/admin/` natif avec modèle `Produit`, middleware HTTP sécurisé `core/middleware.py`, `wsgi.py` Vercel + `whitenoise`, PostgreSQL via `DATABASE_URL`) ou **Flask** (`--backend flask`)
- **Édition & Administration** :
  - `/dashboard` intuitif **façon Notion page par page** (création/renommage/suppression de pages, blocs éditables inline, glisser-déposer, commandes `/`, indentation Tab/Shift+Tab, corbeille et historique de versions)
  - Authentification administrateur **scrypt + 2FA TOTP anti-rejeu**, verrouillage brute-force, mots de passe de 12+ caractères et téléversement sécurisé d'images (`PNG`, `JPEG`, `WebP`, `GIF`)
  - **Gestion directe des produits** dans `/dashboard` (« Produits & Catalogue ») et dans Django `/admin/`
  - **Barre des langues & CSV multilingue** (`ID, Anglais, Français, Espagnol, ..., Portugais`) éditable et importable/exportable directement dans `/dashboard` et Django `/admin/`
- **Frontend sans CDN externe** : Feuille CSS statique précompilée (`static/css/sitegenai.css`) + Effets d'animation 3D (`static/css/animations3d.css`) + **Vanilla JavaScript uniquement** (`site.js`, `dashboard.js`) + bandeau de consentement RGPD + `/favicon.svg` + `/manifest.webmanifest`
- **SEO, AEO & Sécurité** : Indexation complète du site, `sitemap.xml`, `robots.txt`, `llms.txt`, `/.well-known/security.txt`, balises `hreflang`, Schema.org JSON-LD (`LocalBusiness`, `Product`, `FAQPage`)
- **Chatbot IA double-mode** : Visiteur (AEO, multilingue, protection anti-injection) & Assistant Propriétaire (données SQL agrégées sans fuite de données personnelles) + Google Analytics 4 (conditionné au consentement RGPD) et Search Console
- **Déploiement** : Configuration Vercel automatique (`vercel.json`, support des médias binaires en base64, contrôle `DATABASE_URL` obligatoire sauf `--allow-ephemeral` en démo).

## Commandes CLI
```bash
sitegenai init mon_site.kivy
sitegenai validate mon_site.kivy
sitegenai i18n-extract mon_site.kivy -o traductions.csv
sitegenai generate mon_site.kivy --csv traductions.csv -o ./mon_site_client  # Django (défaut)
sitegenai generate mon_site.kivy -o ./mon_site_client --dry-run              # Prévisualisation sans écrire
sitegenai generate mon_site.kivy -o ./mon_site_client --force                # Écrase les fichiers modifiés
sitegenai create-admin ./mon_site_client --email admin@exemple.fr --password "MotDePasseRobuste2026!"
sitegenai doctor ./mon_site_client
sitegenai dev ./mon_site_client --host 127.0.0.1 --port 5000
sitegenai deploy ./mon_site_client --prod
```

## Variables d'environnement principales (production)
- `DATABASE_URL` : URL PostgreSQL requise sur Vercel pour Django
- `DJANGO_SECRET_KEY` / `SESSION_SECRET` : secrets cryptographiques requis en production
- `SITEGENAI_SETUP_TOKEN` : jeton requis pour l'initialisation via `/api/auth/bootstrap` (alternative à `sitegenai create-admin`)
- `ALLOWED_HOSTS` et `TRUSTED_PROXY=1` (uniquement derrière un reverse proxy de confiance)
- `GEMINI_API_KEY` (ou `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`) : clé API serveur pour le chatbot

## Documentation officielle
- **[Tutoriel pas à pas (`TUTORIAL.md`)](./TUTORIAL.md)** : prise en main guidée façon documentation Python, de l'installation jusqu'au déploiement Vercel et à l'administration client.
- **[Référence technique complète (`docs.md`)](./docs.md)** : grammaire `.kivy`, sections racine, tous les blocs, CSS 3D, formules `Decimal`, i18n CSV, endpoints API et codes d'erreur.

