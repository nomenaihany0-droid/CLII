"""Tests d'intégration CLI de bout en bout (Django par défaut + Flask, Notion page/page, Produits, Vercel)."""

from __future__ import annotations

import json
import py_compile
import tempfile
import unittest
from pathlib import Path

from sitegenai.cli import main as cli_main
from sitegenai.deployer import _collect_project_files, deployer_vercel
from sitegenai.errors import DeployError


class TestGeneratorAndCLI(unittest.TestCase):
    def test_full_cli_workflow_generates_valid_django_and_flask_vercel_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            kivy_file = tmp_path / "client.kivy"
            django_dir = tmp_path / "client_django"
            flask_dir = tmp_path / "client_flask"

            # 1. init & validate & seo-audit & export
            self.assertEqual(cli_main(["init", str(kivy_file)]), 0)
            self.assertTrue(kivy_file.exists())
            self.assertEqual(cli_main(["validate", str(kivy_file)]), 0)
            self.assertEqual(cli_main(["seo-audit", str(kivy_file)]), 0)

            json_out = tmp_path / "bundle.json"
            self.assertEqual(cli_main(["export", str(kivy_file), "--to", "json", "-o", str(json_out)]), 0)
            self.assertTrue(json_out.exists())

            # 2. Generate Django (défaut) + zip
            self.assertEqual(cli_main(["generate", str(kivy_file), "-o", str(django_dir), "--zip"]), 0)
            expected_django = [
                "manage.py",
                "site_project/settings.py",
                "site_project/urls.py",
                "site_project/wsgi.py",
                "core/models.py",
                "core/admin.py",
                "core/views.py",
                "core/urls.py",
                "core/migrations/0001_initial.py",
                "api/index.py",
                "vercel.json",
                "requirements.txt",
                ".env.example",
                "site_bundle.json",
                "sitemap.xml",
                "robots.txt",
                "llms.txt",
                "templates/site_django.html",
                "templates/dashboard_django.html",
                "static/css/animations3d.css",
                "static/js/site.js",
                "static/js/dashboard.js",
                "site_engine/chatbot.py",
            ]
            for rel in expected_django:
                self.assertTrue((django_dir / rel).exists(), f"Fichier Django manquant: {rel}")

            self.assertTrue(django_dir.with_suffix(".zip").exists())
            for py_file in django_dir.rglob("*.py"):
                py_compile.compile(str(py_file), doraise=True)

            # Vérifier Présence du modèle Produit dans Django /admin + Notion page/page dans dashboard
            admin_py = (django_dir / "core" / "admin.py").read_text(encoding="utf-8")
            self.assertIn("class ProduitAdmin", admin_py)
            models_py = (django_dir / "core" / "models.py").read_text(encoding="utf-8")
            self.assertIn("class Produit(models.Model)", models_py)
            dash_js = (django_dir / "static" / "js" / "dashboard.js").read_text(encoding="utf-8")
            self.assertIn("/api/dashboard/products", dash_js)
            self.assertIn("sg-new-page-btn", dash_js)

            # 3. Generate Flask (--backend flask)
            self.assertEqual(cli_main(["generate", str(kivy_file), "-o", str(flask_dir), "--backend", "flask"]), 0)
            for rel in ("app.py", "api/index.py", "vercel.json", "templates/site.html", "templates/dashboard.html"):
                self.assertTrue((flask_dir / rel).exists(), f"Fichier Flask manquant: {rel}")
            for py_file in flask_dir.rglob("*.py"):
                py_compile.compile(str(py_file), doraise=True)

            vjson = json.loads((django_dir / "vercel.json").read_text(encoding="utf-8"))
            self.assertEqual(vjson["builds"][0]["src"], "api/index.py")

            collected = _collect_project_files(django_dir)
            paths = {item["file"] for item in collected}
            self.assertIn("manage.py", paths)
            self.assertIn("core/admin.py", paths)
            self.assertIn("api/index.py", paths)

            with self.assertRaises(DeployError) as ctx_db:
                deployer_vercel(django_dir, token="")
            self.assertEqual(ctx_db.exception.code, "DATABASE_URL_MANQUANTE")

            with self.assertRaises(DeployError) as ctx:
                deployer_vercel(django_dir, token="", allow_ephemeral=True)
            self.assertIn(ctx.exception.code, ("VERCEL_NON_CONFIGURE", "DEPLOY_VERCEL_CLI_ERREUR"))


if __name__ == "__main__":
    unittest.main()
