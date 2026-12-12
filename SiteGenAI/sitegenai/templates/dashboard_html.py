"""Template HTML/Tailwind CSS du Dashboard Propriétaire SaaS (Auth 2FA, Supervision IA, Éditeur Notion, CRM Leads & Paramètres)."""

DASHBOARD_HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{{ site.nom }} — Espace d'Administration</title>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  <link rel="manifest" href="/manifest.webmanifest" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/static/css/sitegenai.css" />
  <style>
    *, *::before, *::after { box-sizing: border-box; }
    body { margin: 0; font-family: "DM Sans", system-ui, sans-serif; background: #F8FAFC; color: #0F172A; }
    .hidden { display: none !important; }
    .font-display { font-family: "Plus Jakarta Sans", system-ui, sans-serif; }
    .font-mono { font-family: "JetBrains Mono", monospace; }
    .tabular-nums { font-variant-numeric: tabular-nums; }
    .sg-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 0.75rem; }
    .sg-auth-grid { background-image: radial-gradient(#CBD5E1 1px, transparent 1px); background-size: 22px 22px; }
    .sg-nav-btn { cursor: pointer; transition: background-color 150ms ease, color 150ms ease; }
    .sg-tab { animation: fadeInTab 180ms ease both; }
    .sg-ai-chip { cursor: pointer; transition: background-color 150ms ease, border-color 150ms ease; }
    @keyframes fadeInTab { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
  </style>
</head>
<body class="min-h-screen bg-slate-50 text-slate-900 font-sans antialiased">

  <!-- Bandeau Hors-Ligne -->
  <div id="sg-offline-banner" class="hidden bg-amber-50 border-b border-amber-200 px-4 py-2 text-xs text-amber-900 text-center">
    Mode hors-ligne actif : vos modifications sont mises en file d'attente et seront synchronisées automatiquement dès le retour du réseau.
  </div>

  <!-- Écran Connexion / Initialisation / Récupération / 2FA Administrateur -->
  <div id="sg-auth-screen" class="sg-auth-grid min-h-screen flex items-center justify-center p-4 sm:p-8">
    <div class="w-full max-w-4xl grid lg:grid-cols-12 rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-xl">
      <!-- Panneau Éditorial & Sécurité (Gauche) -->
      <div class="lg:col-span-5 bg-slate-900 text-slate-100 p-8 sm:p-10 flex flex-col justify-between gap-8 relative overflow-hidden">
        <div class="space-y-6 relative z-10">
          <div class="inline-flex items-center gap-2.5">
            <svg width="28" height="28" viewBox="0 0 28 28" fill="none" aria-hidden="true">
              <rect x="2" y="2" width="24" height="24" rx="6" fill="#2563EB" />
              <path d="M14 7.5L19.5 10V14.2C19.5 17.5 17.1 20.4 14 21.3C10.9 20.4 8.5 17.5 8.5 14.2V10L14 7.5Z" stroke="white" stroke-width="1.6" stroke-linejoin="round" />
              <path d="M11.8 14.2L13.3 15.7L16.5 12.5" stroke="white" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="font-display text-sm font-bold tracking-tight text-white">{{ site.nom }}</span>
          </div>
          <div class="space-y-3">
            <p class="font-mono text-[11px] uppercase tracking-widest text-blue-300">Back-Office Sécurisé</p>
            <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight text-white leading-tight">
              Pilotez votre site, vos leads et votre agent IA.
            </h2>
            <p class="text-sm text-slate-300 leading-relaxed">
              Éditez chaque page sans code, suivez les conversions en temps réel et exploitez les analyses automatisées.
            </p>
          </div>
        </div>

        <ul class="space-y-3 text-xs text-slate-300 relative z-10 border-t border-slate-800 pt-6">
          <li class="flex items-start gap-2.5">
            <span class="text-blue-400 font-bold">✓</span>
            <span>Chiffrement scrypt des identifiants et protection anti force brute</span>
          </li>
          <li class="flex items-start gap-2.5">
            <span class="text-blue-400 font-bold">✓</span>
            <span>Double authentification TOTP (Google Authenticator / Authy)</span>
          </li>
          <li class="flex items-start gap-2.5">
            <span class="text-blue-400 font-bold">✓</span>
            <span>Agent IA de supervision, alertes proactives &amp; sauvegardes DB</span>
          </li>
        </ul>
      </div>

      <!-- Panneau Formulaire (Droite) -->
      <div class="lg:col-span-7 p-8 sm:p-10 flex flex-col justify-between gap-6">
        <!-- Flux Principal : Connexion / Bootstrap -->
        <div id="sg-login-panel" class="space-y-6">
          <div class="space-y-1.5">
            <p class="font-mono text-xs uppercase tracking-wider text-blue-700 font-semibold">Administration</p>
            <h1 id="sg-auth-title" class="font-display text-2xl font-bold tracking-tight text-slate-900">Connexion Administrateur</h1>
            <p id="sg-auth-desc" class="text-sm text-slate-600">Connectez-vous avec votre email administrateur et votre mot de passe pour accéder au tableau de bord.</p>
          </div>

          <form id="sg-auth-form" class="space-y-4">
            <div id="sg-auth-name-wrap" class="hidden space-y-1.5">
              <label for="sg-auth-name" class="block text-sm font-medium text-slate-700">Nom complet</label>
              <input id="sg-auth-name" type="text" placeholder="Camille Laurent"
                     class="w-full rounded-lg border border-slate-200 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600" />
            </div>

            <div class="space-y-1.5">
              <label for="sg-auth-email" class="block text-sm font-medium text-slate-700">Email administrateur</label>
              <input id="sg-auth-email" type="email" autocomplete="email" placeholder="admin@entreprise.fr"
                     class="w-full rounded-lg border border-slate-200 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600" />
            </div>

            <div class="space-y-1.5">
              <div class="flex items-center justify-between gap-2">
                <label id="sg-auth-label" for="sg-auth-passcode" class="block text-sm font-medium text-slate-700">Mot de passe</label>
                <button id="sg-forgot-link" type="button" class="text-xs font-medium text-blue-700 hover:underline">Mot de passe oublié ?</button>
              </div>
              <div class="relative">
                <input id="sg-auth-passcode" type="password" required minlength="12" autocomplete="current-password" placeholder="••••••••••••"
                       class="w-full rounded-lg border border-slate-200 px-3.5 py-2.5 pr-16 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600" />
                <button id="sg-toggle-pw" type="button" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-xs text-slate-500 hover:text-slate-900 px-1.5 py-0.5">
                  Afficher
                </button>
              </div>
            </div>

            <div id="sg-auth-setup-token-wrap" class="hidden space-y-1.5">
              <label for="sg-auth-setup-token" class="block text-sm font-medium text-slate-700">Jeton d'initialisation serveur</label>
              <input id="sg-auth-setup-token" type="password" autocomplete="off" placeholder="Valeur de SITEGENAI_SETUP_TOKEN"
                     class="w-full rounded-lg border border-slate-200 px-3.5 py-2.5 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-blue-600" />
              <p class="text-[11px] text-slate-500">Requis pour le premier compte web, ou utilisez <code class="font-mono bg-slate-100 px-1 rounded">sitegenai create-admin .</code> en CLI.</p>
            </div>

            <p id="sg-auth-error" class="hidden rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"></p>

            <button type="submit" id="sg-auth-submit" class="w-full rounded-lg bg-slate-900 px-4 py-3 text-sm font-semibold text-white hover:bg-blue-700 transition-colors">
              Se connecter à l'espace admin
            </button>
          </form>
        </div>

        <!-- Flux 2FA TOTP -->
        <div id="sg-2fa-challenge-panel" class="hidden space-y-6">
          <div class="space-y-1.5">
            <p class="font-mono text-xs uppercase tracking-wider text-blue-700 font-semibold">Vérification 2FA requise</p>
            <h2 class="font-display text-2xl font-bold tracking-tight text-slate-900">Code à usage unique (TOTP)</h2>
            <p class="text-sm text-slate-600">Saisissez le code à 6 chiffres généré par votre application d'authentification.</p>
          </div>
          <form id="sg-2fa-form" class="space-y-4">
            <div class="space-y-1.5">
              <label for="sg-auth-2fa-code" class="block text-sm font-medium text-slate-700">Code 2FA (6 chiffres)</label>
              <input id="sg-auth-2fa-code" type="text" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required placeholder="123456"
                     class="w-full rounded-lg border border-slate-200 px-4 py-3 text-center font-mono text-xl tracking-[0.35em] focus:outline-none focus:ring-2 focus:ring-blue-600" />
            </div>
            <p id="sg-2fa-error" class="hidden rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"></p>
            <button id="sg-2fa-verify-btn" type="submit" class="w-full rounded-lg bg-blue-700 px-4 py-3 text-sm font-semibold text-white hover:bg-blue-800">
              Vérifier et accéder
            </button>
            <button id="sg-2fa-back-btn" type="button" class="w-full text-xs text-slate-500 hover:text-slate-900">
              ← Retour à la connexion
            </button>
          </form>
        </div>

        <!-- Flux Récupération mot de passe -->
        <div id="sg-recover-panel" class="hidden space-y-5">
          <div class="space-y-1.5">
            <p class="font-mono text-xs uppercase tracking-wider text-blue-700 font-semibold">Récupération sécurisée</p>
            <h2 class="font-display text-2xl font-bold tracking-tight text-slate-900">Réinitialiser le mot de passe</h2>
            <p class="text-sm text-slate-600">Recevez un code de vérification temporaire pour définir un nouveau mot de passe administrateur.</p>
          </div>

          <div class="space-y-3">
            <div class="flex gap-2">
              <input id="sg-rec-email" type="email" placeholder="admin@entreprise.fr"
                     class="flex-1 rounded-lg border border-slate-200 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600" />
              <button id="sg-rec-request-btn" type="button" class="rounded-lg bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-slate-800 whitespace-nowrap">
                Envoyer code
              </button>
            </div>
            <p id="sg-rec-devhint" class="hidden rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 font-mono text-xs text-blue-900"></p>
          </div>

          <form id="sg-rec-reset-form" class="space-y-3 pt-2 border-t border-slate-100">
            <input id="sg-rec-code" type="text" required placeholder="Code à 6 chiffres"
                   class="w-full rounded-lg border border-slate-200 px-3.5 py-2.5 font-mono text-sm" />
            <input id="sg-rec-newpw" type="password" required minlength="12" placeholder="Nouveau mot de passe (12 car. min.)"
                   class="w-full rounded-lg border border-slate-200 px-3.5 py-2.5 text-sm" />
            <p id="sg-rec-feedback" class="hidden text-xs"></p>
            <button id="sg-rec-reset-btn" type="submit" class="w-full rounded-lg bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-800">
              Confirmer la réinitialisation
            </button>
            <button id="sg-rec-back-btn" type="button" class="w-full text-xs text-slate-500 hover:text-slate-900">
              ← Retour à la connexion
            </button>
          </form>
        </div>

        <div class="pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
          <a href="/" class="hover:text-slate-900 hover:underline">← Retour au site public</a>
          {% if backend == 'django' %}<a href="/admin/" class="hover:text-slate-900 hover:underline">Admin Django ORM</a>{% endif %}
        </div>
      </div>
    </div>
  </div>

  <!-- Application Dashboard SaaS -->
  <div id="sg-dash-app" class="hidden min-h-screen flex flex-col lg:flex-row">
    <!-- Sidebar (260px) -->
    <aside class="w-full lg:w-64 shrink-0 border-b lg:border-b-0 lg:border-r border-slate-200 bg-white flex flex-col justify-between">
      <div class="p-5 space-y-6">
        <div class="space-y-1">
          <a href="/" class="font-display text-base font-bold tracking-tight text-slate-900 block truncate">{{ site.nom }}</a>
          <p id="sg-admin-identity" class="text-xs text-slate-500 truncate">Espace Administrateur</p>
        </div>
        <nav id="sg-dash-nav" class="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-1 gap-1 text-sm">
          <button type="button" data-tab="overview" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium bg-slate-100 text-slate-900">Tableau de bord</button>
          <button type="button" data-tab="editeur" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Pages (Éditeur Notion)</button>
          <button type="button" data-tab="produits" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Produits &amp; Catalogue</button>
          <button type="button" data-tab="langues" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Langues &amp; CSV</button>
          <button type="button" data-tab="variables" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Tarifs &amp; Variables</button>
          <button type="button" data-tab="seo" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">SEO &amp; AEO</button>
          <button type="button" data-tab="analytics" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Analytics &amp; Réseaux</button>
          <button type="button" data-tab="assistant" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Agent IA Supervision</button>
          <button type="button" data-tab="connaissance" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Base de connaissance</button>
          <button type="button" data-tab="demandes" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Leads &amp; Messages</button>
          <button type="button" data-tab="parametres" class="sg-nav-btn text-left rounded-lg px-3 py-2 font-medium text-slate-600 hover:bg-slate-50">Paramètres &amp; Sécurité</button>
        </nav>
      </div>
      <div class="p-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
        <a href="/" target="_blank" class="hover:text-slate-900 hover:underline whitespace-nowrap">Voir le site</a>
        {% if backend == 'django' %}<a href="/admin/" target="_blank" class="hover:text-slate-900 hover:underline whitespace-nowrap">Admin Django</a>{% endif %}
        <button id="sg-logout-btn" type="button" class="hover:text-slate-900 whitespace-nowrap">Déconnexion</button>
      </div>
    </aside>

    <!-- Main Viewport -->
    <div class="flex-1 flex flex-col min-w-0">
      <header class="border-b border-slate-200 bg-white px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
        <div class="flex items-center gap-2 text-sm">
          <span class="text-slate-500">Administration</span>
          <span class="text-slate-300">/</span>
          <span id="sg-breadcrumb-tab" class="font-semibold text-slate-900">Tableau de bord</span>
        </div>
        <div class="flex flex-wrap items-center gap-2.5">
          <span id="sg-save-status" class="text-xs text-slate-500 font-mono tabular-nums">Enregistré</span>
          <button id="sg-undo-btn" type="button" class="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 whitespace-nowrap">Annuler</button>
          <button id="sg-redo-btn" type="button" class="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 whitespace-nowrap">Rétablir</button>
          <button id="sg-snapshot-btn" type="button" class="rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 whitespace-nowrap">Sauvegarder version</button>
        </div>
      </header>

      <main class="flex-1 p-6 max-w-6xl w-full mx-auto space-y-6">
        <!-- TAB 0: Tableau de Bord Analytique Temps Réel -->
        <section id="tab-overview" class="sg-tab space-y-6">
          <div class="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 class="font-display text-xl font-bold tracking-tight">Vue d'ensemble en temps réel</h2>
              <p class="text-xs text-slate-500">Visiteurs, taux de conversion, clics sur vos boutons d'action, alertes et bilan IA automatisé.</p>
            </div>
            <button id="sg-refresh-overview-btn" type="button" class="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold hover:bg-slate-50 whitespace-nowrap">Actualiser</button>
          </div>

          <!-- 4 KPI Cards -->
          <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div class="sg-card p-5 space-y-1">
              <p class="text-xs font-medium text-slate-500">Visiteurs uniques (7j)</p>
              <p id="sg-kpi-visitors" class="font-mono text-2xl font-bold tabular-nums text-slate-900">0</p>
              <p id="sg-kpi-views" class="text-xs text-slate-500 tabular-nums">0 pages vues</p>
            </div>
            <div class="sg-card p-5 space-y-1">
              <p class="text-xs font-medium text-slate-500">Taux de conversion</p>
              <p id="sg-kpi-conv" class="font-mono text-2xl font-bold tabular-nums text-blue-700">0%</p>
              <p id="sg-kpi-leads" class="text-xs text-slate-500 tabular-nums">0 prospects enregistrés</p>
            </div>
            <div class="sg-card p-5 space-y-1">
              <p class="text-xs font-medium text-slate-500">Clics sur CTA</p>
              <p id="sg-kpi-cta" class="font-mono text-2xl font-bold tabular-nums text-slate-900">0</p>
              <p id="sg-kpi-abandons" class="text-xs text-slate-500 tabular-nums">0 abandons formulaire</p>
            </div>
            <div class="sg-card p-5 space-y-1">
              <p class="text-xs font-medium text-slate-500">Santé SEO &amp; AEO</p>
              <p id="sg-kpi-seo" class="font-mono text-2xl font-bold tabular-nums text-emerald-700">—</p>
              <p id="sg-kpi-aeo" class="text-xs text-slate-500 tabular-nums">AEO : —</p>
            </div>
          </div>

          <div class="grid gap-6 lg:grid-cols-12">
            <!-- Graphique Activité Quotidienne -->
            <div class="lg:col-span-7 sg-card p-5 space-y-4">
              <div class="flex items-center justify-between">
                <h3 class="font-display text-sm font-semibold">Activité des 7 derniers jours</h3>
                <span class="font-mono text-[11px] text-slate-500">Vues · Clics · Leads</span>
              </div>
              <div id="sg-overview-chart" class="min-h-[180px] flex items-end gap-2 pt-2"></div>
            </div>

            <!-- Sources de trafic -->
            <div class="lg:col-span-5 sg-card p-5 space-y-4">
              <h3 class="font-display text-sm font-semibold">Sources de trafic</h3>
              <div id="sg-overview-sources" class="space-y-2.5 text-xs"></div>
            </div>
          </div>

          <div class="grid gap-6 lg:grid-cols-12">
            <!-- Alertes Intelligentes -->
            <div class="lg:col-span-6 sg-card p-5 space-y-3">
              <h3 class="font-display text-sm font-semibold">Alertes intelligentes &amp; Anomalies</h3>
              <div id="sg-overview-alerts" class="space-y-2.5 text-xs"></div>
            </div>

            <!-- Performance par Page -->
            <div class="lg:col-span-6 sg-card p-5 space-y-3">
              <h3 class="font-display text-sm font-semibold">Conversion par page</h3>
              <div id="sg-overview-pages" class="space-y-2 text-xs"></div>
            </div>
          </div>

          <!-- Aperçu Bilan Automatisé -->
          <div class="sg-card p-5 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <h3 class="font-display text-sm font-semibold">Dernier bilan automatisé de l'Agent IA</h3>
              <button id="sg-overview-gen-report" type="button" class="rounded-lg bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-800 whitespace-nowrap">Générer un rapport maintenant</button>
            </div>
            <pre id="sg-overview-report" class="whitespace-pre-wrap font-sans text-xs text-slate-700 leading-relaxed bg-slate-50 rounded-lg border border-slate-200 p-4"></pre>
          </div>
        </section>

        <!-- TAB 1: Éditeur Visuel Notion Page par Page -->
        <section id="tab-editeur" class="sg-tab hidden space-y-6">
          <div class="grid gap-6 lg:grid-cols-12">
            <!-- Arborescence Pages (façon Notion) -->
            <div class="lg:col-span-3 sg-card p-4 space-y-4 h-fit">
              <div class="flex items-center justify-between">
                <h2 class="font-display text-xs font-semibold uppercase tracking-wide text-slate-500">Pages du site</h2>
                <button id="sg-new-page-btn" type="button" class="rounded-md bg-slate-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-slate-800">+ Page</button>
              </div>
              <div id="sg-pages-sidebar" class="space-y-1 text-sm"></div>
            </div>

            <!-- Document Page Active -->
            <div class="lg:col-span-9 space-y-5">
              <div class="sg-card p-5 space-y-4">
                <div class="flex flex-wrap items-center justify-between gap-3">
                  <div class="flex-1 min-w-[200px] space-y-2">
                    <input id="sg-page-title-input" type="text" placeholder="Titre de la page"
                           class="w-full font-display text-xl font-bold tracking-tight border-b border-transparent focus:border-slate-300 focus:outline-none pb-1" />
                    <div class="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                      <label class="flex items-center gap-1.5">URL: /<input id="sg-page-slug-input" type="text" class="rounded border border-slate-200 px-2 py-0.5 font-mono text-xs w-36" /></label>
                      <label class="flex items-center gap-1.5"><input id="sg-page-menu-check" type="checkbox" /> Visible au menu</label>
                    </div>
                  </div>
                  <button id="sg-delete-page-btn" type="button" class="rounded-lg border border-red-200 px-3 py-1.5 text-xs text-red-700 hover:bg-red-50 whitespace-nowrap">Supprimer page</button>
                </div>
                <input id="sg-page-desc-input" type="text" placeholder="Meta description SEO de cette page (110–160 caractères recommandés)"
                       class="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs" />
              </div>

              <!-- Barre d'ajout / commande slash -->
              <div class="flex flex-wrap items-center justify-between gap-3 sg-card px-4 py-3">
                <span class="text-xs text-slate-500">Astuce Notion : glissez les blocs, tapez <code class="font-mono bg-slate-100 px-1 rounded">/</code> (<code class="font-mono bg-slate-100 px-1 rounded">/tarifs</code>, <code class="font-mono bg-slate-100 px-1 rounded">/cartes</code>...) ou Tab / Shift+Tab.</span>
                <div class="flex items-center gap-2">
                  <select id="sg-add-block-type" class="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs">
                    <option value="Hero">+ Hero (Bannière)</option>
                    <option value="Titre">+ Titre</option>
                    <option value="Texte">+ Paragraphe</option>
                    <option value="Liste">+ Liste à puces</option>
                    <option value="Cartes">+ Grille de Cartes</option>
                    <option value="Carte">+ Carte (dans Grille)</option>
                    <option value="Produits">+ Grille Produits</option>
                    <option value="Tarifs">+ Grille Tarifs (Mensuel/Annuel)</option>
                    <option value="Comparatif">+ Tableau Comparatif</option>
                    <option value="Statistiques">+ Chiffres clés (Statistiques)</option>
                    <option value="Partenaires">+ Logos Partenaires</option>
                    <option value="Equipe">+ Équipe (Membres)</option>
                    <option value="Temoignages">+ Grille Témoignages</option>
                    <option value="Callout">+ Encadré</option>
                    <option value="Question">+ Question FAQ (AEO)</option>
                    <option value="Avis">+ Avis client</option>
                    <option value="Devis">+ Simulateur Devis</option>
                    <option value="Contact">+ Formulaire Contact</option>
                    <option value="Legales">+ Bloc Mentions Légales</option>
                  </select>
                  <button id="sg-add-block-btn" type="button" class="rounded-lg bg-blue-700 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-800 whitespace-nowrap">Ajouter bloc</button>
                </div>
              </div>

              <!-- Liste des blocs éditables -->
              <div id="sg-blocks-list" class="space-y-3"></div>

              <div class="grid gap-6 md:grid-cols-2 pt-2">
                <div class="sg-card p-5 space-y-3">
                  <h2 class="font-display text-sm font-semibold">Corbeille récente</h2>
                  <div id="sg-trash-list" class="space-y-2 text-xs text-slate-600"></div>
                </div>
                <div class="sg-card p-5 space-y-3">
                  <h2 class="font-display text-sm font-semibold">Historique des versions</h2>
                  <div id="sg-versions-list" class="space-y-2 text-xs text-slate-600"></div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- TAB 2: Gestion Directe des Produits Client -->
        <section id="tab-produits" class="sg-tab hidden space-y-6">
          <div>
            <h2 class="font-display text-lg font-bold">Catalogue Produits &amp; Services</h2>
            <p class="text-xs text-slate-500">Ajoutez ou modifiez vos produits directement ici : ils s'affichent instantanément sur votre site, dans Google Schema.org et pour l'assistant IA.</p>
          </div>

          <form id="sg-product-form" class="sg-card p-5 grid gap-3 sm:grid-cols-12">
            <input id="sg-prod-nom" type="text" required placeholder="Nom du produit ou service" class="sm:col-span-4 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            <input id="sg-prod-prix" type="text" required value="0.00" placeholder="Prix exact (ex: 49.90)" class="sm:col-span-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-mono tabular-nums" />
            <input id="sg-prod-unite" type="text" placeholder="Unité (ex: pièce, mois)" class="sm:col-span-2 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            <input id="sg-prod-cat" type="text" placeholder="Catégorie" class="sm:col-span-2 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            <select id="sg-prod-page" class="sm:col-span-2 rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white"></select>
            <input id="sg-prod-desc" type="text" placeholder="Description claire et vendeuse du produit..." class="sm:col-span-6 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            <input id="sg-prod-photo" type="text" placeholder="URL photo (ou utilisez l'upload sécurisé ci-dessous)" class="sm:col-span-4 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            <button type="submit" class="sm:col-span-2 rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800 whitespace-nowrap">Ajouter produit</button>
            <div class="sm:col-span-12 flex flex-wrap items-center gap-3 pt-2 border-t border-slate-100">
              <label for="sg-prod-photo-file" class="text-xs font-medium text-slate-600">Importer une image locale (PNG, JPEG, WebP, GIF · 2 Mo max) :</label>
              <input id="sg-prod-photo-file" type="file" accept="image/png,image/jpeg,image/webp,image/gif" class="text-xs text-slate-600" />
              <button id="sg-prod-upload-btn" type="button" class="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium hover:bg-slate-100 whitespace-nowrap">Téléverser</button>
              <span id="sg-prod-upload-status" class="text-xs text-slate-500"></span>
            </div>
          </form>

          <div class="overflow-x-auto sg-card">
            <table class="w-full text-left text-sm">
              <thead class="border-b border-slate-200 text-xs text-slate-500">
                <tr>
                  <th class="px-4 py-3 font-medium">Produit</th>
                  <th class="px-4 py-3 font-medium">Catégorie</th>
                  <th class="px-4 py-3 font-medium">Prix</th>
                  <th class="px-4 py-3 font-medium">Page</th>
                  <th class="px-4 py-3 font-medium">Disponible</th>
                  <th class="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody id="sg-products-tbody" class="divide-y divide-slate-100"></tbody>
            </table>
          </div>

          <div class="sg-card p-5 space-y-3">
            <h3 class="font-display text-sm font-semibold">Médiathèque locale (/static/uploads/)</h3>
            <div id="sg-media-gallery" class="grid gap-3 sm:grid-cols-4 text-xs text-slate-500"></div>
          </div>
        </section>

        <!-- TAB 2b: Barre des Langues & Matching CSV -->
        <section id="tab-langues" class="sg-tab hidden space-y-6">
          <div class="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 class="font-display text-lg font-bold">Barre des langues &amp; Traductions CSV</h2>
              <p class="text-xs text-slate-500">Format CSV : <code class="font-mono bg-slate-100 px-1 rounded">ID, Anglais, Français, Espagnol, ..., Portugais</code>. Chaque texte correspondant par ID (<code class="font-mono">@t:ID</code>) ou texte source est traduit automatiquement.</p>
            </div>
            <div class="flex flex-wrap items-center gap-3">
              <label class="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium">
                <input id="sg-i18n-active" type="checkbox" />
                <span>Barre des langues active</span>
              </label>
              <label class="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs">
                <span class="text-slate-500">Défaut :</span>
                <select id="sg-i18n-default" class="bg-transparent font-medium focus:outline-none"></select>
              </label>
              <button id="sg-i18n-export-btn" type="button" class="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold hover:bg-slate-50 whitespace-nowrap">Exporter CSV</button>
            </div>
          </div>

          <div class="sg-card p-5 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-3">
              <h3 class="font-display text-sm font-semibold">Importer un fichier CSV (ou coller le contenu)</h3>
              <input id="sg-i18n-csv-file" type="file" accept=".csv,text/csv" class="text-xs text-slate-600" />
            </div>
            <textarea id="sg-i18n-csv-paste" rows="4"
                      placeholder="ID,Anglais,Français,Espagnol,Portugais&#10;hero_titre,Welcome to our bakery,Bienvenue dans notre boulangerie,Bienvenido a nuestra panadería,Bem-vindo à nossa padaria"
                      class="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono text-xs"></textarea>
            <div class="flex flex-wrap items-center justify-between gap-3">
              <span id="sg-i18n-feedback" class="text-xs text-slate-600"></span>
              <button id="sg-i18n-import-btn" type="button" class="rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800 whitespace-nowrap">Importer et appliquer le CSV</button>
            </div>
          </div>

          <div class="grid gap-4 sm:grid-cols-2">
            <div class="sg-card p-4 flex items-center gap-2">
              <input id="sg-i18n-new-lang" type="text" placeholder="Nouvelle langue (ex: Allemand, Italien, Arabe)" class="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-xs" />
              <button id="sg-i18n-add-lang-btn" type="button" class="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white whitespace-nowrap">+ Langue</button>
            </div>
            <div class="sg-card p-4 flex items-center gap-2">
              <input id="sg-i18n-new-id" type="text" placeholder="Nouvel ID ou texte à matcher (ex: hero_titre)" class="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-xs font-mono" />
              <button id="sg-i18n-add-id-btn" type="button" class="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white whitespace-nowrap">+ Clé ID</button>
            </div>
          </div>

          <div class="overflow-x-auto sg-card">
            <table id="sg-i18n-table" class="w-full text-left text-xs">
              <thead id="sg-i18n-thead" class="border-b border-slate-200 text-slate-500"></thead>
              <tbody id="sg-i18n-tbody" class="divide-y divide-slate-100"></tbody>
            </table>
          </div>
        </section>

        <!-- TAB 3: Tarifs & Variables Decimal -->
        <section id="tab-variables" class="sg-tab hidden space-y-5">
          <div class="flex items-center justify-between">
            <div>
              <h2 class="font-display text-lg font-bold">Variables tarifaires (Calcul exact Decimal)</h2>
              <p class="text-xs text-slate-500">Modifiez un tarif ici : tous les produits, devis et réponses du chatbot se mettent à jour instantanément.</p>
            </div>
            <button id="sg-add-var-btn" type="button" class="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white whitespace-nowrap">Nouvelle variable</button>
          </div>
          <div class="overflow-x-auto sg-card">
            <table class="w-full text-left text-sm">
              <thead class="border-b border-slate-200 text-xs text-slate-500">
                <tr>
                  <th class="px-4 py-3 font-medium">Identifiant</th>
                  <th class="px-4 py-3 font-medium">Valeur exacte</th>
                  <th class="px-4 py-3 font-medium">Unité</th>
                  <th class="px-4 py-3 font-medium">Description</th>
                  <th class="px-4 py-3 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody id="sg-vars-tbody" class="divide-y divide-slate-100"></tbody>
            </table>
          </div>
        </section>

        <!-- TAB 4: SEO & AEO -->
        <section id="tab-seo" class="sg-tab hidden space-y-6">
          <div class="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 class="font-display text-lg font-bold">Audit SEO &amp; AEO (Référencement naturel et moteurs de réponse)</h2>
              <p class="text-xs text-slate-500">Analyse temps réel du contenu complet, Schema.org JSON-LD, sitemap.xml et llms.txt.</p>
            </div>
            <button id="sg-refresh-seo-btn" type="button" class="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold hover:bg-slate-50 whitespace-nowrap">Relancer l'analyse</button>
          </div>

          <div class="grid gap-4 sm:grid-cols-4">
            <div class="sg-card p-4">
              <p class="text-xs text-slate-500">Score SEO</p>
              <p id="sg-score-seo" class="font-mono text-2xl font-bold tabular-nums mt-1">—</p>
            </div>
            <div class="sg-card p-4">
              <p class="text-xs text-slate-500">Score AEO</p>
              <p id="sg-score-aeo" class="font-mono text-2xl font-bold tabular-nums mt-1">—</p>
            </div>
            <div class="sg-card p-4">
              <p class="text-xs text-slate-500">Mots indexés</p>
              <p id="sg-words-count" class="font-mono text-2xl font-bold tabular-nums mt-1">—</p>
            </div>
            <div class="sg-card p-4">
              <p class="text-xs text-slate-500">Questions AEO (FAQ)</p>
              <p id="sg-faq-count" class="font-mono text-2xl font-bold tabular-nums mt-1">—</p>
            </div>
          </div>

          <div class="grid gap-6 lg:grid-cols-2">
            <div class="sg-card p-5 space-y-3">
              <h3 class="font-display text-sm font-semibold">Contrôles SEO</h3>
              <ul id="sg-seo-checks" class="space-y-2 text-xs"></ul>
            </div>
            <div class="sg-card p-5 space-y-3">
              <h3 class="font-display text-sm font-semibold">Contrôles AEO (Visibilité IA)</h3>
              <ul id="sg-aeo-checks" class="space-y-2 text-xs"></ul>
            </div>
          </div>

          <div class="sg-card p-5 space-y-3">
            <h3 class="font-display text-sm font-semibold">Recommandations prioritaires</h3>
            <div id="sg-seo-recs" class="space-y-2 text-xs"></div>
          </div>
        </section>

        <!-- TAB 5: Analytics, Search Console & Réseaux Sociaux -->
        <section id="tab-analytics" class="sg-tab hidden space-y-6">
          <div class="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 class="font-display text-lg font-bold">Google Analytics, Search Console &amp; Réseaux Sociaux</h2>
              <p class="text-xs text-slate-500">Surveillance réelle de votre trafic, requêtes Google et diffusion sociale avec suivi UTM.</p>
            </div>
            <button id="sg-refresh-mon-btn" type="button" class="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold hover:bg-slate-50 whitespace-nowrap">Synchroniser les rapports</button>
          </div>

          <div class="grid gap-6 lg:grid-cols-2">
            <div class="sg-card p-5 space-y-3">
              <h3 class="font-display text-sm font-semibold">Google Analytics 4</h3>
              <div id="sg-ga4-panel" class="text-xs text-slate-600 space-y-2">Chargement...</div>
            </div>
            <div class="sg-card p-5 space-y-3">
              <h3 class="font-display text-sm font-semibold">Google Search Console</h3>
              <div id="sg-gsc-panel" class="text-xs text-slate-600 space-y-2">Chargement...</div>
            </div>
          </div>

          <div class="sg-card p-5 space-y-4">
            <h3 class="font-display text-sm font-semibold">Publier / Planifier sur les Réseaux Sociaux (UTM automatique)</h3>
            <form id="sg-social-form" class="grid gap-3 sm:grid-cols-12">
              <select id="sg-social-platform" class="sm:col-span-3 rounded-lg border border-slate-200 px-3 py-2 text-sm bg-white">
                <option value="linkedin">LinkedIn</option>
                <option value="instagram">Instagram</option>
                <option value="facebook">Facebook</option>
                <option value="x">X (Twitter)</option>
              </select>
              <input id="sg-social-content" type="text" required placeholder="Texte de la publication sociale..."
                     class="sm:col-span-6 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
              <button type="submit" class="sm:col-span-3 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 whitespace-nowrap">Enregistrer &amp; diffuser</button>
            </form>
            <div id="sg-social-list" class="space-y-2 text-xs text-slate-600"></div>
          </div>
        </section>

        <!-- TAB 6: Agent IA Intégré (Supervision, Chat & Rapports Automatisés) -->
        <section id="tab-assistant" class="sg-tab hidden space-y-5">
          <div class="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 class="font-display text-lg font-bold">Agent IA de Supervision &amp; Analyse d'Activité</h2>
              <p class="text-xs text-slate-500">Interrogez vos données en langage naturel, générez des rapports quotidiens/hebdomadaires et appliquez ses recommandations.</p>
            </div>
            <div class="flex items-center gap-2">
              <button id="sg-gen-daily-report" type="button" class="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold hover:bg-slate-50 whitespace-nowrap">Bilan quotidien</button>
              <button id="sg-gen-weekly-report" type="button" class="rounded-lg bg-blue-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-800 whitespace-nowrap">Bilan hebdomadaire</button>
            </div>
          </div>

          <div class="flex flex-wrap gap-2">
            <button type="button" data-ai-prompt="Combien de prospects avons-nous eu cette semaine ?" class="sg-ai-chip rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50">« Combien de prospects cette semaine ? »</button>
            <button type="button" data-ai-prompt="Quelle page convertit le moins ?" class="sg-ai-chip rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50">« Quelle page convertit le moins ? »</button>
            <button type="button" data-ai-prompt="Y a-t-il des alertes ou anomalies détectées ?" class="sg-ai-chip rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50">« Alertes et anomalies ? »</button>
            <button type="button" data-ai-prompt="Quelles optimisations SEO et CTA recommandes-tu ?" class="sg-ai-chip rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50">« Recommandations d'optimisation ? »</button>
          </div>

          <div class="grid gap-6 lg:grid-cols-12">
            <div class="lg:col-span-8 sg-card flex flex-col h-[500px]">
              <div id="sg-owner-chat-log" class="flex-1 overflow-y-auto p-5 space-y-4 text-sm">
                <div class="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700 leading-relaxed">
                  Je supervise votre site en temps réel (visiteurs, CTA, leads, formulaires, sécurité, SEO/AEO). Posez-moi n'importe quelle question en langage naturel ou demandez une optimisation.
                </div>
              </div>
              <form id="sg-owner-chat-form" class="border-t border-slate-200 p-4 flex items-center gap-3">
                <input id="sg-owner-chat-input" type="text" required placeholder="Posez une question à votre agent IA..."
                       class="flex-1 rounded-lg border border-slate-200 px-3.5 py-2.5 text-sm" />
                <button type="submit" class="rounded-lg bg-blue-700 px-4 py-2.5 text-xs font-semibold text-white hover:bg-blue-800 whitespace-nowrap">Envoyer</button>
              </form>
            </div>

            <div class="lg:col-span-4 sg-card p-5 space-y-3 h-[500px] overflow-y-auto">
              <h3 class="font-display text-sm font-semibold">Historique des rapports générés</h3>
              <div id="sg-reports-list" class="space-y-3 text-xs"></div>
            </div>
          </div>
        </section>

        <!-- TAB 7: Base de connaissance -->
        <section id="tab-connaissance" class="sg-tab hidden space-y-5">
          <div>
            <h2 class="font-display text-lg font-bold">Base de Connaissance Chatbot &amp; AEO</h2>
            <p class="text-xs text-slate-500">Chaque information ajoutée ici est immédiatement lue par l'assistant visiteur et exposée dans llms.txt.</p>
          </div>
          <form id="sg-kb-form" class="sg-card p-5 grid gap-3 sm:grid-cols-12">
            <input id="sg-kb-title" type="text" required placeholder="Sujet ou question (ex: Délais de livraison)" class="sm:col-span-4 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            <input id="sg-kb-content" type="text" required placeholder="Réponse précise et factuelle..." class="sm:col-span-6 rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            <button type="submit" class="sm:col-span-2 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white whitespace-nowrap">Ajouter</button>
          </form>
          <div id="sg-kb-list" class="space-y-2"></div>
        </section>

        <!-- TAB 8: Gestion des Leads & Messages (CRM + Statut + Export CSV) -->
        <section id="tab-demandes" class="sg-tab hidden space-y-6">
          <div class="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 class="font-display text-lg font-bold">Boîte de réception Leads &amp; Messages</h2>
              <p class="text-xs text-slate-500">Suivez chaque prospect (Nouveau, Contacté, Converti), ajoutez vos notes et exportez votre base en CSV.</p>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <input id="sg-leads-search" type="search" placeholder="Rechercher nom, email..."
                     class="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs w-48" />
              <select id="sg-leads-filter" class="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs">
                <option value="all">Tous les statuts</option>
                <option value="nouveau">Nouveau</option>
                <option value="contacté">Contacté</option>
                <option value="converti">Converti</option>
              </select>
              <button id="sg-export-leads-csv" type="button" class="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 whitespace-nowrap">Exporter CSV</button>
            </div>
          </div>

          <div class="sg-card p-5 space-y-3">
            <h3 class="font-display text-sm font-semibold">Messages de contact reçus</h3>
            <div id="sg-messages-list" class="space-y-2.5 text-xs"></div>
          </div>

          <div class="sg-card p-5 space-y-3">
            <h3 class="font-display text-sm font-semibold">Devis calculés (Snapshots exacts)</h3>
            <div id="sg-quotes-list" class="space-y-2.5 text-xs"></div>
          </div>
        </section>

        <!-- TAB 9: Paramètres, Intégrations API, 2FA, Accès Admin & Sauvegardes DB -->
        <section id="tab-parametres" class="sg-tab hidden space-y-6">
          <div>
            <h2 class="font-display text-lg font-bold">Paramètres, Sécurité 2FA, Intégrations &amp; Sauvegardes</h2>
            <p class="text-xs text-slate-500">Configurez vos clés API côté serveur, votre double authentification TOTP, vos administrateurs et vos sauvegardes de base de données.</p>
          </div>

          <div class="grid gap-6 lg:grid-cols-2">
            <!-- Double Authentification 2FA & Sessions -->
            <div class="sg-card p-5 space-y-4">
              <div class="flex items-center justify-between gap-2">
                <h3 class="font-display text-sm font-semibold">Double Authentification (2FA TOTP)</h3>
                <span id="sg-2fa-status-badge" class="font-mono text-[11px] font-semibold px-2.5 py-0.5 rounded border border-slate-200 text-slate-600">Désactivée</span>
              </div>
              <p class="text-xs text-slate-600">Protégez l'accès administrateur avec un code temporaire RFC 6238 (Google Authenticator, Authy, 1Password).</p>
              <div class="flex flex-wrap gap-2">
                <button id="sg-2fa-setup-btn" type="button" class="rounded-lg bg-blue-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-800">Configurer la 2FA</button>
                <button id="sg-revoke-sessions-btn" type="button" class="rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-semibold hover:bg-slate-50">Révoquer toutes les autres sessions</button>
              </div>
              <div id="sg-2fa-setup-box" class="hidden rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3 text-xs">
                <p class="font-semibold text-slate-800">1. Ajoutez ce secret dans votre application d'authentification :</p>
                <p id="sg-2fa-secret-val" class="font-mono font-bold text-sm select-all bg-white border border-slate-200 rounded px-3 py-2"></p>
                <p id="sg-2fa-uri-val" class="font-mono text-[11px] text-slate-500 break-all"></p>
                <div class="flex items-center gap-2 pt-1">
                  <input id="sg-2fa-confirm-code" type="text" maxlength="6" placeholder="Code à 6 chiffres"
                         class="flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-sm" />
                  <button id="sg-2fa-enable-btn" type="button" class="rounded-lg bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-800">Activer 2FA</button>
                </div>
              </div>
              <p id="sg-sec-feedback" class="text-xs text-slate-600"></p>
            </div>

            <!-- Gestion des Administrateurs -->
            <div class="sg-card p-5 space-y-4">
              <h3 class="font-display text-sm font-semibold">Comptes Administrateurs</h3>
              <form id="sg-admin-invite-form" class="grid gap-2 sm:grid-cols-12">
                <input id="sg-adm-nom" type="text" required placeholder="Nom" class="sm:col-span-3 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs" />
                <input id="sg-adm-email" type="email" required placeholder="email@domaine.fr" class="sm:col-span-4 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs" />
                <input id="sg-adm-pw" type="password" required minlength="12" placeholder="Mot de passe (12+)" class="sm:col-span-3 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs" />
                <button type="submit" class="sm:col-span-2 rounded-lg bg-slate-900 px-2.5 py-1.5 text-xs font-semibold text-white">Ajouter</button>
              </form>
              <div id="sg-admins-list" class="space-y-2 text-xs"></div>
            </div>
          </div>

          <!-- Clés API & Intégrations -->
          <form id="sg-settings-form" class="sg-card p-5 space-y-5">
            <div class="flex items-center justify-between gap-3">
              <h3 class="font-display text-sm font-semibold">Clés API, Emailing &amp; Pixels de suivi</h3>
              <span id="sg-settings-feedback" class="text-xs text-emerald-700 font-medium"></span>
            </div>
            <div class="grid gap-4 sm:grid-cols-3 text-xs">
              <label class="space-y-1">
                <span class="font-medium text-slate-700">Fournisseur IA</span>
                <select id="sg-set-ai-provider" class="w-full rounded-lg border border-slate-200 px-3 py-2 bg-white">
                  <option value="gemini">Google Gemini</option>
                  <option value="openai">OpenAI</option>
                  <option value="anthropic">Anthropic</option>
                </select>
              </label>
              <label class="space-y-1">
                <span class="font-medium text-slate-700">Modèle IA</span>
                <input id="sg-set-ai-model" type="text" placeholder="gemini-4-hydrogen" class="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono" />
              </label>
              <label class="space-y-1">
                <span class="font-medium text-slate-700">Clé API Gemini (serveur uniquement)</span>
                <input id="sg-set-gemini-key" type="password" placeholder="Laisser vide pour conserver" class="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono" />
              </label>
              <label class="space-y-1">
                <span class="font-medium text-slate-700">Clé API OpenAI (optionnel)</span>
                <input id="sg-set-openai-key" type="password" placeholder="Laisser vide pour conserver" class="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono" />
              </label>
              <label class="space-y-1">
                <span class="font-medium text-slate-700">Fournisseur Emailing</span>
                <select id="sg-set-emailing-provider" class="w-full rounded-lg border border-slate-200 px-3 py-2 bg-white">
                  <option value="brevo">Brevo (Sendinblue)</option>
                  <option value="resend">Resend</option>
                  <option value="mailchimp">Mailchimp</option>
                  <option value="smtp">SMTP personnalisé</option>
                </select>
              </label>
              <label class="space-y-1">
                <span class="font-medium text-slate-700">Clé API Emailing / Webhook Leads</span>
                <input id="sg-set-webhook-leads" type="url" placeholder="https://hook.make.com/..." class="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono" />
              </label>
              <label class="space-y-1">
                <span class="font-medium text-slate-700">GA4 Measurement ID</span>
                <input id="sg-set-ga4-id" type="text" placeholder="G-XXXXXXXXXX" class="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono" />
              </label>
              <label class="space-y-1">
                <span class="font-medium text-slate-700">Meta Pixel ID</span>
                <input id="sg-set-meta-pixel" type="text" placeholder="123456789012345" class="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono" />
              </label>
              <label class="space-y-1">
                <span class="font-medium text-slate-700">Google Tag Manager ID</span>
                <input id="sg-set-gtm-id" type="text" placeholder="GTM-XXXXXXX" class="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono" />
              </label>
            </div>
            <div class="flex justify-end">
              <button type="submit" class="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800">Enregistrer les paramètres</button>
            </div>
          </form>

          <!-- Sauvegardes Base de Données -->
          <div class="sg-card p-5 space-y-4">
            <div class="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 class="font-display text-sm font-semibold">Sauvegardes de la base de données &amp; Configurations</h3>
                <p class="text-xs text-slate-500">Créez un instantané complet (site, leads, devis, rapports) téléchargeable et restaurable en un clic.</p>
              </div>
              <button id="sg-create-backup-btn" type="button" class="rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800 whitespace-nowrap">Créer une sauvegarde complète</button>
            </div>
            <div id="sg-backups-list" class="space-y-2 text-xs"></div>
          </div>
        </section>
      </main>
    </div>
  </div>

  <script src="/static/js/dashboard.js" defer></script>
</body>
</html>
'''
