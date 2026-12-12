/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useMemo, useState } from 'react';
import {
  Bot,
  Check,
  Copy,
  Database,
  FileCode2,
  Layers,
  Lock,
  ShieldCheck,
  Terminal,
} from 'lucide-react';

type Backend = 'flask' | 'django';

interface PresetInfo {
  id: string;
  label: string;
  sourceFile: string;
  csvFile?: string;
  pages: string[];
  blocks: string[];
  snippet: string;
}

const PRESETS: PresetInfo[] = [
  {
    id: 'saas',
    label: 'SaaS B2B Complet',
    sourceFile: 'SiteGenAI/examples/saas_complet.kivy',
    pages: ['Accueil', 'Fonctionnalités', 'Tarifs', 'À propos & Contact', 'Mentions légales', 'Confidentialité (RGPD)', 'CGU / CGV'],
    blocks: ['Hero', 'Partenaires', 'Statistiques', 'Cartes', 'Temoignages', 'Comparatif', 'Tarifs (Mensuel/Annuel)', 'Devis', 'Equipe', 'Contact'],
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
    id: 'boulangerie',
    label: 'Commerce Local + CSV i18n',
    sourceFile: 'SiteGenAI/examples/boulangerie.kivy',
    csvFile: 'SiteGenAI/examples/traductions.csv',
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
    sourceFile: 'SiteGenAI/examples/agence_digitale.txt',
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

const ARCHITECTURES = [
  {
    icon: Layers,
    title: 'Front-Office Multipage Animé',
    summary:
      'Pages Accueil, Fonctionnalités, Tarifs (sélecteur Mensuel/Annuel), À propos & Contact et Pages Légales RGPD automatiques avec animations 2D/3D et mode clair/sombre.',
  },
  {
    icon: Lock,
    title: 'Auth Admin & Double Facteur 2FA',
    summary:
      'Écran de connexion éditorial avec hachage scrypt, protection anti force brute (8 essais / 15 min), récupération par code jetable et TOTP RFC 6238.',
  },
  {
    icon: Bot,
    title: 'Agent IA Supervision & Alertes',
    summary:
      'Chat propriétaire connecté aux statistiques SQL réelles (visiteurs, clics CTA, leads), alertes proactives et rapports quotidiens/hebdomadaires automatisés.',
  },
  {
    icon: Database,
    title: 'CRM Leads, Export CSV & Backups',
    summary:
      'Boîte de réception unifiée avec statuts (nouveau, contacté, converti), notes internes, export CSV complet et sauvegardes JSON restaurables en un clic.',
  },
];

export default function App() {
  const [selectedPresetId, setSelectedPresetId] = useState<string>('saas');
  const [backend, setBackend] = useState<Backend>('flask');
  const [withZip, setWithZip] = useState<boolean>(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const preset = useMemo(
    () => PRESETS.find((p) => p.id === selectedPresetId) ?? PRESETS[0],
    [selectedPresetId],
  );

  const cliCommand = useMemo(() => {
    const csvPart = preset.csvFile ? ` --csv ${preset.csvFile}` : '';
    const zipPart = withZip ? ' --zip' : '';
    return `PYTHONPATH=SiteGenAI python3 -m sitegenai.cli generate ${preset.sourceFile} -o ./site_genere --backend ${backend}${csvPart}${zipPart}`;
  }, [preset, backend, withZip]);

  const devCommand = `PYTHONPATH=SiteGenAI python3 -m sitegenai.cli dev ./site_genere --port 5000`;
  const testCommand = `PYTHONPATH=SiteGenAI python3 -m unittest discover -s SiteGenAI/tests -v`;

  const copyText = (key: string, text: string) => {
    navigator.clipboard?.writeText(text).catch(() => {});
    setCopiedKey(key);
    window.setTimeout(() => setCopiedKey(null), 1600);
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      {/* Barre de navigation 3 zones */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 py-3.5 flex items-center justify-between gap-6">
          <div className="flex items-center gap-2.5 shrink-0">
            <div className="h-8 w-8 rounded-lg bg-blue-700 text-white flex items-center justify-center">
              <FileCode2 className="h-4 w-4" />
            </div>
            <span className="font-display text-base font-bold tracking-tight whitespace-nowrap">
              SiteGenAI CLI
            </span>
          </div>

          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
            <a href="#architecture" className="hover:text-slate-900 transition-colors whitespace-nowrap">
              Architecture
            </a>
            <a href="#generateur" className="hover:text-slate-900 transition-colors whitespace-nowrap">
              Constructeur CLI
            </a>
            <a href="#securite" className="hover:text-slate-900 transition-colors whitespace-nowrap">
              Sécurité & Conformité
            </a>
          </nav>

          <button
            type="button"
            onClick={() => copyText('header', cliCommand)}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 transition-colors whitespace-nowrap shrink-0 cursor-pointer"
          >
            {copiedKey === 'header' ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
            <span>{copiedKey === 'header' ? 'Commande copiée' : 'Copier commande CLI'}</span>
          </button>
        </div>
      </header>

      <main className="flex-1 mx-auto max-w-6xl w-full px-4 sm:px-6 py-10 sm:py-14 space-y-16">
        {/* Hero */}
        <section className="rounded-2xl border border-slate-200 bg-white p-8 sm:p-12 shadow-sm grid gap-10 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7 space-y-5">
            <p className="font-mono text-xs font-semibold uppercase tracking-widest text-blue-700">
              Générateur Web Python · Django &amp; Flask
            </p>
            <h1 className="font-display text-3xl sm:text-5xl font-bold tracking-tight leading-[1.08] text-slate-900">
              Générez des sites multipages animés avec back-office 2FA et agent IA.
            </h1>
            <p className="text-base text-slate-600 leading-relaxed max-w-2xl">
              À partir d&apos;un fichier structuré <code className="text-xs bg-slate-100 px-1.5 py-0.5 rounded">.kivy</code>,{' '}
              <code className="text-xs bg-slate-100 px-1.5 py-0.5 rounded">.txt</code> ou{' '}
              <code className="text-xs bg-slate-100 px-1.5 py-0.5 rounded">.json</code>, SiteGenAI compile un projet complet
              prêt pour Vercel incluant pages légales RGPD, simulateur de tarifs, CRM CSV et supervision IA temps réel.
            </p>
            <div className="pt-2 flex flex-wrap gap-3">
              <a
                href="#generateur"
                className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-5 py-3 text-sm font-semibold text-white hover:bg-blue-800 transition-colors"
              >
                <Terminal className="h-4 w-4" />
                <span>Configurer une génération</span>
              </a>
              <a
                href="#architecture"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-800 hover:bg-slate-50 transition-colors"
              >
                <span>Explorer l&apos;architecture</span>
              </a>
            </div>
          </div>

          <div className="lg:col-span-5 rounded-xl border border-slate-200 bg-slate-900 text-slate-100 p-6 space-y-4">
            <div className="flex items-center justify-between text-xs font-mono text-slate-400">
              <span>Dossier moteur CLI</span>
              <span>/SiteGenAI</span>
            </div>
            <div className="space-y-2.5 font-mono text-xs">
              <div className="rounded-lg bg-slate-800/80 px-3 py-2.5 text-blue-300">
                sitegenai init mon_site.kivy
              </div>
              <div className="rounded-lg bg-slate-800/80 px-3 py-2.5 text-emerald-300">
                sitegenai generate mon_site.kivy -o ./client --backend {backend}
              </div>
              <div className="rounded-lg bg-slate-800/80 px-3 py-2.5 text-slate-200">
                sitegenai dev ./client --port 5000
              </div>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed pt-1">
              Inclut un serveur de prévisualisation autonome permettant de tester l&apos;ensemble du front-office,
              de l&apos;authentification 2FA et du dashboard sans dépendances tierces.
            </p>
          </div>
        </section>

        {/* Architecture */}
        <section id="architecture" className="space-y-6">
          <div className="space-y-1.5">
            <p className="font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
              Cahier des charges complet
            </p>
            <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
              Chaque site généré inclut ces quatre couches natives
            </h2>
          </div>

          <div className="grid gap-6 sm:grid-cols-2">
            {ARCHITECTURES.map((item) => {
              const Icon = item.icon;
              return (
                <article
                  key={item.title}
                  className="rounded-xl border border-slate-200 bg-white p-6 space-y-3 shadow-xs"
                >
                  <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-700 border border-blue-100">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="font-display text-lg font-bold tracking-tight">{item.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed">{item.summary}</p>
                </article>
              );
            })}
          </div>
        </section>

        {/* Constructeur de commande CLI */}
        <section id="generateur" className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-10 space-y-8 shadow-sm">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div className="space-y-1.5">
              <p className="font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
                Constructeur interactif
              </p>
              <h2 className="font-display text-2xl font-bold tracking-tight">
                Tester &amp; générer un projet client via CLI
              </h2>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {(['flask', 'django'] as const).map((b) => (
                <button
                  key={b}
                  type="button"
                  onClick={() => setBackend(b)}
                  className={`rounded-lg px-4 py-2 text-xs font-semibold uppercase tracking-wider transition-colors cursor-pointer ${
                    backend === b
                      ? 'bg-blue-700 text-white'
                      : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  {b}
                </button>
              ))}
              <label className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={withZip}
                  onChange={(e) => setWithZip(e.target.checked)}
                  className="accent-blue-700"
                />
                <span>Archive .zip</span>
              </label>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-5 space-y-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Modèle source
              </p>
              <div className="space-y-2">
                {PRESETS.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setSelectedPresetId(item.id)}
                    className={`w-full text-left rounded-xl border p-4 transition-colors cursor-pointer ${
                      item.id === preset.id
                        ? 'border-blue-600 bg-blue-50/50'
                        : 'border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    <p className="font-display text-sm font-bold text-slate-900">{item.label}</p>
                    <p className="font-mono text-[11px] text-slate-500 mt-0.5 truncate">{item.sourceFile}</p>
                  </button>
                ))}
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2.5 text-xs">
                <p className="font-semibold text-slate-800">Pages générées automatiquement :</p>
                <p className="text-slate-600 leading-relaxed">{preset.pages.join(' · ')}</p>
                <p className="font-semibold text-slate-800 pt-1">Blocs disponibles :</p>
                <p className="text-slate-600 leading-relaxed">{preset.blocks.join(' · ')}</p>
              </div>
            </div>

            <div className="lg:col-span-7 space-y-4">
              <div className="rounded-xl border border-slate-200 bg-slate-900 text-slate-100 p-5 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
                    1. Génération du projet ({backend.toUpperCase()})
                  </span>
                  <button
                    type="button"
                    onClick={() => copyText('gen', cliCommand)}
                    className="inline-flex items-center gap-1.5 text-xs text-blue-300 hover:text-white cursor-pointer"
                  >
                    {copiedKey === 'gen' ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                    <span>{copiedKey === 'gen' ? 'Copié' : 'Copier'}</span>
                  </button>
                </div>
                <pre className="font-mono text-xs text-emerald-300 whitespace-pre-wrap break-all">
                  {cliCommand}
                </pre>

                <div className="pt-3 border-t border-slate-800 flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
                    2. Aperçu local (Front-office + /dashboard)
                  </span>
                  <button
                    type="button"
                    onClick={() => copyText('dev', devCommand)}
                    className="inline-flex items-center gap-1.5 text-xs text-blue-300 hover:text-white cursor-pointer"
                  >
                    {copiedKey === 'dev' ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                    <span>{copiedKey === 'dev' ? 'Copié' : 'Copier'}</span>
                  </button>
                </div>
                <pre className="font-mono text-xs text-slate-200 whitespace-pre-wrap break-all">
                  {devCommand}
                </pre>

                <div className="pt-3 border-t border-slate-800 flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
                    3. Suite de tests CLI &amp; Sécurité
                  </span>
                  <button
                    type="button"
                    onClick={() => copyText('test', testCommand)}
                    className="inline-flex items-center gap-1.5 text-xs text-blue-300 hover:text-white cursor-pointer"
                  >
                    {copiedKey === 'test' ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                    <span>{copiedKey === 'test' ? 'Copié' : 'Copier'}</span>
                  </button>
                </div>
                <pre className="font-mono text-xs text-slate-300 whitespace-pre-wrap break-all">
                  {testCommand}
                </pre>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-5 space-y-2">
                <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  Extrait syntaxe source
                </p>
                <pre className="font-mono text-xs text-slate-800 overflow-x-auto leading-relaxed">
                  {preset.snippet}
                </pre>
              </div>
            </div>
          </div>
        </section>

        {/* Sécurité & Infrastructure */}
        <section id="securite" className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 flex flex-wrap items-center justify-between gap-6">
          <div className="flex items-start gap-4 max-w-3xl">
            <div className="h-10 w-10 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 flex items-center justify-center shrink-0">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div className="space-y-1">
              <h2 className="font-display text-lg font-bold tracking-tight">
                Sécurité applicative &amp; conformité RGPD intégrées
              </h2>
              <p className="text-sm text-slate-600 leading-relaxed">
                Requêtes SQL paramétrées, échappement strict anti-XSS, protection anti-spam par champ piège,
                mots de passe hachés en scrypt, jetons de session signés HMAC-SHA256 avec révocation et
                double authentification TOTP RFC 6238.
              </p>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white py-6 px-4 sm:px-6 text-xs text-slate-500">
        <div className="mx-auto max-w-6xl flex flex-wrap items-center justify-between gap-4">
          <span>SiteGenAI CLI — Moteur Python Django / Flask</span>
          <span className="font-mono">37 tests automatisés validés</span>
        </div>
      </footer>
    </div>
  );
}
