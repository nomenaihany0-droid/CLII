import type { PresetInfo } from '../types/cli';

export const PRESETS: PresetInfo[] = [
  {
    id: 'saas',
    label: 'SaaS B2B Complet',
    formatLabel: 'Kivy Standard',
    sourceFile: 'SiteGenAI/examples/saas_complet.kivy',
    hasAdminBlock: false,
    pages: [
      'Accueil',
      'Fonctionnalités',
      'Tarifs',
      'À propos & Contact',
      'Mentions légales',
      'Confidentialité (RGPD)',
      'CGU / CGV',
    ],
    blocks: [
      'Hero',
      'Partenaires',
      'Statistiques',
      'Cartes',
      'Témoignages',
      'Comparatif',
      'Tarifs (Mensuel/Annuel)',
      'Devis',
      'Équipe',
      'Contact',
    ],
    snippet: `Site: NovaPulse Cloud
  domaine: https://novapulse-cloud.fr
  siret: "894 512 309 00024"

Tarifs:
  label_mensuel: Mensuel
  label_annuel: Annuel
  remise_annuelle: "-20 %"
  Plan Croissance:
    prix_mensuel: "169"
    prix_annuel: "135"
    recommande: true`,
  },
  {
    id: 'v7_complet',
    label: 'Vitrine & Catalogue Kivy v7',
    formatLabel: 'Kivy v7',
    sourceFile: 'SiteGenAI/examples/site_v7_complet.kivy',
    hasAdminBlock: true,
    previewElement: 'Accueil_hero_titre',
    pages: ['Accueil', 'Catalogue', 'Contact'],
    blocks: [
      'Theme Clair/Sombre',
      'BaseDeDonnees ORM',
      'Admin + Chatbot',
      '7 états & 5 tailles',
      'AccessibilityMenu',
      'Langues FR/EN/MG',
    ],
    snippet: `Theme Clair:
  couleur_principale: bleu
  fond: blanc
  forme: carre_arrondie

BaseDeDonnees:
  Table Produit:
    francais: texte
    anglais: texte etat: auto
    prix: texte

Page Accueil standard:
  Titre Accueil_hero_titre "Boulangerie Artisanale"`,
  },
  {
    id: 'boulangerie',
    label: 'Commerce Local + CSV i18n',
    formatLabel: 'Kivy + CSV',
    sourceFile: 'SiteGenAI/examples/boulangerie.kivy',
    csvFile: 'SiteGenAI/examples/traductions.csv',
    hasAdminBlock: false,
    pages: ['Accueil', 'Mentions légales', 'Confidentialité (RGPD)', 'CGU / CGV'],
    blocks: ['Hero', 'Produits (formules Decimal)', 'Devis', 'Avis', 'FAQ', 'Contact'],
    snippet: `Site: Boulangerie Artisanale Dorée
  symbole_devise: €

Variables:
  Variable prix_pain_campagne:
    valeur: 5.20
  Variable frais_livraison:
    valeur: 12.00

Devis:
  titre: Devis traiteur instantané
  formule: "{personnes} * 3.50 + {frais_livraison}"`,
  },
  {
    id: 'agence',
    label: 'Agence Digitale (.txt)',
    formatLabel: 'Texte INI',
    sourceFile: 'SiteGenAI/examples/agence_digitale.txt',
    hasAdminBlock: false,
    pages: ['Accueil', 'Contact', 'Mentions légales', 'Confidentialité (RGPD)', 'CGU / CGV'],
    blocks: ['Hero', 'Texte', 'Produits', 'Contact'],
    snippet: `[Site]
nom = Studio Horizon Digital
email = contact@studio-horizon.fr

[Page Accueil]
bloc.Hero = "Votre visibilité Google et IA, pilotée avec précision"
bloc.Produits = Audit SEO & AEO complet | Refonte Performance & Conversion`,
  },
];

export const ARCHITECTURES = [
  {
    index: '01.',
    title: 'Front-Office Multipage Animé',
    summary:
      'Pages Accueil, Fonctionnalités, Tarifs (sélecteur Mensuel/Annuel), À propos & Contact et Pages Légales RGPD automatiques avec animations 2D/3D et CSS statique autonome.',
  },
  {
    index: '02.',
    title: 'Authentification Admin & 2FA TOTP',
    summary:
      'Connexion éditoriale avec hachage scrypt, protection anti force brute (verrouillage 429), jetons HMAC-SHA256 révocables et double authentification RFC 6238 anti-rejeu.',
  },
  {
    index: '03.',
    title: 'Agent IA Cloisonné & Supervision',
    summary:
      'Séparation stricte entre l’assistant visiteur et le copilote propriétaire relié aux statistiques réelles, avec filtrage des données personnelles et quotas configurables.',
  },
  {
    index: '04.',
    title: 'Génération Atomique, CRM & Audit SEO',
    summary:
      'Détection des conflits via manifeste SHA-256, mode diff avant écrasement, export CSV des leads, sauvegardes restaurables et diagnostic `doctor` exploitable en CI.',
  },
] as const;

export const BACKEND_DESCRIPTIONS: Record<'django' | 'flask' | 'statique', string> = {
  django: 'Backend prioritaire : ORM, migrations SQL, /admin natif, PostgreSQL via DATABASE_URL et WhiteNoise.',
  flask: 'Backend léger optionnel : serveur SQLite/Flask autonome avec API dashboard et déploiement Vercel.',
  statique: 'Sortie HTML/CSS/JS pure multi-langue (fr/, en/) sans serveur, compatible hébergement statique.',
};
