"""Tests complets pour le langage Kivy SiteGenAI v7 (parseur, erreurs, chainage, statique, Django, kits, apercu)."""

from __future__ import annotations

import ast
import py_compile
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from sitegenai.cli import main as cli_main
from sitegenai.errors import ParseError, SiteGenError
from sitegenai.generator import generer_depuis_fichier
from sitegenai.parsers import is_kivy_v7_source, parse_source
from sitegenai.parsers.kivy_v7 import fix_kivy_v7_source, parse_kivy_v7
from sitegenai.v7_compiler import (
    compiler_css_v7,
    generer_apercu_element,
    resoudre_langue_avec_secours,
    traduire_avec_chatbot_v7,
    verifier_env_mode_prod,
)

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"

BASE_MINIMAL_V7 = """style1 = { fond: bleu, texte: blanc, forme: carre_arrondie, taille: grand, hover: { fond: bleu_fonce }, focus: { bordure: 2px rouge, contour: visible }, mobile: { taille: petit } }
style_carte = { fond: blanc, texte: noir, forme: carre_arrondie, mobile: { taille: petit } }
animation_fondu = { nom: fondu, duree: 1s, declencheur: chargement }

BaseDeDonnees:
   Table Produit:
      Colonne cle: texte, unique, obligatoire
      Colonne francais: texte, obligatoire
      Colonne anglais: texte, vide_au_debut, etat: auto
      Colonne prix: nombre, obligatoire
      Colonne photo: image

Fonction aller_offres():
   action: aller_a_page Offres

Langue LANGUAGE:
   BoutonRadio:
      Francais:
         Texte: "Francais"
         return_dans: LANGUAGE
      Anglais:
         Texte: "English"
         return_dans: LANGUAGE

Mon_site:
   Standard Standard1:
      Navigation:
         Accueil
         Offres
   Page Accueil:
      Standard1:
      Section Hero:
         Titre Accueil_hero_titre: db("Produit.produit_1.francais").langue = LANGUAGE .place(first) .style(style1.fond(rouge).taille(petit).transition(0.12s)) .animation(animation_fondu)
         Photo Accueil_hero_photo: db("Produit.produit_1.photo") .style(style_carte) .secours("Manquante", style: style_carte) .alt("Pain au chocolat")
   Page Offres:
      Standard1:
      Section Liste:
         Texte Offres_txt: "Nos offres" .style(style_carte) .bouton(onclick: aller_offres)
"""


