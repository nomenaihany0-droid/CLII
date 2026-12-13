"""Interface en ligne de commande (CLI) officielle de SiteGenAI (Django par défaut)."""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from . import __version__
from .deployer import deployer_vercel
from .docs_kivy import generer_docs_kivy_html, serve_docs_kivy
from .errors import SiteGenError
from .generator import exporter_zip_projet, generer_depuis_fichier
from .i18n import extraire_csv_depuis_bundle, parser_csv_traductions
from .parsers import export_json, export_kivy, export_texte, fix_kivy_v7_source, is_kivy_v7_source, parse_file
from .preview_server import serve_html_preview, serve_preview
from .security import (
    MIN_ADMIN_PASSWORD_LENGTH,
    enforce_password_strength,
    hash_password,
    is_valid_email,
)
from .seo_aeo import analyser_seo_aeo
from .v7_compiler import generer_apercu_element

STARTER_KIVY = """Site: Mon Entreprise
  slogan: "Des solutions claires et mesurables pour vos clients"
  description: "Découvrez nos prestations, obtenez un devis instantané et échangez avec notre assistant intelligent."
  domaine: https://mon-entreprise.vercel.app
  langue: fr
  email: contact@mon-entreprise.fr
  telephone: "+33 1 23 45 67 89"
  adresse: "12 Rue de l'Innovation, 75001 Paris"
  devise: EUR
  symbole_devise: €

Theme:
  nom: Éditorial Moderne
  mode: clair
  couleur_fond: "#F8FAFC"
  couleur_surface: "#FFFFFF"
  couleur_texte: "#0F172A"
  couleur_accent: "#1E40AF"
  police_titre: Plus Jakarta Sans
  police_texte: DM Sans
  animation_globale: glisse-haut

Variables:
  Variable tarif_base:
    valeur: 85.00
    unite: €
    description: Tarif horaire d'intervention
  Variable frais_deplacement:
    valeur: 25.00
    unite: €
    description: Forfait déplacement

BaseConnaissance:
  Entree Horaires:
    categorie: pratique
    contenu: "Nous intervenons du lundi au vendredi de 8h30 à 18h30 avec devis sous 24 heures."
  Entree Garantie:
    categorie: faq
    contenu: "Toutes nos prestations incluent une garantie satisfaction et un suivi complet."

SEO:
  auto_optimisation: true
  mots_cles_cibles: ["prestations sur mesure", "devis instantané", "Paris"]

Legales:
  editeur: "Mon Entreprise SAS"
  siret: "912 345 678 00019"
  hebergeur: "Vercel Inc., 440 N Barranca Ave, Covina, CA"
  dpo_email: dpo@mon-entreprise.fr

Securite:
  two_factor_optionnel: true
  max_tentatives_connexion: 8

Integrations:
  emailing_fournisseur: resend
  sauvegarde_auto: true

Chatbot:
  actif: true
  nom_assistant: Conseiller Site
  modele: gemini-2.5-flash
  lire_tout_le_site: true
  optimiser_seo_aeo: true

BulleDiscussion:
  active: true
  label: Poser une question

Page Accueil:
  slug: accueil
  description: "Prestations professionnelles, tarifs transparents et simulateur de devis en ligne."
  Hero:
    titre: "Des prestations fiables, chiffrées en toute transparence"
    sous_titre: "Obtenez votre estimation exacte en quelques secondes ou échangez avec notre assistant."
    bouton_texte: Estimer mon projet
    bouton_lien: "/tarifs#devis"
    bouton_secondaire_texte: Découvrir nos services
    bouton_secondaire_lien: "/services"
    animation: inclinaison-souris

  Partenaires:
    titre: "Ils s'appuient sur notre expertise"
    logos: ["Atelier Nord", "Studio Horizon", "Groupe Valois", "Maison Mercure"]

  Statistiques:
    titre: Des engagements mesurables
    colonnes: 3
    Metrique Delai:
      valeur: "48h"
      label: Intervention planifiée
    Metrique Satisfaction:
      valeur: "98%"
      label: Clients satisfaits
    Metrique Devis:
      valeur: "24h"
      label: Réponse garantie

  Produits:
    titre: Nos prestations principales
    colonnes: 3
    animation: zoom-3d
    Produit Audit:
      nom: Audit Initial
      formule: "{tarif_base} * 2"
      description: "Analyse complète de votre besoin et plan d'action chiffré."
      categorie: Conseil
      animation: inclinaison-souris
    Produit Accompagnement:
      nom: Pack Essentiel
      formule: "{tarif_base} * 5 + {frais_deplacement}"
      description: "Mise en œuvre clé en main avec suivi personnalisé."
      categorie: Forfait
      animation: cube
    Produit Maintenance:
      nom: Suivi Mensuel
      prix: "190.00"
      unite: mois
      description: "Optimisation continue et support prioritaire."
      categorie: Abonnement
      animation: bascule

Page Services:
  slug: services
  description: "Prestations détaillées et engagement qualité."
  Hero:
    titre: "Des services conçus pour durer"
    sous_titre: "Chaque mission inclut cadrage précis, livrables documentés et suivi continu."
    bouton_texte: Voir les tarifs
    bouton_lien: "/tarifs"
  Cartes:
    titre: Notre méthode en 3 étapes
    colonnes: 3
    Carte Diagnostic:
      numero: "01"
      titre: Diagnostic précis
      description: "Évaluation sur mesure de vos priorités et contraintes."
    Carte Execution:
      numero: "02"
      titre: Mise en œuvre maîtrisée
      description: "Réalisation structurée avec points d'étape réguliers."
    Carte Suivi:
      numero: "03"
      titre: Suivi & pérennité
      description: "Accompagnement post-livraison et optimisation continue."

Page Tarifs:
  slug: tarifs
  description: "Grille tarifaire claire et simulateur de devis."
  Tarifs:
    titre: Formules transparentes
    colonnes: 3
    Plan Essentiel:
      nom: Essentiel
      prix_mensuel: "140"
      prix_annuel: "115"
      unite: mois
      elements: ["Audit trimestriel", "Support email sous 24h", "Suivi mensuel"]
      bouton_texte: Choisir Essentiel
      bouton_lien: "/contact"
    Plan Croissance:
      nom: Croissance
      prix_mensuel: "290"
      prix_annuel: "240"
      unite: mois
      recommande: true
      badge: Recommandée
      elements: ["Tout Essentiel inclus", "Interventions prioritaires", "Bilans détaillés"]
      bouton_texte: Choisir Croissance
      bouton_lien: "/contact"
    Plan Entreprise:
      nom: Sur mesure
      prix_mensuel: "590"
      prix_annuel: "490"
      unite: mois
      elements: ["Interlocuteur dédié", "SLA garanti 4h", "Accompagnement continu"]
      bouton_texte: Demander un devis
      bouton_lien: "/contact"

  Devis:
    titre: Simulateur de devis instantané
    formule: "{heures} * {tarif_base} + {frais_deplacement}"
    Champ heures:
      label: Nombre d'heures estimées
      type: nombre
      defaut: 4
      min: 1
      max: 100

  FAQ:
    titre: Questions fréquentes
    Question Delais:
      question: "Sous quel délai intervenez-vous ?"
      reponse: "Nous planifions chaque intervention sous 48 heures ouvrées après validation du devis."
    Question Tarifs:
      question: "Comment sont calculés vos tarifs ?"
      reponse: "Nos devis utilisent un tarif horaire transparent de {tarif_base} € plus un forfait déplacement fixe."

Page Contact:
  slug: contact
  description: "Échangez directement avec notre équipe."
  Contact:
    titre: Parlons de votre projet
    description: "Réponse garantie sous 24h ouvrées."
    bouton_texte: Envoyer ma demande
"""


