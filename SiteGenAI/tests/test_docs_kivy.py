"""Tests dédiés au tutoriel Web interactif `sitegenai docs kivy` et à son serveur API."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from sitegenai.cli import main as cli_main
from sitegenai.docs_kivy import (
    _PRESET_EXAMPLES,
    create_docs_handler,
    generer_docs_kivy_html,
)


class TestDocsKivy(unittest.TestCase):
    def test_generated_html_contains_complete_kivy_v7_sections_and_valid_js(self) -> None:
        html_live = generer_docs_kivy_html(api_enabled=True)
        self.assertIn("<!DOCTYPE html>", html_live)
        self.assertIn(".place() .style() .animation() .bouton() .secours() .alt() .soustitres()", html_live)
        self.assertIn("style1.fond(", html_live)
        self.assertIn("ORDRE_METHODE_INVALIDE", html_live)
        self.assertIn("STYLE_3D_SANS_MOBILE", html_live)
        self.assertIn("ADMIN_INTERDIT_EN_STATIQUE", html_live)
        self.assertIn("sitegenai docs kivy", html_live)
        self.assertIn('"apiEnabled": true', html_live)

        # Aucun bloc catch vide dans le JS embarqué (hors balises JSON)
        scripts = [
            m.group(2)
            for m in re.finditer(r"<script([^>]*)>(.*?)</script>", html_live, flags=re.DOTALL)
            if "application/json" not in m.group(1)
        ]
        self.assertTrue(scripts)
        for idx, script_body in enumerate(scripts):
            self.assertIsNone(
                re.search(r"catch\s*\([^)]*\)\s*\{\s*\}", script_body),
                f"Bloc catch JS vide détecté dans le script #{idx}",
            )

        if shutil.which("node"):
            with tempfile.TemporaryDirectory() as tmp:
                for idx, script_body in enumerate(scripts):
                    js_path = Path(tmp) / f"docs_{idx}.js"
                    js_path.write_text(script_body, encoding="utf-8")
                    res = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True)
                    self.assertEqual(res.returncode, 0, f"Erreur syntaxe JS dans script #{idx}: {res.stderr}")

    def test_cli_docs_kivy_export_offline_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "docs" / "kivy_tuto.html"
            rc = cli_main(["docs", "kivy", "-o", str(out_file), "--no-serve", "--no-open"])
            self.assertEqual(rc, 0)
            self.assertTrue(out_file.exists())
            content = out_file.read_text(encoding="utf-8")
            self.assertIn('"apiEnabled": false', content)
            self.assertIn("langage Kivy v7", content)

    def test_http_server_and_sandbox_endpoints(self) -> None:
        html_doc = generer_docs_kivy_html(api_enabled=True)
        handler_cls = create_docs_handler(html_doc)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            # 1. Page principale GET /
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                page_html = resp.read().decode("utf-8")
                self.assertIn("<!DOCTYPE html>", page_html)
                self.assertIn("Kivy", page_html)

            # 2. Route inconnue -> 404
            with self.assertRaises(urllib.error.HTTPError) as ctx_404:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/inconnu", timeout=5)
            self.assertEqual(ctx_404.exception.code, 404)

            def post_json(path: str, payload: dict[str, object]) -> tuple[int, dict[str, object]]:
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{path}",
                    data=data,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        return resp.status, json.loads(resp.read().decode("utf-8"))
                except urllib.error.HTTPError as exc:
                    return exc.code, json.loads(exc.read().decode("utf-8"))

            # 3. Validation source v7 valide
            valid_src = _PRESET_EXAMPLES["boulangerie"]
            st_ok, body_ok = post_json("/api/kivy/validate", {"source": valid_src})
            self.assertEqual(st_ok, 200)
            self.assertTrue(body_ok.get("ok"))
            self.assertTrue(body_ok.get("is_v7"))
            self.assertGreater(int(body_ok.get("score_seo", 0)), 0)

            # 4a. Validation source avec style 3D sans bloc mobile:
            bad_src = _PRESET_EXAMPLES["avec_erreur"]
            st_err, body_err = post_json("/api/kivy/validate", {"source": bad_src})
            self.assertEqual(st_err, 400)
            self.assertFalse(body_err.get("ok"))
            self.assertEqual(body_err.get("erreur", {}).get("code"), "STYLE_3D_SANS_MOBILE")

            # 4b. Validation source avec ordre de méthodes inversé (.style avant .place)
            ordre_src = (
                "style1 = { fond: bleu, texte: blanc, focus: { bordure: 2px rouge, contour: visible } }\n"
                "Mon_site:\n"
                "   Page Accueil:\n"
                "      Section Hero:\n"
                '         Titre Accueil_titre: "Test" .style(style1) .place(first)\n'
            )
            st_ord, body_ord = post_json("/api/kivy/validate", {"source": ordre_src})
            self.assertEqual(st_ord, 400)
            self.assertEqual(body_ord.get("erreur", {}).get("code"), "ORDRE_METHODE_INVALIDE")

            # 5. Auto-correction (/api/kivy/fix) corrige les 2 erreurs en une passe
            st_fix, body_fix = post_json("/api/kivy/fix", {"source": bad_src})
            self.assertEqual(st_fix, 200)
            self.assertTrue(body_fix.get("valid_after_fix"), body_fix)
            self.assertEqual(len(body_fix.get("applied", [])), 2)

            # 6. Compilation aperçu (/api/kivy/preview)
            st_prev, body_prev = post_json("/api/kivy/preview", {"source": valid_src})
            self.assertEqual(st_prev, 200)
            self.assertTrue(body_prev.get("ok"))
            preview_html = str(body_prev.get("html", ""))
            self.assertIn('<header class="sg-menubar">', preview_html)
            self.assertIn("<style>", preview_html)
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
