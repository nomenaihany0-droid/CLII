"""Tests complets du bloc générique Cartes / Grille + Carte (Parser, Export, SEO/AEO, CSV i18n, Générateurs Django & Flask, JS/Python checks)."""

from __future__ import annotations

import py_compile
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from sitegenai.errors import ParseError
from sitegenai.generator import generer_projet_site
from sitegenai.i18n import parser_csv_traductions, traduire_bundle
from sitegenai.parsers import export_kivy, export_texte, parse_kivy
from sitegenai.seo_aeo import indexer_contenu_site


SAMPLE_CARTES_KIVY = """
Site: Studio Horizon
  slogan: "Plateforme de création web"
  description: "Créez et déployez vos applications web avec grille de fonctionnalités et étapes 3D."
  domaine: https://studio-horizon.example
  langue: fr

Variables:
  Variable delai_livraison:
    valeur: 48
    unite: heures

Page Accueil:
  slug: accueil
  description: "Découvrez comment fonctionne la plateforme en 3 étapes et ses 6 piliers."
  Hero:
    titre: "Créez vos applications web sans friction"
    bouton_texte: Démarrer

  Cartes:
    titre: Comment ça fonctionne ?
    sous_titre: Processus en 3 étapes
    colonnes: 3
    Carte Etape1:
      numero: "01"
      titre: "@t:step1_title"
      badge: Instantané
      animation: inclinaison-souris
      description: "Expliquez votre idée en moins de {delai_livraison} heures."
      - Analyse de l'architecture
      - Plan clair validé
    Carte Etape2:
      numero: "02"
      titre: Visualisez en direct
      animation: zoom-3d
      description: "Modifiez chaque bloc en temps réel."
      Elements:
        - Retouche visuelle
        - Édition hybride
    Carte Etape3:
      numero: "03"
      titre: Publiez en un clic
      animation: bascule
      bouton_texte: Voir les offres
      bouton_lien: "#contact"
      description: "Hébergement sécurisé avec SSL inclus."

  Grille:
    titre: Fonctionnalités principales
    colonnes: 2
    Carte UI:
      titre: Interfaces modernes
      animation: cube
      description: "Design responsive avec effets CSS 3D."
    Carte IA:
      titre: IA native intégrée
      animation: retourne
      description: "Chatbot intelligent et recherche sémantique."

  Contact:
    titre: Contactez l'équipe
""".strip()


