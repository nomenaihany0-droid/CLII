"""Tests ciblés d'audit sécurité, fiabilité, CSS statique, CLI et intégration Django/Flask."""

from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import sqlite3
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from sitegenai.chatbot import _scrub_monitoring_pii
from sitegenai.cli import main as cli_main
from sitegenai.deployer import _collect_project_files, deployer_vercel
from sitegenai.errors import DeployError, SiteGenError
from sitegenai.generator import MANIFEST_FILENAME, generer_depuis_fichier
from sitegenai.preview_server import _HeaderDict, _eval_jinja_expr, _load_project_micro_app
from sitegenai.security import (
    enforce_password_strength,
    generate_totp_secret,
    get_trusted_client_ip,
    totp_code,
    verify_totp_step,
)
from sitegenai.styles import compiler_css_statique

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"

# Image PNG 1x1 valide minimale (signature PNG + IHDR + IDAT + IEND)
_MINIMAL_PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class TestSecurityAndAuditRemediation(unittest.TestCase):
    def test_preview_ast_evaluator_blocks_code_execution_and_private_attrs(self) -> None:
        ctx = {"user": {"nom": "Camille", "_secret": "topsecret"}, "items": [1, 2, 3]}
        val, _ = _eval_jinja_expr("len(items) + 1", ctx)
        self.assertEqual(val, 4)

        val_import, _ = _eval_jinja_expr("__import__('os').system('echo pwn')", ctx)
        self.assertIsNone(val_import)

        val_priv, _ = _eval_jinja_expr("user._secret", ctx)
        self.assertIsNone(val_priv)

        val_dunder, _ = _eval_jinja_expr("().__class__.__mro__", ctx)
        self.assertIsNone(val_dunder)

    def test_trusted_client_ip_respects_trusted_proxy_flag(self) -> None:
        old = os.environ.get("TRUSTED_PROXY")
        try:
            os.environ.pop("TRUSTED_PROXY", None)
            self.assertEqual(
                get_trusted_client_ip("198.51.100.10", "203.0.113.5, 10.0.0.1"),
                "198.51.100.10",
            )
            os.environ["TRUSTED_PROXY"] = "1"
            self.assertEqual(
                get_trusted_client_ip("198.51.100.10", "203.0.113.5, 10.0.0.1"),
                "203.0.113.5",
            )
        finally:
            if old is None:
                os.environ.pop("TRUSTED_PROXY", None)
            else:
                os.environ["TRUSTED_PROXY"] = old

    def test_password_strength_and_totp_anti_replay(self) -> None:
        self.assertIsNotNone(enforce_password_strength("Court123!"))
        self.assertIsNotNone(enforce_password_strength("11caractere"))
        self.assertIsNone(enforce_password_strength("MotDePasse12+"))

        secret = generate_totp_secret()
        now = 1_760_000_000
        code_now = totp_code(secret, for_time=now)
        ok1, step1 = verify_totp_step(secret, code_now, last_used_step=-1, for_time=now)
        self.assertTrue(ok1)
        self.assertGreaterEqual(step1, 0)

        # Rejeu du même pas ou d'un pas antérieur refusé
        ok_replay, _ = verify_totp_step(secret, code_now, last_used_step=step1, for_time=now)
        self.assertFalse(ok_replay)
        code_prev = totp_code(secret, for_time=now - 30)
        ok_older, _ = verify_totp_step(secret, code_prev, last_used_step=step1, for_time=now)
        self.assertFalse(ok_older)

        # Pas suivant accepté
        code_next = totp_code(secret, for_time=now + 30)
        ok_next, step2 = verify_totp_step(secret, code_next, last_used_step=step1, for_time=now + 30)
        self.assertTrue(ok_next)
        self.assertEqual(step2, step1 + 1)

    def test_static_css_compilation_and_templates_have_no_external_cdn_or_inline_scripts(self) -> None:
        css = compiler_css_statique('<div class="flex items-center px-4 py-2 text-sm text-slate-900"></div>')
        self.assertIn(".flex", css)
        self.assertIn(".px-4", css)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            django_dir = tmp_path / "proj_django"
            flask_dir = tmp_path / "proj_flask"
            generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", django_dir, backend="django")
            generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", flask_dir, backend="flask")

            for base in (django_dir, flask_dir):
                css_file = base / "static" / "css" / "sitegenai.css"
                anim_file = base / "static" / "css" / "animations3d.css"
                self.assertTrue(css_file.exists())
                self.assertTrue(anim_file.exists())
                self.assertGreater(len(css_file.read_text(encoding="utf-8")), 1500)
                self.assertIn(".sg-skip-link", anim_file.read_text(encoding="utf-8"))

            for tpl_path in (
                django_dir / "templates" / "site_django.html",
                django_dir / "templates" / "dashboard_django.html",
                flask_dir / "templates" / "site.html",
                flask_dir / "templates" / "dashboard.html",
            ):
                html_src = tpl_path.read_text(encoding="utf-8")
                self.assertNotIn("cdn.tailwindcss.com", html_src, f"CDN trouvé dans {tpl_path}")
                self.assertIn("/static/css/sitegenai.css", html_src)
                self.assertIn("/favicon.svg", html_src)
                self.assertIn("/manifest.webmanifest", html_src)
                # Aucun script inline sans attribut src (hors application/ld+json)
                import re

                for m in re.finditer(r"<script\b([^>]*)>", html_src, re.IGNORECASE):
                    attrs = m.group(1)
                    if "application/ld+json" in attrs:
                        continue
                    self.assertIn("src=", attrs, f"Script inline détecté dans {tpl_path}")

    def test_generator_missing_files_dry_run_and_manifest_conflict_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with self.assertRaises(SiteGenError) as err_src:
                generer_depuis_fichier(tmp_path / "inexistant.kivy", tmp_path / "out")
            self.assertEqual(err_src.exception.code, "FICHIER_INTROUVABLE")

            with self.assertRaises(SiteGenError) as err_csv:
                generer_depuis_fichier(
                    EXAMPLES_DIR / "saas_complet.kivy",
                    tmp_path / "out",
                    csv_path=tmp_path / "absent.csv",
                )
            self.assertEqual(err_csv.exception.code, "CSV_INTROUVABLE")

            out_dir = tmp_path / "django_site"
            dry_res = generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", out_dir, dry_run=True)
            self.assertTrue(dry_res["dry_run"])
            self.assertIn("manage.py", dry_res["planned_files"])
            self.assertFalse(out_dir.exists())

            # Génération initiale + regénération propre sans modification locale
            generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", out_dir)
            self.assertTrue((out_dir / MANIFEST_FILENAME).exists())
            res_clean = generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", out_dir)
            self.assertEqual(res_clean["conflicts"], [])

            # Modification manuelle protégée tant que --force n'est pas passé
            target_edit = out_dir / "README.md"
            target_edit.write_text("# Modifié manuellement\n", encoding="utf-8")
            with self.assertRaises(SiteGenError) as err_mod:
                generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", out_dir)
            self.assertEqual(err_mod.exception.code, "FICHIERS_MODIFIES")

            res_forced = generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", out_dir, force=True)
            self.assertIn("README.md", res_forced["conflicts"])
            self.assertIn("Django", target_edit.read_text(encoding="utf-8"))

    def test_cli_doctor_create_admin_and_deployer_hardening(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            django_dir = tmp_path / "site_django"
            flask_dir = tmp_path / "site_flask"
            generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", django_dir, backend="django")
            generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", flask_dir, backend="flask")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_doc = cli_main(["doctor", str(django_dir)])
            self.assertEqual(rc_doc, 0)
            doc = json.loads(buf.getvalue())
            self.assertEqual(doc["backend_detecte"], "django")
            self.assertTrue(doc["fichiers"]["css_statique"])
            self.assertTrue(doc["fichiers"]["manifest"])
            self.assertTrue(doc["fichiers"]["middleware_django"])

            # create-admin rejette un mot de passe court ou un email invalide
            self.assertEqual(
                cli_main(["create-admin", str(flask_dir), "--email", "admin@test.fr", "--password", "Court123"]),
                1,
            )
            self.assertEqual(
                cli_main(["create-admin", str(flask_dir), "--email", "pas-un-email", "--password", "MotDePasseRobuste2026!"]),
                1,
            )

            buf_adm = io.StringIO()
            with contextlib.redirect_stdout(buf_adm):
                rc_adm = cli_main(
                    [
                        "create-admin",
                        str(flask_dir),
                        "--email",
                        "owner@test.fr",
                        "--password",
                        "MotDePasseRobuste2026!",
                        "--nom",
                        "Proprio",
                    ]
                )
            self.assertEqual(rc_adm, 0)
            adm_res = json.loads(buf_adm.getvalue())
            self.assertTrue(adm_res["ok"])
            self.assertEqual(adm_res["backend"], "flask")
            with sqlite3.connect(str(flask_dir / "data" / "sitegenai.db")) as conn:
                row = conn.execute("SELECT email, role FROM admin_users WHERE email = ?", ("owner@test.fr",)).fetchone()
                self.assertEqual(row, ("owner@test.fr", "super_admin"))

            # B4 : encodage base64 des assets binaires (.png)
            img_path = django_dir / "static" / "uploads" / "logo.png"
            img_path.write_bytes(_MINIMAL_PNG_BYTES)
            collected = _collect_project_files(django_dir)
            png_entry = next(f for f in collected if f["file"] == "static/uploads/logo.png")
            self.assertEqual(png_entry.get("encoding"), "base64")
            self.assertEqual(base64.b64decode(png_entry["data"]), _MINIMAL_PNG_BYTES)

            # S10 : VERCEL_TOKEN transmis par variable d'env et jamais en argument CLI
            captured_cmds: list[tuple[list[str], str | None]] = []

            def _fake_run(cmd, **kwargs):
                captured_cmds.append((list(cmd), (kwargs.get("env") or {}).get("VERCEL_TOKEN")))
                return subprocess.CompletedProcess(cmd, 0, stdout="https://demo-sitegenai.vercel.app\n", stderr="")

            with self.assertRaises(DeployError) as err_db:
                deployer_vercel(django_dir, token="secret_tok_test")
            self.assertEqual(err_db.exception.code, "DATABASE_URL_MANQUANTE")

            with (
                mock.patch("sitegenai.deployer.shutil.which", return_value="/usr/bin/vercel"),
                mock.patch("sitegenai.deployer.subprocess.run", side_effect=_fake_run),
            ):
                dep = deployer_vercel(django_dir, token="secret_tok_test", allow_ephemeral=True)
            self.assertTrue(dep["ok"])
            self.assertEqual(len(captured_cmds), 1)
            cmd_args, env_tok = captured_cmds[0]
            self.assertNotIn("secret_tok_test", " ".join(cmd_args))
            self.assertNotIn("--token", cmd_args)
            self.assertEqual(env_tok, "secret_tok_test")

    def test_flask_micro_app_security_headers_404_lockout_413_and_media_upload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "audit_flask"
            generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", out_dir, backend="flask")
            micro_app, req_obj = _load_project_micro_app(out_dir)

            def call_raw(
                method: str,
                path: str,
                raw_bytes: bytes = b"",
                token: str | None = None,
                remote_addr: str = "127.0.0.1",
            ):
                req_obj.method = method
                req_obj.path = path
                req_obj.args = {}
                req_obj.remote_addr = remote_addr
                req_obj.data = raw_bytes
                headers = {}
                if token:
                    headers["Authorization"] = f"Bearer {token}"
                req_obj.headers = _HeaderDict(headers)
                return micro_app.dispatch(method, path)

            def call(method: str, path: str, body: dict | None = None, token: str | None = None, remote_addr: str = "127.0.0.1"):
                raw = json.dumps(body).encode("utf-8") if body is not None else b""
                return call_raw(method, path, raw, token=token, remote_addr=remote_addr)

            # En-têtes de sécurité et ressources statiques/standards
            r_home = call("GET", "/")
            self.assertEqual(r_home.status_code, 200)
            self.assertEqual(r_home.headers.get("X-Content-Type-Options"), "nosniff")
            self.assertEqual(r_home.headers.get("X-Frame-Options"), "DENY")
            csp = r_home.headers.get("Content-Security-Policy", "")
            self.assertIn("script-src 'self'", csp)
            self.assertNotIn("cdn.tailwindcss.com", csp)

            self.assertEqual(call("GET", "/favicon.svg").status_code, 200)
            self.assertEqual(call("GET", "/manifest.webmanifest").status_code, 200)
            sec_txt = call("GET", "/.well-known/security.txt")
            self.assertEqual(sec_txt.status_code, 200)
            self.assertIn("Contact:", sec_txt.body.decode("utf-8"))

            # Vrai statut HTTP 404 sur une route inexistante
            r_404 = call("GET", "/page-qui-nexiste-pas-du-tout")
            self.assertEqual(r_404.status_code, 404)

            # Rejet 413 sur charge utile JSON publique surdimensionnée (> 64 Ko)
            oversized = json.dumps({"nom": "A", "email": "a@b.fr", "message": "x" * 70000}).encode("utf-8")
            r_413 = call_raw("POST", "/api/contact", oversized)
            self.assertEqual(r_413.status_code, 413)

            # Bootstrap avec jeton puis upload média authentifié + verrouillage brute-force 429
            old_tok = os.environ.get("SITEGENAI_SETUP_TOKEN")
            os.environ["SITEGENAI_SETUP_TOKEN"] = "AuditSetupToken2026!"
            try:
                boot = call(
                    "POST",
                    "/api/auth/bootstrap",
                    {
                        "email": "sec-admin@novapulse.fr",
                        "nom": "Admin",
                        "password": "SuperPassword2026!",
                        "setup_token": "AuditSetupToken2026!",
                    },
                )
                self.assertEqual(boot.status_code, 201)
                token = json.loads(boot.body)["token"]
            finally:
                if old_tok is None:
                    os.environ.pop("SITEGENAI_SETUP_TOKEN", None)
                else:
                    os.environ["SITEGENAI_SETUP_TOKEN"] = old_tok

            # Upload média : PNG valide accepté (201), octets factices rejetés (400), listing (200)
            up_ok = call(
                "POST",
                "/api/dashboard/media",
                {"filename": "../evil.png", "data_base64": base64.b64encode(_MINIMAL_PNG_BYTES).decode("ascii")},
                token=token,
            )
            self.assertEqual(up_ok.status_code, 201)
            up_json = json.loads(up_ok.body)
            self.assertTrue(up_json["url"].startswith("/static/uploads/"))
            self.assertNotIn("..", up_json["name"])

            up_bad = call(
                "POST",
                "/api/dashboard/media",
                {"filename": "fake.png", "data_base64": base64.b64encode(b"<script>alert(1)</script>").decode("ascii")},
                token=token,
            )
            self.assertEqual(up_bad.status_code, 400)

            listing = call("GET", "/api/dashboard/media", token=token)
            self.assertEqual(listing.status_code, 200)
            self.assertGreaterEqual(len(json.loads(listing.body)["files"]), 1)

            # Verrouillage 429 après tentatives répétées depuis une IP attaquante
            saw_429 = False
            for idx in range(10):
                fail = call(
                    "POST",
                    "/api/auth/login",
                    {"email": "sec-admin@novapulse.fr", "password": "MauvaisPassword!"},
                    remote_addr="203.0.113.99",
                )
                if idx == 0:
                    self.assertEqual(fail.status_code, 401)
                self.assertIn(fail.status_code, (401, 429))
                if fail.status_code == 429:
                    saw_429 = True
                    break
            self.assertTrue(saw_429, "Le seuil brute-force aurait dû déclencher 429")
            locked = call(
                "POST",
                "/api/auth/login",
                {"email": "sec-admin@novapulse.fr", "password": "SuperPassword2026!"},
                remote_addr="203.0.113.99",
            )
            self.assertEqual(locked.status_code, 429)

    def test_chatbot_scrubs_pii_from_monitoring_payload(self) -> None:
        raw = {
            "summary": {"visiteurs_uniques": 10},
            "recent_leads": {
                "quotes": [
                    {
                        "id": 1,
                        "titre": "Pack Croissance",
                        "resultat": "290",
                        "devise": "EUR",
                        "statut": "nouveau",
                        "client_nom": "Alice Martin",
                        "client_email": "alice@secret.fr",
                        "notes": "Téléphone privé 0600000000",
                        "created_at": "2026-12-12T10:00:00Z",
                    }
                ],
                "messages": [
                    {
                        "id": 2,
                        "nom": "Bob",
                        "email": "bob@secret.fr",
                        "sujet": "Devis",
                        "message": "Contenu confidentiel",
                        "statut": "nouveau",
                        "created_at": "2026-12-12T10:00:00Z",
                    }
                ],
            },
        }
        scrubbed_json = json.dumps(_scrub_monitoring_pii(raw), ensure_ascii=False)
        self.assertNotIn("alice@secret.fr", scrubbed_json)
        self.assertNotIn("bob@secret.fr", scrubbed_json)
        self.assertNotIn("Contenu confidentiel", scrubbed_json)
        self.assertIn("Pack Croissance", scrubbed_json)


if __name__ == "__main__":
    unittest.main()