KIT_BOULANGERIE_V7 = """Variable padding_normal: 16px
Variable transition_rapide: 0.12s

Theme Clair:
   couleur_principale: bleu
   couleur_texte: noir
   fond: blanc
   forme: carre_arrondie

style1 = { fond: bleu, texte: blanc, forme: carre_arrondie, taille: grand, padding: padding_normal, transition: 0.18s, focus: { bordure: 2px rouge, contour: visible }, hover: { fond: bleu_fonce }, mobile: { taille: petit, padding: 8px } }
style_carte = { fond: blanc, texte: noir, forme: carre_arrondie, ombre: douce, padding: padding_normal, focus: { bordure: 2px bleu, contour: visible }, mobile: { taille: petit } }
animation_shake = { nom: shake, duree: 0.5s, declencheur: hover, repetition: 1 }
animation_fondu = { nom: fondu, duree: 1s, declencheur: chargement, opacite: 0 vers 1 }

BaseDeDonnees:
   Table Produit:
      Colonne cle: texte, unique, obligatoire
      Colonne francais: texte, obligatoire
      Colonne anglais: texte, vide_au_debut, etat: auto
      Colonne malgache: texte, vide_au_debut, etat: auto
      Colonne prix: nombre, obligatoire
      Colonne photo: image
   Table Commande:
      Colonne produit: lien_vers Produit.cle
      Colonne quantite: nombre, defaut: 1
      Colonne date: date, auto: maintenant

Fonction aller_offres():
   action: aller_a_page Offres
   animation: animation_fondu
Fonction ajouter_panier(produit):
   action: ajouter_panier produit
   base: ajouter dans Table Commande, produit = produit, quantite = 1
Fonction traduire_tout():
   action: quand Admin enregistre Produit
   agent: chatbot, traduire francais vers anglais, malgache, ecrire dans BaseDeDonnees

Composant CarteProduit(produit):
   Section Carte:
      Photo Carte_photo: db("Produit.produit.photo") .style(style_carte) .secours("Il manque une photo", style: style_carte, action: ouvrir_admin_produit) .alt("Produit artisanal de la boulangerie")
      Texte Carte_nom: db("Produit.produit.francais").langue = LANGUAGE .style(style_carte)
      Texte Carte_prix: db("Produit.produit.prix") .style(style_carte)
      Texte Carte_bouton: "Ajouter" .style(style1) .animation(animation_shake) .bouton(onclick: ajouter_panier(produit), style: style1, animation: animation_shake)

Langue LANGUAGE:
   BoutonRadio:
      Francais:
         Texte: "Francais"
         return_dans: LANGUAGE
      Anglais:
         Texte: "English"
         return_dans: LANGUAGE
      Malgache:
         Texte: "Malagasy"
         return_dans: LANGUAGE

Mon_site:
   Theme: Clair
   Standard Standard1:
      Navigation:
         Menubar:
            Logo: "Boulangerie Artisanale"
            Lien: "Accueil" .bouton(onclick: aller_accueil)
            Lien: "Offres" .bouton(onclick: aller_offres)
            Burger: oui, position: droite
   Admin:
      Return:
         nom: Get1
      Nom:
         Texte: "Nom du client"
         return_dans: Get1
   Page Accueil:
      Standard1:
      Section Hero:
         Titre Accueil_hero_titre: db("Produit.produit_1.francais").langue = LANGUAGE .place(first) .style(style1.fond(rouge).taille(petit).transition(0.12s)) .animation(animation_fondu)
         Photo Accueil_hero_photo: db("Produit.produit_1.photo") .style(style_carte) .secours("Il manque une photo", style: style_carte, action: ouvrir_admin_produit) .alt("Pain au chocolat frais")
         ProgressBar Accueil_progress: valeur: 60, max: 100, texte: "60% - Cuisson en cours" .style(style_carte)
         Texte Accueil_bouton_offres: "Voir les offres" .style(style1) .bouton(onclick: aller_offres)
   Page Offres:
      Standard1:
      Section Catalogue:
         Composant CarteProduit(produit_1)
         Composant CarteProduit(produit_2)
      Section PanierSection:
         Panier Offres_panier: "Panier" .style(style_carte)
"""

