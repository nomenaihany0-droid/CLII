"""Tests unitaires du moteur Decimal et de la résolution des styles 2D/3D."""

from __future__ import annotations

import unittest
from decimal import Decimal

from sitegenai.errors import FormulaError
from sitegenai.formules import creer_snapshot_devis, evaluer_formule
from sitegenai.styles import classes_animation_bloc, resoudre_style_bloc


class TestFormulesEtStyles(unittest.TestCase):
    def test_decimal_precision(self):
        res = evaluer_formule("0.1 + 0.2")
        self.assertEqual(res, Decimal("0.30"))

    def test_formula_with_variables_and_fields(self):
        variables = {"prix_u": {"valeur": "19.95"}, "frais": {"valeur": "10.05"}}
        champs = {"qte": "3"}
        res = evaluer_formule("{qte} * {prix_u} + {frais}", variables=variables, champs=champs)
        self.assertEqual(res, Decimal("69.90"))

    def test_quote_snapshot_immutable(self):
        variables = {"tarif": {"valeur": "50.00"}}
        snap = creer_snapshot_devis("Devis Web", "{tarif} * {jours}", variables, {"jours": 2})
        self.assertEqual(snap["resultat"], "100.00")
        variables["tarif"]["valeur"] = "999.00"
        self.assertEqual(snap["variables_snapshot"]["tarif"], "50.00")

    def test_division_by_zero_raises(self):
        with self.assertRaises(FormulaError):
            evaluer_formule("100 / 0")

    def test_style_inheritance_hierarchy(self):
        theme = {"couleur_accent": "#111111", "animation_globale": "fondu"}
        composants = {"Carte": {"style": {"couleur_accent": "#222222", "animation": "retourne"}}}
        bloc = {"composant": "Carte", "style": {"animation": "inclinaison-souris"}, "props": {}}
        resolved = resoudre_style_bloc(bloc, composants=composants, theme=theme)
        self.assertEqual(resolved["couleur_accent"], "#222222")
        self.assertEqual(resolved["animation"], "inclinaison-souris")
        self.assertTrue(resolved["est_3d"])
        cls = classes_animation_bloc(resolved)
        self.assertIn("sg-anim-inclinaison-souris", cls)
        self.assertIn("sg-3d-stage", cls)


if __name__ == "__main__":
    unittest.main()
