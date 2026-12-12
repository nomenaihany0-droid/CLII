"""Vanilla JavaScript uniquement pour le site public (Scroll Reveal, 3D, Tarifs Mensuel/Annuel, Devis, Contact, Chatbot, Telemetry)."""

SITE_JS_TEMPLATE = r'''(function () {
  'use strict';

  document.documentElement.classList.add('sg-js-ready');

  const getConsent = () => {
    try { return localStorage.getItem('sg_consent'); } catch (_) { return null; }
  };
  const hasConsent = () => getConsent() === 'accepted';

  // Identifiant visiteur anonyme par session navigateur (respectueux RGPD)
  const getVisitorId = () => {
    try {
      let vid = sessionStorage.getItem('sg_vid');
      if (!vid) {
        vid = 'v-' + Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
        sessionStorage.setItem('sg_vid', vid);
      }
      return vid;
    } catch (_) {
      return 'v-anon';
    }
  };

  const detectSource = () => {
    try {
      const qs = new URLSearchParams(window.location.search);
      const utm = qs.get('utm_source');
      if (utm) return utm.toLowerCase();
      if (document.referrer) {
        const refHost = new URL(document.referrer).hostname;
        if (refHost && refHost !== window.location.hostname) return refHost;
      }
    } catch (err) {
      console.warn("Source de trafic non résolue :", err);
    }
    return 'direct';
  };

  let ga4Loaded = false;
  const loadGa4IfConsented = () => {
    if (ga4Loaded || !hasConsent()) return;
    const ga4Id = (document.body?.dataset?.ga4Id || '').trim();
    if (!ga4Id || !/^G-[A-Z0-9]+$/i.test(ga4Id)) return;
    ga4Loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', ga4Id, { anonymize_ip: true });
    const s = document.createElement('script');
    s.async = true;
    s.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(ga4Id)}`;
    document.head.appendChild(s);
  };

  const trackEvent = (eventType, meta = {}) => {
    if (!hasConsent()) return;
    try {
      const payload = JSON.stringify({
        event_type: eventType,
        page_path: window.location.pathname || '/',
        source: detectSource(),
        visitor_id: getVisitorId(),
        meta,
      });
      if (navigator.sendBeacon) {
        const blob = new Blob([payload], { type: 'application/json' });
        navigator.sendBeacon('/api/track', blob);
      } else {
        fetch('/api/track', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: payload,
          keepalive: true,
        }).catch((err) => {
          console.warn("Télémétrie ignorée :", err);
        });
      }
    } catch (err) {
      console.warn("Suivi événement impossible :", err);
    }
  };

  // Bandeau consentement RGPD avant tout suivi analytics
  const rgpdBanner = document.getElementById('sg-rgpd-banner');
  const rgpdAccept = document.getElementById('sg-rgpd-accept');
  const rgpdDecline = document.getElementById('sg-rgpd-decline');
  if (rgpdBanner && !getConsent()) {
    rgpdBanner.classList.remove('hidden');
  }
  if (rgpdAccept) {
    rgpdAccept.addEventListener('click', () => {
      try {
        localStorage.setItem('sg_consent', 'accepted');
      } catch (err) {
        console.warn("Consentement RGPD non persisté :", err);
      }
      rgpdBanner?.classList.add('hidden');
      loadGa4IfConsented();
      trackEvent('page_view');
    });
  }
  if (rgpdDecline) {
    rgpdDecline.addEventListener('click', () => {
      try {
        localStorage.setItem('sg_consent', 'declined');
      } catch (err) {
        console.warn("Refus RGPD non persisté :", err);
      }
      rgpdBanner?.classList.add('hidden');
    });
  }

  // Enregistrement page_view + GA4 uniquement si consentement accordé
  if (hasConsent()) {
    loadGa4IfConsented();
    trackEvent('page_view');
  }
  window.addEventListener('error', (err) => {
    trackEvent('js_error', { message: String(err.message || 'JS Error').slice(0, 140) });
  });

  // 1. Menu mobile responsive
  const menuBtn = document.getElementById('sg-mobile-menu-btn');
  const mobileMenu = document.getElementById('sg-mobile-menu');
  if (menuBtn && mobileMenu) {
    menuBtn.addEventListener('click', () => {
      const open = !mobileMenu.classList.contains('hidden');
      mobileMenu.classList.toggle('hidden', open);
      menuBtn.setAttribute('aria-expanded', String(!open));
    });
  }

  // 1b. Bascule Thème Clair/Sombre
  const themeBtn = document.getElementById('sg-theme-toggle');
  if (themeBtn) {
    try {
      const savedTheme = localStorage.getItem('sg_theme');
      if (savedTheme === 'sombre') document.documentElement.classList.add('dark');
      else if (savedTheme === 'clair') document.documentElement.classList.remove('dark');
    } catch (err) {
      console.warn("Lecture du thème local impossible :", err);
    }
    themeBtn.addEventListener('click', () => {
      const isDark = document.documentElement.classList.toggle('dark');
      try {
        localStorage.setItem('sg_theme', isDark ? 'sombre' : 'clair');
      } catch (err) {
        console.warn("Sauvegarde du thème impossible :", err);
      }
    });
  }

  // 1c. Barre des langues (changement de langue dynamique)
  const langSwitcher = document.getElementById('sg-lang-switcher');
  if (langSwitcher) {
    langSwitcher.addEventListener('change', () => {
      const code = langSwitcher.value;
      const basePath = langSwitcher.dataset.currentPath || window.location.pathname || '/';
      window.location.href = `${basePath}?lang=${encodeURIComponent(code)}`;
    });
  }

  // 2. Scroll Reveal & compteurs + Effets 3D CSS + Vanilla JS
  const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const revealEls = Array.from(document.querySelectorAll('.sg-reveal'));

  const animateCounter = (el) => {
    if (el.dataset.sgCounted) return;
    el.dataset.sgCounted = '1';
    const raw = (el.dataset.sgCount || '').trim();
    const match = raw.match(/^([+-]?)(\d+(?:[.,]\d+)?)/);
    if (!match || reduceMotion) return;
    const prefix = match[1] || '';
    const numStr = match[2];
    const target = parseFloat(numStr.replace(',', '.'));
    if (isNaN(target) || target <= 0) return;
    const fullPrefixNum = prefix + numStr;
    const suffix = el.textContent.replace(fullPrefixNum, '').trim();
    const hasDecimal = numStr.includes('.') || numStr.includes(',');
    const duration = 700;
    const start = performance.now();
    const step = (now) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      const val = target * eased;
      const formatted = hasDecimal ? val.toFixed(1) : String(Math.round(val));
      el.textContent = suffix ? `${prefix}${formatted}${suffix}` : `${prefix}${formatted}`;
      if (p < 1) requestAnimationFrame(step);
      else el.textContent = suffix ? `${prefix}${numStr}${suffix}` : `${prefix}${numStr}`;
    };
    requestAnimationFrame(step);
  };

  if (reduceMotion || !('IntersectionObserver' in window)) {
    revealEls.forEach((el) => el.classList.add('sg-revealed'));
    document.querySelectorAll('[data-sg-count]').forEach(animateCounter);
  } else {
    const revealVisible = () => {
      const limit = (window.innerHeight || 900) + 60;
      revealEls.forEach((el) => {
        if (el.classList.contains('sg-revealed')) return;
        const rect = el.getBoundingClientRect();
        if (rect.top <= limit) {
          el.classList.add('sg-revealed');
          el.querySelectorAll('[data-sg-count]').forEach(animateCounter);
        }
      });
    };
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('sg-revealed');
          entry.target.querySelectorAll('[data-sg-count]').forEach(animateCounter);
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.01, rootMargin: '60px 0px 60px 0px' });

    revealEls.forEach((el, idx) => {
      el.style.setProperty('--sg-delay', `${Math.min(idx * 40, 220)}ms`);
      const rect = el.getBoundingClientRect();
      if (rect.top < window.innerHeight * 0.98) {
        el.classList.add('sg-revealed');
        el.querySelectorAll('[data-sg-count]').forEach(animateCounter);
      } else {
        observer.observe(el);
      }
    });
    window.addEventListener('scroll', revealVisible, { passive: true });
  }

  if (!reduceMotion) {
    document.querySelectorAll('.sg-anim-inclinaison-souris').forEach((card) => {
      let rafId = null;
      card.addEventListener('mousemove', (e) => {
        if (rafId) cancelAnimationFrame(rafId);
        rafId = requestAnimationFrame(() => {
          const rect = card.getBoundingClientRect();
          const x = (e.clientX - rect.left) / rect.width - 0.5;
          const y = (e.clientY - rect.top) / rect.height - 0.5;
          card.style.setProperty('--sg-rx', `${(-y * 8).toFixed(2)}deg`);
          card.style.setProperty('--sg-ry', `${(x * 10).toFixed(2)}deg`);
          card.style.setProperty('--sg-tz', '12px');
        });
      });
      card.addEventListener('mouseleave', () => {
        if (rafId) cancelAnimationFrame(rafId);
        card.style.setProperty('--sg-rx', '0deg');
        card.style.setProperty('--sg-ry', '0deg');
        card.style.setProperty('--sg-tz', '0px');
      });
    });

    document.querySelectorAll('[data-sg-trigger="clic"]').forEach((el) => {
      el.addEventListener('click', () => {
        el.classList.toggle('sg-is-active');
      });
    });
  }

  // 2b. Sélecteur Mensuel / Annuel sur Tarifs
  document.querySelectorAll('.sg-pricing-section').forEach((section) => {
    const buttons = section.querySelectorAll('.sg-billing-btn');
    const prices = section.querySelectorAll('.sg-plan-price');
    buttons.forEach((btn) => {
      btn.addEventListener('click', () => {
        const mode = btn.dataset.billing === 'annuel' ? 'annuel' : 'mensuel';
        buttons.forEach((b) => {
          const active = b === btn;
          b.setAttribute('aria-pressed', String(active));
          b.classList.toggle('text-white', active);
          b.classList.toggle('opacity-80', !active);
          b.style.backgroundColor = active ? 'var(--sg-accent)' : 'transparent';
        });
        prices.forEach((pEl) => {
          const nextVal = pEl.dataset[mode];
          if (nextVal !== undefined) pEl.textContent = nextVal;
        });
        trackEvent('cta_click', { cta: `billing_${mode}` });
      });
    });
  });

  // Suivi clics CTA
  document.querySelectorAll('[data-sg-cta]').forEach((el) => {
    el.addEventListener('click', () => {
      trackEvent('cta_click', { cta: el.dataset.sgCta || 'cta' });
    });
  });

  // 3. Simulateurs de Devis (calcul Decimal exact côté serveur)
  document.querySelectorAll('.sg-devis-form').forEach((form) => {
    const resultEl = form.querySelector('.sg-devis-result');
    const feedbackEl = form.querySelector('.sg-devis-feedback');

    const collectFields = () => {
      const champs = {};
      form.querySelectorAll('input[name], select[name]').forEach((input) => {
        if (input.name === 'client_nom' || input.name === 'client_email') return;
        champs[input.name] = input.value;
      });
      return champs;
    };

    const previewQuote = async () => {
      const formule = form.dataset.formule || '';
      if (!formule) return;
      try {
        const res = await fetch('/api/devis/calculer', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ formule, champs: collectFields() }),
        });
        const data = await res.json();
        if (res.ok && data.resultat !== undefined && resultEl) {
          resultEl.textContent = `${data.resultat} ${data.symbole || '€'}`;
        }
      } catch (err) {
        console.warn("Calcul aperçu devis indisponible :", err);
        if (resultEl && !resultEl.textContent) resultEl.textContent = '—';
      }
    };

    form.querySelectorAll('input, select').forEach((el) => {
      if (el.name !== 'client_nom' && el.name !== 'client_email') {
        el.addEventListener('input', previewQuote);
        el.addEventListener('change', previewQuote);
      }
    });
    previewQuote();

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const formule = form.dataset.formule || '';
      const titre = form.dataset.titre || 'Devis';
      const nom = form.querySelector('[name="client_nom"]')?.value || '';
      const email = form.querySelector('[name="client_email"]')?.value || '';
      if (feedbackEl) {
        feedbackEl.classList.remove('hidden');
        feedbackEl.textContent = 'Enregistrement du devis exact...';
      }
      try {
        const res = await fetch('/api/devis', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            titre,
            formule,
            champs: collectFields(),
            client_nom: nom,
            client_email: email,
          }),
        });
        const data = await res.json();
        if (res.ok && data.snapshot) {
          if (resultEl) resultEl.textContent = `${data.snapshot.resultat} ${data.symbole || '€'}`;
          if (feedbackEl) feedbackEl.textContent = `Devis #${data.id} enregistré (${data.snapshot.resultat} ${data.symbole || '€'}).`;
          trackEvent('form_submit', { form: 'devis' });
        } else if (feedbackEl) {
          feedbackEl.textContent = data.erreur?.message || 'Erreur lors du calcul.';
        }
      } catch (err) {
        if (feedbackEl) feedbackEl.textContent = 'Connexion au serveur impossible.';
      }
    });
  });

  // 4. Formulaire Contact + détection démarrage/abandon
  const contactForm = document.getElementById('sg-contact-form');
  if (contactForm) {
    const fb = document.getElementById('sg-contact-feedback');
    let formStarted = false;
    let formSubmitted = false;

    contactForm.addEventListener('input', () => {
      if (!formStarted) {
        formStarted = true;
        trackEvent('form_start', { form: 'contact' });
      }
    });

    window.addEventListener('pagehide', () => {
      if (formStarted && !formSubmitted) {
        trackEvent('form_abandon', { form: 'contact' });
      }
    });

    contactForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = Object.fromEntries(new FormData(contactForm).entries());
      if (fb) fb.textContent = 'Envoi en cours...';
      try {
        const res = await fetch('/api/contact', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (res.ok && data.ok) {
          formSubmitted = true;
          contactForm.reset();
          trackEvent('form_submit', { form: 'contact' });
          if (fb) fb.textContent = 'Message envoyé avec succès. Nous vous répondrons rapidement.';
        } else if (fb) {
          fb.textContent = data.erreur || 'Vérifiez les champs du formulaire.';
        }
      } catch (_) {
        if (fb) fb.textContent = 'Erreur réseau lors de l’envoi.';
      }
    });
  }

  // 5. Bulle Chatbot IA Visiteur
  const toggleBtn = document.getElementById('sg-chat-toggle');
  const closeBtn = document.getElementById('sg-chat-close');
  const panel = document.getElementById('sg-chat-panel');
  const chatForm = document.getElementById('sg-chat-form');
  const chatInput = document.getElementById('sg-chat-input');
  const messagesBox = document.getElementById('sg-chat-messages');
  const history = [];

  const appendBubble = (role, text) => {
    if (!messagesBox) return;
    const div = document.createElement('div');
    div.className = role === 'user'
      ? 'ml-auto max-w-[85%] rounded-xl px-3 py-2 text-xs text-white'
      : 'mr-auto max-w-[90%] rounded-xl border p-3 text-xs leading-relaxed whitespace-pre-wrap';
    if (role === 'user') {
      div.style.backgroundColor = 'var(--sg-accent)';
    } else {
      div.style.borderColor = 'var(--sg-border)';
    }
    div.textContent = text;
    messagesBox.appendChild(div);
    messagesBox.scrollTop = messagesBox.scrollHeight;
  };

  const sendVisitorQuestion = async (q) => {
    if (!q.trim()) return;
    appendBubble('user', q);
    const loading = document.createElement('div');
    loading.className = 'text-xs opacity-60 italic';
    loading.textContent = 'Analyse du site en cours...';
    messagesBox.appendChild(loading);
    messagesBox.scrollTop = messagesBox.scrollHeight;

    try {
      const activeLang = document.documentElement.dataset.sgLang || 'fr';
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q, historique: history, lang: activeLang }),
      });
      const data = await res.json();
      loading.remove();
      if (res.ok && data.ok) {
        history.push({ role: 'user', content: q }, { role: 'assistant', content: data.reponse });
        appendBubble('assistant', data.reponse);
      } else {
        appendBubble('assistant', data.erreur || 'Assistant indisponible.');
      }
    } catch (_) {
      loading.remove();
      appendBubble('assistant', 'Erreur de connexion avec le serveur.');
    }
  };

  if (toggleBtn && panel) {
    toggleBtn.addEventListener('click', () => {
      panel.classList.toggle('hidden');
      if (!panel.classList.contains('hidden') && chatInput) chatInput.focus();
    });
  }
  if (closeBtn && panel) {
    closeBtn.addEventListener('click', () => panel.classList.add('hidden'));
  }
  if (chatForm && chatInput) {
    chatForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const q = chatInput.value.trim();
      if (!q) return;
      chatInput.value = '';
      sendVisitorQuestion(q);
    });
  }
  document.querySelectorAll('.sg-chat-sug').forEach((btn) => {
    btn.addEventListener('click', () => {
      sendVisitorQuestion(btn.textContent || '');
    });
  });
})();
'''