KIT_PEINTURE_V7 = """Variable padding_normal: 16px

Theme Clair:
   couleur_principale: bleu
   couleur_texte: noir
   fond: blanc
   forme: carre_arrondie

style_hero = { fond: bleu, texte: blanc, forme: carre_arrondie, taille: grand, padding: padding_normal, focus: { bordure: 2px rouge, contour: visible }, hover: { fond: bleu_fonce }, mobile: { taille: petit } }
style_carte = { fond: blanc, texte: noir, forme: carre_arrondie, ombre: douce, padding: padding_normal, mobile: { taille: petit } }
animation_fondu = { nom: fondu, duree: 0.8s, declencheur: chargement, opacite: 0 vers 1 }

BaseDeDonnees:
   Table Prestation:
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
   Theme: Clair
   Standard Standard1:
      Navigation:
         Menubar:
            Logo: "Atelier Peinture & Facade"
            Lien: "Accueil" .bouton(onclick: aller_accueil)
            Lien: "Offres" .bouton(onclick: aller_offres)
            Burger: oui, position: droite
   Page Accueil:
      Standard1:
      Section Hero:
         Titre Accueil_titre: db("Prestation.peinture_1.francais").langue = LANGUAGE .place(first) .style(style_hero) .animation(animation_fondu)
         GalerieAvantApres Accueil_comparateur: "Avant / Apres chantier" .style(style_carte)
         ThemeSwitcher Accueil_theme_switch: "Mode" .style(style_carte)
   Page Offres:
      Standard1:
      Section Prestations:
         Texte Offres_prix: db("Prestation.peinture_1.prix") .style(style_carte)
         Accordeon Offres_faq: "Questions frequentes"
            Question: "Quel delai d'intervention ?"
            Reponse: "Intervention sous 48h apres validation du devis."
"""

KIT_BOUTIQUE_V7 = """Variable padding_normal: 16px

Theme Clair:
   couleur_principale: bleu
   couleur_texte: noir
   fond: blanc
   forme: carre_arrondie

style_btn = { fond: bleu, texte: blanc, forme: carre_arrondie, taille: moyen, transition: 0.18s, focus: { bordure: 2px rouge, contour: visible }, hover: { fond: bleu_fonce }, click: { fond: vert }, desactive: { fond: gris, opacite: 0.5 }, mobile: { taille: petit, padding: 8px } }
style_carte = { fond: blanc, texte: noir, forme: carre_arrondie, ombre: douce, padding: padding_normal, mobile: { taille: petit } }
animation_shake = { nom: shake, duree: 0.4s, declencheur: hover, repetition: 1 }

BaseDeDonnees:
   Table Produit:
      Colonne cle: texte, unique, obligatoire
      Colonne francais: texte, obligatoire
      Colonne anglais: texte, vide_au_debut, etat: auto
      Colonne prix: nombre, obligatoire
      Colonne photo: image
   Table Commande:
      Colonne produit: lien_vers Produit.cle
      Colonne quantite: nombre, defaut: 1

Fonction aller_offres():
   action: aller_a_page Offres
Fonction ajouter_panier(produit):
   action: ajouter_panier produit
   base: ajouter dans Table Commande, produit = produit, quantite = 1

Langue LANGUAGE:
   BoutonRadio:
      Francais:
         Texte: "Francais"
         return_dans: LANGUAGE
      Anglais:
         Texte: "English"
         return_dans: LANGUAGE

Mon_site:
   Theme: Clair
   Standard Standard1:
      Navigation:
         Menubar:
            Logo: "Boutique Atelier"
            Lien: "Accueil" .bouton(onclick: aller_accueil)
            Lien: "Offres" .bouton(onclick: aller_offres)
            Burger: oui, position: droite
   Admin:
      Return:
         nom: Get1
      Email:
         Texte: "Email"
         type: email
         return_dans: Get1
   Page Accueil:
      Standard1:
      Section Hero:
         Titre Accueil_titre: "Boutique en ligne" .place(first) .style(style_btn.fond(rouge))
         SearchBar Accueil_recherche: "Rechercher un article..." .style(style_carte)
         Photo Accueil_photo: db("Produit.produit_1.photo") .style(style_carte) .secours("Image manquante", action: ouvrir_admin_produit) .alt("Article phare de la boutique")
         Texte Accueil_ajouter: "Ajouter" .style(style_btn) .animation(animation_shake) .bouton(onclick: ajouter_panier(produit_1))
   Page Offres:
      Standard1:
      Section Catalogue:
         Panier Offres_panier: "Panier" .style(style_carte)
         Etoiles Offres_avis: "4.9/5" .style(style_carte)
"""

