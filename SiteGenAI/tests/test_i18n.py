"""Tests unitaires et d'intégration pour la barre des langues et le matching CSV multilingue."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from sitegenai.cli import main as cli_main
from sitegenai.generator import generer_depuis_fichier
from sitegenai.i18n import (
    exporter_csv_traductions,
    extraire_csv_depuis_bundle,
    obtenir_libelles_ui,
    parser_csv_traductions,
    traduire_bundle,
)
from sitegenai.parsers import parse_file


class I18nCsvTests(unittest.TestCase):
    def test_parse_csv_and_export_roundtrip(self) -> None:
        csv_text = (
            "ID, Anglais, Français, Espagnol, Italien, Portugais\n"
            "hero_titre, Hello World, Bonjour le monde, Hola Mundo, Ciao Mondo, Olá Mundo\n"
            "cta_btn, Order now, Commander, Pedir ahora, Ordina ora, Pedir agora\n"
        )
        parsed = parser_csv_traductions(csv_text)
        self.assertTrue(parsed["actif"])
        self.assertEqual(parsed["langue_defaut"], "fr")
        codes = [l["code"] for l in parsed["langues"]]
        self.assertEqual(codes, ["en", "fr", "es", "it", "pt"])
        self.assertEqual(parsed["entrees"]["hero_titre"]["pt"], "Olá Mundo")

        exported = exporter_csv_traductions(parsed)
        reparsed = parser_csv_traductions(exported)
        self.assertEqual(reparsed["entrees"], parsed["entrees"])

    def test_semicolon_csv_delimiter(self) -> None:
        csv_text = "ID;Anglais;Français;Espagnol;Portugais\nslogan;Fresh bread;Pain frais;Pan fresco;Pão fresco\n"
        parsed = parser_csv_traductions(csv_text)
        self.assertEqual(parsed["entrees"]["slogan"]["es"], "Pan fresco")

    def test_matching_by_id_and_reverse_source_text(self) -> None:
        examples_dir = Path(__file__).resolve().parent.parent / "examples"
        bundle = parse_file(examples_dir / "boulangerie.kivy")
        csv_text = (examples_dir / "traductions.csv").read_text(encoding="utf-8")
        bundle["i18n"] = parser_csv_traductions(csv_text)

        # Injection d'une clé explicite @t:hero_cta pour vérifier les 2 modes de matching
        bundle["pages"][0]["blocs"][0]["props"]["bouton_texte"] = "@t:hero_cta"

        en_bundle, active_en = traduire_bundle(bundle, lang_code="en")
        self.assertEqual(active_en, "en")
        hero_en = en_bundle["pages"][0]["blocs"][0]["props"]
        # Match par texte source complet (sans modifier le .kivy)
        self.assertEqual(hero_en["titre"], "The true taste of sourdough and PDO butter in Lyon")
        # Match par @t:ID explicite
        self.assertEqual(hero_en["bouton_texte"], "Calculate a catering quote")
        # Match produit par texte source
        pain_en = en_bundle["pages"][0]["blocs"][1]["enfants"][0]["props"]
        self.assertEqual(pain_en["nom"], "Sourdough Country Loaf")

        pt_bundle, active_pt = traduire_bundle(bundle, lang_code="pt")
        self.assertEqual(active_pt, "pt")
        self.assertEqual(
            pt_bundle["pages"][0]["blocs"][0]["props"]["titre"],
            "O verdadeiro sabor do fermento natural e da manteiga DOP em Lyon",
        )
        self.assertEqual(obtenir_libelles_ui("pt")["contact_cta"], "Contate-nos")

    def test_kivy_langues_section_with_csv_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "langs.csv").write_text(
                "ID,Anglais,Français,Espagnol,Portugais\n"
                "t1,Our Agency,Notre Agence,Nuestra Agencia,Nossa Agência\n",
                encoding="utf-8",
            )
            kivy_file = tmp_path / "site.kivy"
            kivy_file.write_text(
                "Site: Agence\n"
                "  langue: fr\n"
                "Langues:\n"
                "  actif: true\n"
                "  defaut: fr\n"
                "  fichier_csv: ./langs.csv\n"
                "Page Accueil:\n"
                "  slug: accueil\n"
                "  Hero:\n"
                "    titre: @t:t1\n",
                encoding="utf-8",
            )
            bundle = parse_file(kivy_file)
            self.assertTrue(bundle["i18n"]["actif"])
            self.assertEqual(len(bundle["i18n"]["langues"]), 4)
            es_bundle, _ = traduire_bundle(bundle, "es")
            self.assertEqual(es_bundle["pages"][0]["blocs"][0]["props"]["titre"], "Nuestra Agencia")

    def test_generate_django_and_flask_with_csv_and_cli_extract(self) -> None:
        examples_dir = Path(__file__).resolve().parent.parent / "examples"
        boulangerie = examples_dir / "boulangerie.kivy"
        csv_file = examples_dir / "traductions.csv"

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            extracted_csv = tmp_path / "extracted.csv"
            rc = cli_main(["i18n-extract", str(boulangerie), "-o", str(extracted_csv)])
            self.assertEqual(rc, 0)
            self.assertTrue(extracted_csv.exists())
            content = extracted_csv.read_text(encoding="utf-8")
            self.assertIn("ID,Anglais,Français,Espagnol,Portugais", content)

            django_out = tmp_path / "django_i18n"
            res_dj = generer_depuis_fichier(boulangerie, django_out, backend="django", csv_path=csv_file)
            self.assertEqual(res_dj["backend"], "django")
            self.assertTrue((django_out / "site_engine" / "i18n.py").exists())
            self.assertIn("sg-lang-switcher", (django_out / "templates" / "site_django.html").read_text(encoding="utf-8"))
            self.assertIn("tab-langues", (django_out / "templates" / "dashboard_django.html").read_text(encoding="utf-8"))
            self.assertIn("/api/dashboard/i18n/csv", (django_out / "static" / "js" / "dashboard.js").read_text(encoding="utf-8"))
            self.assertIn("class Traduction(", (django_out / "core" / "models.py").read_text(encoding="utf-8"))
            self.assertIn("TraductionAdmin", (django_out / "core" / "admin.py").read_text(encoding="utf-8"))

            flask_out = tmp_path / "flask_i18n"
            rc_gen = cli_main([
                "generate",
                str(boulangerie),
                "--backend",
                "flask",
                "--csv",
                str(csv_file),
                "-o",
                str(flask_out),
            ])
            self.assertEqual(rc_gen, 0)
            self.assertTrue((flask_out / "site_engine" / "i18n.py").exists())
            self.assertIn("api_dashboard_i18n", (flask_out / "app.py").read_text(encoding="utf-8"))
            self.assertIn("sg-lang-switcher", (flask_out / "templates" / "site.html").read_text(encoding="utf-8"))

    def test_extraire_csv_depuis_bundle(self) -> None:
        examples_dir = Path(__file__).resolve().parent.parent / "examples"
        bundle = parse_file(examples_dir / "boulangerie.kivy")
        csv_txt = extraire_csv_depuis_bundle(bundle)
        self.assertIn("accueil_titre", csv_txt)
        self.assertIn("Le vrai goût du levain", csv_txt)


if __name__ == "__main__":
    unittest.main()
