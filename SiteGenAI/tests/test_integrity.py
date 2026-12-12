"""Tests complets d'intégrité du code, de cohérence HTML/JS, de non-duplication et des flux CLI."""

from __future__ import annotations

import ast
import importlib
import json
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sitegenai.cli import main as cli_main
from sitegenai.generator import generer_depuis_fichier


PKG_ROOT = Path(__file__).resolve().parents[1] / "sitegenai"
EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


class TestCodebaseIntegrity(unittest.TestCase):
    def test_no_duplicate_defs_or_imports_in_package(self) -> None:
        for py_file in sorted(PKG_ROOT.rglob("*.py")):
            src = py_file.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(py_file))
            seen_defs: set[str] = set()
            seen_imports: set[tuple[str | None, str, str | None]] = set()
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    self.assertNotIn(
                        node.name,
                        seen_defs,
                        f"Définition dupliquée '{node.name}' dans {py_file.name}:{node.lineno}",
                    )
                    seen_defs.add(node.name)
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        key = (node.module, alias.name, alias.asname)
                        self.assertNotIn(
                            key,
                            seen_imports,
                            f"Import dupliqué '{node.module}.{alias.name}' dans {py_file.name}:{node.lineno}",
                        )
                        seen_imports.add(key)

    def test_generated_django_and_flask_have_no_duplicates_and_valid_templates(self) -> None:
        boulangerie = EXAMPLES_DIR / "boulangerie.kivy"
        csv_file = EXAMPLES_DIR / "traductions.csv"

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            dj = generer_depuis_fichier(boulangerie, tmp_path / "dj", backend="django", csv_path=csv_file)
            fl = generer_depuis_fichier(boulangerie, tmp_path / "fl", backend="flask", csv_path=csv_file)
            dj_dir = Path(dj["output_dir"])
            fl_dir = Path(fl["output_dir"])

            for label, proj in (("django", dj_dir), ("flask", fl_dir)):
                for pf in sorted(proj.rglob("*.py")):
                    py_compile.compile(str(pf), doraise=True)
                    src = pf.read_text(encoding="utf-8")
                    tree = ast.parse(src, filename=str(pf))
                    seen_defs: set[str] = set()
                    seen_imports: set[tuple[str | None, str, str | None]] = set()
                    for node in tree.body:
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                            self.assertNotIn(
                                node.name,
                                seen_defs,
                                f"[{label}] Définition dupliquée '{node.name}' dans {pf.relative_to(proj)}",
                            )
                            seen_defs.add(node.name)
                        elif isinstance(node, ast.ImportFrom):
                            for alias in node.names:
                                key = (node.module, alias.name, alias.asname)
                                self.assertNotIn(
                                    key,
                                    seen_imports,
                                    f"[{label}] Import dupliqué dans {pf.relative_to(proj)}:{node.lineno}",
                                )
                                seen_imports.add(key)

            # Django : aucune migration CreateModel en double, aucune route dupliquée, mkdir SQLite en fallback
            mig_src = (dj_dir / "core" / "migrations" / "0001_initial.py").read_text(encoding="utf-8")
            models_created = re.findall(r'migrations\.CreateModel\(\s*name="([^"]+)"', mig_src)
            self.assertEqual(len(models_created), len(set(models_created)), f"CreateModel dupliqués: {models_created}")

            urls_src = (dj_dir / "core" / "urls.py").read_text(encoding="utf-8")
            url_paths = re.findall(r'path\("([^"]*)"', urls_src)
            self.assertEqual(len(url_paths), len(set(url_paths)), f"URLs Django dupliquées: {url_paths}")

            settings_src = (dj_dir / "site_project" / "settings.py").read_text(encoding="utf-8")
            self.assertGreaterEqual(settings_src.count("sqlite_path.parent.mkdir(parents=True, exist_ok=True)"), 2)

            # Flask : aucune route @app.route dupliquée
            app_src = (fl_dir / "app.py").read_text(encoding="utf-8")
            flask_routes = re.findall(r'@app\.route\("([^"]+)"', app_src)
            self.assertEqual(len(flask_routes), len(set(flask_routes)), f"Routes Flask dupliquées: {flask_routes}")

            # Cohérence DOM HTML <-> Vanilla JS
            dash_html = (dj_dir / "templates" / "dashboard_django.html").read_text(encoding="utf-8")
            dash_js = (dj_dir / "static" / "js" / "dashboard.js").read_text(encoding="utf-8")
            dash_html_ids = set(re.findall(r'id=["\']([^"\']+)["\']', dash_html))
            dash_js_ids = set(re.findall(r'getElementById\(["\']([^"\']+)["\']\)', dash_js))
            self.assertEqual(sorted(i for i in dash_js_ids if i not in dash_html_ids), [])

            site_js = (fl_dir / "static" / "js" / "site.js").read_text(encoding="utf-8")
            site_js_ids = set(re.findall(r'getElementById\(["\']([^"\']+)["\']\)', site_js))
            for html_path in (fl_dir / "templates" / "site.html", dj_dir / "templates" / "site_django.html"):
                txt = html_path.read_text(encoding="utf-8")
                h_ids = set(re.findall(r'id=["\']([^"\']+)["\']', txt))
                self.assertEqual(
                    sorted(i for i in site_js_ids if i not in h_ids and not i.startswith("sg-devis-")),
                    [],
                    f"ID JS manquant dans {html_path.name}",
                )
                self.assertEqual(len(re.findall(r"\{%\s*if\b", txt)), len(re.findall(r"\{%\s*endif\s*%\}", txt)))
                self.assertEqual(len(re.findall(r"\{%\s*for\b", txt)), len(re.findall(r"\{%\s*endfor\s*%\}", txt)))

            # Aucun construit Jinja2 incompatible dans le template Django
            site_dj = (dj_dir / "templates" / "site_django.html").read_text(encoding="utf-8")
            self.assertNotIn(".get(", site_dj)
            self.assertNotIn("|tojson", site_dj)
            self.assertNotIn("{% set ", site_dj)

            # Chaque bloc documenté doit être géré dans les deux templates HTML (Flask + Django)
            expected_blocks = [
                "Hero", "Titre", "Texte", "Image", "Liste", "Bouton",
                "Produits", "Cartes", "Grille", "Devis", "Galerie",
                "Avis", "Separateur", "Callout", "Contact", "FAQ", "SocialFeed",
            ]
            for html_path in (fl_dir / "templates" / "site.html", dj_dir / "templates" / "site_django.html"):
                txt = html_path.read_text(encoding="utf-8")
                for bname in expected_blocks:
                    self.assertIn(bname, txt, f"Bloc '{bname}' absent de {html_path.name}")

            site_fl = (fl_dir / "templates" / "site.html").read_text(encoding="utf-8")
            self.assertNotIn("this.parentElement.innerHTML=", site_fl)
            self.assertIn('<select name="{{ ch.props.nom_resolu }}"', site_dj)

            # Le moteur autonome site_engine copié dans le projet généré doit s'importer et fonctionner
            sys.path.insert(0, str(dj_dir))
            try:
                se_seo = importlib.import_module("site_engine.seo_aeo")
                se_i18n = importlib.import_module("site_engine.i18n")
                se_formules = importlib.import_module("site_engine.formules")
                se_styles = importlib.import_module("site_engine.styles")
                se_mon = importlib.import_module("site_engine.monitoring")
                bundle = json.loads((dj_dir / "site_bundle.json").read_text(encoding="utf-8"))
                audit = se_seo.analyser_seo_aeo(bundle)
                self.assertGreater(audit["score_seo"], 0)
                tr_bundle, active = se_i18n.traduire_bundle(bundle, "en")
                self.assertEqual(active, "en")
                self.assertTrue(tr_bundle["pages"])

                # Exécution directe de _prepare_blocks_for_render extrait des deux backends (Django & Flask)
                for label, code_file in (
                    ("django", dj_dir / "core" / "views.py"),
                    ("flask", fl_dir / "app.py"),
                ):
                    code_src = code_file.read_text(encoding="utf-8")
                    tree = ast.parse(code_src, filename=str(code_file))
                    fn_nodes = [
                        n for n in tree.body
                        if isinstance(n, ast.FunctionDef)
                        and n.name in ("_resolve_image_url", "_prepare_blocks_for_render")
                    ]
                    mod = ast.Module(body=fn_nodes, type_ignores=[])
                    ns = {
                        "Any": object,
                        "resoudre_style_bloc": se_styles.resoudre_style_bloc,
                        "classes_animation_bloc": se_styles.classes_animation_bloc,
                        "interpoler_variables_texte": se_formules.interpoler_variables_texte,
                        "evaluer_formule": se_formules.evaluer_formule,
                        "construire_lien_utm": se_mon.construire_lien_utm,
                    }
                    exec(compile(mod, str(code_file), "exec"), ns)
                    prepare_fn = ns["_prepare_blocks_for_render"]

                    # 1. Vérifier que {frais_livraison} dans FAQ de boulangerie.kivy est bien interpolé
                    faq_page = next(p for p in bundle["pages"] if any(b.get("type") == "FAQ" for b in p.get("blocs", [])))
                    rendered_faq_page = prepare_fn(faq_page, bundle)
                    faq_blk = next(b for b in rendered_faq_page if b.get("type") == "FAQ")
                    faq_all_reps = " ".join(q["props"]["reponse"] for q in faq_blk["enfants_resolus"])
                    self.assertNotIn("{frais_livraison}", faq_all_reps, f"[{label}] Variable non interpolée dans FAQ")
                    self.assertIn("12", faq_all_reps, f"[{label}] Valeur attendue manquante dans FAQ")

                    # 2. Vérifier Hero, Titre, Callout, Avis, Devis (choix), Galerie et SocialFeed
                    synth_bundle = {
                        "site": {"nom": "L'Atelier", "url": "https://atelier.example"},
                        "variables": {"delai": "48h", "tva": 20},
                        "catalogue_photos": {"p1": {"url": "https://cdn.example/1.jpg"}},
                        "reseaux_sociaux": {"plateformes": ["LinkedIn", "Instagram"]},
                        "composants": {},
                        "theme": {},
                    }
                    synth_page = {
                        "slug": "test",
                        "blocs": [
                            {"type": "Hero", "props": {"titre": "L'offre en {delai}", "sous_titre": "TVA {tva}%", "texte": "Livré en {delai}"}},
                            {"type": "Titre", "props": {"texte": "Sous {delai}", "sous_titre": "TVA {tva}%"}},
                            {"type": "Callout", "props": {"titre": "Note {delai}", "texte": "Garanti {delai}"}},
                            {"type": "Avis", "props": {"commentaire": "Reçu en {delai}", "resultat": "+{tva}%"}},
                            {
                                "type": "Devis",
                                "props": {"titre": "Devis {delai}", "formule": "qte * 10"},
                                "enfants": [
                                    {"type": "Champ", "nom": "formule", "props": {"type": "choix", "options": ["A", {"valeur": "2", "label": "B"}]}},
                                    {"type": "Champ", "nom": "qte", "props": {"type": "nombre", "min": 1, "max": 50}},
                                ],
                            },
                            {"type": "Galerie", "props": {"titre": "Photos", "colonnes": 2, "photos": ["p1", "https://cdn.example/2.jpg"]}},
                            {"type": "SocialFeed", "props": {"titre": "Suivez-nous"}},
                        ],
                    }
                    res_blocks = prepare_fn(synth_page, synth_bundle)
                    by_type = {b["type"]: b for b in res_blocks}
                    self.assertEqual(by_type["Hero"]["props"]["titre"], "L'offre en 48h")
                    self.assertEqual(by_type["Titre"]["props"]["texte"], "Sous 48h")
                    self.assertEqual(by_type["Callout"]["props"]["texte"], "Garanti 48h")
                    self.assertEqual(by_type["Avis"]["props"]["commentaire"], "Reçu en 48h")
                    devis_children = by_type["Devis"]["enfants_resolus"]
                    self.assertEqual(devis_children[0]["props"]["options_resolues"][0], {"valeur": "A", "label": "A"})
                    self.assertEqual(devis_children[0]["props"]["options_resolues"][1], {"valeur": "2", "label": "B"})
                    self.assertTrue(devis_children[1]["props"]["has_min"])
                    self.assertEqual(len(by_type["Galerie"]["photos_resolues"]), 2)
                    self.assertEqual(len(by_type["SocialFeed"]["plateformes_resolues"]), 2)
                    self.assertIn("utm_source=linkedin", by_type["SocialFeed"]["plateformes_resolues"][0]["url"])
            finally:
                sys.path.remove(str(dj_dir))
                for mod_name in [m for m in list(sys.modules) if m == "site_engine" or m.startswith("site_engine.")]:
                    del sys.modules[mod_name]

            if shutil.which("node"):
                for jf in list(dj_dir.rglob("*.js")) + list(fl_dir.rglob("*.js")):
                    res = subprocess.run(["node", "--check", str(jf)], capture_output=True, text=True)
                    self.assertEqual(res.returncode, 0, res.stderr)

    def test_cli_text_and_kivy_workflows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            txt_example = EXAMPLES_DIR / "agence_digitale.txt"
            self.assertEqual(cli_main(["validate", str(txt_example)]), 0)
            self.assertEqual(cli_main(["seo-audit", str(txt_example)]), 0)
            self.assertEqual(cli_main(["generate", str(txt_example), "-o", str(tmp_path / "txt_dj")]), 0)
            self.assertTrue((tmp_path / "txt_dj" / "manage.py").exists())
            kivy_out = tmp_path / "agence.kivy"
            self.assertEqual(cli_main(["export", str(txt_example), "--to", "kivy", "-o", str(kivy_out)]), 0)
            self.assertEqual(cli_main(["validate", str(kivy_out)]), 0)

    def test_no_empty_python_or_css_classes(self) -> None:
        for py_file in sorted(PKG_ROOT.rglob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    real_body = [
                        b
                        for b in node.body
                        if not (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and isinstance(b.value.value, str))
                        and not isinstance(b, ast.Pass)
                    ]
                    self.assertTrue(real_body, f"Classe Python vide détectée: {py_file.name}:{node.lineno} class {node.name}")

        v7_example = EXAMPLES_DIR / "site_v7_complet.kivy"
        with tempfile.TemporaryDirectory() as tmp:
            res = generer_depuis_fichier(v7_example, Path(tmp) / "v7_dj", backend="django")
            out_dir = Path(res["output_dir"])
            css_text = (out_dir / "static" / "style.css").read_text(encoding="utf-8") + "\n" + (out_dir / "static" / "animations.css").read_text(encoding="utf-8")
            defined_sg = set(re.findall(r"\.(sg-[a-zA-Z0-9_-]+)", css_text))
            for html_file in sorted((out_dir / "templates").rglob("*.html")):
                html_txt = html_file.read_text(encoding="utf-8")
                for m in re.finditer(r'class=["\']([^"\']+)["\']', html_txt):
                    tokens = m.group(1).split()
                    self.assertEqual(len(tokens), len(set(tokens)), f"Classes dupliquées dans {html_file.name}: {tokens}")
                    for tok in tokens:
                        if tok.startswith("sg-") and not tok.startswith("sg-ui-") and not tok.startswith("sg-el-") and not tok.startswith("sg-anim-") and not tok.startswith("sg-place-"):
                            self.assertIn(tok, defined_sg, f"Classe CSS sans règle '{tok}' dans {html_file.name}")



if __name__ == "__main__":
    unittest.main()