KITS_V7 = {
    "boulangerie": KIT_BOULANGERIE_V7,
    "peinture": KIT_PEINTURE_V7,
    "boutique": KIT_BOUTIQUE_V7,
    "v7": KIT_PEINTURE_V7,
}


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.fichier)
    if target.exists() and not args.force:
        print(f"Erreur: '{target}' existe déjà. Utilisez --force pour écraser.", file=sys.stderr)
        return 1
    kit_name = getattr(args, "kit", None)
    content = KITS_V7[kit_name] if kit_name in KITS_V7 else STARTER_KIVY
    target.write_text(content, encoding="utf-8")
    print(f"Fichier modèle créé : {target}" + (f" (kit {kit_name})" if kit_name else ""))
    print(f"Générez votre site Django avec : sitegenai generate {target} -o ./mon_site")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    src_path = Path(args.fichier)
    smart_mobile = bool(getattr(args, "smart_mobile", False))
    try:
        if getattr(args, "fix", False) and src_path.exists():
            raw = src_path.read_text(encoding="utf-8")
            if is_kivy_v7_source(raw):
                fixed_src, applied = fix_kivy_v7_source(raw)
                if applied:
                    src_path.write_text(fixed_src, encoding="utf-8")
                    print(f"Auto-correction appliquée ({len(applied)} ligne(s) corrigée(s)) dans {src_path}.")
        bundle = parse_file(src_path, fmt=args.format, smart_mobile=smart_mobile)
        if getattr(args, "csv", None):
            csv_file = Path(args.csv)
            if not csv_file.exists():
                print(f"Erreur: fichier CSV introuvable '{csv_file}'.", file=sys.stderr)
                return 1
            bundle["i18n"] = parser_csv_traductions(csv_file.read_text(encoding="utf-8"), existing_i18n=bundle.get("i18n"))
    except (SiteGenError, ValueError) as exc:
        if isinstance(exc, SiteGenError):
            print(str(exc), file=sys.stderr)
        else:
            print(f"Erreur: {exc}", file=sys.stderr)
        return 1
    audit = analyser_seo_aeo(bundle)
    print(
        json.dumps(
            {
                "valide": True,
                "format": bundle.get("format_kivy", "standard"),
                "site": bundle["site"]["nom"],
                "pages": len(bundle["pages"]),
                "variables": len(bundle["variables"]),
                "langues": [l["nom"] for l in (bundle.get("i18n") or {}).get("langues", [])],
                "traductions": len((bundle.get("i18n") or {}).get("entrees", {})),
                "score_seo": audit["score_seo"],
                "score_aeo": audit["score_aeo"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _cmd_apercu(args: argparse.Namespace) -> int:
    src_path = Path(args.fichier)
    try:
        bundle = parse_file(src_path, fmt="auto")
        html_doc = generer_apercu_element(bundle, args.element, source_dir=src_path.parent)
    except (SiteGenError, ValueError) as exc:
        print(str(exc) if isinstance(exc, SiteGenError) else f"Erreur: {exc}", file=sys.stderr)
        return 1

    if getattr(args, "out", None):
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html_doc, encoding="utf-8")
        print(f"Aperçu généré : {out_path}")
    elif not getattr(args, "serve", False):
        out_path = src_path.with_name(f"apercu_{args.element}.html")
        out_path.write_text(html_doc, encoding="utf-8")
        print(f"Aperçu généré : {out_path}")

    if getattr(args, "serve", False):
        return serve_html_preview(html_doc, host=args.host, port=args.port)
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    want_diff = bool(getattr(args, "diff", False))
    try:
        res = generer_depuis_fichier(
            args.fichier,
            output_dir=args.output,
            fmt=args.format,
            backend=args.backend,
            csv_path=args.csv,
            force=args.force,
            dry_run=bool(args.dry_run or want_diff),
            mode=getattr(args, "mode", "dev"),
            smart_mobile=bool(getattr(args, "smart_mobile", False)),
        )
    except (SiteGenError, ValueError) as exc:
        if isinstance(exc, SiteGenError):
            print(str(exc), file=sys.stderr)
        else:
            print(f"Erreur: {exc}", file=sys.stderr)
        return 1

    if res.get("dry_run"):
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    print(f"Site {res['backend'].upper()} ({res.get('mode', 'dev')}) généré avec succès dans : {res['output_dir']}")
    print(f"  Entreprise : {res['site']} | Pages : {res['pages']} | SEO : {res['score_seo']}/100 | AEO : {res['score_aeo']}/100")
    if res.get("admin_password_generated"):
        print(f"  Mot de passe Admin (affiché une seule fois) : {res['admin_password_generated']}")

    if args.zip:
        zpath = exporter_zip_projet(res["output_dir"])
        print(f"  Archive ZIP créée : {zpath}")

    if args.deploy:
        try:
            dep = deployer_vercel(
                res["output_dir"],
                prod=not args.preview,
                project_name=args.name,
                allow_ephemeral=args.allow_ephemeral,
            )
            print(f"  Déployé sur Vercel ({dep['method']}) : {dep.get('url', '')}")
        except SiteGenError as exc:
            print(f"  Déploiement Vercel non effectué : {exc}", file=sys.stderr)
            return 1
    return 0


def _cmd_create_admin(args: argparse.Namespace) -> int:
    proj = Path(args.dossier).resolve()
    email = str(args.email or "").strip().lower()
    password = str(args.password or "").strip()
    nom = str(args.nom or "Administrateur").strip() or "Administrateur"
    role = str(args.role or "super_admin").strip()
    if role not in ("super_admin", "admin", "editeur"):
        role = "super_admin"

    if not is_valid_email(email):
        print("Erreur: adresse email invalide.", file=sys.stderr)
        return 1
    pw_err = enforce_password_strength(password, MIN_ADMIN_PASSWORD_LENGTH)
    if pw_err:
        print(f"Erreur: {pw_err}", file=sys.stderr)
        return 1

    manage_file = proj / "manage.py"
    app_file = proj / "app.py"

    if manage_file.exists():
        if importlib.util.find_spec("django") is None:
            for venv_py in (proj / ".venv" / "bin" / "python", proj / "venv" / "bin" / "python"):
                if venv_py.exists():
                    cmd = [
                        str(venv_py),
                        "-m",
                        "sitegenai.cli",
                        "create-admin",
                        str(proj),
                        "--email",
                        email,
                        "--password",
                        password,
                        "--nom",
                        nom,
                        "--role",
                        role,
                    ]
                    return subprocess.call(cmd, cwd=str(proj))
            print(
                "Erreur: Django n'est pas installé dans l'environnement Python actif. Installez `pip install -r requirements.txt` puis réessayez.",
                file=sys.stderr,
            )
            return 1

        sys.path.insert(0, str(proj))
        try:
            os.environ.setdefault("DJANGO_SETTINGS_MODULE", "site_project.settings")
            import django
            from django.core.management import call_command

            django.setup()
            call_command("migrate", verbosity=0)

            from core.models import AdminUser, SiteState

            seed_path = proj / "site_bundle.json"
            if seed_path.exists() and not SiteState.objects.filter(pk=1).exists():
                SiteState.objects.create(pk=1, bundle_json=seed_path.read_text(encoding="utf-8"))

            now = _now_iso()
            existing = AdminUser.objects.filter(email=email).first()
            if existing is not None:
                existing.nom = nom
                existing.role = role
                existing.password_hash = hash_password(password)
                existing.token_version = int(existing.token_version) + 1
                existing.save()
            else:
                AdminUser.objects.create(
                    email=email,
                    nom=nom,
                    role=role,
                    password_hash=hash_password(password),
                    token_version=1,
                    created_at=now,
                )
        finally:
            if str(proj) in sys.path:
                sys.path.remove(str(proj))

        print(json.dumps({"ok": True, "backend": "django", "email": email, "role": role}, ensure_ascii=False))
        return 0

    if app_file.exists():
        db_path = Path(os.environ.get("DATABASE_PATH") or (proj / "data" / "sitegenai.db"))
        db_path.parent.mkdir(parents=True, exist_ok=True)
        now = _now_iso()
        with sqlite3.connect(str(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS admin_users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    nom TEXT NOT NULL DEFAULT 'Administrateur',
                    role TEXT NOT NULL DEFAULT 'super_admin',
                    password_hash TEXT NOT NULL,
                    totp_secret TEXT NOT NULL DEFAULT '',
                    totp_enabled INTEGER NOT NULL DEFAULT 0,
                    last_totp_step INTEGER NOT NULL DEFAULT -1,
                    recovery_code_hash TEXT NOT NULL DEFAULT '',
                    recovery_expires_at INTEGER NOT NULL DEFAULT 0,
                    token_version INTEGER NOT NULL DEFAULT 1,
                    last_login_at TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )
            existing = conn.execute("SELECT id, token_version FROM admin_users WHERE email = ?", (email,)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE admin_users SET nom = ?, role = ?, password_hash = ?, token_version = ? WHERE id = ?",
                    (nom, role, hash_password(password), int(existing["token_version"]) + 1, existing["id"]),
                )
            else:
                conn.execute(
                    "INSERT INTO admin_users (email, nom, role, password_hash, token_version, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                    (email, nom, role, hash_password(password), now),
                )
            conn.commit()
        print(json.dumps({"ok": True, "backend": "flask", "email": email, "role": role}, ensure_ascii=False))
        return 0

    print(f"Erreur: aucun projet Django (manage.py) ou Flask (app.py) trouvé dans '{proj}'.", file=sys.stderr)
    return 1


def _cmd_doctor(args: argparse.Namespace) -> int:
    proj = Path(args.dossier).resolve()
    has_django = importlib.util.find_spec("django") is not None
    has_flask = importlib.util.find_spec("flask") is not None
    if (proj / "manage.py").exists():
        backend_detecte = "django"
    elif (proj / "app.py").exists():
        backend_detecte = "flask"
    elif (proj / "index.html").exists() and (proj / "style.css").exists():
        backend_detecte = "statique"
    else:
        backend_detecte = "aucun"

    bundle_ok = False
    bundle_path = proj / "site_bundle.json"
    if bundle_path.exists():
        try:
            parsed = json.loads(bundle_path.read_text(encoding="utf-8"))
            bundle_ok = isinstance(parsed, dict) and bool(parsed.get("pages"))
        except Exception:
            bundle_ok = False

    css_statique_ok = (
        (proj / "static" / "css" / "sitegenai.css").exists()
        or (proj / "static" / "style.css").exists()
        or (proj / "style.css").exists()
    )
    manifest_ok = (proj / ".sitegenai-manifest.json").exists()
    middleware_ok = (proj / "core" / "middleware.py").exists() or (
        backend_detecte == "django" and (proj / "site_project" / "settings.py").exists()
    )

    warnings: list[str] = []
    errors: list[str] = []
    if backend_detecte == "aucun":
        errors.append("Aucun projet SiteGenAI valide détecté (manage.py, app.py ou index.html + style.css).")
    if not css_statique_ok:
        errors.append("Feuille de styles statique introuvable.")
    if not manifest_ok:
        warnings.append("Manifeste .sitegenai-manifest.json absent.")
    if backend_detecte in ("django", "flask") and not bundle_ok:
        errors.append("site_bundle.json manquant ou invalide.")
    if backend_detecte == "django" and not has_django:
        warnings.append("Django n'est pas installé dans l'environnement Python actif.")
    if backend_detecte in ("django", "flask"):
        if not os.environ.get("DATABASE_URL", "").strip():
            warnings.append("DATABASE_URL non configuré (SQLite local utilisé).")
        if backend_detecte == "django" and not os.environ.get("DJANGO_SECRET_KEY", "").strip():
            warnings.append("DJANGO_SECRET_KEY non configuré dans l'environnement.")

    strict_mode = bool(getattr(args, "strict", False))
    ok = len(errors) == 0 and (not strict_mode or len(warnings) == 0)

    report = {
        "ok": ok,
        "python": sys.version.split()[0],
        "dossier": str(proj),
        "backend_detecte": backend_detecte,
        "dependances": {
            "django": has_django,
            "whitenoise": importlib.util.find_spec("whitenoise") is not None,
            "dj_database_url": importlib.util.find_spec("dj_database_url") is not None,
            "flask_optionnel": has_flask,
        },
        "fichiers": {
            "site_bundle_valide": bundle_ok,
            "css_statique": css_statique_ok,
            "manifest": manifest_ok,
            "middleware_django": middleware_ok,
        },
        "environnement": {
            "database_url_configure": bool(os.environ.get("DATABASE_URL", "").strip()),
            "django_secret_configure": bool(os.environ.get("DJANGO_SECRET_KEY", "").strip()),
            "session_secret_configure": bool(os.environ.get("SESSION_SECRET", "").strip()),
            "setup_token_configure": bool(os.environ.get("SITEGENAI_SETUP_TOKEN", "").strip()),
            "gemini_api_key_configure": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
        },
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if errors or (strict_mode and warnings):
        return 1
    return 0


def _cmd_seo_audit(args: argparse.Namespace) -> int:
    try:
        bundle = parse_file(args.fichier, fmt=args.format)
    except SiteGenError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    audit = analyser_seo_aeo(bundle)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    try:
        bundle = parse_file(args.fichier, fmt="auto")
    except SiteGenError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    if args.to == "json":
        out = export_json(bundle)
    elif args.to == "texte":
        out = export_texte(bundle)
    else:
        out = export_kivy(bundle)
    if args.output:
        Path(args.output).write_text(out, encoding="utf-8")
        print(f"Exporté vers : {args.output}")
    else:
        print(out)
    return 0


def _cmd_i18n_extract(args: argparse.Namespace) -> int:
    try:
        bundle = parse_file(args.fichier, fmt="auto")
    except SiteGenError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    csv_out = extraire_csv_depuis_bundle(bundle, colonnes=args.langs)
    if args.output:
        Path(args.output).write_text(csv_out, encoding="utf-8")
        print(f"CSV multilingue généré : {args.output}")
    else:
        print(csv_out)
    return 0


def _cmd_deploy(args: argparse.Namespace) -> int:
    try:
        dep = deployer_vercel(
            args.dossier,
            prod=not args.preview,
            project_name=args.name,
            token=args.token,
            allow_ephemeral=args.allow_ephemeral,
        )
        print(json.dumps(dep, ensure_ascii=False, indent=2))
        return 0
    except SiteGenError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2), file=sys.stderr)
        return 1


def _cmd_dev(args: argparse.Namespace) -> int:
    proj = Path(args.dossier).resolve()
    manage_file = proj / "manage.py"
    app_file = proj / "app.py"
    static_index = proj / "index.html"
    host = str(args.host or "127.0.0.1")
    env = os.environ.copy()
    env["PORT"] = str(args.port)
    env["HOST"] = host
    if manage_file.exists():
        if importlib.util.find_spec("django") is not None:
            subprocess.run([sys.executable, str(manage_file), "migrate", "--noinput"], cwd=str(proj), env=env, check=False)
            return subprocess.call([sys.executable, str(manage_file), "runserver", f"{host}:{args.port}"], cwd=str(proj), env=env)
        return serve_preview(proj, host=host, port=args.port)
    if app_file.exists():
        if importlib.util.find_spec("flask") is not None:
            return subprocess.call([sys.executable, str(app_file)], cwd=str(proj), env=env)
        return serve_preview(proj, host=host, port=args.port)
    if static_index.exists():
        return serve_preview(proj, host=host, port=args.port)
    print(f"Erreur: ni 'manage.py' (Django), ni 'app.py' (Flask), ni 'index.html' (statique) trouvé dans '{proj}'.", file=sys.stderr)
    return 1


def _cmd_docs(args: argparse.Namespace) -> int:
    sujet = getattr(args, "sujet", "kivy") or "kivy"
    if sujet != "kivy":
        print(f"Erreur: sujet de documentation inconnu '{sujet}'. Utilisez 'sitegenai docs kivy'.", file=sys.stderr)
        return 1

    if getattr(args, "out", None):
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(generer_docs_kivy_html(api_enabled=False), encoding="utf-8")
        print(f"Tutoriel interactif Kivy v7 généré : {out_path}")

    if not getattr(args, "no_serve", False):
        return serve_docs_kivy(
            host=str(getattr(args, "host", "127.0.0.1") or "127.0.0.1"),
            port=int(getattr(args, "port", 8090)),
            open_browser=not bool(getattr(args, "no_open", False)),
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sitegenai",
        description="SiteGenAI — Générateur CLI Kivy v7 -> Django (prioritaire) / Statique / Flask + CSS 3D + Vanilla JS",
    )
    parser.add_argument("--version", action="version", version=f"SiteGenAI {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Crée un fichier .kivy prêt à personnaliser (ou un kit v7)")
    p_init.add_argument("fichier", nargs="?", default="mon_site.kivy", help="Chemin du fichier à créer")
    p_init.add_argument("--kit", default=None, choices=["boulangerie", "peinture", "boutique", "v7"], help="Kit de démarrage Kivy v7")
    p_init.add_argument("--force", action="store_true", help="Écrase le fichier s'il existe")
    p_init.set_defaults(func=_cmd_init)

    p_val = sub.add_parser("validate", help="Valide la syntaxe Kivy, les 7 états, l'accessibilité et les formules")
    p_val.add_argument("fichier", help="Fichier source (.kivy, .txt ou .json)")
    p_val.add_argument("--format", default="auto", choices=["auto", "kivy", "kivy_v7", "texte", "json"])
    p_val.add_argument("--csv", default=None, help="Fichier CSV multilingue optionnel (ID, Anglais, Français, ...)")
    p_val.add_argument("--fix", action="store_true", help="Applique automatiquement la correction proposée sur le fichier .kivy")
    p_val.add_argument("--smart-mobile", action="store_true", help="Génère automatiquement la config mobile 3D si omise")
    p_val.set_defaults(func=_cmd_validate)

    p_ap = sub.add_parser("apercu", help="Génère un aperçu HTML instantané pour un seul élément nommé")
    p_ap.add_argument("fichier", help="Fichier .kivy v7")
    p_ap.add_argument("--element", required=True, help="Nom de l'élément (ex: Accueil_hero_titre)")
    p_ap.add_argument("-o", "--out", default=None, help="Fichier HTML de sortie optionnel")
    p_ap.add_argument("--serve", action="store_true", help="Lance un serveur HTTP local pour l'aperçu")
    p_ap.add_argument("--host", default="127.0.0.1")
    p_ap.add_argument("--port", type=int, default=8080)
    p_ap.set_defaults(func=_cmd_apercu)

    p_gen = sub.add_parser("generate", help="Génère le site Django (par défaut), Statique ou Flask + CSS 3D + Vanilla JS")
    p_gen.add_argument("fichier", help="Fichier source (.kivy, .txt ou .json)")
    p_gen.add_argument("-o", "--output", default="./site_genere", help="Dossier de sortie du projet généré")
    p_gen.add_argument("--backend", default="django", choices=["django", "statique", "flask"], help="Backend cible (défaut: django)")
    p_gen.add_argument("--mode", default="dev", choices=["dev", "prod"], help="Mode dev (strict photos) ou prod (secours & mot de passe fort)")
    p_gen.add_argument("--format", default="auto", choices=["auto", "kivy", "kivy_v7", "texte", "json"])
    p_gen.add_argument("--csv", default=None, help="Fichier CSV de traductions (ID, Anglais, Français, Espagnol, ..., Portugais)")
    p_gen.add_argument("--smart-mobile", action="store_true", help="Génère automatiquement la config mobile 3D si omise")
    p_gen.add_argument("--force", action="store_true", help="Écrase les fichiers modifiés manuellement")
    p_gen.add_argument("--dry-run", action="store_true", help="Prévisualise les fichiers planifiés et les conflits sans écrire")
    p_gen.add_argument("--diff", action="store_true", help="Affiche le diff détaillé (ajoutés, modifiés, conflits) sans écrire")
    p_gen.add_argument("--zip", action="store_true", help="Génère aussi une archive .zip prête à partager")
    p_gen.add_argument("--deploy", action="store_true", help="Déploie automatiquement sur Vercel après génération")
    p_gen.add_argument("--preview", action="store_true", help="Déploie en preview Vercel (au lieu de production)")
    p_gen.add_argument("--allow-ephemeral", action="store_true", help="Autorise un déploiement sans DATABASE_URL (démo uniquement)")
    p_gen.add_argument("--name", default=None, help="Nom du projet Vercel")
    p_gen.set_defaults(func=_cmd_generate)

    p_adm = sub.add_parser("create-admin", help="Crée ou met à jour un administrateur (Django ou Flask) avec mot de passe robuste (12+ car.)")
    p_adm.add_argument("dossier", nargs="?", default="./site_genere", help="Dossier du projet généré")
    p_adm.add_argument("--email", required=True, help="Email de l'administrateur")
    p_adm.add_argument("--password", required=True, help="Mot de passe robuste (minimum 12 caractères)")
    p_adm.add_argument("--nom", default="Administrateur", help="Nom complet")
    p_adm.add_argument("--role", default="super_admin", choices=["super_admin", "admin", "editeur"], help="Rôle administrateur")
    p_adm.set_defaults(func=_cmd_create_admin)

    p_doc = sub.add_parser("doctor", help="Vérifie les dépendances Django/Python, la configuration et l'état du projet généré")
    p_doc.add_argument("dossier", nargs="?", default=".", help="Dossier du projet à diagnostiquer")
    p_doc.add_argument("--strict", action="store_true", help="Retourne le code 1 si des avertissements de production sont présents")
    p_doc.set_defaults(func=_cmd_doctor)

    p_seo = sub.add_parser("seo-audit", help="Exécute l'audit complet SEO & AEO du site")
    p_seo.add_argument("fichier", help="Fichier source (.kivy, .txt ou .json)")
    p_seo.add_argument("--format", default="auto", choices=["auto", "kivy", "kivy_v7", "texte", "json"])
    p_seo.set_defaults(func=_cmd_seo_audit)

    p_exp = sub.add_parser("export", help="Convertit un site entre Kivy, Texte et JSON")
    p_exp.add_argument("fichier", help="Fichier source")
    p_exp.add_argument("--to", default="json", choices=["kivy", "texte", "json"])
    p_exp.add_argument("-o", "--output", default=None, help="Fichier de sortie")
    p_exp.set_defaults(func=_cmd_export)

    p_i18n = sub.add_parser("i18n-extract", help="Extrait tous les textes du site vers un CSV (ID, Anglais, Français, Espagnol, Portugais)")
    p_i18n.add_argument("fichier", help="Fichier source (.kivy, .txt ou .json)")
    p_i18n.add_argument("-o", "--output", default=None, help="Chemin du CSV à générer (sinon stdout)")
    p_i18n.add_argument("--langs", nargs="+", default=["Anglais", "Français", "Espagnol", "Portugais"], help="Colonnes de langues à inclure")
    p_i18n.set_defaults(func=_cmd_i18n_extract)

    p_dep = sub.add_parser("deploy", help="Déploie un projet généré sur Vercel")
    p_dep.add_argument("dossier", nargs="?", default="./site_genere", help="Dossier du projet généré")
    p_dep.add_argument("--preview", action="store_true", help="Déploiement preview au lieu de production")
    p_dep.add_argument("--allow-ephemeral", action="store_true", help="Autorise un déploiement sans DATABASE_URL (démo uniquement)")
    p_dep.add_argument("--name", default=None, help="Nom du projet Vercel")
    p_dep.add_argument("--token", default=None, help="Jeton Vercel (ou VERCEL_TOKEN)")
    p_dep.set_defaults(func=_cmd_deploy)

    p_dev = sub.add_parser("dev", help="Lance le serveur Django/Flask/Statique local pour prévisualiser le site")
    p_dev.add_argument("dossier", nargs="?", default="./site_genere", help="Dossier du projet généré")
    p_dev.add_argument("--host", default="127.0.0.1", help="Adresse d'écoute locale (défaut: 127.0.0.1)")
    p_dev.add_argument("--port", type=int, default=8000, help="Port local (défaut: 8000)")
    p_dev.set_defaults(func=_cmd_dev)

    p_docs = sub.add_parser("docs", help="Affiche la page Web interactive complète du langage Kivy v7")
    p_docs.add_argument("sujet", nargs="?", default="kivy", choices=["kivy"], help="Sujet de documentation (défaut: kivy)")
    p_docs.add_argument("-o", "--out", default=None, help="Exporte la page HTML autonome vers un fichier")
    p_docs.add_argument("--host", default="127.0.0.1", help="Adresse d'écoute locale (défaut: 127.0.0.1)")
    p_docs.add_argument("--port", type=int, default=8090, help="Port HTTP local (défaut: 8090)")
    p_docs.add_argument("--no-open", action="store_true", help="N'ouvre pas automatiquement le navigateur Web")
    p_docs.add_argument("--no-serve", action="store_true", help="Génère uniquement le fichier HTML sans lancer le serveur")
    p_docs.set_defaults(func=_cmd_docs)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
