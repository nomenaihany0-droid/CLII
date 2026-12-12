"""Tests unitaires des parseurs Kivy, Texte, JSON et de la validation stricte."""

from __future__ import annotations

import unittest
from pathlib import Path

from sitegenai.errors import ParseError
from sitegenai.parsers import export_kivy, parse_file, parse_json_site, parse_kivy, parse_texte_imbrique


class TestParsers(unittest.TestCase):
    def test_parse_boulangerie_example(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "boulangerie.kivy"
        bundle = parse_file(path)
        self.assertEqual(bundle["site"]["nom"], "Boulangerie Artisanale Dorée")
        self.assertEqual(len(bundle["pages"]), 1)
        self.assertIn("CarteProduit", bundle["composants"])
        self.assertIn("prix_plateau_unite", bundle["variables"])

        # Round-trip export -> re-parse
        kivy_out = export_kivy(bundle)
        reparsed = parse_kivy(kivy_out)
        self.assertEqual(reparsed["site"]["nom"], bundle["site"]["nom"])
        self.assertEqual(len(reparsed["pages"][0]["blocs"]), len(bundle["pages"][0]["blocs"]))

    def test_parse_texte_example(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "agence_digitale.txt"
        bundle = parse_file(path)
        self.assertEqual(bundle["site"]["nom"], "Studio Horizon Digital")
        self.assertEqual(len(bundle["pages"]), 2)

    def test_parse_json_canonical(self):
        bundle = parse_json_site({
            "site": {"nom": "Test JSON", "email": "a@b.fr"},
            "variables": {"taux": {"valeur": "10.00"}},
            "pages": [{"slug": "accueil", "titre": "Accueil", "blocs": []}],
        })
        self.assertEqual(bundle["site"]["nom"], "Test JSON")

    def test_tab_indentation_rejected(self):
        with self.assertRaises(ParseError) as ctx:
            parse_kivy("Site:\n\tnom: Test\n")
        self.assertEqual(ctx.exception.code, "INDENTATION_INVALIDE")
        self.assertEqual(ctx.exception.ligne, 2)

    def test_odd_indentation_rejected(self):
        with self.assertRaises(ParseError) as ctx:
            parse_kivy("Site:\n   nom: Test\n")
        self.assertEqual(ctx.exception.code, "INDENTATION_INVALIDE")

    def test_unknown_block_type(self):
        with self.assertRaises(ParseError) as ctx:
            parse_kivy("Page Accueil:\n  WidgetMagique:\n    titre: Boom\n")
        self.assertEqual(ctx.exception.code, "TYPE_INCONNU")

    def test_forbidden_property(self):
        with self.assertRaises(ParseError) as ctx:
            parse_kivy("Page Accueil:\n  Texte:\n    propriete_interdite: 123\n")
        self.assertEqual(ctx.exception.code, "PROPRIETE_INTERDITE")

    def test_unknown_component_rejected(self):
        with self.assertRaises(ParseError) as ctx:
            parse_kivy("Page Accueil:\n  Produits:\n    Produit Pain@Inconnu:\n      nom: Pain\n")
        self.assertEqual(ctx.exception.code, "COMPOSANT_INCONNU")

    def test_unknown_formula_variable_rejected(self):
        with self.assertRaises(ParseError) as ctx:
            parse_kivy("Page Accueil:\n  Devis:\n    formule: \"{var_absente} * 2\"\n")
        self.assertEqual(ctx.exception.code, "VARIABLE_INCONNUE")

    def test_unknown_photo_rejected(self):
        src = "CataloguePhotos:\n  p1: https://example.com/p1.jpg\nPage Accueil:\n  Image:\n    photo: photo_absente\n"
        with self.assertRaises(ParseError) as ctx:
            parse_kivy(src)
        self.assertEqual(ctx.exception.code, "PHOTO_INCONNU")

    def test_invalid_nesting_produit(self):
        with self.assertRaises(ParseError) as ctx:
            parse_kivy("Page Accueil:\n  Produit Seul:\n    nom: X\n")
        self.assertEqual(ctx.exception.code, "NESTING_INVALIDE")


if __name__ == "__main__":
    unittest.main()
