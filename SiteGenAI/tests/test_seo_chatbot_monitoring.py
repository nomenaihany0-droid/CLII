"""Tests SEO/AEO, indexation complète du site, Monitoring GA4/GSC/Social et Chatbot."""

from __future__ import annotations

import unittest
from pathlib import Path

from sitegenai.chatbot import construire_contexte_site_complet, repondre_visiteur
from sitegenai.monitoring import construire_lien_utm, recuperer_rapport_ga4, recuperer_rapport_gsc
from sitegenai.parsers import parse_file
from sitegenai.seo_aeo import (
    analyser_seo_aeo,
    generer_json_ld,
    generer_llms_txt,
    generer_robots_txt,
    generer_sitemap_xml,
    indexer_contenu_site,
)


class TestSeoMonitoringChatbot(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "boulangerie.kivy"
        self.bundle = parse_file(path)

    def test_full_site_index_and_seo_aeo(self):
        idx = indexer_contenu_site(self.bundle)
        self.assertEqual(len(idx["produits"]), 3)
        self.assertGreaterEqual(len(idx["faq"]), 3)
        # Vérifie que la formule du Coffret Réunion (3.50 * 10 + 12.00 = 47.00) est résolue
        coffret = next(p for p in idx["produits"] if "Coffret" in p["nom"])
        self.assertEqual(coffret["prix"], "47.00")

        audit = analyser_seo_aeo(self.bundle)
        self.assertGreaterEqual(audit["score_seo"], 70)
        self.assertGreaterEqual(audit["score_aeo"], 75)

    def test_json_ld_sitemap_robots_llms(self):
        schemas = generer_json_ld(self.bundle, page=self.bundle["pages"][0])
        types = [s["@type"] for s in schemas]
        self.assertIn("FAQPage", types)
        self.assertIn("Product", types)
        self.assertIn("LocalBusiness", types)

        sitemap = generer_sitemap_xml(self.bundle)
        self.assertIn("<urlset", sitemap)
        robots = generer_robots_txt(self.bundle)
        self.assertIn("Sitemap:", robots)
        llms = generer_llms_txt(self.bundle)
        self.assertIn("# Boulangerie Artisanale Dorée", llms)
        self.assertIn("47.00 EUR", llms)

    def test_monitoring_honest_unconfigured_state_and_utm(self):
        ga4 = recuperer_rapport_ga4(property_id="", access_token="")
        self.assertFalse(ga4["configured"])
        gsc = recuperer_rapport_gsc(site_url="", access_token="")
        self.assertFalse(gsc["configured"])
        utm = construire_lien_utm("https://boulangerie.fr/", "LinkedIn")
        self.assertIn("utm_source=linkedin", utm)
        self.assertIn("utm_medium=social", utm)

    def test_chatbot_context_reads_entire_site_and_handles_missing_key(self):
        ctx = construire_contexte_site_complet(self.bundle)
        self.assertIn("Pain de Campagne au Levain", ctx)
        self.assertIn("47.00", ctx)
        res = repondre_visiteur(self.bundle, "Quels sont vos horaires ?", api_key="")
        self.assertFalse(res["ok"])
        self.assertIn("non configurée", res["erreur"])


if __name__ == "__main__":
    unittest.main()