class TestKivyV7(unittest.TestCase):
    def test_valid_full_v7_example_parses_and_compiles_css_states_and_breakpoints(self) -> None:
        v7_file = EXAMPLES_DIR / "site_v7_complet.kivy"
        src = v7_file.read_text(encoding="utf-8")
        self.assertTrue(is_kivy_v7_source(src))
        bundle = parse_kivy_v7(src)
        self.assertEqual(bundle["format_kivy"], "v7")
        # Le chaînage ne mute jamais style1 d'origine
        self.assertEqual(bundle["styles_v7"]["style1"]["fond"], "bleu")
        hero_el = bundle["pages"][0]["sections"][0]["elements"][0]
        self.assertEqual(hero_el["style"]["resolved"]["fond"], "rouge")
        self.assertEqual(hero_el["style"]["resolved"]["taille"], "petit")
        self.assertEqual(hero_el["style"]["resolved"]["transition"], "0.12s")

        # Composant CarteProduit expandé 2 fois avec suffixes uniques
        offres_els = bundle["pages"][1]["sections"][0]["elements"]
        noms = [e["nom"] for e in offres_els]
        self.assertIn("Carte_photo_produit_1", noms)
        self.assertIn("Carte_photo_produit_2", noms)

        # CSS contient les 7 états et les 5 breakpoints
        style_css, anim_css = compiler_css_v7(bundle)
        for token in (
            ":hover",
            ":focus-visible",
            ":active",
            ":disabled",
            '[data-sg-state="loading"]',
            '[data-sg-state="error"]',
            '[data-sg-state="success"]',
            "@media (max-width: 319px)",
            "@media (max-width: 767px)",
            "@media (min-width: 768px) and (max-width: 1023px)",
            "@media (min-width: 1024px) and (max-width: 1439px)",
            "@media (min-width: 1440px)",
            "@media (prefers-reduced-motion: reduce)",
            "@media print",
        ):
            self.assertIn(token, style_css)
        self.assertIn("@keyframes sg-shake", anim_css)

    def test_legacy_kivy_remains_compatible(self) -> None:
        legacy_src = (EXAMPLES_DIR / "boulangerie.kivy").read_text(encoding="utf-8")
        self.assertFalse(is_kivy_v7_source(legacy_src))
        bundle = parse_source(legacy_src)
        self.assertNotEqual(bundle.get("format_kivy"), "v7")

    def test_all_v7_error_codes_and_autofix(self) -> None:
        def expect_code(modified: str, expected_code: str) -> ParseError:
            with self.assertRaises(ParseError) as ctx:
                parse_kivy_v7(modified)
            self.assertEqual(ctx.exception.code, expected_code, f"Reçu {ctx.exception}")
            self.assertIn(f"ERREUR [{expected_code}]", str(ctx.exception))
            return ctx.exception

        # 1. ORDRE_METHODE_INVALIDE + --fix auto-repair
        bad_order = BASE_MINIMAL_V7.replace(
            '.place(first) .style(style1.fond(rouge).taille(petit).transition(0.12s))',
            '.style(style1.fond(rouge).taille(petit).transition(0.12s)) .place(first)',
        )
        err = expect_code(bad_order, "ORDRE_METHODE_INVALIDE")
        self.assertIsNotNone(err.ligne_corrigee)
        fixed_src, applied = fix_kivy_v7_source(bad_order)
        self.assertTrue(applied)
        self.assertEqual(parse_kivy_v7(fixed_src)["format_kivy"], "v7")

        # 2. CLE_STYLE_INCONNUE
        expect_code(BASE_MINIMAL_V7.replace("fond: bleu", "couleur: bleu"), "CLE_STYLE_INCONNUE")
        expect_code(BASE_MINIMAL_V7.replace(".fond(rouge)", ".couleur(rouge)"), "CLE_STYLE_INCONNUE")

        # 3. CLE_STYLE_DUPLIQUEE
        expect_code(BASE_MINIMAL_V7.replace(".fond(rouge)", ".fond(rouge).fond(vert)"), "CLE_STYLE_DUPLIQUEE")

        # 4. STYLE_3D_SANS_MOBILE
        s3d = BASE_MINIMAL_V7.replace(
            "style_carte = { fond: blanc, texte: noir, forme: carre_arrondie, mobile: { taille: petit } }",
            "style_carte = { fond: blanc, texte: noir, perspective: 1300px }",
        )
        err_3d = expect_code(s3d, "STYLE_3D_SANS_MOBILE")
        self.assertIn("mobile:", err_3d.ligne_corrigee or "")
        # --smart-mobile autorise la 3D sans mobile explicite
        self.assertEqual(parse_kivy_v7(s3d, smart_mobile=True)["format_kivy"], "v7")

        # 5. ANIMATION_SANS_TACTILE
        anim_bad = BASE_MINIMAL_V7.replace(
            "declencheur: chargement",
            "declencheur: souris_bouge",
        )
        expect_code(anim_bad, "ANIMATION_SANS_TACTILE")

        # 6. ACCESSIBILITE_SANS_FOCUS
        no_focus = BASE_MINIMAL_V7.replace(
            "focus: { bordure: 2px rouge, contour: visible }",
            "focus: { contour: aucun }",
        )
        expect_code(no_focus, "ACCESSIBILITE_SANS_FOCUS")

        # 7. ACCESSIBILITE_CONTRASTE
        low_contrast = BASE_MINIMAL_V7.replace(
            "style_carte = { fond: blanc, texte: noir,",
            "style_carte = { fond: blanc, texte: blanc,",
        )
        expect_code(low_contrast, "ACCESSIBILITE_CONTRASTE")

        # 8. ACCESSIBILITE_SANS_ALT
        expect_code(BASE_MINIMAL_V7.replace(' .alt("Pain au chocolat")', ""), "ACCESSIBILITE_SANS_ALT")

        # 9. BOUTON_SUR_ELEMENT_INTERDIT (Tableau ne peut pas avoir .bouton())
        bad_btn = BASE_MINIMAL_V7.replace(
            'Texte Offres_txt: "Nos offres" .style(style_carte) .bouton(onclick: aller_offres)',
            'Tableau Offres_tbl: "Tarifs" .bouton(onclick: aller_offres)',
        )
        expect_code(bad_btn, "BOUTON_SUR_ELEMENT_INTERDIT")

        # 10. NOM_SANS_PREFIXE & NOM_DUPLIQUE
        expect_code(BASE_MINIMAL_V7.replace("Offres_txt", "monbloc"), "NOM_SANS_PREFIXE")
        expect_code(BASE_MINIMAL_V7.replace("Offres_txt", "Accueil_hero_titre"), "NOM_DUPLIQUE")

        # 11. TABLE_INCONNUE & COLONNE_INCONNUE
        expect_code(BASE_MINIMAL_V7.replace("Produit.produit_1.photo", "Inconnue.produit_1.photo"), "TABLE_INCONNUE")
        expect_code(BASE_MINIMAL_V7.replace("Produit.produit_1.photo", "Produit.produit_1.colonne_x"), "COLONNE_INCONNUE")

        # 12. PAGE_INCONNUE_DANS_NAV & STANDARD_INCONNU & FONCTION_INCONNUE & LANGUE_INCONNUE & PAGE_VIDE
        expect_code(BASE_MINIMAL_V7.replace("         Offres\n", "         Offres\n         Inexistante\n", 1), "PAGE_INCONNUE_DANS_NAV")
        expect_code(BASE_MINIMAL_V7.replace("Standard1:\n      Section Hero:", "StandardInconnu:\n      Section Hero:"), "STANDARD_INCONNU")
        expect_code(BASE_MINIMAL_V7.replace("onclick: aller_offres", "onclick: fn_absente"), "FONCTION_INCONNUE")
        expect_code(BASE_MINIMAL_V7.replace(".langue = LANGUAGE", ".language"), "LANGUE_INCONNUE")
        expect_code(BASE_MINIMAL_V7.replace('Texte Offres_txt: "Nos offres" .style(style_carte) .bouton(onclick: aller_offres)', ""), "PAGE_VIDE")

        # 13. RETURN_INCONNU
        bad_ret = BASE_MINIMAL_V7 + "\n"
        bad_ret = bad_ret.replace(
            "Mon_site:\n",
            'Mon_site:\n   Admin:\n      Return:\n         nom: Get1\n      Nom:\n         Texte: "Nom"\n         return_dans: Get99\n',
        )
        expect_code(bad_ret, "RETURN_INCONNU")

    def test_statique_backend_restrictions_and_multilang_output(self) -> None:
        # Admin et fonctions DB interdits en --backend statique
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            v7_full = EXAMPLES_DIR / "site_v7_complet.kivy"
            with self.assertRaises(SiteGenError) as ctx_adm:
                generer_depuis_fichier(v7_full, tmp_path / "stat_fail", backend="statique", mode="prod")
            self.assertEqual(ctx_adm.exception.code, "ADMIN_INTERDIT_EN_STATIQUE")

            # Fichier statique valide (sans Admin ni base: ajouter)
            static_kivy = tmp_path / "vitrine.kivy"
            static_kivy.write_text(
                BASE_MINIMAL_V7.replace(
                    '         Photo Accueil_hero_photo:',
                    '         ProgressBar Accueil_progress: valeur: 50, max: 100, texte: "50%" .style(style_carte)\n         Photo Accueil_hero_photo:',
                ),
                encoding="utf-8",
            )
            res = generer_depuis_fichier(static_kivy, tmp_path / "site_statique", backend="statique", mode="prod")
            out_dir = Path(res["output_dir"])
            self.assertTrue((out_dir / "fr" / "index.html").exists())
            self.assertTrue((out_dir / "en" / "index.html").exists())
            self.assertTrue((out_dir / "style.css").exists())
            self.assertTrue((out_dir / "animations.css").exists())
            self.assertTrue((out_dir / "script.js").exists())
            self.assertIn("sg-progress-wrap", (out_dir / "fr" / "index.html").read_text(encoding="utf-8"))

            if shutil.which("node"):
                chk = subprocess.run(["node", "--check", str(out_dir / "script.js")], capture_output=True, text=True)
                self.assertEqual(chk.returncode, 0, chk.stderr)

            # En --mode dev, une photo locale manquante bloque avec PHOTO_MANQUANTE_DEV
            local_photo_kivy = tmp_path / "local_img.kivy"
            local_photo_kivy.write_text(
                BASE_MINIMAL_V7.replace('db("Produit.produit_1.photo")', '"pain_introuvable.jpg"'),
                encoding="utf-8",
            )
            with self.assertRaises(SiteGenError) as ctx_ph:
                generer_depuis_fichier(local_photo_kivy, tmp_path / "stat_dev", backend="statique", mode="dev")
            self.assertEqual(ctx_ph.exception.code, "PHOTO_MANQUANTE_DEV")

            # En --mode prod, la photo manquante passe et génère le secours
            res_prod = generer_depuis_fichier(local_photo_kivy, tmp_path / "stat_prod", backend="statique", mode="prod")
            self.assertIn("Manquante", (Path(res_prod["output_dir"]) / "index.html").read_text(encoding="utf-8"))

    def test_django_backend_v7_models_admin_chatbot_fallback_and_prod_password(self) -> None:
        with self.assertRaises(SiteGenError) as ctx_pwd:
            verifier_env_mode_prod("ADMIN_PASSWORD=codesecret\n", "prod")
        self.assertEqual(ctx_pwd.exception.code, "MOT_DE_PASSE_DEV_EN_PROD")

        # Fallback langue + Chatbot retry 3x + respect etat: manuel
        row = {"cle": "p1", "francais": "Pain au chocolat", "anglais": "", "malgache": "", "espagnol": "Manuel Espagnol"}
        cols_meta = {
            "francais": {"etat": "auto"},
            "anglais": {"etat": "auto"},
            "malgache": {"etat": "auto"},
            "espagnol": {"etat": "manuel"},
        }
        attempts = {"count": 0}

        def flaky_translator(text: str, lang_code: str) -> str:
            attempts["count"] += 1
            if lang_code == "mg":
                raise TimeoutError("429")
            return f"{lang_code}:{text}"

        logs: list[str] = []
        hist: list[dict[str, str]] = []
        traduire_avec_chatbot_v7(row, cols_meta, translator_fn=flaky_translator, historique=hist, logs=logs)
        self.assertEqual(row["anglais"], "en:Pain au chocolat")
        # Malgache a échoué 3 fois -> fallback français + log
        self.assertEqual(row["malgache"], "Pain au chocolat")
        self.assertTrue(any("fallback francais" in lg for lg in logs))
        # Espagnol etat: manuel -> jamais touché
        self.assertEqual(row["espagnol"], "Manuel Espagnol")
        # Historique conservé
        self.assertTrue(any(h["colonne"] == "anglais" and h["auteur"] == "chatbot" for h in hist))

        # Chaîne de secours lecture : cible -> anglais -> français
        fb_logs: list[str] = []
        self.assertEqual(resoudre_langue_avec_secours({"francais": "Pain", "anglais": "Bread", "espagnol": ""}, "es", fb_logs, "p1"), "Bread")
        self.assertTrue(any("fallback anglais" in lg for lg in fb_logs))

        # Génération Django complète v7
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            v7_full = EXAMPLES_DIR / "site_v7_complet.kivy"
            res = generer_depuis_fichier(v7_full, tmp_path / "dj_v7", backend="django", mode="prod")
            dj_dir = Path(res["output_dir"])
            self.assertIsNotNone(res.get("admin_password_generated"))
            self.assertNotIn("codesecret", (dj_dir / ".env").read_text(encoding="utf-8"))
            for expected in (
                "manage.py",
                "core/models.py",
                "core/admin.py",
                "core/forms.py",
                "core/views.py",
                "core/urls.py",
                "texte.csv",
                "static/style.css",
                "static/animations.css",
                "static/script.js",
            ):
                self.assertTrue((dj_dir / expected).exists(), f"{expected} manquant")

            models_src = (dj_dir / "core" / "models.py").read_text(encoding="utf-8")
            self.assertIn("class Produit(models.Model):", models_src)
            self.assertIn("class HistoriqueModification(models.Model):", models_src)
            self.assertIn("class PageVersion(models.Model):", models_src)
            admin_src = (dj_dir / "core" / "admin.py").read_text(encoding="utf-8")
            self.assertIn("post_save", admin_src)
            self.assertIn("MANUAL_COLS", admin_src)

            for pf in dj_dir.rglob("*.py"):
                py_compile.compile(str(pf), doraise=True)
                ast.parse(pf.read_text(encoding="utf-8"))

            if shutil.which("node"):
                chk = subprocess.run(["node", "--check", str(dj_dir / "static" / "script.js")], capture_output=True, text=True)
                self.assertEqual(chk.returncode, 0, chk.stderr)

    def test_cli_kits_apercu_and_validate_fix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for kit in ("boulangerie", "peinture", "boutique"):
                kf = tmp_path / f"{kit}.kivy"
                self.assertEqual(cli_main(["init", str(kf), "--kit", kit]), 0)
                self.assertEqual(cli_main(["validate", str(kf)]), 0)

            apercu_out = tmp_path / "hero_preview.html"
            self.assertEqual(
                cli_main(["apercu", str(tmp_path / "boulangerie.kivy"), "--element", "Accueil_hero_titre", "-o", str(apercu_out)]),
                0,
            )
            self.assertIn("Accueil_hero_titre", apercu_out.read_text(encoding="utf-8"))

            # Test --fix via CLI
            broken = tmp_path / "broken.kivy"
            broken.write_text(
                BASE_MINIMAL_V7.replace(
                    '.place(first) .style(style1.fond(rouge).taille(petit).transition(0.12s))',
                    '.style(style1.fond(rouge).taille(petit).transition(0.12s)) .place(first)',
                ),
                encoding="utf-8",
            )
            self.assertEqual(cli_main(["validate", str(broken)]), 1)
            self.assertEqual(cli_main(["validate", str(broken), "--fix"]), 0)


if __name__ == "__main__":
    unittest.main()
