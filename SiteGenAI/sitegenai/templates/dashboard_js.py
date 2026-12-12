"""Vanilla JavaScript sécurisé pour le Dashboard Propriétaire (Auth 2FA, Supervision IA, Éditeur Notion, CRM & Paramètres)."""

DASHBOARD_JS_TEMPLATE = r'''(function () {
  'use strict';

  // Jeton Bearer conservé uniquement en mémoire JS (jamais localStorage)
  let authToken = null;
  let challengeToken = null;
  let currentUser = null;
  let bundle = null;
  let activePageIdx = 0;
  let undoStack = [];
  let redoStack = [];
  let autosaveTimer = null;
  let pendingOfflineSave = false;
  let dragIndex = null;
  let cachedInbox = { messages: [], quotes: [] };

  const escapeHtml = (val) => String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');

  const authScreen = document.getElementById('sg-auth-screen');
  const dashApp = document.getElementById('sg-dash-app');
  const loginPanel = document.getElementById('sg-login-panel');
  const twoFaPanel = document.getElementById('sg-2fa-challenge-panel');
  const recoverPanel = document.getElementById('sg-recover-panel');

  const authForm = document.getElementById('sg-auth-form');
  const authNameWrap = document.getElementById('sg-auth-name-wrap');
  const authNameInput = document.getElementById('sg-auth-name');
  const authEmailInput = document.getElementById('sg-auth-email');
  const authPassInput = document.getElementById('sg-auth-passcode');
  const authSetupWrap = document.getElementById('sg-auth-setup-token-wrap');
  const authSetupInput = document.getElementById('sg-auth-setup-token');
  const authTitle = document.getElementById('sg-auth-title');
  const authDesc = document.getElementById('sg-auth-desc');
  const authLabel = document.getElementById('sg-auth-label');
  const authSubmit = document.getElementById('sg-auth-submit');
  const authErr = document.getElementById('sg-auth-error');
  const saveStatusEl = document.getElementById('sg-save-status');
  const offlineBanner = document.getElementById('sg-offline-banner');

  let authMode = 'login';

  const apiFetch = async (url, options = {}) => {
    const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
    if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
    const res = await fetch(url, Object.assign({}, options, { headers }));
    const data = await res.json().catch(() => ({}));
    if (res.status === 401 && authToken) {
      authToken = null;
      dashApp.classList.add('hidden');
      authScreen.classList.remove('hidden');
    }
    return { res, data };
  };

  const showAuthPanel = (panelName) => {
    loginPanel?.classList.toggle('hidden', panelName !== 'login');
    twoFaPanel?.classList.toggle('hidden', panelName !== '2fa');
    recoverPanel?.classList.toggle('hidden', panelName !== 'recover');
  };

  const initAuth = async () => {
    try {
      const { data } = await apiFetch('/api/auth/status');
      if (data.needs_bootstrap) {
        authMode = 'bootstrap';
        if (authTitle) authTitle.textContent = 'Initialiser votre compte administrateur';
        if (authDesc) authDesc.textContent = 'Première ouverture : créez votre compte administrateur sécurisé (12 caractères min.) avec votre jeton serveur ou via CLI create-admin.';
        if (authLabel) authLabel.textContent = 'Mot de passe administrateur (12+ car.)';
        if (authSubmit) authSubmit.textContent = 'Créer le compte et accéder';
        authNameWrap?.classList.remove('hidden');
        authSetupWrap?.classList.remove('hidden');
      } else {
        authMode = 'login';
        authNameWrap?.classList.add('hidden');
        authSetupWrap?.classList.add('hidden');
      }
    } catch (err) {
      console.warn("Statut d'authentification indisponible :", err);
    }
  };

  document.getElementById('sg-toggle-pw')?.addEventListener('click', (e) => {
    const isPw = authPassInput.type === 'password';
    authPassInput.type = isPw ? 'text' : 'password';
    e.target.textContent = isPw ? 'Masquer' : 'Afficher';
  });

  document.getElementById('sg-forgot-link')?.addEventListener('click', () => {
    showAuthPanel('recover');
    const recEmail = document.getElementById('sg-rec-email');
    if (recEmail && authEmailInput?.value) recEmail.value = authEmailInput.value;
  });

  document.getElementById('sg-rec-back-btn')?.addEventListener('click', () => showAuthPanel('login'));
  document.getElementById('sg-2fa-back-btn')?.addEventListener('click', () => {
    challengeToken = null;
    showAuthPanel('login');
  });

  const completeLogin = async (data) => {
    authToken = data.token;
    currentUser = data.user || null;
    if (authPassInput) authPassInput.value = '';
    const idEl = document.getElementById('sg-admin-identity');
    if (idEl && currentUser) {
      idEl.textContent = `${currentUser.nom || 'Administrateur'} (${currentUser.email || ''})`;
    }
    authScreen.classList.add('hidden');
    dashApp.classList.remove('hidden');
    showAuthPanel('login');
    await loadAllDashboardData();
  };

  if (authForm) {
    authForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      authErr.classList.add('hidden');
      const email = (authEmailInput?.value || '').trim();
      const password = authPassInput.value;
      const nom = (authNameInput?.value || '').trim();

      if (authMode === 'bootstrap') {
        const setup_token = (authSetupInput?.value || '').trim();
        const { res, data } = await apiFetch('/api/auth/bootstrap', {
          method: 'POST',
          body: JSON.stringify({ email: email || 'admin@site.local', password, passcode: password, nom: nom || 'Administrateur', setup_token }),
        });
        if (!res.ok || !data.token) {
          authErr.textContent = data.erreur || 'Impossible de créer le compte.';
          authErr.classList.remove('hidden');
          return;
        }
        await completeLogin(data);
        return;
      }

      const { res, data } = await apiFetch('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password, passcode: password }),
      });
      if (data.requires_2fa && data.challenge_token) {
        challengeToken = data.challenge_token;
        showAuthPanel('2fa');
        document.getElementById('sg-auth-2fa-code')?.focus();
        return;
      }
      if (!res.ok || !data.token) {
        authErr.textContent = data.erreur || 'Identifiants invalides.';
        authErr.classList.remove('hidden');
        return;
      }
      await completeLogin(data);
    });
  }

  document.getElementById('sg-2fa-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = document.getElementById('sg-2fa-error');
    errEl.classList.add('hidden');
    const totp_code = (document.getElementById('sg-auth-2fa-code')?.value || '').trim();
    const { res, data } = await apiFetch('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ challenge_token: challengeToken, totp_code }),
    });
    if (!res.ok || !data.token) {
      errEl.textContent = data.erreur || 'Code 2FA invalide.';
      errEl.classList.remove('hidden');
      return;
    }
    challengeToken = null;
    document.getElementById('sg-auth-2fa-code').value = '';
    await completeLogin(data);
  });

  document.getElementById('sg-rec-request-btn')?.addEventListener('click', async () => {
    const email = (document.getElementById('sg-rec-email')?.value || '').trim();
    const hint = document.getElementById('sg-rec-devhint');
    const fb = document.getElementById('sg-rec-feedback');
    const { res, data } = await apiFetch('/api/auth/recover/request', {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
    if (fb) {
      fb.textContent = data.message || data.erreur || '';
      fb.className = `text-xs ${res.ok ? 'text-emerald-700' : 'text-red-600'}`;
      fb.classList.remove('hidden');
    }
    if (hint && data.dev_code) {
      hint.textContent = `Code local de test (hors SMTP) : ${data.dev_code}`;
      hint.classList.remove('hidden');
    }
  });

  document.getElementById('sg-rec-reset-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = (document.getElementById('sg-rec-email')?.value || '').trim();
    const code = (document.getElementById('sg-rec-code')?.value || '').trim();
    const new_password = document.getElementById('sg-rec-newpw')?.value || '';
    const fb = document.getElementById('sg-rec-feedback');
    const { res, data } = await apiFetch('/api/auth/recover/reset', {
      method: 'POST',
      body: JSON.stringify({ email, code, new_password }),
    });
    if (fb) {
      fb.textContent = data.message || data.erreur || '';
      fb.className = `text-xs ${res.ok ? 'text-emerald-700' : 'text-red-600'}`;
      fb.classList.remove('hidden');
    }
    if (res.ok) {
      setTimeout(() => showAuthPanel('login'), 900);
    }
  });

  document.getElementById('sg-logout-btn')?.addEventListener('click', () => {
    authToken = null;
    currentUser = null;
    dashApp.classList.add('hidden');
    authScreen.classList.remove('hidden');
    showAuthPanel('login');
  });

  const updateOnlineState = async () => {
    const online = navigator.onLine;
    offlineBanner?.classList.toggle('hidden', online);
    if (online && pendingOfflineSave && bundle && authToken) {
      pendingOfflineSave = false;
      await persistBundleNow();
    }
  };
  window.addEventListener('online', updateOnlineState);
  window.addEventListener('offline', updateOnlineState);

  const tabLabels = {
    overview: 'Tableau de bord',
    editeur: 'Pages (Éditeur Notion)',
    produits: 'Produits & Catalogue',
    langues: 'Langues & CSV',
    variables: 'Tarifs & Variables',
    seo: 'SEO & AEO',
    analytics: 'Analytics & Réseaux',
    assistant: 'Agent IA Supervision',
    connaissance: 'Base de connaissance',
    demandes: 'Leads & Messages',
    parametres: 'Paramètres & Sécurité',
  };
  const switchTab = (tab) => {
    document.querySelectorAll('.sg-nav-btn').forEach((b) => {
      const active = b.dataset.tab === tab;
      b.classList.toggle('bg-slate-100', active);
      b.classList.toggle('text-slate-900', active);
      b.classList.toggle('text-slate-600', !active);
    });
    document.querySelectorAll('.sg-tab').forEach((sec) => {
      sec.classList.toggle('hidden', sec.id !== `tab-${tab}`);
    });
    const bc = document.getElementById('sg-breadcrumb-tab');
    if (bc) bc.textContent = tabLabels[tab] || tab;
  };
  document.querySelectorAll('.sg-nav-btn').forEach((btn) => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
  });

  // Vue d'ensemble Analytique & Alertes
  const loadOverview = async () => {
    const { res, data } = await apiFetch('/api/dashboard/overview');
    if (!res.ok) return;
    const s = data.summary || {};
    document.getElementById('sg-kpi-visitors').textContent = String(s.visiteurs_uniques || 0);
    document.getElementById('sg-kpi-views').textContent = `${s.pages_vues || 0} pages vues`;
    document.getElementById('sg-kpi-conv').textContent = `${s.taux_conversion ?? 0}%`;
    document.getElementById('sg-kpi-leads').textContent = `${s.leads_totaux || 0} prospect(s) total`;
    document.getElementById('sg-kpi-cta').textContent = String(s.clics_cta || 0);
    document.getElementById('sg-kpi-abandons').textContent = `${s.abandons_formulaire || 0} abandon(s)`;
    document.getElementById('sg-kpi-seo').textContent = `${data.seo_score ?? '—'}/100`;
    document.getElementById('sg-kpi-aeo').textContent = `AEO : ${data.aeo_score ?? '—'}/100`;

    // Graphique barres quotidiennes
    const chartEl = document.getElementById('sg-overview-chart');
    if (chartEl) {
      chartEl.innerHTML = '';
      const serie = s.serie_quotidienne || [];
      const maxVal = Math.max(1, ...serie.map((d) => Math.max(d.vues || 0, d.clics || 0, d.leads || 0)));
      serie.forEach((d) => {
        const col = document.createElement('div');
        col.className = 'flex-1 flex flex-col items-center gap-1.5 min-w-[32px]';
        const bars = document.createElement('div');
        bars.className = 'w-full h-32 flex items-end justify-center gap-1';
        const mkBar = (val, cls, title) => {
          const b = document.createElement('div');
          const h = Math.max(4, Math.round((val / maxVal) * 116));
          b.className = `w-2.5 rounded-t ${cls}`;
          b.style.height = `${h}px`;
          b.title = `${title}: ${val}`;
          return b;
        };
        bars.appendChild(mkBar(d.vues || 0, 'bg-slate-800', 'Vues'));
        bars.appendChild(mkBar(d.clics || 0, 'bg-blue-600', 'Clics CTA'));
        bars.appendChild(mkBar(d.leads || 0, 'bg-emerald-600', 'Leads'));
        const lbl = document.createElement('span');
        lbl.className = 'font-mono text-[10px] text-slate-500';
        lbl.textContent = String(d.date || '').slice(5);
        col.appendChild(bars);
        col.appendChild(lbl);
        chartEl.appendChild(col);
      });
    }

    // Sources
    const srcEl = document.getElementById('sg-overview-sources');
    if (srcEl) {
      srcEl.innerHTML = '';
      const srcs = s.sources || [];
      if (!srcs.length) {
        srcEl.innerHTML = '<p class="text-slate-500">En attente des premières visites.</p>';
      } else {
        const tot = srcs.reduce((acc, x) => acc + (x.visites || 0), 0) || 1;
        srcs.slice(0, 6).forEach((item) => {
          const pct = Math.round(((item.visites || 0) / tot) * 100);
          const row = document.createElement('div');
          row.className = 'space-y-1';
          row.innerHTML = `<div class="flex justify-between font-medium"><span>${escapeHtml(item.source)}</span><span class="font-mono tabular-nums">${item.visites} (${pct}%)</span></div>
            <div class="h-1.5 rounded-full bg-slate-100 overflow-hidden"><div class="h-full bg-blue-600 rounded-full" style="width:${pct}%"></div></div>`;
          srcEl.appendChild(row);
        });
      }
    }

    // Alertes intelligentes
    const alEl = document.getElementById('sg-overview-alerts');
    if (alEl) {
      alEl.innerHTML = '';
      const alerts = data.alerts || [];
      if (!alerts.length) {
        alEl.innerHTML = '<p class="text-emerald-700">Aucune anomalie détectée sur le site.</p>';
      } else {
        alerts.forEach((al) => {
          const badgeCls = al.niveau === 'critique' ? 'border-red-200 bg-red-50 text-red-900' : al.niveau === 'attention' ? 'border-amber-200 bg-amber-50 text-amber-900' : 'border-slate-200 bg-slate-50 text-slate-800';
          const d = document.createElement('div');
          d.className = `rounded-lg border p-3 space-y-1 ${badgeCls}`;
          d.innerHTML = `<p class="font-semibold">${escapeHtml(al.titre)}</p><p class="opacity-85">${escapeHtml(al.detail)}</p><p class="text-[11px] opacity-75">Action : ${escapeHtml(al.suggestion)}</p>`;
          alEl.appendChild(d);
        });
      }
    }

    // Conversion par page
    const pgEl = document.getElementById('sg-overview-pages');
    if (pgEl) {
      pgEl.innerHTML = '';
      const pgs = s.pages || [];
      if (!pgs.length) {
        pgEl.innerHTML = '<p class="text-slate-500">Aucune page consultée pour le moment.</p>';
      } else {
        pgs.slice(0, 6).forEach((p) => {
          const row = document.createElement('div');
          row.className = 'flex items-center justify-between gap-2 border-b border-slate-100 pb-2';
          row.innerHTML = `<span class="font-mono font-medium truncate">${escapeHtml(p.page)}</span>
            <span class="font-mono text-slate-600 tabular-nums shrink-0">${p.vues} vues · ${p.clics_cta} CTA · ${p.taux_conversion}%</span>`;
          pgEl.appendChild(row);
        });
      }
    }

    const repEl = document.getElementById('sg-overview-report');
    if (repEl && data.report) {
      renderReportFormatted(repEl, data.report.resume_markdown || '');
    }
    const reportsList = document.getElementById('sg-reports-list');
    if (reportsList && Array.isArray(data.saved_reports)) {
      renderReportsList(data.saved_reports);
    }

    if (data.user) {
      currentUser = data.user;
      const b2fa = document.getElementById('sg-2fa-status-badge');
      if (b2fa) {
        b2fa.textContent = data.user.totp_enabled ? 'Activée (TOTP)' : 'Désactivée';
        b2fa.className = data.user.totp_enabled
          ? 'font-mono text-[11px] font-semibold px-2.5 py-0.5 rounded border border-emerald-200 bg-emerald-50 text-emerald-800'
          : 'font-mono text-[11px] font-semibold px-2.5 py-0.5 rounded border border-slate-200 text-slate-600';
      }
    }
  };
  document.getElementById('sg-refresh-overview-btn')?.addEventListener('click', loadOverview);

  const renderReportFormatted = (container, mdText) => {
    if (!container) return;
    const lines = String(mdText || '').split('\n');
    const htmlLines = lines.map((line) => {
      const trimmed = line.trim();
      const safe = escapeHtml(trimmed)
        .replace(/\*\*([^*]+)\*\*/g, '<strong class="text-slate-900 font-semibold">$1</strong>')
        .replace(/`([^`]+)`/g, '<code class="font-mono text-[11px] bg-slate-100 px-1 py-0.5 rounded">$1</code>');
      if (!trimmed) return '<div class="h-1"></div>';
      if (trimmed.startsWith('## ')) return `<p class="font-semibold text-slate-800 pt-1">${safe.slice(3)}</p>`;
      if (trimmed.startsWith('# ')) return `<p class="font-display font-bold text-slate-900 text-xs">${safe.slice(2)}</p>`;
      if (trimmed.startsWith('- ')) return `<p class="pl-2 text-slate-600">• ${safe.slice(2)}</p>`;
      return `<p class="text-slate-600">${safe}</p>`;
    });
    container.innerHTML = htmlLines.join('');
  };

  const renderReportsList = (reports) => {
    const el = document.getElementById('sg-reports-list');
    if (!el) return;
    el.innerHTML = '';
    if (!reports.length) {
      el.innerHTML = '<p class="text-slate-500">Aucun rapport archivé. Cliquez sur « Bilan quotidien » ou « Bilan hebdomadaire ».</p>';
      return;
    }
    reports.forEach((r) => {
      const box = document.createElement('div');
      box.className = 'rounded-lg border border-slate-200 p-3 space-y-1.5 bg-slate-50/40';
      const head = document.createElement('div');
      head.className = 'flex items-center justify-between font-semibold text-slate-800';
      head.innerHTML = `<span>Bilan ${escapeHtml(r.periode)}</span><span class="font-mono text-[10px] text-slate-500">${escapeHtml(String(r.created_at || '').slice(0, 16))}</span>`;
      const body = document.createElement('div');
      body.className = 'text-[11px] leading-relaxed max-h-44 overflow-y-auto space-y-0.5';
      renderReportFormatted(body, r.resume_markdown || '');
      box.appendChild(head);
      box.appendChild(body);
      el.appendChild(box);
    });
  };

  const generateReportNow = async (periode) => {
    const { res, data } = await apiFetch('/api/dashboard/reports', {
      method: 'POST',
      body: JSON.stringify({ periode }),
    });
    if (res.ok && data.report) {
      const repEl = document.getElementById('sg-overview-report');
      if (repEl) renderReportFormatted(repEl, data.report.resume_markdown || '');
      const rRes = await apiFetch('/api/dashboard/reports');
      if (rRes.res.ok) renderReportsList(rRes.data.reports || []);
    }
  };
  document.getElementById('sg-overview-gen-report')?.addEventListener('click', () => generateReportNow('hebdomadaire'));
  document.getElementById('sg-gen-daily-report')?.addEventListener('click', () => generateReportNow('quotidien'));
  document.getElementById('sg-gen-weekly-report')?.addEventListener('click', () => generateReportNow('hebdomadaire'));

  const pushUndo = () => {
    if (!bundle) return;
    undoStack.push(JSON.stringify(bundle));
    if (undoStack.length > 30) undoStack.shift();
    redoStack = [];
  };

  const persistBundleNow = async () => {
    if (!bundle || !authToken) return;
    if (!navigator.onLine) {
      pendingOfflineSave = true;
      saveStatusEl.textContent = 'En attente (hors-ligne)';
      return;
    }
    saveStatusEl.textContent = 'Sauvegarde...';
    const { res } = await apiFetch('/api/dashboard/bundle', {
      method: 'PUT',
      body: JSON.stringify({ bundle }),
    });
    saveStatusEl.textContent = res.ok ? 'Enregistré' : 'Erreur sauvegarde';
  };

  const scheduleAutosave = () => {
    saveStatusEl.textContent = 'Modification en cours...';
    if (autosaveTimer) clearTimeout(autosaveTimer);
    autosaveTimer = setTimeout(persistBundleNow, 1200);
  };

  document.getElementById('sg-undo-btn')?.addEventListener('click', () => {
    if (!undoStack.length) return;
    redoStack.push(JSON.stringify(bundle));
    bundle = JSON.parse(undoStack.pop());
    renderEditor();
    renderI18n();
    renderVariables();
    renderKnowledge();
    loadProducts();
    scheduleAutosave();
  });

  document.getElementById('sg-redo-btn')?.addEventListener('click', () => {
    if (!redoStack.length) return;
    undoStack.push(JSON.stringify(bundle));
    bundle = JSON.parse(redoStack.pop());
    renderEditor();
    renderI18n();
    renderVariables();
    renderKnowledge();
    loadProducts();
    scheduleAutosave();
  });

  document.getElementById('sg-snapshot-btn')?.addEventListener('click', async () => {
    const label = `Sauvegarde ${new Date().toLocaleTimeString('fr-FR')}`;
    const { res } = await apiFetch('/api/dashboard/versions', {
      method: 'POST',
      body: JSON.stringify({ label }),
    });
    if (res.ok) await loadVersionsAndTrash();
  });

  const makeDefaultBlock = (type) => {
    const newBlk = { type, props: {}, style: { animation: 'glisse-haut' }, enfants: [] };
    if (type === 'Hero') newBlk.props = { titre: 'Titre principal de la page', sous_titre: 'Sous-titre clair et convaincant.', bouton_texte: 'Nous contacter', bouton_lien: '#contact' };
    else if (type === 'Titre') newBlk.props = { texte: 'Nouveau titre de section', niveau: 2 };
    else if (type === 'Texte') newBlk.props = { contenu: 'Rédigez votre paragraphe ici...' };
    else if (type === 'Liste') newBlk.props = { titre: 'Points clés', elements: ['Avantage 1', 'Avantage 2'] };
    else if (type === 'Cartes' || type === 'Grille') {
      newBlk.props = { titre: 'Nos points forts', sous_titre: 'Architecture', colonnes: 3 };
      newBlk.enfants = [
        { type: 'Carte', props: { numero: '01', titre: 'Première carte', description: 'Décrivez votre premier atout ou étape.', badge: '' }, style: { animation: 'inclinaison-souris' }, enfants: [] },
        { type: 'Carte', props: { numero: '02', titre: 'Deuxième carte', description: 'Décrivez votre deuxième atout ou étape.', badge: '' }, style: { animation: 'zoom-3d' }, enfants: [] },
        { type: 'Carte', props: { numero: '03', titre: 'Troisième carte', description: 'Décrivez votre troisième atout ou étape.', badge: '' }, style: { animation: 'bascule' }, enfants: [] },
      ];
    }
    else if (type === 'Tarifs') {
      newBlk.props = { titre: 'Tarifs transparents', sous_titre: 'Formules', remise_annuelle: '-20%', colonnes: 3 };
      newBlk.enfants = [
        { type: 'Plan', nom: 'Essentiel', props: { nom: 'Essentiel', prix_mensuel: '49', prix_annuel: '39', recommande: false, elements: ['Site multipage', 'Support email'] }, style: { animation: 'inclinaison-souris' }, enfants: [] },
        { type: 'Plan', nom: 'Croissance', props: { nom: 'Croissance', prix_mensuel: '129', prix_annuel: '99', recommande: true, badge: 'Recommandé', elements: ['Tout Essentiel', 'Agent IA intégré', 'SEO / AEO'] }, style: { animation: 'zoom-3d' }, enfants: [] },
      ];
    }
    else if (type === 'Comparatif') {
      newBlk.props = { titre: 'Comparatif détaillé', colonne_nous: 'Notre plateforme', colonne_autre: 'Solution classique' };
      newBlk.enfants = [
        { type: 'Critere', nom: 'Agent IA', props: { nom: 'Agent IA Supervision', nous: 'Inclus nativement', autre: 'Module payant' }, style: {}, enfants: [] },
      ];
    }
    else if (type === 'Statistiques') {
      newBlk.props = { titre: 'Indicateurs clés', colonnes: 3 };
      newBlk.enfants = [
        { type: 'Metrique', nom: 'Satisfaction', props: { valeur: '98', unite: '%', label: 'Satisfaction client' }, style: {}, enfants: [] },
      ];
    }
    else if (type === 'Partenaires') {
      newBlk.props = { titre: 'Ils nous font confiance', logos: ['Partenaire A', 'Partenaire B', 'Partenaire C'] };
    }
    else if (type === 'Equipe') {
      newBlk.props = { titre: 'Notre équipe', colonnes: 3 };
      newBlk.enfants = [
        { type: 'Membre', nom: 'Camille Laurent', props: { nom: 'Camille Laurent', role: 'Direction', bio: 'Experte en stratégie digitale.' }, style: {}, enfants: [] },
      ];
    }
    else if (type === 'Temoignages') {
      newBlk.props = { titre: 'Retours clients', colonnes: 2 };
      newBlk.enfants = [
        { type: 'Avis', props: { auteur: 'Marc D.', role: 'Dirigeant', commentaire: 'Une hausse nette de nos conversions dès la première semaine.' }, style: {}, enfants: [] },
      ];
    }
    else if (type === 'Legales') newBlk.props = { titre: 'Mentions légales', contenu: 'Raison sociale, SIRET, coordonnées et hébergement.' };
    else if (type === 'Callout') newBlk.props = { titre: 'Information importante', texte: 'Détail utile pour vos visiteurs.' };
    else if (type === 'Avis') newBlk.props = { auteur: 'Client satisfait', role: 'Dirigeant', commentaire: 'Prestation rapide et conforme au devis.' };
    else if (type === 'Produits') newBlk.props = { titre: 'Nos produits & services', colonnes: 3 };
    else if (type === 'Devis') {
      newBlk.props = { titre: 'Simulateur de devis', formule: '50' };
      newBlk.enfants = [{ type: 'Champ', nom: 'quantite', props: { nom: 'quantite', label: 'Quantité', type: 'nombre', defaut: 1 }, style: {}, enfants: [] }];
    }
    else if (type === 'Contact') newBlk.props = { titre: 'Contactez-nous', description: 'Réponse sous 24h ouvrées.', bouton_texte: 'Envoyer' };
    return newBlk;
  };

  const blockMainText = (blk) => {
    const p = blk.props || {};
    if (blk.type === 'Hero') return p.titre || '';
    if (blk.type === 'Titre') return p.texte || '';
    if (blk.type === 'Texte') return p.contenu || p.texte || '';
    if (blk.type === 'Callout') return p.texte || p.contenu || '';
    if (blk.type === 'Avis') return p.commentaire || p.texte || '';
    if (blk.type === 'Legales') return p.contenu || p.titre || '';
    if (['Produits', 'Cartes', 'Grille', 'Carte', 'Devis', 'FAQ', 'Contact', 'Tarifs', 'Comparatif', 'Equipe', 'Statistiques', 'Partenaires', 'Temoignages'].includes(blk.type)) return p.titre || blk.type;
    if (blk.type === 'Liste') return (p.elements || []).join(' · ');
    return p.texte || p.titre || blk.type;
  };

  const updateBlockMainText = (blk, val) => {
    blk.props = blk.props || {};
    if (blk.type === 'Hero') blk.props.titre = val;
    else if (blk.type === 'Titre') blk.props.texte = val;
    else if (blk.type === 'Texte') blk.props.contenu = val;
    else if (blk.type === 'Callout') blk.props.texte = val;
    else if (blk.type === 'Avis') blk.props.commentaire = val;
    else if (blk.type === 'Legales') blk.props.contenu = val;
    else if (['Produits', 'Cartes', 'Grille', 'Carte', 'Devis', 'FAQ', 'Contact', 'Tarifs', 'Comparatif', 'Equipe', 'Statistiques', 'Partenaires', 'Temoignages'].includes(blk.type)) blk.props.titre = val;
    else if (blk.type === 'Liste') blk.props.elements = val.split('·').map((s) => s.trim()).filter(Boolean);
    else blk.props.texte = val;
  };

  const slugify = (txt) => (txt || 'page').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'page';

  // Éditeur Notion Page par Page
  const renderEditor = () => {
    if (!bundle) return;
    const pages = bundle.pages || [];
    if (activePageIdx >= pages.length) activePageIdx = 0;

    const sidebar = document.getElementById('sg-pages-sidebar');
    const prodPageSel = document.getElementById('sg-prod-page');
    sidebar.innerHTML = '';
    if (prodPageSel) prodPageSel.innerHTML = '';

    pages.forEach((p, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      const active = idx === activePageIdx;
      btn.className = `w-full text-left rounded-lg px-3 py-2 text-xs font-medium flex items-center justify-between gap-2 ${active ? 'bg-slate-100 text-slate-900 font-semibold' : 'text-slate-600 hover:bg-slate-50'}`;
      btn.innerHTML = `<span class="truncate">${escapeHtml(p.titre || p.slug)}</span><span class="font-mono text-[10px] opacity-60">${(p.blocs || []).length}</span>`;
      btn.addEventListener('click', () => {
        activePageIdx = idx;
        renderEditor();
      });
      sidebar.appendChild(btn);

      if (prodPageSel) {
        const opt = document.createElement('option');
        opt.value = p.slug;
        opt.textContent = p.titre || p.slug;
        prodPageSel.appendChild(opt);
      }
    });

    const page = pages[activePageIdx];
    const titleInp = document.getElementById('sg-page-title-input');
    const slugInp = document.getElementById('sg-page-slug-input');
    const descInp = document.getElementById('sg-page-desc-input');
    const menuCheck = document.getElementById('sg-page-menu-check');
    const listEl = document.getElementById('sg-blocks-list');
    listEl.innerHTML = '';

    if (!page) return;
    titleInp.value = page.titre || '';
    slugInp.value = page.slug || '';
    descInp.value = page.description || '';
    menuCheck.checked = page.visible_menu !== false;

    (page.blocs || []).forEach((blk, bIdx) => {
      const card = document.createElement('div');
      const indentLevel = Number(blk.indent || 0);
      card.className = 'sg-card p-4 space-y-3 transition-shadow';
      card.style.marginLeft = `${indentLevel * 24}px`;
      card.draggable = true;

      card.addEventListener('dragstart', () => { dragIndex = bIdx; card.classList.add('opacity-50'); });
      card.addEventListener('dragend', () => { dragIndex = null; card.classList.remove('opacity-50'); });
      card.addEventListener('dragover', (e) => e.preventDefault());
      card.addEventListener('drop', (e) => {
        e.preventDefault();
        if (dragIndex === null || dragIndex === bIdx) return;
        pushUndo();
        const [moved] = page.blocs.splice(dragIndex, 1);
        page.blocs.splice(bIdx, 0, moved);
        renderEditor();
        scheduleAutosave();
      });

      const head = document.createElement('div');
      head.className = 'flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500';
      head.innerHTML = `<span class="font-semibold text-slate-800 cursor-grab">⋮⋮ ${escapeHtml(blk.type)}</span>`;

      const controls = document.createElement('div');
      controls.className = 'flex items-center gap-2';

      const animSel = document.createElement('select');
      animSel.className = 'rounded border border-slate-200 px-2 py-1 text-xs bg-white';
      ['aucune', 'glisse-haut', 'apparition', 'cascade', 'fondu', 'inclinaison-souris', 'retourne', 'bascule', 'tourne', 'zoom-3d', 'cube'].forEach((a) => {
        const o = document.createElement('option');
        o.value = a;
        o.textContent = a;
        animSel.appendChild(o);
      });
      animSel.value = blk.style?.animation || blk.props?.animation || 'aucune';
      animSel.addEventListener('change', () => {
        pushUndo();
        blk.style = blk.style || {};
        blk.style.animation = animSel.value;
        scheduleAutosave();
      });

      const mkBtn = (label, onClick, danger = false) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.textContent = label;
        b.className = `rounded border px-2 py-1 text-xs ${danger ? 'border-red-200 text-red-700 hover:bg-red-50' : 'border-slate-200 hover:bg-slate-50'}`;
        b.addEventListener('click', onClick);
        return b;
      };

      controls.appendChild(animSel);
      controls.appendChild(mkBtn('↑', () => {
        if (bIdx === 0) return;
        pushUndo();
        [page.blocs[bIdx - 1], page.blocs[bIdx]] = [page.blocs[bIdx], page.blocs[bIdx - 1]];
        renderEditor();
        scheduleAutosave();
      }));
      controls.appendChild(mkBtn('↓', () => {
        if (bIdx >= page.blocs.length - 1) return;
        pushUndo();
        [page.blocs[bIdx + 1], page.blocs[bIdx]] = [page.blocs[bIdx], page.blocs[bIdx + 1]];
        renderEditor();
        scheduleAutosave();
      }));
      controls.appendChild(mkBtn('Dupliquer', () => {
        pushUndo();
        page.blocs.splice(bIdx + 1, 0, JSON.parse(JSON.stringify(blk)));
        renderEditor();
        scheduleAutosave();
      }));
      controls.appendChild(mkBtn('Supprimer', async () => {
        pushUndo();
        const [removed] = page.blocs.splice(bIdx, 1);
        await apiFetch('/api/dashboard/trash', {
          method: 'POST',
          body: JSON.stringify({ page_slug: page.slug, bloc: removed }),
        });
        renderEditor();
        await persistBundleNow();
        await loadVersionsAndTrash();
      }, true));

      head.appendChild(controls);
      card.appendChild(head);

      const input = document.createElement('textarea');
      input.rows = 2;
      input.className = 'w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600';
      input.value = blockMainText(blk);
      input.addEventListener('input', () => {
        const val = input.value;
        const slashMap = {
          '/titre': 'Titre',
          '/texte': 'Texte',
          '/cartes': 'Cartes',
          '/grille': 'Grille',
          '/produits': 'Produits',
          '/tarifs': 'Tarifs',
          '/comparatif': 'Comparatif',
          '/statistiques': 'Statistiques',
          '/partenaires': 'Partenaires',
          '/equipe': 'Equipe',
          '/temoignages': 'Temoignages',
          '/faq': 'FAQ',
          '/devis': 'Devis',
          '/callout': 'Callout',
          '/avis': 'Avis',
        };
        const trimmed = val.trim().toLowerCase();
        if (slashMap[trimmed]) {
          pushUndo();
          page.blocs[bIdx] = makeDefaultBlock(slashMap[trimmed]);
          renderEditor();
          scheduleAutosave();
          return;
        }
        updateBlockMainText(blk, val);
        scheduleAutosave();
      });
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Tab') {
          e.preventDefault();
          pushUndo();
          blk.indent = e.shiftKey ? Math.max(0, (blk.indent || 0) - 1) : Math.min(3, (blk.indent || 0) + 1);
          renderEditor();
          scheduleAutosave();
        }
      });
      card.appendChild(input);

      if (blk.type === 'Cartes' || blk.type === 'Grille') {
        blk.props = blk.props || {};
        blk.enfants = blk.enfants || [];

        const gridBar = document.createElement('div');
        gridBar.className = 'flex flex-wrap items-center justify-between gap-2 pt-1 text-xs text-slate-600';

        const colWrap = document.createElement('label');
        colWrap.className = 'flex items-center gap-1.5';
        colWrap.innerHTML = '<span>Colonnes :</span>';
        const colSel = document.createElement('select');
        colSel.className = 'rounded border border-slate-200 px-2 py-0.5 text-xs bg-white';
        [1, 2, 3, 4].forEach((n) => {
          const opt = document.createElement('option');
          opt.value = String(n);
          opt.textContent = String(n);
          colSel.appendChild(opt);
        });
        colSel.value = String(blk.props.colonnes || 3);
        colSel.addEventListener('change', () => {
          pushUndo();
          blk.props.colonnes = Number(colSel.value);
          scheduleAutosave();
        });
        colWrap.appendChild(colSel);

        const addChildBtn = document.createElement('button');
        addChildBtn.type = 'button';
        addChildBtn.className = 'rounded border border-slate-200 px-2.5 py-1 text-xs font-medium hover:bg-slate-50';
        addChildBtn.textContent = '+ Ajouter une carte';
        addChildBtn.addEventListener('click', () => {
          pushUndo();
          blk.enfants.push({
            type: 'Carte',
            props: {
              numero: String(blk.enfants.length + 1).padStart(2, '0'),
              titre: 'Nouvelle carte',
              description: 'Décrivez cet élément ici.',
              badge: '',
            },
            style: { animation: 'inclinaison-souris' },
            enfants: [],
          });
          renderEditor();
          scheduleAutosave();
        });

        gridBar.appendChild(colWrap);
        gridBar.appendChild(addChildBtn);
        card.appendChild(gridBar);

        const childrenWrap = document.createElement('div');
        childrenWrap.className = 'grid gap-2 sm:grid-cols-2 pt-1';
        blk.enfants.forEach((child, cIdx) => {
          child.props = child.props || {};
          child.style = child.style || {};
          const sub = document.createElement('div');
          sub.className = 'rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-2 text-xs';

          const subTop = document.createElement('div');
          subTop.className = 'flex items-center justify-between gap-2';

          const numInp = document.createElement('input');
          numInp.type = 'text';
          numInp.placeholder = 'N° (01)';
          numInp.value = child.props.numero || '';
          numInp.className = 'w-16 rounded border border-slate-200 bg-white px-2 py-1 font-mono text-xs';
          numInp.addEventListener('input', () => {
            child.props.numero = numInp.value;
            scheduleAutosave();
          });

          const cAnimSel = document.createElement('select');
          cAnimSel.className = 'rounded border border-slate-200 bg-white px-2 py-1 text-xs';
          ['aucune', 'glisse-haut', 'fondu', 'inclinaison-souris', 'retourne', 'bascule', 'tourne', 'zoom-3d', 'cube'].forEach((a) => {
            const o = document.createElement('option');
            o.value = a;
            o.textContent = a;
            cAnimSel.appendChild(o);
          });
          cAnimSel.value = child.style.animation || child.props.animation || 'inclinaison-souris';
          cAnimSel.addEventListener('change', () => {
            pushUndo();
            child.style.animation = cAnimSel.value;
            scheduleAutosave();
          });

          const delSubBtn = document.createElement('button');
          delSubBtn.type = 'button';
          delSubBtn.className = 'text-xs text-red-600 hover:underline';
          delSubBtn.textContent = 'Supprimer';
          delSubBtn.addEventListener('click', () => {
            pushUndo();
            blk.enfants.splice(cIdx, 1);
            renderEditor();
            scheduleAutosave();
          });

          subTop.appendChild(numInp);
          subTop.appendChild(cAnimSel);
          subTop.appendChild(delSubBtn);

          const cTitleInp = document.createElement('input');
          cTitleInp.type = 'text';
          cTitleInp.placeholder = 'Titre de la carte';
          cTitleInp.value = child.props.titre || '';
          cTitleInp.className = 'w-full rounded border border-slate-200 bg-white px-2 py-1 font-medium text-xs';
          cTitleInp.addEventListener('input', () => {
            child.props.titre = cTitleInp.value;
            scheduleAutosave();
          });

          const cDescInp = document.createElement('textarea');
          cDescInp.rows = 2;
          cDescInp.placeholder = 'Description de la carte...';
          cDescInp.value = child.props.description || child.props.texte || '';
          cDescInp.className = 'w-full rounded border border-slate-200 bg-white px-2 py-1 text-xs';
          cDescInp.addEventListener('input', () => {
            child.props.description = cDescInp.value;
            scheduleAutosave();
          });

          sub.appendChild(subTop);
          sub.appendChild(cTitleInp);
          sub.appendChild(cDescInp);
          childrenWrap.appendChild(sub);
        });
        card.appendChild(childrenWrap);
      }

      if (blk.type === 'Tarifs') {
        blk.enfants = blk.enfants || [];
        const plansWrap = document.createElement('div');
        plansWrap.className = 'grid gap-2 sm:grid-cols-3 pt-1';
        blk.enfants.forEach((pl) => {
          pl.props = pl.props || {};
          const box = document.createElement('div');
          box.className = 'rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-1.5 text-xs';
          const nInp = document.createElement('input');
          nInp.value = pl.props.nom || pl.nom || '';
          nInp.placeholder = 'Nom du plan';
          nInp.className = 'w-full rounded border border-slate-200 bg-white px-2 py-1 font-medium';
          nInp.addEventListener('input', () => { pl.props.nom = nInp.value; scheduleAutosave(); });
          const pRow = document.createElement('div');
          pRow.className = 'grid grid-cols-2 gap-1.5';
          const mInp = document.createElement('input');
          mInp.value = pl.props.prix_mensuel || pl.props.prix || '';
          mInp.placeholder = 'Mensuel';
          mInp.className = 'rounded border border-slate-200 bg-white px-2 py-1 font-mono';
          mInp.addEventListener('input', () => { pl.props.prix_mensuel = mInp.value; scheduleAutosave(); });
          const aInp = document.createElement('input');
          aInp.value = pl.props.prix_annuel || '';
          aInp.placeholder = 'Annuel';
          aInp.className = 'rounded border border-slate-200 bg-white px-2 py-1 font-mono';
          aInp.addEventListener('input', () => { pl.props.prix_annuel = aInp.value; scheduleAutosave(); });
          pRow.appendChild(mInp);
          pRow.appendChild(aInp);
          box.appendChild(nInp);
          box.appendChild(pRow);
          plansWrap.appendChild(box);
        });
        card.appendChild(plansWrap);
      }

      listEl.appendChild(card);
    });
  };

  document.getElementById('sg-page-title-input')?.addEventListener('input', (e) => {
    const page = bundle?.pages?.[activePageIdx];
    if (!page) return;
    page.titre = e.target.value;
    renderEditor();
    scheduleAutosave();
  });
  document.getElementById('sg-page-slug-input')?.addEventListener('change', (e) => {
    const page = bundle?.pages?.[activePageIdx];
    if (!page) return;
    pushUndo();
    page.slug = slugify(e.target.value);
    renderEditor();
    scheduleAutosave();
  });
  document.getElementById('sg-page-desc-input')?.addEventListener('input', (e) => {
    const page = bundle?.pages?.[activePageIdx];
    if (!page) return;
    page.description = e.target.value;
    scheduleAutosave();
  });
  document.getElementById('sg-page-menu-check')?.addEventListener('change', (e) => {
    const page = bundle?.pages?.[activePageIdx];
    if (!page) return;
    pushUndo();
    page.visible_menu = Boolean(e.target.checked);
    scheduleAutosave();
  });

  document.getElementById('sg-new-page-btn')?.addEventListener('click', () => {
    if (!bundle) return;
    pushUndo();
    const num = (bundle.pages?.length || 0) + 1;
    const slug = `nouvelle-page-${num}`;
    bundle.pages = bundle.pages || [];
    bundle.pages.push({
      type: 'Page',
      id: slug,
      slug,
      titre: `Nouvelle page ${num}`,
      description: '',
      mots_cles: [],
      visible_menu: true,
      style: {},
      blocs: [makeDefaultBlock('Hero'), makeDefaultBlock('Texte')],
      sous_pages: [],
    });
    activePageIdx = bundle.pages.length - 1;
    renderEditor();
    scheduleAutosave();
  });

  document.getElementById('sg-delete-page-btn')?.addEventListener('click', () => {
    if (!bundle || (bundle.pages || []).length <= 1) return;
    pushUndo();
    bundle.pages.splice(activePageIdx, 1);
    activePageIdx = Math.max(0, activePageIdx - 1);
    renderEditor();
    scheduleAutosave();
  });

  document.getElementById('sg-add-block-btn')?.addEventListener('click', () => {
    if (!bundle || !bundle.pages.length) return;
    const type = document.getElementById('sg-add-block-type').value;
    pushUndo();
    const page = bundle.pages[activePageIdx];
    if (type === 'Question') {
      let faqBlk = page.blocs.find((b) => b.type === 'FAQ');
      if (!faqBlk) {
        faqBlk = { type: 'FAQ', props: { titre: 'Questions fréquentes' }, style: {}, enfants: [] };
        page.blocs.push(faqBlk);
      }
      faqBlk.enfants.push({
        type: 'Question',
        props: { question: 'Nouvelle question fréquente ?', reponse: 'Réponse claire et directe pour vos clients et les moteurs IA.' },
        style: {},
        enfants: [],
      });
    } else if (type === 'Carte') {
      let gridBlk = page.blocs.find((b) => b.type === 'Cartes' || b.type === 'Grille');
      if (!gridBlk) {
        gridBlk = { type: 'Cartes', props: { titre: 'Nos points forts', colonnes: 3 }, style: {}, enfants: [] };
        page.blocs.push(gridBlk);
      }
      gridBlk.enfants = gridBlk.enfants || [];
      gridBlk.enfants.push({
        type: 'Carte',
        props: {
          numero: String(gridBlk.enfants.length + 1).padStart(2, '0'),
          titre: 'Nouvelle carte',
          description: 'Description de votre carte.',
          badge: '',
        },
        style: { animation: 'inclinaison-souris' },
        enfants: [],
      });
    } else {
      page.blocs.push(makeDefaultBlock(type));
    }
    renderEditor();
    scheduleAutosave();
  });

  // Gestion directe des Produits
  const loadProducts = async () => {
    const { res, data } = await apiFetch('/api/dashboard/products');
    if (!res.ok) return;
    const tbody = document.getElementById('sg-products-tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    const products = data.products || [];
    if (!products.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="px-4 py-6 text-center text-xs text-slate-500">Aucun produit pour le moment. Utilisez le formulaire ci-dessus pour ajouter votre premier produit.</td></tr>';
      return;
    }
    products.forEach((p) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td class="px-4 py-3">
          <input data-pidx="${p.index}" data-pfield="nom" value="${escapeHtml(p.nom)}" class="w-full rounded border border-slate-200 px-2 py-1 text-sm font-medium" />
          <input data-pidx="${p.index}" data-pfield="description" value="${escapeHtml(p.description)}" placeholder="Description" class="mt-1 w-full rounded border border-slate-100 px-2 py-1 text-xs text-slate-600" />
        </td>
        <td class="px-4 py-3"><input data-pidx="${p.index}" data-pfield="categorie" value="${escapeHtml(p.categorie)}" class="w-28 rounded border border-slate-200 px-2 py-1 text-xs" /></td>
        <td class="px-4 py-3"><input data-pidx="${p.index}" data-pfield="prix" value="${escapeHtml(p.prix)}" class="w-24 rounded border border-slate-200 px-2 py-1 font-mono text-xs tabular-nums" /></td>
        <td class="px-4 py-3 text-xs text-slate-500">/${escapeHtml(p.page_slug)}</td>
        <td class="px-4 py-3"><input type="checkbox" data-pidx="${p.index}" data-pfield="disponible" ${p.disponible ? 'checked' : ''} /></td>
        <td class="px-4 py-3 text-right space-x-2 whitespace-nowrap">
          <button type="button" data-save-prod="${p.index}" class="rounded border border-slate-200 px-2.5 py-1 text-xs font-medium hover:bg-slate-50">Mettre à jour</button>
          <button type="button" data-del-prod="${p.index}" class="text-xs text-red-600 hover:underline">Supprimer</button>
        </td>
      `;
      tbody.appendChild(tr);
    });

    tbody.querySelectorAll('button[data-save-prod]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const idx = btn.dataset.saveProd;
        const payload = {};
        tbody.querySelectorAll(`[data-pidx="${idx}"]`).forEach((inp) => {
          payload[inp.dataset.pfield] = inp.type === 'checkbox' ? inp.checked : inp.value;
        });
        const { res: uRes } = await apiFetch(`/api/dashboard/products/${idx}`, {
          method: 'PUT',
          body: JSON.stringify(payload),
        });
        if (uRes.ok) {
          btn.textContent = 'Enregistré';
          await loadBundleOnly();
          setTimeout(() => { btn.textContent = 'Mettre à jour'; }, 1200);
        }
      });
    });

    tbody.querySelectorAll('button[data-del-prod]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const idx = btn.dataset.delProd;
        const { res: dRes } = await apiFetch(`/api/dashboard/products/${idx}`, { method: 'DELETE' });
        if (dRes.ok) {
          await loadProducts();
          await loadBundleOnly();
        }
      });
    });
  };

  document.getElementById('sg-product-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      nom: document.getElementById('sg-prod-nom').value.trim(),
      prix: document.getElementById('sg-prod-prix').value.trim(),
      unite: document.getElementById('sg-prod-unite').value.trim(),
      categorie: document.getElementById('sg-prod-cat').value.trim(),
      page_slug: document.getElementById('sg-prod-page').value || 'accueil',
      description: document.getElementById('sg-prod-desc').value.trim(),
      photo: document.getElementById('sg-prod-photo').value.trim(),
      disponible: true,
    };
    const { res } = await apiFetch('/api/dashboard/products', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      e.target.reset();
      document.getElementById('sg-prod-prix').value = '0.00';
      await loadProducts();
      await loadBundleOnly();
    }
  });

  const loadMediaGallery = async () => {
    const gallery = document.getElementById('sg-media-gallery');
    if (!gallery) return;
    const { res, data } = await apiFetch('/api/dashboard/media');
    if (!res.ok) return;
    const files = data.files || [];
    gallery.innerHTML = files.length ? '' : '<p class="text-xs text-slate-500">Aucun média téléversé pour le moment.</p>';
    files.forEach((f) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'rounded-lg border border-slate-200 p-2 text-left hover:bg-slate-50 space-y-1.5';
      const img = document.createElement('img');
      img.src = f.url;
      img.alt = f.name || 'Média';
      img.className = 'w-full h-24 object-cover rounded';
      const cap = document.createElement('p');
      cap.className = 'font-mono text-[10px] text-slate-600 truncate';
      cap.textContent = f.name || f.url;
      btn.appendChild(img);
      btn.appendChild(cap);
      btn.addEventListener('click', () => {
        const photoInp = document.getElementById('sg-prod-photo');
        if (photoInp) photoInp.value = f.url;
      });
      gallery.appendChild(btn);
    });
  };

  document.getElementById('sg-prod-upload-btn')?.addEventListener('click', () => {
    const fileInp = document.getElementById('sg-prod-photo-file');
    const st = document.getElementById('sg-prod-upload-status');
    const file = fileInp?.files?.[0];
    if (!file) {
      if (st) st.textContent = 'Sélectionnez une image (PNG, JPEG, WebP ou GIF).';
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      if (st) st.textContent = 'Fichier trop volumineux (maximum 2 Mo).';
      return;
    }
    const reader = new FileReader();
    reader.onload = async () => {
      if (st) st.textContent = 'Téléversement sécurisé...';
      const { res, data } = await apiFetch('/api/dashboard/media', {
        method: 'POST',
        body: JSON.stringify({ filename: file.name, data_url: String(reader.result || '') }),
      });
      if (res.ok && data.url) {
        const photoInp = document.getElementById('sg-prod-photo');
        if (photoInp) photoInp.value = data.url;
        if (st) st.textContent = `Téléversé : ${data.url}`;
        await loadMediaGallery();
      } else if (st) {
        st.textContent = data.erreur || 'Échec du téléversement.';
      }
    };
    reader.readAsDataURL(file);
  });

  // Barre des langues & CSV multilingue
  const ensureI18nState = () => {
    if (!bundle) return null;
    if (!bundle.i18n || typeof bundle.i18n !== 'object') {
      bundle.i18n = {
        actif: false,
        langue_defaut: 'fr',
        langues: [
          { code: 'en', nom: 'Anglais' },
          { code: 'fr', nom: 'Français' },
          { code: 'es', nom: 'Espagnol' },
          { code: 'pt', nom: 'Portugais' },
        ],
        entrees: {},
      };
    }
    if (!Array.isArray(bundle.i18n.langues) || !bundle.i18n.langues.length) {
      bundle.i18n.langues = [
        { code: 'en', nom: 'Anglais' },
        { code: 'fr', nom: 'Français' },
      ];
    }
    if (!bundle.i18n.entrees || typeof bundle.i18n.entrees !== 'object') {
      bundle.i18n.entrees = {};
    }
    return bundle.i18n;
  };

  const saveI18nNow = async (feedbackMsg = '') => {
    const i18n = ensureI18nState();
    if (!i18n || !authToken) return;
    saveStatusEl.textContent = 'Sauvegarde langues...';
    const { res } = await apiFetch('/api/dashboard/i18n', {
      method: 'PUT',
      body: JSON.stringify({ i18n }),
    });
    saveStatusEl.textContent = res.ok ? 'Enregistré' : 'Erreur sauvegarde';
    const fb = document.getElementById('sg-i18n-feedback');
    if (fb && feedbackMsg) fb.textContent = res.ok ? feedbackMsg : 'Erreur lors de la sauvegarde.';
  };

  const renderI18n = () => {
    const i18n = ensureI18nState();
    if (!i18n) return;

    const activeChk = document.getElementById('sg-i18n-active');
    const defSel = document.getElementById('sg-i18n-default');
    const thead = document.getElementById('sg-i18n-thead');
    const tbody = document.getElementById('sg-i18n-tbody');
    if (!thead || !tbody) return;

    if (activeChk) activeChk.checked = Boolean(i18n.actif);
    if (defSel) {
      defSel.innerHTML = '';
      i18n.langues.forEach((l) => {
        const opt = document.createElement('option');
        opt.value = l.code;
        opt.textContent = `${l.nom} (${l.code})`;
        defSel.appendChild(opt);
      });
      defSel.value = i18n.langue_defaut || i18n.langues[0]?.code || 'fr';
    }

    thead.innerHTML = '';
    const trHead = document.createElement('tr');
    const thId = document.createElement('th');
    thId.className = 'px-4 py-3 font-medium';
    thId.textContent = 'ID';
    trHead.appendChild(thId);

    i18n.langues.forEach((l) => {
      const th = document.createElement('th');
      th.className = 'px-4 py-3 font-medium';
      th.textContent = `${l.nom} (${l.code})`;
      trHead.appendChild(th);
    });

    const thAct = document.createElement('th');
    thAct.className = 'px-4 py-3 font-medium text-right';
    thAct.textContent = 'Action';
    trHead.appendChild(thAct);
    thead.appendChild(trHead);

    tbody.innerHTML = '';
    const entries = Object.entries(i18n.entrees || {});
    if (!entries.length) {
      const trEmpty = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = i18n.langues.length + 2;
      td.className = 'px-4 py-6 text-center text-slate-500';
      td.textContent = 'Aucune clé CSV pour le moment. Importez un fichier CSV ou ajoutez une clé ID ci-dessus.';
      trEmpty.appendChild(td);
      tbody.appendChild(trEmpty);
      return;
    }

    entries.forEach(([rowId, vals]) => {
      const tr = document.createElement('tr');
      const tdId = document.createElement('td');
      tdId.className = 'px-4 py-2.5 font-mono font-semibold text-slate-800 whitespace-nowrap';
      tdId.textContent = rowId;
      tr.appendChild(tdId);

      i18n.langues.forEach((l) => {
        const td = document.createElement('td');
        td.className = 'px-3 py-2';
        const inp = document.createElement('input');
        inp.type = 'text';
        inp.value = (vals && vals[l.code]) || '';
        inp.placeholder = l.nom;
        inp.className = 'w-full min-w-[140px] rounded border border-slate-200 px-2 py-1 text-xs';
        inp.addEventListener('change', async () => {
          i18n.entrees[rowId] = i18n.entrees[rowId] || {};
          i18n.entrees[rowId][l.code] = inp.value;
          await saveI18nNow(`Clé '${rowId}' mise à jour.`);
        });
        td.appendChild(inp);
        tr.appendChild(td);
      });

      const tdAct = document.createElement('td');
      tdAct.className = 'px-4 py-2 text-right whitespace-nowrap';
      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'text-xs text-red-600 hover:underline';
      delBtn.textContent = 'Supprimer';
      delBtn.addEventListener('click', async () => {
        pushUndo();
        delete i18n.entrees[rowId];
        renderI18n();
        await saveI18nNow(`Clé '${rowId}' supprimée.`);
      });
      tdAct.appendChild(delBtn);
      tr.appendChild(tdAct);
      tbody.appendChild(tr);
    });
  };

  document.getElementById('sg-i18n-active')?.addEventListener('change', async (e) => {
    const i18n = ensureI18nState();
    if (!i18n) return;
    i18n.actif = Boolean(e.target.checked);
    await saveI18nNow(i18n.actif ? 'Barre des langues activée.' : 'Barre des langues désactivée.');
  });

  document.getElementById('sg-i18n-default')?.addEventListener('change', async (e) => {
    const i18n = ensureI18nState();
    if (!i18n) return;
    i18n.langue_defaut = e.target.value;
    await saveI18nNow(`Langue par défaut : ${e.target.value}`);
  });

  document.getElementById('sg-i18n-csv-file')?.addEventListener('change', (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const paste = document.getElementById('sg-i18n-csv-paste');
      if (paste) paste.value = String(reader.result || '');
    };
    reader.readAsText(file, 'utf-8');
  });

  document.getElementById('sg-i18n-import-btn')?.addEventListener('click', async () => {
    const csv = document.getElementById('sg-i18n-csv-paste')?.value.trim() || '';
    const fb = document.getElementById('sg-i18n-feedback');
    if (!csv) {
      if (fb) fb.textContent = 'Sélectionnez ou collez un fichier CSV avant d’importer.';
      return;
    }
    const { res, data } = await apiFetch('/api/dashboard/i18n/csv', {
      method: 'POST',
      body: JSON.stringify({ csv }),
    });
    if (res.ok && data.i18n) {
      bundle.i18n = data.i18n;
      renderI18n();
      if (fb) fb.textContent = `CSV importé : ${Object.keys(data.i18n.entrees || {}).length} clés et ${(data.i18n.langues || []).length} langues.`;
    } else if (fb) {
      fb.textContent = data.erreur || 'Erreur lors de l’import CSV.';
    }
  });

  document.getElementById('sg-i18n-export-btn')?.addEventListener('click', async () => {
    const headers = {};
    if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
    const res = await fetch('/api/dashboard/i18n/csv', { headers });
    if (!res.ok) return;
    const text = await res.text();
    const blob = new Blob([text], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'traductions.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  });

  document.getElementById('sg-i18n-add-lang-btn')?.addEventListener('click', async () => {
    const inp = document.getElementById('sg-i18n-new-lang');
    const raw = (inp?.value || '').trim();
    if (!raw) return;
    const alias = {
      anglais: 'en', english: 'en', en: 'en',
      français: 'fr', francais: 'fr', french: 'fr', fr: 'fr',
      espagnol: 'es', espanol: 'es', spanish: 'es', es: 'es',
      portugais: 'pt', portugues: 'pt', portuguese: 'pt', pt: 'pt',
      allemand: 'de', german: 'de', deutsch: 'de', de: 'de',
      italien: 'it', italian: 'it', italiano: 'it', it: 'it',
      arabe: 'ar', arabic: 'ar', ar: 'ar',
    };
    const code = alias[raw.toLowerCase()] || raw.toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 6) || 'lang';
    const i18n = ensureI18nState();
    if (!i18n.langues.some((l) => l.code === code)) {
      pushUndo();
      i18n.langues.push({ code, nom: raw });
      i18n.actif = true;
      renderI18n();
      await saveI18nNow(`Langue '${raw}' (${code}) ajoutée.`);
    }
    inp.value = '';
  });

  document.getElementById('sg-i18n-add-id-btn')?.addEventListener('click', async () => {
    const inp = document.getElementById('sg-i18n-new-id');
    const id = (inp?.value || '').trim();
    if (!id) return;
    const i18n = ensureI18nState();
    if (!i18n.entrees[id]) {
      pushUndo();
      i18n.entrees[id] = {};
      i18n.langues.forEach((l) => { i18n.entrees[id][l.code] = ''; });
      renderI18n();
      await saveI18nNow(`Clé '${id}' ajoutée.`);
    }
    inp.value = '';
  });

  // Variables Decimal
  const renderVariables = () => {
    if (!bundle) return;
    const tbody = document.getElementById('sg-vars-tbody');
    tbody.innerHTML = '';
    const vars = bundle.variables || {};
    Object.entries(vars).forEach(([k, info]) => {
      const tr = document.createElement('tr');
      const val = typeof info === 'object' ? info.valeur : info;
      const unite = typeof info === 'object' ? (info.unite || '') : '';
      const desc = typeof info === 'object' ? (info.description || '') : '';
      tr.innerHTML = `
        <td class="px-4 py-3 font-mono text-xs font-semibold">${escapeHtml(k)}</td>
        <td class="px-4 py-3"><input data-var="${escapeHtml(k)}" data-field="valeur" value="${escapeHtml(val)}" class="w-28 rounded border border-slate-200 px-2 py-1 font-mono text-xs tabular-nums" /></td>
        <td class="px-4 py-3"><input data-var="${escapeHtml(k)}" data-field="unite" value="${escapeHtml(unite)}" class="w-20 rounded border border-slate-200 px-2 py-1 text-xs" /></td>
        <td class="px-4 py-3"><input data-var="${escapeHtml(k)}" data-field="description" value="${escapeHtml(desc)}" class="w-full rounded border border-slate-200 px-2 py-1 text-xs" /></td>
        <td class="px-4 py-3 text-right"><button type="button" data-del-var="${escapeHtml(k)}" class="text-xs text-red-600 hover:underline">Supprimer</button></td>
      `;
      tbody.appendChild(tr);
    });
    tbody.querySelectorAll('input[data-var]').forEach((inp) => {
      inp.addEventListener('input', () => {
        const vk = inp.dataset.var;
        const vf = inp.dataset.field;
        if (typeof bundle.variables[vk] !== 'object') bundle.variables[vk] = { valeur: String(bundle.variables[vk]) };
        bundle.variables[vk][vf] = inp.value;
        scheduleAutosave();
      });
    });
    tbody.querySelectorAll('button[data-del-var]').forEach((btn) => {
      btn.addEventListener('click', () => {
        pushUndo();
        delete bundle.variables[btn.dataset.delVar];
        renderVariables();
        scheduleAutosave();
      });
    });
  };

  document.getElementById('sg-add-var-btn')?.addEventListener('click', () => {
    const key = `tarif_${Object.keys(bundle.variables || {}).length + 1}`;
    pushUndo();
    bundle.variables[key] = { valeur: '50.00', unite: '€', description: 'Nouveau tarif' };
    renderVariables();
    scheduleAutosave();
  });

  // Audit SEO & AEO
  const loadSeoAudit = async () => {
    const { res, data } = await apiFetch('/api/dashboard/seo-audit');
    if (!res.ok) return;
    document.getElementById('sg-score-seo').textContent = `${data.score_seo}/100`;
    document.getElementById('sg-score-aeo').textContent = `${data.score_aeo}/100`;
    document.getElementById('sg-words-count').textContent = String(data.mots_indexes);
    document.getElementById('sg-faq-count').textContent = String(data.faq_count);

    const renderChecks = (elId, checks) => {
      const ul = document.getElementById(elId);
      ul.innerHTML = '';
      (checks || []).forEach((c) => {
        const li = document.createElement('li');
        li.className = 'flex items-start justify-between gap-3 border-b border-slate-100 pb-2';
        li.innerHTML = `<span class="font-medium text-slate-800">${escapeHtml(c.critere)}</span><span class="text-right text-slate-600">${escapeHtml(c.statut.toUpperCase())} · ${escapeHtml(c.detail)}</span>`;
        ul.appendChild(li);
      });
    };
    renderChecks('sg-seo-checks', data.seo_checks);
    renderChecks('sg-aeo-checks', data.aeo_checks);

    const recsEl = document.getElementById('sg-seo-recs');
    recsEl.innerHTML = '';
    if (!(data.recommandations || []).length) {
      recsEl.innerHTML = '<p class="text-slate-600">Aucune anomalie critique détectée.</p>';
    } else {
      data.recommandations.forEach((r) => {
        const d = document.createElement('div');
        d.className = 'rounded-lg border border-slate-200 p-3 flex items-center justify-between gap-4';
        d.innerHTML = `<span><strong>${escapeHtml(r.type.toUpperCase())} (${escapeHtml(r.priorite)}) :</strong> ${escapeHtml(r.message)}</span>`;
        recsEl.appendChild(d);
      });
    }
  };
  document.getElementById('sg-refresh-seo-btn')?.addEventListener('click', loadSeoAudit);

  // Analytics, Search Console & Social
  const loadMonitoring = async () => {
    const { res, data } = await apiFetch('/api/dashboard/monitoring');
    if (!res.ok) return;
    const ga4El = document.getElementById('sg-ga4-panel');
    if (!data.ga4?.configured) {
      ga4El.innerHTML = `<p>${escapeHtml(data.ga4?.message || 'GA4 non configuré.')}</p><p class="font-mono text-[11px] text-slate-500">Variables serveur requises : GA4_PROPERTY_ID, GOOGLE_ACCESS_TOKEN</p>`;
    } else if (!data.ga4.ok) {
      ga4El.innerHTML = `<p class="text-red-600">Erreur GA4 : ${escapeHtml(JSON.stringify(data.ga4.error))}</p>`;
    } else {
      ga4El.innerHTML = `<p class="font-mono tabular-nums">Utilisateurs: ${data.ga4.totaux.utilisateurs} · Sessions: ${data.ga4.totaux.sessions} · Vues: ${data.ga4.totaux.vues}</p>`;
    }

    const gscEl = document.getElementById('sg-gsc-panel');
    if (!data.gsc?.configured) {
      gscEl.innerHTML = `<p>${escapeHtml(data.gsc?.message || 'Search Console non configurée.')}</p><p class="font-mono text-[11px] text-slate-500">Variables serveur requises : GSC_SITE_URL, GOOGLE_ACCESS_TOKEN</p>`;
    } else if (!data.gsc.ok) {
      gscEl.innerHTML = `<p class="text-red-600">Erreur GSC : ${escapeHtml(JSON.stringify(data.gsc.error))}</p>`;
    } else {
      gscEl.innerHTML = `<p class="font-mono tabular-nums">Clics: ${data.gsc.totaux.clics} · Impressions: ${data.gsc.totaux.impressions}</p>`;
    }

    const socList = document.getElementById('sg-social-list');
    socList.innerHTML = '';
    (data.social_posts || []).forEach((p) => {
      const div = document.createElement('div');
      div.className = 'rounded-lg border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-2';
      div.innerHTML = `<span><strong>${escapeHtml(p.plateforme)}</strong> · ${escapeHtml(p.contenu)}</span><span class="font-mono text-[11px] text-slate-500">${escapeHtml(p.statut)}</span>`;
      socList.appendChild(div);
    });
  };
  document.getElementById('sg-refresh-mon-btn')?.addEventListener('click', loadMonitoring);

  document.getElementById('sg-social-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const plateforme = document.getElementById('sg-social-platform').value;
    const contenu = document.getElementById('sg-social-content').value.trim();
    if (!contenu) return;
    const { res } = await apiFetch('/api/dashboard/social', {
      method: 'POST',
      body: JSON.stringify({ plateforme, contenu }),
    });
    if (res.ok) {
      document.getElementById('sg-social-content').value = '';
      await loadMonitoring();
    }
  });

  // Agent IA Supervision
  const ownerLog = document.getElementById('sg-owner-chat-log');
  const ownerHistory = [];
  const askOwnerAssistant = async (msg) => {
    if (!msg) return;
    const uDiv = document.createElement('div');
    uDiv.className = 'ml-auto max-w-[80%] rounded-xl bg-slate-900 px-4 py-2.5 text-xs text-white';
    uDiv.textContent = msg;
    ownerLog.appendChild(uDiv);
    ownerLog.scrollTop = ownerLog.scrollHeight;

    const { res, data } = await apiFetch('/api/chat/dashboard', {
      method: 'POST',
      body: JSON.stringify({ instruction: msg, historique: ownerHistory }),
    });

    const aDiv = document.createElement('div');
    aDiv.className = 'mr-auto max-w-[90%] rounded-xl border border-slate-200 bg-white p-4 text-xs space-y-3';
    if (!res.ok || !data.ok) {
      aDiv.textContent = data.erreur || 'Erreur lors de l’appel à l’assistant.';
      ownerLog.appendChild(aDiv);
      return;
    }
    ownerHistory.push({ role: 'user', content: msg }, { role: 'assistant', content: data.reponse });
    const p = document.createElement('div');
    p.className = 'leading-relaxed space-y-1';
    renderReportFormatted(p, data.reponse);
    aDiv.appendChild(p);

    if (Array.isArray(data.actions) && data.actions.length) {
      const actWrap = document.createElement('div');
      actWrap.className = 'flex flex-wrap gap-2 pt-1';
      data.actions.forEach((act) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'rounded-lg bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-800';
        btn.textContent = act.label || act.type;
        btn.addEventListener('click', async () => {
          const execRes = await apiFetch('/api/dashboard/actions', {
            method: 'POST',
            body: JSON.stringify({ action: act }),
          });
          if (execRes.res.ok) {
            btn.textContent = `Appliqué : ${act.label || act.type}`;
            btn.disabled = true;
            btn.className = 'rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white';
            await loadAllDashboardData();
          }
        });
        actWrap.appendChild(btn);
      });
      aDiv.appendChild(actWrap);
    }
    ownerLog.appendChild(aDiv);
    ownerLog.scrollTop = ownerLog.scrollHeight;
  };

  document.getElementById('sg-owner-chat-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const inp = document.getElementById('sg-owner-chat-input');
    const msg = inp.value.trim();
    if (!msg) return;
    inp.value = '';
    await askOwnerAssistant(msg);
  });

  document.querySelectorAll('.sg-ai-chip').forEach((chip) => {
    chip.addEventListener('click', () => {
      askOwnerAssistant(chip.dataset.aiPrompt || chip.textContent);
    });
  });

  // Base de connaissance
  const renderKnowledge = () => {
    if (!bundle) return;
    const list = document.getElementById('sg-kb-list');
    list.innerHTML = '';
    (bundle.base_connaissance || []).forEach((item, idx) => {
      const row = document.createElement('div');
      row.className = 'sg-card p-4 flex items-start justify-between gap-4 text-sm';
      const info = document.createElement('div');
      const titleP = document.createElement('p');
      titleP.className = 'font-semibold';
      titleP.textContent = item.titre || '';
      const contP = document.createElement('p');
      contP.className = 'text-xs text-slate-600 mt-1';
      contP.textContent = item.contenu || '';
      info.appendChild(titleP);
      info.appendChild(contP);

      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'text-xs text-red-600 hover:underline shrink-0';
      del.textContent = 'Supprimer';
      del.addEventListener('click', () => {
        pushUndo();
        bundle.base_connaissance.splice(idx, 1);
        renderKnowledge();
        scheduleAutosave();
      });
      row.appendChild(info);
      row.appendChild(del);
      list.appendChild(row);
    });
  };

  document.getElementById('sg-kb-form')?.addEventListener('submit', (e) => {
    e.preventDefault();
    const titre = document.getElementById('sg-kb-title').value.trim();
    const contenu = document.getElementById('sg-kb-content').value.trim();
    if (!titre || !contenu) return;
    pushUndo();
    bundle.base_connaissance = bundle.base_connaissance || [];
    bundle.base_connaissance.push({ titre, contenu, categorie: 'general' });
    document.getElementById('sg-kb-title').value = '';
    document.getElementById('sg-kb-content').value = '';
    renderKnowledge();
    scheduleAutosave();
  });

  const loadVersionsAndTrash = async () => {
    const [vRes, tRes] = await Promise.all([
      apiFetch('/api/dashboard/versions'),
      apiFetch('/api/dashboard/trash'),
    ]);
    const vEl = document.getElementById('sg-versions-list');
    vEl.innerHTML = '';
    (vRes.data.versions || []).forEach((v) => {
      const d = document.createElement('div');
      d.className = 'flex items-center justify-between gap-2 border-b border-slate-100 pb-1.5';
      const span = document.createElement('span');
      span.textContent = `${v.label} · ${v.created_at}`;
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'text-blue-700 hover:underline';
      btn.textContent = 'Restaurer';
      btn.addEventListener('click', async () => {
        await apiFetch(`/api/dashboard/versions/${v.id}/restore`, { method: 'POST' });
        await loadAllDashboardData();
      });
      d.appendChild(span);
      d.appendChild(btn);
      vEl.appendChild(d);
    });

    const tEl = document.getElementById('sg-trash-list');
    tEl.innerHTML = '';
    (tRes.data.items || []).forEach((it) => {
      const d = document.createElement('div');
      d.className = 'flex items-center justify-between gap-2 border-b border-slate-100 pb-1.5';
      const span = document.createElement('span');
      span.textContent = `${it.bloc?.type || 'Bloc'} (${it.page_slug})`;
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'text-blue-700 hover:underline';
      btn.textContent = 'Restaurer';
      btn.addEventListener('click', async () => {
        await apiFetch(`/api/dashboard/trash/${it.id}/restore`, { method: 'POST' });
        await loadAllDashboardData();
      });
      d.appendChild(span);
      d.appendChild(btn);
      tEl.appendChild(d);
    });
  };

  // CRM Leads Inbox + Statut + Notes + Export CSV
  const renderInboxFiltered = () => {
    const q = (document.getElementById('sg-leads-search')?.value || '').trim().toLowerCase();
    const st = document.getElementById('sg-leads-filter')?.value || 'all';
    const matches = (item, textFields) => {
      const statusOk = st === 'all' || (item.statut || 'nouveau') === st;
      if (!statusOk) return false;
      if (!q) return true;
      return textFields.some((f) => String(f || '').toLowerCase().includes(q));
    };

    const mkLeadCard = (leadType, item, headTxt, bodyTxt, extraRight) => {
      const card = document.createElement('div');
      card.className = 'rounded-lg border border-slate-200 p-3.5 space-y-2';

      const top = document.createElement('div');
      top.className = 'flex flex-wrap items-center justify-between gap-2';
      const titleEl = document.createElement('p');
      titleEl.className = 'font-semibold text-slate-900';
      titleEl.textContent = headTxt;

      const right = document.createElement('div');
      right.className = 'flex items-center gap-2';
      if (extraRight) {
        const badge = document.createElement('span');
        badge.className = 'font-mono font-bold tabular-nums text-blue-700';
        badge.textContent = extraRight;
        right.appendChild(badge);
      }
      const sel = document.createElement('select');
      sel.className = 'rounded border border-slate-200 bg-white px-2 py-1 text-xs font-medium';
      ['nouveau', 'contacté', 'converti'].forEach((optVal) => {
        const o = document.createElement('option');
        o.value = optVal;
        o.textContent = optVal.charAt(0).toUpperCase() + optVal.slice(1);
        sel.appendChild(o);
      });
      sel.value = item.statut || 'nouveau';
      sel.addEventListener('change', async () => {
        item.statut = sel.value;
        await apiFetch(`/api/dashboard/leads/${leadType}/${item.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ statut: sel.value, notes: item.notes || '' }),
        });
      });
      right.appendChild(sel);

      top.appendChild(titleEl);
      top.appendChild(right);
      card.appendChild(top);

      if (bodyTxt) {
        const msgEl = document.createElement('p');
        msgEl.className = 'text-slate-600';
        msgEl.textContent = bodyTxt;
        card.appendChild(msgEl);
      }

      const notesRow = document.createElement('div');
      notesRow.className = 'flex items-center gap-2 pt-1';
      const noteInp = document.createElement('input');
      noteInp.type = 'text';
      noteInp.value = item.notes || '';
      noteInp.placeholder = 'Note de suivi interne...';
      noteInp.className = 'flex-1 rounded border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs';
      noteInp.addEventListener('change', async () => {
        item.notes = noteInp.value;
        await apiFetch(`/api/dashboard/leads/${leadType}/${item.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ statut: sel.value, notes: noteInp.value }),
        });
      });
      const dateSpan = document.createElement('span');
      dateSpan.className = 'font-mono text-[10px] text-slate-400 shrink-0';
      dateSpan.textContent = String(item.created_at || '').slice(0, 10);
      notesRow.appendChild(noteInp);
      notesRow.appendChild(dateSpan);
      card.appendChild(notesRow);
      return card;
    };

    const mEl = document.getElementById('sg-messages-list');
    const msgs = (cachedInbox.messages || []).filter((m) => matches(m, [m.nom, m.email, m.sujet, m.message]));
    mEl.innerHTML = msgs.length ? '' : '<p class="text-slate-500">Aucun message correspondant.</p>';
    msgs.forEach((m) => mEl.appendChild(mkLeadCard('message', m, `${m.nom} (${m.email}) — ${m.sujet || 'Contact'}`, m.message, '')));

    const qEl = document.getElementById('sg-quotes-list');
    const quotes = (cachedInbox.quotes || []).filter((it) => matches(it, [it.titre, it.client_nom, it.client_email]));
    qEl.innerHTML = quotes.length ? '' : '<p class="text-slate-500">Aucun devis correspondant.</p>';
    quotes.forEach((it) => qEl.appendChild(mkLeadCard('quote', it, `${it.titre} · ${it.client_nom || 'Visiteur'} (${it.client_email || '—'})`, '', `${it.resultat} ${it.devise}`)));
  };

  const loadInbox = async () => {
    const { data } = await apiFetch('/api/dashboard/inbox');
    cachedInbox = { messages: data.messages || [], quotes: data.quotes || [] };
    renderInboxFiltered();
  };

  document.getElementById('sg-leads-search')?.addEventListener('input', renderInboxFiltered);
  document.getElementById('sg-leads-filter')?.addEventListener('change', renderInboxFiltered);
  document.getElementById('sg-export-leads-csv')?.addEventListener('click', async () => {
    const headers = {};
    if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
    const res = await fetch('/api/dashboard/leads/export.csv', { headers });
    if (!res.ok) return;
    const text = await res.text();
    const blob = new Blob([text], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'leads_sitegenai.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  });

  // Paramètres, 2FA, Admins & Sauvegardes DB
  const loadSettingsTab = async () => {
    const [sRes, aRes, bRes] = await Promise.all([
      apiFetch('/api/dashboard/settings'),
      apiFetch('/api/dashboard/admins'),
      apiFetch('/api/dashboard/backups'),
    ]);

    if (sRes.res.ok) {
      const d = sRes.data;
      document.getElementById('sg-set-ai-provider').value = d.chatbot?.fournisseur || 'gemini';
      document.getElementById('sg-set-ai-model').value = d.chatbot?.modele || 'gemini-4-hydrogen';
      document.getElementById('sg-set-emailing-provider').value = d.integrations?.emailing_provider || 'brevo';
      document.getElementById('sg-set-ga4-id').value = d.analytics?.ga4_measurement_id || '';
      document.getElementById('sg-set-meta-pixel').value = d.integrations?.meta_pixel_id || '';
      document.getElementById('sg-set-gtm-id').value = d.integrations?.tag_manager_id || '';
    }

    const admEl = document.getElementById('sg-admins-list');
    if (admEl && aRes.res.ok) {
      admEl.innerHTML = '';
      (aRes.data.admins || []).forEach((u) => {
        const row = document.createElement('div');
        row.className = 'flex items-center justify-between gap-2 border-b border-slate-100 pb-2';
        row.innerHTML = `<span><strong>${escapeHtml(u.nom)}</strong> (${escapeHtml(u.email)}) · <span class="font-mono">${escapeHtml(u.role)}</span>${u.totp_enabled ? ' · 2FA' : ''}</span>`;
        if (!currentUser || u.id !== currentUser.id) {
          const del = document.createElement('button');
          del.type = 'button';
          del.className = 'text-red-600 hover:underline';
          del.textContent = 'Retirer';
          del.addEventListener('click', async () => {
            await apiFetch(`/api/dashboard/admins/${u.id}`, { method: 'DELETE' });
            await loadSettingsTab();
          });
          row.appendChild(del);
        }
        admEl.appendChild(row);
      });
    }

    const bkEl = document.getElementById('sg-backups-list');
    if (bkEl && bRes.res.ok) {
      bkEl.innerHTML = '';
      const bks = bRes.data.backups || [];
      if (!bks.length) {
        bkEl.innerHTML = '<p class="text-slate-500">Aucune sauvegarde manuelle créée pour le moment.</p>';
      } else {
        bks.forEach((b) => {
          const row = document.createElement('div');
          row.className = 'flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2';
          const info = document.createElement('span');
          info.textContent = `${b.label} · ${Math.max(1, Math.round((b.size_bytes || 0) / 1024))} Ko · ${String(b.created_at || '').slice(0, 16)}`;
          const btns = document.createElement('div');
          btns.className = 'flex items-center gap-3';
          const dlBtn = document.createElement('button');
          dlBtn.type = 'button';
          dlBtn.className = 'text-slate-700 hover:underline';
          dlBtn.textContent = 'Télécharger JSON';
          dlBtn.addEventListener('click', async () => {
            const headers = {};
            if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
            const r = await fetch(`/api/dashboard/backups/${b.id}/download`, { headers });
            if (!r.ok) return;
            const txt = await r.text();
            const blob = new Blob([txt], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `sitegenai_backup_${b.id}.json`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            URL.revokeObjectURL(url);
          });
          const rstBtn = document.createElement('button');
          rstBtn.type = 'button';
          rstBtn.className = 'text-blue-700 font-medium hover:underline';
          rstBtn.textContent = 'Restaurer';
          rstBtn.addEventListener('click', async () => {
            await apiFetch(`/api/dashboard/backups/${b.id}/restore`, { method: 'POST' });
            await loadAllDashboardData();
          });
          btns.appendChild(dlBtn);
          btns.appendChild(rstBtn);
          row.appendChild(info);
          row.appendChild(btns);
          bkEl.appendChild(row);
        });
      }
    }
  };

  document.getElementById('sg-2fa-setup-btn')?.addEventListener('click', async () => {
    const fb = document.getElementById('sg-sec-feedback');
    const { res, data } = await apiFetch('/api/auth/2fa/setup', { method: 'POST' });
    if (!res.ok) {
      if (fb) fb.textContent = data.erreur || 'Erreur 2FA.';
      return;
    }
    document.getElementById('sg-2fa-setup-box')?.classList.remove('hidden');
    document.getElementById('sg-2fa-secret-val').textContent = data.secret || '';
    document.getElementById('sg-2fa-uri-val').textContent = data.otpauth_uri || '';
  });

  document.getElementById('sg-2fa-enable-btn')?.addEventListener('click', async () => {
    const code = (document.getElementById('sg-2fa-confirm-code')?.value || '').trim();
    const fb = document.getElementById('sg-sec-feedback');
    const { res, data } = await apiFetch('/api/auth/2fa/enable', {
      method: 'POST',
      body: JSON.stringify({ totp_code: code }),
    });
    if (fb) fb.textContent = res.ok ? 'Double authentification 2FA activée avec succès.' : (data.erreur || 'Code invalide.');
    if (res.ok) {
      document.getElementById('sg-2fa-setup-box')?.classList.add('hidden');
      await loadOverview();
      await loadSettingsTab();
    }
  });

  document.getElementById('sg-revoke-sessions-btn')?.addEventListener('click', async () => {
    const fb = document.getElementById('sg-sec-feedback');
    const { res, data } = await apiFetch('/api/auth/sessions/revoke', { method: 'POST' });
    if (res.ok && data.token) {
      authToken = data.token;
      if (fb) fb.textContent = 'Toutes les autres sessions actives ont été révoquées.';
    }
  });

  document.getElementById('sg-admin-invite-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      nom: document.getElementById('sg-adm-nom').value.trim(),
      email: document.getElementById('sg-adm-email').value.trim(),
      password: document.getElementById('sg-adm-pw').value,
      role: 'admin',
    };
    const { res, data } = await apiFetch('/api/dashboard/admins', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    const fb = document.getElementById('sg-sec-feedback');
    if (res.ok) {
      e.target.reset();
      await loadSettingsTab();
    } else if (fb) {
      fb.textContent = data.erreur || 'Erreur lors de la création.';
    }
  });

  document.getElementById('sg-settings-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      chatbot: {
        fournisseur: document.getElementById('sg-set-ai-provider').value,
        modele: document.getElementById('sg-set-ai-model').value.trim(),
      },
      analytics: {
        ga4_measurement_id: document.getElementById('sg-set-ga4-id').value.trim(),
      },
      integrations: {
        emailing_provider: document.getElementById('sg-set-emailing-provider').value,
        meta_pixel_id: document.getElementById('sg-set-meta-pixel').value.trim(),
        tag_manager_id: document.getElementById('sg-set-gtm-id').value.trim(),
      },
      gemini_api_key: document.getElementById('sg-set-gemini-key').value.trim(),
      openai_api_key: document.getElementById('sg-set-openai-key').value.trim(),
      webhook_leads_url: document.getElementById('sg-set-webhook-leads').value.trim(),
    };
    const { res } = await apiFetch('/api/dashboard/settings', {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
    const fb = document.getElementById('sg-settings-feedback');
    if (fb) fb.textContent = res.ok ? 'Paramètres enregistrés.' : 'Erreur sauvegarde.';
    document.getElementById('sg-set-gemini-key').value = '';
    document.getElementById('sg-set-openai-key').value = '';
  });

  document.getElementById('sg-create-backup-btn')?.addEventListener('click', async () => {
    const { res } = await apiFetch('/api/dashboard/backups', {
      method: 'POST',
      body: JSON.stringify({ label: `Sauvegarde manuelle ${new Date().toLocaleString('fr-FR')}` }),
    });
    if (res.ok) await loadSettingsTab();
  });

  const loadBundleOnly = async () => {
    const { res, data } = await apiFetch('/api/dashboard/bundle');
    if (res.ok && data.bundle) {
      bundle = data.bundle;
      renderEditor();
      renderI18n();
      renderVariables();
      renderKnowledge();
    }
  };

  const loadAllDashboardData = async () => {
    await loadBundleOnly();
    await Promise.all([
      loadOverview(),
      loadProducts(),
      loadMediaGallery(),
      loadSeoAudit(),
      loadMonitoring(),
      loadVersionsAndTrash(),
      loadInbox(),
      loadSettingsTab(),
    ]);
  };

  initAuth();
})();
'''
