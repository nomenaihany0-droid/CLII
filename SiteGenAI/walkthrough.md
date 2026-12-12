# SiteGenAI — Audit Remediation Walkthrough

# Security Summary

SiteGenAI has been hardened across its Django primary backend, optional Flask backend, local preview server, frontend templates, AI assistant pipeline, and deployment CLI:

1. **Authentication, Bootstrap & Session Integrity**:
   - Administrator account bootstrapping (`/api/auth/bootstrap`) fails closed unless `SITEGENAI_SETUP_TOKEN` is explicitly set and verified in constant time, or provisioned offline with `sitegenai create-admin`.
   - Passwords require at least 12 characters (`enforce_password_strength`) and are hashed with salted `scrypt`.
   - Signed session tokens enforce strict 7-field parsing (`verify_session_token`), expiration checks, and `token_version` revocation.
   - TOTP two-factor authentication tracks `last_totp_step` (`verify_totp_step`) to reject replayed or older 30-second codes.
   - Brute-force protection enforces combined IP and email rate limiting, while `X-Forwarded-For` is ignored unless `TRUSTED_PROXY=1` is configured.
2. **Database & Production Fail-Closed Guards**:
   - Generated Django projects prioritize PostgreSQL via `DATABASE_URL` and refuse to start or deploy to Vercel without `DATABASE_URL` and `DJANGO_SECRET_KEY` (unless explicitly overridden with `--allow-ephemeral` / `SITEGENAI_ALLOW_EPHEMERAL_DB=1` for demo environments).
   - `ALLOWED_HOSTS` defaults to explicit loopback, `.vercel.app`, and the site domain rather than a wildcard.
   - Vercel tokens are passed exclusively via the `VERCEL_TOKEN` environment variable and never placed on CLI argument lists.
3. **HTTP Hardening, Upload Validation & Zero Inline Scripts**:
   - External Tailwind CDN scripts and inline `<script>` tags have been removed from all public and dashboard templates (`site_django.html`, `site.html`, `dashboard_django.html`, `dashboard.html`) in favor of statically compiled `static/css/sitegenai.css`, `static/css/animations3d.css`, `static/js/site.js`, and `static/js/dashboard.js`.
   - `SecurityHeadersMiddleware` (Django) and `@app.after_request` (Flask) emit strict `Content-Security-Policy` (`script-src 'self'`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Permissions-Policy`.
   - Authenticated media uploads (`/api/dashboard/media`) validate file signatures via magic bytes (`PNG`, `JPEG`, `GIF`, `WebP`), cap file sizes at 2 MiB, and confine storage paths strictly under `static/uploads/` (`safe_upload_target`).
   - Public endpoints enforce JSON size limits (`413`) and per-endpoint rate limiting (`429`), while nonexistent pages return genuine HTTP `404` responses.
4. **Safe Preview Evaluation & AI Privacy**:
   - `preview_server.py` replaces dynamic `eval` expression evaluation with a bounded AST evaluator that blocks arbitrary calls and private/dunder attribute traversal.
   - `chatbot.py` passes Gemini keys via `x-goog-api-key` headers, isolates visitor input inside bounded `<visiteur_question>` tags, and scrubs visitor emails and message bodies from monitoring payloads before LLM calls.
5. **RGPD Consent & Standards Compliance**:
   - Analytics tracking and GA4 script loading wait for explicit visitor consent via `#sg-rgpd-banner`.
   - Generated projects include `/favicon.svg`, `/manifest.webmanifest`, `/.well-known/security.txt`, keyboard skip links (`.sg-skip-link`), semantic `<main id="main-content">`, and lazy loading for below-the-fold media.
   - Generator output uses `.sitegenai-manifest.json` SHA-256 tracking (`--dry-run` / `--force`) to prevent silently overwriting user edits, and Vercel file collection preserves binary assets with base64 encoding.

## PoC Verification

All checks were executed directly in the workspace after final edits:

- **Full Python Test Suite**:
  - Command: `PYTHONPATH=SiteGenAI python3 -m unittest discover -s SiteGenAI/tests -v`
  - Result: **45 tests ran in 5.722s — OK** (`test_parser_and_formulas.py`, `test_seo_chatbot_monitoring.py`, `test_generator_cli.py`, `test_cahier_des_charges.py`, `test_security_audit.py`).
  - Covered behaviors include:
    - AST preview expression blocking for `__import__`, private attributes, and `__class__.__mro__`.
    - `TRUSTED_PROXY` gating of `X-Forwarded-For`, 12-character password enforcement, and TOTP anti-replay rejection.
    - Static CSS generation (`sitegenai.css` + `.sg-skip-link` in `animations3d.css`) and verification that none of the generated HTML templates reference `cdn.tailwindcss.com` or inline executable `<script>` blocks.
    - Structured generator errors (`FICHIER_INTROUVABLE`, `CSV_INTROUVABLE`), `--dry-run` preview, non-destructive `.sitegenai-manifest.json` conflict detection (`FICHIERS_MODIFIES`), and `--force` overwrite.
    - CLI `doctor` reporting Django as the active backend, CLI `create-admin` creating SQLite admins and rejecting weak passwords, base64 encoding for binary `.png` deployment assets, `DATABASE_URL_MANQUANTE` fail-closed deploy check, and subprocess invocation with `VERCEL_TOKEN` kept out of CLI arguments.
    - Live Flask micro-app dispatch tests verifying security headers, `/favicon.svg`, `/manifest.webmanifest`, `/.well-known/security.txt`, HTTP `404` on unknown routes, HTTP `413` on oversized JSON bodies, `SITEGENAI_SETUP_TOKEN` gating on `/api/auth/bootstrap`, authenticated `/api/dashboard/media` upload validation (valid 1x1 PNG -> `201`, invalid payload -> `400`, listing -> `200`), and `429` brute-force lockout.
    - Chatbot monitoring PII scrubbing verifying visitor email addresses and private message bodies are stripped before serialization.
- **JavaScript Syntax Verification**:
  - Verified during `test_cahier_des_charges.py` / `test_generator_cli.py` (when `node` is present) and `node --check` on generated `static/js/site.js` and `static/js/dashboard.js`.
