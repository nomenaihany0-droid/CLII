"""Tests complets du cahier des charges (Sécurité scrypt/2FA TOTP, Pages Légales, Supervision IA, CRM CSV & Serveur Preview)."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sitegenai.chatbot import analyser_question_supervision
from sitegenai.cli import main as cli_main
from sitegenai.generator import generer_depuis_fichier
from sitegenai.monitoring import (
    calculer_resume_activite,
    detecter_alertes_intelligentes,
    generer_rapport_automatise,
)
from sitegenai.parsers import parse_file
from sitegenai.preview_server import _load_project_micro_app
from sitegenai.security import (
    build_otpauth_uri,
    generate_totp_secret,
    hash_password,
    is_honeypot_triggered,
    is_safe_url,
    issue_session_token,
    totp_code,
    verify_password,
    verify_session_token,
    verify_totp,
)
from sitegenai.seo_aeo import analyser_seo_aeo, generer_sitemap_xml

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


class TestCahierDesCharges(unittest.TestCase):
    def test_security_scrypt_totp_sessions_and_url_checks(self) -> None:
        pw_hash = hash_password("MotDePasseRobuste2026!")
        self.assertIn(":", pw_hash)
        self.assertTrue(verify_password("MotDePasseRobuste2026!", pw_hash))
        self.assertFalse(verify_password("MauvaisMotDePasse", pw_hash))

        secret = generate_totp_secret()
        uri = build_otpauth_uri(secret, "admin@novapulse.fr", "NovaPulse")
        self.assertIn("otpauth://totp/", uri)
        code = totp_code(secret)
        self.assertEqual(len(code), 6)
        self.assertTrue(verify_totp(secret, code))
        self.assertFalse(verify_totp(secret, "000000" if code != "000000" else "999999"))

        sec_key = b"secret-de-test-session"
        token = issue_session_token(sec_key, email="admin@novapulse.fr", role="super_admin", session_version=3)
        payload = verify_session_token(sec_key, token, min_version=3)
        self.assertIsNotNone(payload)
        self.assertEqual(payload["email"], "admin@novapulse.fr")
        self.assertEqual(payload["version"], 3)
        self.assertIsNone(verify_session_token(sec_key, token, min_version=4))

        self.assertTrue(is_safe_url("https://example.com/demo"))
        self.assertTrue(is_safe_url("/tarifs#devis"))
        self.assertFalse(is_safe_url("javascript:alert(1)"))
        self.assertFalse(is_safe_url("data:text/html,<script>alert(1)</script>"))
        self.assertTrue(is_honeypot_triggered({"website_hp": "https://spam.example"}))
        self.assertFalse(is_honeypot_triggered({"website_hp": ""}))

    def test_saas_complet_parsing_seo_and_ai_supervision(self) -> None:
        import datetime

        src = EXAMPLES_DIR / "saas_complet.kivy"
        bundle = parse_file(src)
        self.assertEqual(len(bundle["pages"]), 4)
        self.assertTrue(bundle["legales"]["siret"])
        audit = analyser_seo_aeo(bundle)
        self.assertGreaterEqual(audit["score_seo"], 70)
        self.assertGreaterEqual(audit["score_aeo"], 80)

        sitemap = generer_sitemap_xml(bundle)
        self.assertIn("/mentions-legales", sitemap)
        self.assertIn("/confidentialite", sitemap)
        self.assertIn("/cgu-cgv", sitemap)

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        events = [
            {"event_type": "page_view", "page_path": "/", "visitor_id": "v1", "source": "google", "created_at": now_iso},
            {"event_type": "page_view", "page_path": "/tarifs", "visitor_id": "v1", "source": "google", "created_at": now_iso},
            {"event_type": "cta_click", "page_path": "/tarifs", "visitor_id": "v1", "source": "google", "detail": "plan_Croissance", "created_at": now_iso},
            {"event_type": "form_submit", "page_path": "/a-propos", "visitor_id": "v1", "source": "google", "created_at": now_iso},
            {"event_type": "spam_blocked", "page_path": "/a-propos", "visitor_id": "bot", "source": "direct", "created_at": now_iso},
        ]
        summary = calculer_resume_activite(
            events=events,
            quotes=[{"id": 1, "created_at": now_iso}],
            messages=[{"id": 1, "created_at": now_iso}],
        )
        self.assertEqual(summary["pages_vues"], 2)
        self.assertEqual(summary["clics_cta"], 1)
        self.assertEqual(summary["leads_totaux"], 2)

        alerts = detecter_alertes_intelligentes(summary, failed_logins=[], bundle=bundle)
        self.assertTrue(any(a["categorie"] == "spam" for a in alerts))
        report = generer_rapport_automatise(bundle, summary, alerts, periode="hebdomadaire")
        self.assertIn("NovaPulse Cloud", report["resume_markdown"])

        ans = analyser_question_supervision(
            bundle,
            "Combien de prospects avons-nous eu cette semaine ?",
            {"summary": summary, "alerts": alerts},
        )
        self.assertEqual(ans["source"], "supervision_db")
        self.assertIn("2", ans["reponse"])

    def test_end_to_end_flask_preview_server_public_auth_2fa_crm_and_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "novapulse_flask"
            generer_depuis_fichier(EXAMPLES_DIR / "saas_complet.kivy", out_dir, backend="flask")
            micro_app, req_obj = _load_project_micro_app(out_dir)

            def call(method: str, path: str, body: dict | None = None, token: str | None = None, query: dict | None = None):
                req_obj.method = method
                req_obj.path = path
                req_obj.args = query or {}
                req_obj.remote_addr = "127.0.0.1"
                req_obj.data = json.dumps(body).encode("utf-8") if body is not None else b""
                headers = {}
                if token:
                    headers["Authorization"] = f"Bearer {token}"
                from sitegenai.preview_server import _HeaderDict

                req_obj.headers = _HeaderDict(headers)
                return micro_app.dispatch(method, path)

            # Pages publiques + légales virtuelles + SEO
            for p in ("/", "/fonctionnalites", "/tarifs", "/a-propos", "/mentions-legales", "/confidentialite", "/cgu-cgv", "/dashboard"):
                r = call("GET", p)
                self.assertEqual(r.status_code, 200, f"Échec GET {p}")
                html_txt = r.body.decode("utf-8")
                self.assertNotIn("{{", html_txt, f"Tag Jinja non rendu sur {p}")
                self.assertNotIn("{%", html_txt, f"Bloc Jinja non rendu sur {p}")

            self.assertEqual(call("GET", "/sitemap.xml").status_code, 200)
            self.assertEqual(call("GET", "/robots.txt").status_code, 200)
            self.assertEqual(call("GET", "/llms.txt").status_code, 200)

            # Tracking + Contact + Honeypot
            self.assertEqual(call("POST", "/api/track", {"event_type": "page_view", "page_path": "/tarifs", "visitor_id": "vis1", "source": "google"}).status_code, 201)
            self.assertEqual(call("POST", "/api/track", {"event_type": "cta_click", "page_path": "/tarifs", "visitor_id": "vis1", "detail": "plan_Croissance"}).status_code, 201)
            c_ok = call("POST", "/api/contact", {"nom": "Jean Test", "email": "jean@test.fr", "sujet": "Démo", "message": "Intéressé par Croissance."})
            self.assertEqual(c_ok.status_code, 201)
            c_spam = call("POST", "/api/contact", {"nom": "Bot", "email": "bot@spam.fr", "message": "Buy now", "website_hp": "http://bad.example"})
            self.assertEqual(c_spam.status_code, 201)

            # Auth bootstrap + login + 2FA TOTP
            st = json.loads(call("GET", "/api/auth/status").body)
            self.assertTrue(st["needs_bootstrap"])
            boot_denied = call(
                "POST",
                "/api/auth/bootstrap",
                {"email": "admin@novapulse.fr", "nom": "Camille", "password": "SuperPassword2026!"},
            )
            self.assertEqual(boot_denied.status_code, 403)
            old_setup_tok = os.environ.get("SITEGENAI_SETUP_TOKEN")
            os.environ["SITEGENAI_SETUP_TOKEN"] = "TestSetupToken2026!"
            try:
                boot = call(
                    "POST",
                    "/api/auth/bootstrap",
                    {
                        "email": "admin@novapulse.fr",
                        "nom": "Camille",
                        "password": "SuperPassword2026!",
                        "setup_token": "TestSetupToken2026!",
                    },
                )
                self.assertEqual(boot.status_code, 201)
                tok = json.loads(boot.body)["token"]
            finally:
                if old_setup_tok is None:
                    os.environ.pop("SITEGENAI_SETUP_TOKEN", None)
                else:
                    os.environ["SITEGENAI_SETUP_TOKEN"] = old_setup_tok

            # Setup + Enable 2FA
            setup_2fa = json.loads(call("POST", "/api/auth/2fa/setup", {}, token=tok).body)
            secret_2fa = setup_2fa["secret"]
            en_2fa = call("POST", "/api/auth/2fa/enable", {"totp_code": totp_code(secret_2fa)}, token=tok)
            self.assertEqual(en_2fa.status_code, 200)

            # Login doit exiger étape 2FA, rejeter le rejeu du même code TOTP, puis réussir avec le pas suivant
            login_step1 = json.loads(call("POST", "/api/auth/login", {"email": "admin@novapulse.fr", "password": "SuperPassword2026!"}).body)
            self.assertTrue(login_step1.get("requires_2fa"))
            replay_attempt = call("POST", "/api/auth/login", {"challenge_token": login_step1["challenge_token"], "totp_code": totp_code(secret_2fa)})
            self.assertEqual(replay_attempt.status_code, 401)
            next_code = totp_code(secret_2fa, for_time=int(time.time()) + 30)
            login_step2 = call("POST", "/api/auth/login", {"challenge_token": login_step1["challenge_token"], "totp_code": next_code})
            self.assertEqual(login_step2.status_code, 200)
            tok2 = json.loads(login_step2.body)["token"]

            # Overview + AI Supervision + Report + CRM + Backup
            ov = json.loads(call("GET", "/api/dashboard/overview", token=tok2).body)
            self.assertGreaterEqual(ov["summary"]["pages_vues"], 1)
            self.assertEqual(ov["summary"]["spam_bloques"], 1)
            self.assertGreaterEqual(ov["summary"]["leads_totaux"], 1)

            rep = call("POST", "/api/dashboard/reports", {"periode": "hebdomadaire"}, token=tok2)
            self.assertEqual(rep.status_code, 201)

            chat_res = json.loads(call("POST", "/api/chat/dashboard", {"instruction": "Combien de prospects avons-nous eu ?"}, token=tok2).body)
            self.assertIn("reponse", chat_res)

            inbox = json.loads(call("GET", "/api/dashboard/inbox", token=tok2).body)
            self.assertEqual(len(inbox["messages"]), 1)
            msg_id = inbox["messages"][0]["id"]
            self.assertEqual(call("PATCH", f"/api/dashboard/leads/message/{msg_id}", {"statut": "converti", "notes": "Signé annuellement"}, token=tok2).status_code, 200)

            csv_resp = call("GET", "/api/dashboard/leads/export.csv", token=tok2)
            self.assertEqual(csv_resp.status_code, 200)
            self.assertIn("Jean Test", csv_resp.body.decode("utf-8"))

            bkp_create = json.loads(call("POST", "/api/dashboard/backups", {"label": "Backup test"}, token=tok2).body)
            self.assertEqual(bkp_create["ok"], True)
            bkp_id = bkp_create["id"]
            bkp_dl = call("GET", f"/api/dashboard/backups/{bkp_id}/download", token=tok2)
            self.assertEqual(bkp_dl.status_code, 200)
            self.assertIn("bundle", json.loads(bkp_dl.body))


if __name__ == "__main__":
    unittest.main()