class TestCartesGrilleBlock(unittest.TestCase):
    def test_parse_cartes_and_grille_with_children_bullets_and_variables(self):
        bundle = parse_kivy(SAMPLE_CARTES_KIVY)
        blocs = bundle["pages"][0]["blocs"]

        cartes_blk = next(b for b in blocs if b["type"] == "Cartes")
        self.assertEqual(cartes_blk["props"]["titre"], "Comment ça fonctionne ?")
        self.assertEqual(cartes_blk["props"]["colonnes"], 3)
        self.assertEqual(len(cartes_blk["enfants"]), 3)

        c1 = cartes_blk["enfants"][0]
        self.assertEqual(c1["type"], "Carte")
        self.assertEqual(c1["props"]["numero"], "01")
        self.assertEqual(c1["props"]["badge"], "Instantané")
        self.assertEqual(c1["props"]["elements"], ["Analyse de l'architecture", "Plan clair validé"])

        c2 = cartes_blk["enfants"][1]
        self.assertEqual(c2["props"]["elements"], ["Retouche visuelle", "Édition hybride"])

        grille_blk = next(b for b in blocs if b["type"] == "Grille")
        self.assertEqual(grille_blk["props"]["colonnes"], 2)
        self.assertEqual(len(grille_blk["enfants"]), 2)

        # Round-trip export
        exported_kivy = export_kivy(bundle)
        self.assertIn("Cartes:", exported_kivy)
        self.assertIn("Carte", exported_kivy)

        exported_text = export_texte(bundle)
        self.assertIn("Comment ça fonctionne ?", exported_text)
        self.assertIn("Analyse de l'architecture", exported_text)

    def test_carte_outside_cartes_or_grille_raises_nesting_error(self):
        bad_kivy = """
Page Accueil:
  Carte Orpheline:
    titre: Interdit ici
""".strip()
        with self.assertRaises(ParseError) as ctx:
            parse_kivy(bad_kivy)
        self.assertEqual(ctx.exception.code, "NESTING_INVALIDE")

    def test_seo_indexer_and_i18n_translate_cartes(self):
        bundle = parse_kivy(SAMPLE_CARTES_KIVY)
        seo_index = indexer_contenu_site(bundle)
        full_text = seo_index["corpus"]
        self.assertIn("Comment ça fonctionne ?", full_text)
        self.assertIn("Processus en 3 étapes", full_text)
        self.assertIn("Analyse de l'architecture", full_text)
        self.assertIn("Interfaces modernes", full_text)

        csv_data = (
            "ID,Français,Anglais,Espagnol\n"
            "step1_title,Décrivez votre projet,Describe your project,Describe tu proyecto\n"
            "Visualisez en direct,Visualisez en direct,Preview live,Vista previa en vivo\n"
            "Analyse de l'architecture,Analyse de l'architecture,Architecture analysis,Análisis de arquitectura\n"
        )
        bundle["i18n"] = parser_csv_traductions(csv_data)
        bundle_en, active_lang = traduire_bundle(bundle, "en")
        self.assertEqual(active_lang, "en")
        cartes_en = next(b for b in bundle_en["pages"][0]["blocs"] if b["type"] == "Cartes")
        self.assertEqual(cartes_en["enfants"][0]["props"]["titre"], "Describe your project")
        self.assertEqual(cartes_en["enfants"][0]["props"]["elements"][0], "Architecture analysis")
        self.assertEqual(cartes_en["enfants"][1]["props"]["titre"], "Preview live")

    def test_generate_django_and_flask_sites_with_cartes_and_notion_editor(self):
        bundle = parse_kivy(SAMPLE_CARTES_KIVY)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            django_dir = tmp_path / "site_django"
            flask_dir = tmp_path / "site_flask"
            generer_projet_site(bundle, django_dir, backend="django")
            generer_projet_site(bundle, flask_dir, backend="flask")

            # Compilation Python de tous les fichiers générés
            for root_dir in (django_dir, flask_dir):
                for py_file in root_dir.rglob("*.py"):
                    py_compile.compile(str(py_file), doraise=True)

            # Vérification rendu HTML Cartes / Grille
            site_django_html = (django_dir / "templates" / "site_django.html").read_text(encoding="utf-8")
            self.assertIn("bloc.type == 'Cartes' or bloc.type == 'Grille'", site_django_html)
            self.assertIn("bloc.colonnes_grid", site_django_html)

            site_flask_html = (flask_dir / "templates" / "site.html").read_text(encoding="utf-8")
            self.assertIn("bloc.type in ['Cartes', 'Grille']", site_flask_html)
            self.assertIn("cp.get('titre_resolu')", site_flask_html)

            # Vérification Éditeur Notion Cartes / Carte
            dash_html = (django_dir / "templates" / "dashboard_django.html").read_text(encoding="utf-8")
            self.assertIn('value="Cartes"', dash_html)
            self.assertIn('value="Carte"', dash_html)
            # Vérifier absence de doublon #tab-langues
            self.assertEqual(dash_html.count('id="tab-langues"'), 1)

            dash_js = (django_dir / "static" / "js" / "dashboard.js").read_text(encoding="utf-8")
            self.assertIn("'/cartes': 'Cartes'", dash_js)
            self.assertIn("+ Ajouter une carte", dash_js)
            self.assertEqual(dash_js.count("const ensureI18nState"), 1)

            # Vérification syntaxe Vanilla JS avec Node.js si présent
            if shutil.which("node"):
                for js_file in (
                    django_dir / "static" / "js" / "site.js",
                    django_dir / "static" / "js" / "dashboard.js",
                    flask_dir / "static" / "js" / "site.js",
                    flask_dir / "static" / "js" / "dashboard.js",
                ):
                    res = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True)
                    self.assertEqual(res.returncode, 0, f"Erreur JS sur {js_file}: {res.stderr}")
