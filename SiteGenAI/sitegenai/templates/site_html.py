"""Template Jinja2 responsive (Tailwind CSS + Animations 2D/3D + Schema.org SEO/AEO) du site public."""

SITE_HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="{{ active_lang | default(site.get('langue', 'fr')) }}" data-sg-lang="{{ active_lang | default(site.get('langue', 'fr')) }}" class="{{ 'dark' if theme.get('mode') == 'sombre' else '' }}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{{ page_title }}</title>
  <meta name="description" content="{{ page_description }}" />
  {% if page_keywords %}<meta name="keywords" content="{{ page_keywords }}" />{% endif %}
  <link rel="canonical" href="{{ canonical_url }}" />
  {% if i18n_actif and langues %}
  {% for lang_item in langues %}
  <link rel="alternate" hreflang="{{ lang_item.code }}" href="{{ current_path }}?lang={{ lang_item.code }}" />
  {% endfor %}
  {% endif %}
  <meta property="og:title" content="{{ page_title }}" />
  <meta property="og:description" content="{{ page_description }}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{{ canonical_url }}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{{ page_title }}" />
  <meta name="twitter:description" content="{{ page_description }}" />

  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  <link rel="manifest" href="/manifest.webmanifest" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="{{ fonts_url }}" rel="stylesheet" />

  <style>{{ css_variables | safe }}</style>
  <link rel="stylesheet" href="/static/css/sitegenai.css" />
  <link rel="stylesheet" href="/static/css/animations3d.css" />

  {% for schema in json_ld_list %}
  <script type="application/ld+json">{{ schema | tojson | safe }}</script>
  {% endfor %}
</head>
<body class="min-h-screen antialiased selection:bg-blue-600/15" data-ga4-id="{{ analytics.get('ga4_measurement_id', '') }}" style="background-color: var(--sg-bg); color: var(--sg-text); font-family: var(--sg-font-body);">
  <a href="#main-content" class="sg-skip-link">Aller au contenu principal</a>

  <!-- Barre de navigation 3 zones (Marque · Liens · Actions) -->
  <header class="sticky top-0 z-40 border-b backdrop-blur-md" style="background-color: color-mix(in srgb, var(--sg-surface) 90%, transparent); border-color: var(--sg-border);">
    <div class="mx-auto flex max-w-6xl items-center justify-between gap-6 px-4 py-3.5 sm:px-6">
      <a href="{{ '/' + ('?lang=' + active_lang if i18n_actif else '') }}" class="font-display text-lg font-bold tracking-tight whitespace-nowrap shrink-0" style="font-family: var(--sg-font-display);">
        {{ site.get('nom', 'Site') }}
      </a>

      <nav aria-label="Navigation principale" class="hidden md:flex items-center gap-6 text-sm font-medium opacity-80">
        {% for nav_page in nav_pages[:5] %}
        {% set nav_href = ('/' if loop.first and nav_page.slug == 'accueil' else '/' + nav_page.slug) + ('?lang=' + active_lang if i18n_actif else '') %}
        <a href="{{ nav_href }}"
           class="hover:opacity-100 transition-opacity whitespace-nowrap shrink-0 pb-0.5 {{ 'font-semibold opacity-100 border-b-2' if nav_page.slug == current_page.slug else '' }}"
           style="{{ 'border-color: var(--sg-accent);' if nav_page.slug == current_page.slug else '' }}">
          {{ nav_page.titre }}
        </a>
        {% endfor %}
      </nav>

      <div class="flex items-center gap-2.5 shrink-0">
        {% if i18n_actif and langues %}
        <div id="sg-lang-bar" class="flex items-center shrink-0">
          <select id="sg-lang-switcher" aria-label="{{ ui.get('lang_label', 'Langue') }}"
                  data-current-path="{{ current_path }}"
                  class="rounded-lg border px-2.5 py-1.5 text-xs font-medium bg-transparent cursor-pointer whitespace-nowrap shrink-0"
                  style="border-color: var(--sg-border);">
            {% for lang_item in langues %}
            <option value="{{ lang_item.code }}" {{ 'selected' if lang_item.code == active_lang else '' }} style="color: #0f172a; background: #ffffff;">
              {{ lang_item.nom }}
            </option>
            {% endfor %}
          </select>
        </div>
        {% endif %}
        <button id="sg-theme-toggle" type="button" aria-label="Basculer le thème clair/sombre"
                class="inline-flex h-9 w-9 items-center justify-center rounded-lg border text-xs transition-colors hover:opacity-80 shrink-0"
                style="border-color: var(--sg-border); background-color: var(--sg-surface);">
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"/>
          </svg>
        </button>
        <a href="{{ contact_cta_href | default('#contact') }}"
           data-sg-cta="header_contact"
           class="sg-btn-primary hidden sm:inline-flex px-4 py-2 text-xs whitespace-nowrap shrink-0">
          {{ ui.get('contact_cta', 'Nous contacter') }}
        </a>
        <button id="sg-mobile-menu-btn" type="button" aria-label="Ouvrir le menu" aria-expanded="false"
                class="md:hidden inline-flex h-10 w-10 items-center justify-center rounded-lg border"
                style="border-color: var(--sg-border);">
          <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" d="M4 7h16M4 12h16M4 17h16"/>
          </svg>
        </button>
      </div>
    </div>

    <!-- Menu mobile -->
    <div id="sg-mobile-menu" class="hidden md:hidden border-t px-4 py-3 space-y-2" style="background-color: var(--sg-surface); border-color: var(--sg-border);">
      {% for nav_page in nav_pages %}
      {% set m_href = ('/' if loop.first and nav_page.slug == 'accueil' else '/' + nav_page.slug) + ('?lang=' + active_lang if i18n_actif else '') %}
      <a href="{{ m_href }}"
         class="block rounded-md px-3 py-2.5 text-sm font-medium">
        {{ nav_page.titre }}
      </a>
      {% endfor %}
      {% if i18n_actif and langues %}
      <div class="flex flex-wrap gap-2 px-3 py-2 border-t" style="border-color: var(--sg-border);">
        {% for lang_item in langues %}
        <a href="{{ current_path }}?lang={{ lang_item.code }}"
           class="rounded-md border px-2.5 py-1 text-xs {{ 'font-bold underline' if lang_item.code == active_lang else 'opacity-75' }}"
           style="border-color: var(--sg-border);">
          {{ lang_item.nom }}
        </a>
        {% endfor %}
      </div>
      {% endif %}
      <a href="{{ contact_cta_href | default('#contact') }}" class="block rounded-md px-3 py-2.5 text-sm font-semibold" style="color: var(--sg-accent);">{{ ui.get('contact_cta', 'Nous contacter') }}</a>
    </div>
  </header>

  <main id="main-content" class="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-14 space-y-16">
    {% for bloc in rendered_blocks %}
      {% set anim_cls = bloc.anim_class %}
      {% set props = bloc.props %}

      {% if bloc.type == 'Hero' %}
      <section class="sg-reveal {{ anim_cls }}"
               data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-elevated overflow-hidden p-8 sm:p-12 lg:p-14 grid gap-10 lg:grid-cols-12 lg:items-center">
          <div class="lg:col-span-7 flex flex-col justify-center space-y-6">
            {% if site.get('slogan') %}
            <p class="font-mono text-xs font-semibold uppercase tracking-widest opacity-70" style="color: var(--sg-accent);">{{ site.get('nom', '') }}</p>
            {% endif %}
            <h1 class="font-display font-bold tracking-tight text-balance leading-[1.08]"
                style="font-size: clamp(2.25rem, 4.4vw, 3.65rem); font-family: var(--sg-font-display);">
              {{ props.get('titre', site.get('nom', '')) }}
            </h1>
            {% if props.get('sous_titre') %}
            <p class="text-base sm:text-lg leading-relaxed opacity-85 max-w-2xl">{{ props.get('sous_titre') }}</p>
            {% endif %}
            {% if props.get('texte') %}
            <p class="text-sm sm:text-base leading-relaxed opacity-75 max-w-2xl">{{ props.get('texte') }}</p>
            {% endif %}
            <div class="pt-2 flex flex-wrap items-center gap-3.5">
              {% if props.get('bouton_texte') %}
              <a href="{{ props.get('bouton_lien', contact_cta_href | default('#contact')) }}"
                 data-sg-cta="hero_primary"
                 class="sg-btn-primary px-6 py-3.5 text-sm whitespace-nowrap shrink-0">
                <span>{{ props.get('bouton_texte') }}</span>
                <span aria-hidden="true">→</span>
              </a>
              {% endif %}
              {% if props.get('bouton_secondaire_texte') %}
              <a href="{{ props.get('bouton_secondaire_lien', '#contact') }}"
                 data-sg-cta="hero_secondary"
                 class="sg-btn-secondary px-5 py-3.5 text-sm whitespace-nowrap shrink-0">
                {{ props.get('bouton_secondaire_texte') }}
              </a>
              {% endif %}
            </div>
            {% if props.get('badges') or props.get('metriques') %}
            <div class="pt-4 border-t grid grid-cols-2 sm:grid-cols-3 gap-4 text-xs" style="border-color: var(--sg-border);">
              {% for m_item in (props.get('metriques') or props.get('badges') or [])[:3] %}
              <div class="space-y-0.5">
                <p class="font-medium opacity-85">{{ m_item }}</p>
              </div>
              {% endfor %}
            </div>
            {% endif %}
          </div>
          <div class="lg:col-span-5">
            {% if bloc.image_url %}
            <div class="h-full min-h-[260px] lg:min-h-[340px] overflow-hidden rounded-xl border" style="border-color: var(--sg-border);">
              <img src="{{ bloc.image_url }}" alt="{{ props.get('titre', site.get('nom', '')) }}"
                   referrerpolicy="no-referrer"
                   class="h-full w-full object-cover" />
            </div>
            {% else %}
            <div class="flex h-full min-h-[280px] flex-col justify-between rounded-xl border p-7 relative overflow-hidden"
                 style="border-color: var(--sg-accent-border); background: linear-gradient(145deg, var(--sg-accent-soft), var(--sg-surface));">
              <div class="flex items-center justify-between text-xs font-mono opacity-75">
                <span>{{ site.get('type_organisation', 'Entreprise') }}</span>
                <span>{{ site.get('domaine', '') | replace('https://', '') | replace('http://', '') }}</span>
              </div>
              <div class="my-8 space-y-3">
                <p class="font-display text-2xl font-bold tracking-tight leading-snug">{{ site.get('slogan', '') }}</p>
                <p class="text-sm opacity-75 leading-relaxed">{{ site.get('description', '') }}</p>
              </div>
              <div class="pt-4 border-t flex flex-wrap items-center justify-between gap-2 text-xs opacity-75" style="border-color: var(--sg-border);">
                <span>{{ site.get('adresse') or site.get('email', '') }}</span>
                {% if site.get('telephone') %}<span class="font-mono">{{ site.get('telephone') }}</span>{% endif %}
              </div>
            </div>
            {% endif %}
          </div>
        </div>
      </section>

      {% elif bloc.type == 'Partenaires' %}
      <section class="sg-reveal space-y-5 {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-8 space-y-5">
          {% if props.get('titre') %}
          <p class="text-center font-mono text-xs font-semibold uppercase tracking-widest opacity-65">{{ props.get('titre') }}</p>
          {% endif %}
          <div class="sg-logo-strip items-center">
            {% if bloc.enfants_resolus %}
              {% for part in bloc.enfants_resolus %}
              <div class="rounded-lg border px-4 py-3 text-center transition-colors" style="border-color: var(--sg-border); background-color: var(--sg-bg);">
                <p class="font-display text-sm font-semibold tracking-tight">{{ part.props.get('nom') or part.nom }}</p>
                {% if part.props.get('secteur') %}<p class="text-[11px] opacity-65 mt-0.5">{{ part.props.get('secteur') }}</p>{% endif %}
              </div>
              {% endfor %}
            {% else %}
              {% for logo_nom in props.get('logos', []) %}
              <div class="rounded-lg border px-4 py-3 text-center" style="border-color: var(--sg-border); background-color: var(--sg-bg);">
                <p class="font-display text-sm font-semibold tracking-tight">{{ logo_nom }}</p>
              </div>
              {% endfor %}
            {% endif %}
          </div>
        </div>
      </section>

      {% elif bloc.type == 'Statistiques' %}
      <section class="sg-reveal space-y-6 {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        {% if props.get('titre') or props.get('sous_titre') %}
        <div class="space-y-1.5 max-w-3xl">
          {% if props.get('sous_titre') %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ props.get('sous_titre') }}</p>{% endif %}
          {% if props.get('titre') %}<h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ props.get('titre') }}</h2>{% endif %}
        </div>
        {% endif %}
        {% set scols = bloc.colonnes_grid | default(4) %}
        <div class="sg-3d-inner grid gap-5 sm:grid-cols-2 {% if scols == 2 %}lg:grid-cols-2{% elif scols == 3 %}lg:grid-cols-3{% else %}lg:grid-cols-4{% endif %}">
          {% for met in bloc.enfants_resolus %}
          {% set mp = met.props %}
          <div class="sg-surface-card p-6 space-y-2">
            <p class="font-mono text-3xl sm:text-4xl font-bold tracking-tight tabular-nums" style="color: var(--sg-accent);" data-sg-count="{{ mp.get('valeur', '') }}">
              {{ mp.get('valeur', '') }}{{ mp.get('unite', '') }}
            </p>
            <p class="font-display text-sm font-semibold">{{ mp.get('label') or met.nom }}</p>
            {% if mp.get('detail') %}<p class="text-xs opacity-70 leading-relaxed">{{ mp.get('detail') }}</p>{% endif %}
          </div>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Titre' %}
      <section class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner space-y-2 max-w-3xl">
          {% set lvl = props.get('niveau', 2) | int %}
          <h{{ lvl if lvl in [1,2,3,4] else 2 }} class="font-display text-2xl sm:text-3xl font-bold tracking-tight text-balance" style="font-family: var(--sg-font-display);">
            {{ props.get('texte', '') }}
          </h{{ lvl if lvl in [1,2,3,4] else 2 }}>
          {% if props.get('sous_titre') %}
          <p class="text-base opacity-75 leading-relaxed">{{ props.get('sous_titre') }}</p>
          {% endif %}
        </div>
      </section>

      {% elif bloc.type == 'Texte' %}
      <section class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner max-w-3xl text-base leading-relaxed opacity-90 space-y-2">
          {% if props.get('titre') %}<h3 class="font-display text-xl font-semibold">{{ props.get('titre') }}</h3>{% endif %}
          <p>{{ props.get('contenu_resolu') or props.get('contenu') or props.get('texte', '') }}</p>
        </div>
      </section>

      {% elif bloc.type == 'Liste' %}
      <section class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-8 space-y-4">
          {% if props.get('titre') %}
          <h2 class="font-display text-xl font-semibold tracking-tight">{{ props.get('titre') }}</h2>
          {% endif %}
          <ul class="grid gap-3 sm:grid-cols-2 text-sm sm:text-base">
            {% for item in props.get('elements_resolus', props.get('elements', [])) %}
            <li class="flex items-start gap-3">
              <span class="mt-2 h-1.5 w-1.5 rounded-full shrink-0" style="background-color: var(--sg-accent);"></span>
              <span>{{ item }}</span>
            </li>
            {% endfor %}
          </ul>
        </div>
      </section>

      {% elif bloc.type == 'Image' %}
      <figure class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card overflow-hidden">
          {% if bloc.image_url %}
          <img src="{{ bloc.image_url }}" alt="{{ props.get('titre') or site.get('nom', '') }}" loading="lazy"
               referrerpolicy="no-referrer" class="w-full max-h-[460px] object-cover" />
          {% endif %}
          {% if props.get('legende') %}
          <figcaption class="px-5 py-3 text-xs opacity-70 border-t" style="border-color: var(--sg-border);">{{ props.get('legende') }}</figcaption>
          {% endif %}
        </div>
      </figure>

      {% elif bloc.type == 'Bouton' %}
      <div class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <a href="{{ props.get('lien', '#contact') }}"
           data-sg-cta="inline_button"
           class="sg-3d-inner sg-btn-primary px-5 py-2.5 text-sm whitespace-nowrap shrink-0">
          {{ props.get('texte') or props.get('label', 'Découvrir') }}
        </a>
      </div>

      {% elif bloc.type == 'Produits' %}
      <section class="sg-reveal space-y-6">
        {% if props.get('titre') %}
        <div class="space-y-1.5 max-w-3xl">
          {% if props.get('sous_titre') %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ props.get('sous_titre') }}</p>{% endif %}
          <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ props.get('titre') }}</h2>
          {% if props.get('description') %}<p class="text-sm sm:text-base opacity-75">{{ props.get('description') }}</p>{% endif %}
        </div>
        {% endif %}
        {% set pcols = bloc.colonnes_grid | default(3) %}
        <div class="grid gap-6 sm:grid-cols-2 {% if pcols == 1 %}lg:grid-cols-1{% elif pcols == 2 %}lg:grid-cols-2{% elif pcols == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %}">
          {% for prod in bloc.enfants_resolus %}
          {% set pp = prod.props %}
          {% if pp.get('disponible', True) != False %}
          <article class="flex flex-col {{ prod.anim_class }}"
                   style="--sg-delay: {{ loop.index0 * 60 }}ms;"
                   data-sg-trigger="{{ prod.style.get('declencheur', 'survol') }}">
            <div class="sg-3d-inner sg-surface-card p-6 flex-1 flex flex-col justify-between gap-4">
              <div class="space-y-3">
                {% if prod.image_url %}
                <div class="aspect-[4/3] overflow-hidden rounded-lg border" style="border-color: var(--sg-border);">
                  <img src="{{ prod.image_url }}" alt="{{ pp.get('nom', '') }}" loading="lazy" referrerpolicy="no-referrer" class="h-full w-full object-cover" />
                </div>
                {% endif %}
                <div class="flex items-baseline justify-between gap-3">
                  <h3 class="font-display text-lg font-semibold tracking-tight">{{ pp.get('nom') or prod.nom }}</h3>
                  <span class="font-mono text-base font-bold tabular-nums shrink-0" style="color: var(--sg-accent);">
                    {{ prod.prix_resolu }} {{ site.get('symbole_devise', '€') }}{% if pp.get('unite') %} / {{ pp.get('unite') }}{% endif %}
                  </span>
                </div>
                {% if pp.get('categorie') %}
                <div class="text-xs opacity-65">{{ pp.get('categorie') }}{% if pp.get('badge') %} · {{ pp.get('badge') }}{% endif %}</div>
                {% endif %}
                {% if pp.get('description') %}
                <p class="text-sm leading-relaxed opacity-80">{{ pp.get('description_resolue', pp.get('description')) }}</p>
                {% endif %}
              </div>
              {% if pp.get('bouton_texte') %}
              <div class="pt-2">
                <a href="{{ pp.get('bouton_lien', contact_cta_href | default('#contact')) }}"
                   data-sg-cta="product_{{ loop.index }}"
                   class="text-xs font-semibold hover:underline underline-offset-4" style="color: var(--sg-accent);">
                  {{ pp.get('bouton_texte') }} →
                </a>
              </div>
              {% endif %}
            </div>
          </article>
          {% endif %}
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type in ['Cartes', 'Grille'] %}
      <section class="sg-reveal space-y-6 {{ anim_cls }}"
               data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        {% if props.get('titre') or props.get('sous_titre_resolu') or props.get('description_resolue') %}
        <div class="space-y-1.5 max-w-3xl">
          {% if props.get('sous_titre_resolu') %}
          <p class="font-mono text-xs font-semibold uppercase tracking-wider opacity-80" style="color: var(--sg-accent);">{{ props.get('sous_titre_resolu') }}</p>
          {% endif %}
          {% if props.get('titre') %}
          <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight" style="font-family: var(--sg-font-display);">{{ props.get('titre') }}</h2>
          {% endif %}
          {% if props.get('description_resolue') %}
          <p class="text-sm sm:text-base leading-relaxed opacity-75">{{ props.get('description_resolue') }}</p>
          {% endif %}
        </div>
        {% endif %}
        {% set gcols = bloc.colonnes_grid | default(3) %}
        <div class="grid gap-6 sm:grid-cols-2 {% if gcols == 1 %}lg:grid-cols-1{% elif gcols == 2 %}lg:grid-cols-2{% elif gcols == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %}">
          {% for card in bloc.enfants_resolus %}
          {% set cp = card.props %}
          <article class="flex flex-col {{ card.anim_class }}"
                   style="--sg-delay: {{ loop.index0 * 60 }}ms;"
                   data-sg-trigger="{{ card.style.get('declencheur', 'survol') }}">
            <div class="sg-3d-inner sg-surface-card p-6 flex-1 flex flex-col justify-between gap-4">
              <div class="space-y-3">
                {% if card.image_url %}
                <div class="aspect-[16/10] overflow-hidden rounded-lg border" style="border-color: var(--sg-border);">
                  <img src="{{ card.image_url }}" alt="{{ cp.get('titre_resolu', '') }}" loading="lazy" referrerpolicy="no-referrer" class="h-full w-full object-cover" />
                </div>
                {% endif %}
                {% if cp.get('numero') or cp.get('badge') or cp.get('icone') %}
                <div class="flex items-center justify-between gap-2 text-xs">
                  <div class="flex items-center gap-2">
                    {% if cp.get('numero') %}
                    <span class="font-mono text-sm font-bold tabular-nums" style="color: var(--sg-accent);">{{ cp.get('numero') }}</span>
                    {% endif %}
                    {% if cp.get('icone') %}
                    <span class="font-mono text-xs opacity-75">{{ cp.get('icone') }}</span>
                    {% endif %}
                  </div>
                  {% if cp.get('badge') %}
                  <span class="rounded border px-2 py-0.5 font-mono text-[11px] font-medium opacity-85" style="border-color: var(--sg-border);">{{ cp.get('badge') }}</span>
                  {% endif %}
                </div>
                {% endif %}
                {% if cp.get('titre_resolu') %}
                <h3 class="font-display text-lg font-semibold tracking-tight">{{ cp.get('titre_resolu') }}</h3>
                {% endif %}
                {% if cp.get('sous_titre_resolu') %}
                <p class="text-xs font-medium opacity-70">{{ cp.get('sous_titre_resolu') }}</p>
                {% endif %}
                {% if cp.get('description_resolue') %}
                <p class="text-sm leading-relaxed opacity-80">{{ cp.get('description_resolue') }}</p>
                {% endif %}
                {% if cp.get('elements_resolus') %}
                <ul class="space-y-2 pt-1 text-sm opacity-85">
                  {% for el in cp.get('elements_resolus', []) %}
                  <li class="flex items-start gap-2.5">
                    <span class="mt-2 h-1.5 w-1.5 rounded-full shrink-0" style="background-color: var(--sg-accent);"></span>
                    <span>{{ el }}</span>
                  </li>
                  {% endfor %}
                </ul>
                {% endif %}
              </div>
              {% if cp.get('bouton_texte') or cp.get('bouton_lien') or cp.get('lien') %}
              <div class="pt-2">
                <a href="{{ cp.get('bouton_lien') or cp.get('lien') or '#contact' }}"
                   data-sg-cta="card_{{ loop.index }}"
                   class="inline-flex items-center gap-1.5 text-xs font-semibold hover:underline underline-offset-4"
                   style="color: var(--sg-accent);">
                  <span>{{ cp.get('bouton_texte') or 'Découvrir →' }}</span>
                </a>
              </div>
              {% endif %}
            </div>
          </article>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Tarifs' %}
      <section id="tarifs" class="sg-reveal sg-pricing-section space-y-8 {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="flex flex-wrap items-end justify-between gap-6">
          <div class="space-y-1.5 max-w-2xl">
            {% if props.get('sous_titre') %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ props.get('sous_titre') }}</p>{% endif %}
            <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ props.get('titre', 'Des formules adaptées à votre croissance') }}</h2>
            {% if props.get('description') %}<p class="text-sm sm:text-base opacity-75">{{ props.get('description') }}</p>{% endif %}
          </div>
          <div class="sg-pricing-switch inline-flex items-center rounded-xl border p-1 text-xs font-semibold"
               role="group" aria-label="Périodicité de facturation"
               style="background-color: var(--sg-surface); border-color: var(--sg-border);">
            <button type="button" data-billing="mensuel" aria-pressed="true"
                    class="sg-billing-btn rounded-lg px-4 py-2 transition-colors text-white"
                    style="background-color: var(--sg-accent);">
              {{ props.get('label_mensuel') or ui.get('monthly', 'Mensuel') }}
            </button>
            <button type="button" data-billing="annuel" aria-pressed="false"
                    class="sg-billing-btn rounded-lg px-4 py-2 transition-colors opacity-80 hover:opacity-100">
              {{ props.get('label_annuel') or ui.get('yearly', 'Annuel') }}{% if props.get('remise_annuelle') %} ({{ props.get('remise_annuelle') }}){% endif %}
            </button>
          </div>
        </div>

        {% set tcols = bloc.colonnes_grid | default(3) %}
        <div class="grid gap-6 sm:grid-cols-2 {% if tcols == 1 %}lg:grid-cols-1{% elif tcols == 2 %}lg:grid-cols-2{% elif tcols == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %} items-stretch">
          {% for plan in bloc.enfants_resolus %}
          {% set pp = plan.props %}
          {% set is_rec = pp.get('recommande', False) %}
          <article class="flex flex-col {{ plan.anim_class }}" data-sg-trigger="{{ plan.style.get('declencheur', 'survol') }}">
            <div class="sg-3d-inner sg-surface-card flex-1 flex flex-col justify-between p-7 space-y-6"
                 style="{{ 'border: 2px solid var(--sg-accent); background: linear-gradient(180deg, var(--sg-accent-soft) 0%, var(--sg-surface) 38%);' if is_rec else '' }}">
              <div class="space-y-4">
                <div class="flex items-center justify-between gap-2">
                  <h3 class="font-display text-lg font-bold tracking-tight">{{ pp.get('nom') or plan.nom }}</h3>
                  {% if is_rec or pp.get('badge') %}
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded border"
                        style="{{ 'border-color: var(--sg-accent); color: var(--sg-accent);' if is_rec else 'border-color: var(--sg-border);' }}">
                    {{ pp.get('badge') or ui.get('recommended', 'Recommandée') }}
                  </span>
                  {% endif %}
                </div>
                {% if pp.get('cible') or pp.get('description') %}
                <p class="text-xs opacity-75 leading-relaxed">{{ pp.get('description') or pp.get('cible') }}</p>
                {% endif %}
                <div class="pt-1 flex items-baseline gap-1.5">
                  <span class="sg-plan-price font-mono text-3xl sm:text-4xl font-bold tracking-tight tabular-nums"
                        data-mensuel="{{ pp.get('prix_mensuel') or pp.get('prix', '0') }}"
                        data-annuel="{{ pp.get('prix_annuel') or pp.get('prix_mensuel') or pp.get('prix', '0') }}">
                    {{ pp.get('prix_mensuel') or pp.get('prix', '0') }}
                  </span>
                  <span class="text-sm font-medium opacity-70">{{ site.get('symbole_devise', '€') }} / {{ pp.get('unite', 'mois') }}</span>
                </div>
                {% if pp.get('elements_resolus') %}
                <ul class="space-y-2.5 pt-3 border-t text-sm" style="border-color: var(--sg-border);">
                  {% for feat in pp.get('elements_resolus', []) %}
                  <li class="flex items-start gap-2.5">
                    <span class="font-bold shrink-0" style="color: var(--sg-accent);">✓</span>
                    <span class="opacity-85">{{ feat }}</span>
                  </li>
                  {% endfor %}
                </ul>
                {% endif %}
              </div>
              <a href="{{ pp.get('bouton_lien', contact_cta_href | default('#contact')) }}"
                 data-sg-cta="plan_{{ pp.get('nom') or plan.nom }}"
                 class="{{ 'sg-btn-primary' if is_rec else 'sg-btn-secondary' }} w-full py-3 px-4 text-xs">
                {{ pp.get('bouton_texte', 'Choisir cette formule') }}
              </a>
            </div>
          </article>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Comparatif' %}
      <section class="sg-reveal space-y-6 {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="space-y-1.5 max-w-3xl">
          {% if props.get('sous_titre') %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ props.get('sous_titre') }}</p>{% endif %}
          {% if props.get('titre') %}<h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ props.get('titre') }}</h2>{% endif %}
          {% if props.get('description') %}<p class="text-sm opacity-75">{{ props.get('description') }}</p>{% endif %}
        </div>
        <div class="sg-3d-inner sg-surface-card overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="border-b text-xs uppercase tracking-wider opacity-75" style="border-color: var(--sg-border);">
              <tr>
                <th class="px-6 py-4 font-semibold">Critère</th>
                <th class="px-6 py-4 font-bold" style="color: var(--sg-accent);">{{ props.get('colonne_nous') or site.get('nom', 'Notre solution') }}</th>
                <th class="px-6 py-4 font-medium">{{ props.get('colonne_autre', 'Approche classique') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y" style="border-color: var(--sg-border);">
              {% for crit in bloc.enfants_resolus %}
              {% set crp = crit.props %}
              <tr>
                <td class="px-6 py-4">
                  <p class="font-medium">{{ crp.get('nom') or crit.nom }}</p>
                  {% if crp.get('detail') %}<p class="text-xs opacity-65 mt-0.5">{{ crp.get('detail') }}</p>{% endif %}
                </td>
                <td class="px-6 py-4 font-semibold" style="color: var(--sg-accent);">{{ crp.get('nous', 'Inclus') }}</td>
                <td class="px-6 py-4 opacity-70">{{ crp.get('autre', 'Optionnel') }}</td>
              </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
      </section>

      {% elif bloc.type == 'Equipe' %}
      <section class="sg-reveal space-y-6 {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="space-y-1.5 max-w-3xl">
          {% if props.get('sous_titre') %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ props.get('sous_titre') }}</p>{% endif %}
          {% if props.get('titre') %}<h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ props.get('titre') }}</h2>{% endif %}
          {% if props.get('description') %}<p class="text-sm opacity-75">{{ props.get('description') }}</p>{% endif %}
        </div>
        {% set ecols = bloc.colonnes_grid | default(3) %}
        <div class="grid gap-6 sm:grid-cols-2 {% if ecols == 2 %}lg:grid-cols-2{% elif ecols == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %}">
          {% for mem in bloc.enfants_resolus %}
          {% set mp = mem.props %}
          <article class="flex flex-col {{ mem.anim_class }}" data-sg-trigger="{{ mem.style.get('declencheur', 'survol') }}">
            <div class="sg-3d-inner sg-surface-card p-6 flex-1 space-y-4">
              <div class="flex items-center gap-4">
                {% if mem.image_url %}
                <img src="{{ mem.image_url }}" alt="{{ mp.get('nom') or mem.nom }}" loading="lazy" referrerpolicy="no-referrer" class="h-14 w-14 rounded-full object-cover border" style="border-color: var(--sg-border);" />
                {% else %}
                <div class="h-14 w-14 rounded-full flex items-center justify-center font-display text-lg font-bold text-white shrink-0" style="background-color: var(--sg-accent);">
                  {{ (mp.get('nom') or mem.nom or 'A')[:1] }}
                </div>
                {% endif %}
                <div>
                  <h3 class="font-display text-base font-bold">{{ mp.get('nom') or mem.nom }}</h3>
                  {% if mp.get('role') %}<p class="text-xs font-medium" style="color: var(--sg-accent);">{{ mp.get('role') }}</p>{% endif %}
                </div>
              </div>
              {% if mp.get('bio') %}<p class="text-sm opacity-80 leading-relaxed">{{ mp.get('bio') }}</p>{% endif %}
              {% if mp.get('specialite') %}<p class="font-mono text-[11px] opacity-65">{{ mp.get('specialite') }}</p>{% endif %}
            </div>
          </article>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Temoignages' %}
      <section class="sg-reveal space-y-6 {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="space-y-1.5 max-w-3xl">
          {% if props.get('sous_titre') %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ props.get('sous_titre') }}</p>{% endif %}
          {% if props.get('titre') %}<h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ props.get('titre') }}</h2>{% endif %}
        </div>
        {% set t_cols = bloc.colonnes_grid | default(3) %}
        <div class="grid gap-6 sm:grid-cols-2 {% if t_cols == 2 %}lg:grid-cols-2{% else %}lg:grid-cols-3{% endif %}">
          {% for av in bloc.enfants_resolus %}
          {% set ap = av.props %}
          <article class="flex flex-col {{ av.anim_class }}" data-sg-trigger="{{ av.style.get('declencheur', 'survol') }}">
            <div class="sg-3d-inner sg-surface-card p-6 flex-1 flex flex-col justify-between gap-4">
              <p class="text-sm sm:text-base leading-relaxed">« {{ ap.get('commentaire') or ap.get('texte', '') }} »</p>
              <div class="pt-3 border-t text-xs opacity-75 flex flex-wrap items-center justify-between gap-2" style="border-color: var(--sg-border);">
                <div>
                  <span class="font-semibold opacity-100">{{ ap.get('auteur', 'Client') }}</span>
                  {% if ap.get('role') or ap.get('entreprise') %}
                  <span> · {{ ap.get('role', '') }}{% if ap.get('role') and ap.get('entreprise') %}, {% endif %}{{ ap.get('entreprise', '') }}</span>
                  {% endif %}
                </div>
                {% if ap.get('resultat') %}<span class="font-mono font-semibold" style="color: var(--sg-accent);">{{ ap.get('resultat') }}</span>{% endif %}
              </div>
            </div>
          </article>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Legales' %}
      <section class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-10 space-y-5 max-w-4xl">
          <h2 class="font-display text-2xl font-bold tracking-tight">{{ props.get('titre', 'Informations légales') }}</h2>
          <div class="text-sm leading-relaxed opacity-85 space-y-3 whitespace-pre-line">{{ props.get('contenu', '') }}</div>
          <div class="pt-4 border-t grid gap-3 sm:grid-cols-2 text-xs opacity-75" style="border-color: var(--sg-border);">
            {% if props.get('editeur') or site.get('raison_sociale') or site.get('nom') %}
            <p><strong>Éditeur :</strong> {{ props.get('editeur') or site.get('raison_sociale') or site.get('nom') }}</p>
            {% endif %}
            {% if props.get('siret') or site.get('siret') %}
            <p><strong>SIRET :</strong> {{ props.get('siret') or site.get('siret') }}</p>
            {% endif %}
            {% if props.get('hebergeur') or site.get('hebergeur') %}
            <p><strong>Hébergeur :</strong> {{ props.get('hebergeur') or site.get('hebergeur') }}</p>
            {% endif %}
            {% if props.get('dpo_email') or site.get('dpo_email') or site.get('email') %}
            <p><strong>Contact RGPD / DPO :</strong> {{ props.get('dpo_email') or site.get('dpo_email') or site.get('email') }}</p>
            {% endif %}
          </div>
        </div>
      </section>

      {% elif bloc.type == 'Devis' %}
      <section id="devis" class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-8 space-y-6">
          <div>
            <h2 class="font-display text-2xl font-bold tracking-tight">{{ props.get('titre', 'Simulateur de devis') }}</h2>
            {% if props.get('description') %}<p class="mt-1 text-sm opacity-75">{{ props.get('description') }}</p>{% endif %}
          </div>
          <form class="sg-devis-form grid gap-4 sm:grid-cols-2" data-formule="{{ props.get('formule', '') }}" data-titre="{{ props.get('titre', 'Devis') }}">
            {% for ch in bloc.enfants %}
            {% set cp = ch.props %}
            {% set cname = cp.get('nom') or ch.nom %}
            <label class="block space-y-1.5 text-sm">
              <span class="font-medium">{{ cp.get('label') or cname }}{% if cp.get('unite') %} ({{ cp.get('unite') }}){% endif %}</span>
              {% if cp.get('type') == 'choix' and cp.get('options') %}
              <select name="{{ cname }}" class="w-full rounded-lg border px-3 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);">
                {% for opt in cp.get('options', []) %}
                <option value="{{ opt.valeur if opt is mapping else opt }}" style="color: #0f172a; background: #ffffff;">{{ opt.label if opt is mapping else opt }}</option>
                {% endfor %}
              </select>
              {% else %}
              <input type="number" step="any" name="{{ cname }}"
                     value="{{ cp.get('defaut', 1) }}"
                     {% if cp.get('min') is not none %}min="{{ cp.get('min') }}"{% endif %}
                     {% if cp.get('max') is not none %}max="{{ cp.get('max') }}"{% endif %}
                     class="w-full rounded-lg border px-3 py-2.5 text-sm font-mono tabular-nums bg-transparent"
                     style="border-color: var(--sg-border);" />
              {% endif %}
            </label>
            {% endfor %}
            <div class="sm:col-span-2 grid gap-4 sm:grid-cols-2 pt-3 border-t" style="border-color: var(--sg-border);">
              <input type="text" name="client_nom" placeholder="Votre nom (optionnel pour enregistrer)" class="rounded-lg border px-3 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);" />
              <input type="email" name="client_email" placeholder="Votre email (optionnel)" class="rounded-lg border px-3 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);" />
            </div>
            <div class="sm:col-span-2 flex flex-wrap items-center justify-between gap-4 pt-2">
              <div>
                <span class="text-xs opacity-65">{{ ui.get('quote_estimate', 'Estimation exacte') }}</span>
                <p class="sg-devis-result font-mono text-2xl font-bold tabular-nums" style="color: var(--sg-accent);">— {{ site.get('symbole_devise', '€') }}</p>
              </div>
              <button type="submit" data-sg-cta="devis_submit" class="sg-btn-primary px-5 py-3 text-sm whitespace-nowrap shrink-0">
                {{ props.get('bouton_texte', 'Calculer & enregistrer le devis') }}
              </button>
            </div>
            <p class="sg-devis-feedback sm:col-span-2 text-xs opacity-80 hidden"></p>
          </form>
        </div>
      </section>

      {% elif bloc.type == 'FAQ' %}
      <section id="faq" class="sg-reveal space-y-4">
        <h2 class="font-display text-2xl font-bold tracking-tight">{{ props.get('titre', 'Questions fréquentes') }}</h2>
        <div class="sg-surface-card divide-y" style="border-color: var(--sg-border);">
          {% for q in bloc.get('enfants_resolus', bloc.enfants) %}
          {% set qp = q.props %}
          <details class="group p-5">
            <summary class="flex cursor-pointer list-none items-center justify-between gap-4 font-medium text-base">
              <span>{{ qp.get('question') or q.nom }}</span>
              <span class="text-lg opacity-60 group-open:rotate-45 transition-transform">+</span>
            </summary>
            <p class="mt-3 text-sm leading-relaxed opacity-80">{{ qp.get('reponse', '') }}</p>
          </details>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Galerie' %}
      <section class="sg-reveal space-y-6 {{ anim_cls }}"
               data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        {% if props.get('titre') %}
        <h2 class="font-display text-2xl font-bold tracking-tight">{{ props.get('titre') }}</h2>
        {% endif %}
        {% set gcols = bloc.get('colonnes_grid', 3) %}
        <div class="grid gap-4 sm:grid-cols-2 {% if gcols == 1 %}lg:grid-cols-1{% elif gcols == 2 %}lg:grid-cols-2{% elif gcols == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %}">
          {% for photo in bloc.get('photos_resolues', []) %}
          <figure class="sg-surface-card overflow-hidden">
            <img src="{{ photo.url }}" alt="{{ photo.alt }}" loading="lazy" referrerpolicy="no-referrer" class="aspect-[4/3] w-full object-cover" />
            {% if photo.legende %}
            <figcaption class="px-4 py-2.5 text-xs opacity-75 border-t" style="border-color: var(--sg-border);">{{ photo.legende }}</figcaption>
            {% endif %}
          </figure>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'SocialFeed' %}
      <section class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-8 space-y-4">
          {% if props.get('titre') %}<h2 class="font-display text-2xl font-bold tracking-tight">{{ props.get('titre') }}</h2>{% endif %}
          {% if props.get('description') %}<p class="text-sm opacity-80 max-w-2xl">{{ props.get('description') }}</p>{% endif %}
          <div class="flex flex-wrap gap-3">
            {% for plat in bloc.get('plateformes_resolues', []) %}
            <a href="{{ plat.url }}" target="_blank" rel="noopener noreferrer"
               class="sg-btn-secondary px-4 py-2 text-sm">
              <span>{{ plat.nom }}</span>
              <span aria-hidden="true">↗</span>
            </a>
            {% endfor %}
          </div>
          {% if props.get('cta_texte') %}
          <p class="text-xs opacity-70">{{ props.get('cta_texte') }}</p>
          {% endif %}
        </div>
      </section>

      {% elif bloc.type == 'Avis' %}
      <article class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card p-6 space-y-3">
          <p class="text-base leading-relaxed">« {{ props.get('commentaire') or props.get('texte', '') }} »</p>
          <div class="text-xs opacity-70 flex flex-wrap items-center gap-2">
            <span class="font-semibold opacity-100">{{ props.get('auteur', 'Client') }}</span>
            {% if props.get('role') %}<span>·</span><span>{{ props.get('role') }}</span>{% endif %}
            {% if props.get('entreprise') %}<span>·</span><span>{{ props.get('entreprise') }}</span>{% endif %}
            {% if props.get('resultat') %}<span>·</span><span class="font-medium">{{ props.get('resultat') }}</span>{% endif %}
          </div>
        </div>
      </article>

      {% elif bloc.type == 'Callout' %}
      <aside class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card p-6 space-y-2" style="background-color: var(--sg-accent-soft); border-color: var(--sg-accent-border);">
          {% if props.get('titre') %}<h3 class="font-display text-base font-semibold">{{ props.get('titre') }}</h3>{% endif %}
          <p class="text-sm opacity-85 leading-relaxed">{{ props.get('texte') or props.get('contenu', '') }}</p>
        </div>
      </aside>

      {% elif bloc.type == 'Separateur' %}
      <hr style="border-color: var(--sg-border);" />

      {% elif bloc.type == 'Contact' %}
      <section id="contact" class="sg-reveal {{ anim_cls }}" data-sg-trigger="{{ bloc.style.get('declencheur', 'survol') }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-10 grid gap-8 md:grid-cols-12">
          <div class="md:col-span-5 space-y-4">
            <h2 class="font-display text-2xl font-bold tracking-tight">{{ props.get('titre', 'Contactez-nous') }}</h2>
            {% if props.get('description') %}<p class="text-sm opacity-80 leading-relaxed">{{ props.get('description') }}</p>{% endif %}
            <div class="space-y-2 text-sm opacity-85 pt-2">
              {% if props.get('email') or site.get('email') %}<p><strong>Email :</strong> {{ props.get('email') or site.get('email') }}</p>{% endif %}
              {% if props.get('telephone') or site.get('telephone') %}<p><strong>Téléphone :</strong> {{ props.get('telephone') or site.get('telephone') }}</p>{% endif %}
              {% if props.get('adresse') or site.get('adresse') %}<p><strong>Adresse :</strong> {{ props.get('adresse') or site.get('adresse') }}</p>{% endif %}
              {% if props.get('horaires') %}<p><strong>Horaires :</strong> {{ props.get('horaires') }}</p>{% endif %}
            </div>
          </div>
          <form id="sg-contact-form" class="md:col-span-7 grid gap-4">
            <input type="text" name="website_hp" tabindex="-1" autocomplete="off" class="hidden" aria-hidden="true" />
            <div class="grid gap-4 sm:grid-cols-2">
              <input type="text" name="nom" required placeholder="Votre nom" class="rounded-lg border px-3.5 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);" />
              <input type="email" name="email" required placeholder="Votre email" class="rounded-lg border px-3.5 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);" />
            </div>
            <input type="text" name="sujet" placeholder="Sujet de votre demande" class="rounded-lg border px-3.5 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);" />
            <textarea name="message" required rows="4" placeholder="Décrivez votre besoin..." class="rounded-lg border px-3.5 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);"></textarea>
            <div class="flex flex-wrap items-center justify-between gap-4">
              <p id="sg-contact-feedback" class="text-xs opacity-80"></p>
              <button type="submit" data-sg-cta="contact_submit" class="sg-btn-primary px-5 py-3 text-sm whitespace-nowrap shrink-0">
                {{ props.get('bouton_texte', 'Envoyer le message') }}
              </button>
            </div>
          </form>
        </div>
      </section>
      {% endif %}
    {% endfor %}
  </main>

  <footer class="mt-20 border-t py-12 text-sm" style="border-color: var(--sg-border); background-color: var(--sg-surface);">
    <div class="mx-auto max-w-6xl px-4 sm:px-6 space-y-10">
      <div class="grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
        <div class="space-y-2.5">
          <p class="font-display text-base font-bold tracking-tight">{{ site.get('nom', '') }}</p>
          <p class="text-xs opacity-70 leading-relaxed">{{ site.get('slogan') or site.get('description', '') }}</p>
        </div>
        <div class="space-y-2">
          <p class="font-mono text-xs font-semibold uppercase tracking-wider opacity-60">Navigation</p>
          <ul class="space-y-1.5 text-xs opacity-85">
            {% for nav_page in nav_pages[:5] %}
            {% set f_href = ('/' if loop.first and nav_page.slug == 'accueil' else '/' + nav_page.slug) + ('?lang=' + active_lang if i18n_actif else '') %}
            <li><a href="{{ f_href }}" class="hover:underline">{{ nav_page.titre }}</a></li>
            {% endfor %}
          </ul>
        </div>
        <div class="space-y-2">
          <p class="font-mono text-xs font-semibold uppercase tracking-wider opacity-60">Conformité & Légal</p>
          <ul class="space-y-1.5 text-xs opacity-85">
            <li><a href="/mentions-legales" class="hover:underline">{{ ui.get('legal_notices', 'Mentions légales') }}</a></li>
            <li><a href="/confidentialite" class="hover:underline">{{ ui.get('privacy_policy', 'Confidentialité (RGPD)') }}</a></li>
            <li><a href="/cgu-cgv" class="hover:underline">{{ ui.get('terms', 'CGU / CGV') }}</a></li>
          </ul>
        </div>
        <div class="space-y-2">
          <p class="font-mono text-xs font-semibold uppercase tracking-wider opacity-60">Outils & Administration</p>
          <ul class="space-y-1.5 text-xs opacity-85">
            <li><a href="/dashboard" class="hover:underline font-semibold">{{ ui.get('owner_space', 'Administration') }}</a></li>
            <li><a href="/sitemap.xml" class="hover:underline">Sitemap XML</a></li>
            <li><a href="/llms.txt" class="hover:underline">Index IA (llms.txt)</a></li>
          </ul>
        </div>
      </div>

      <div class="pt-6 border-t flex flex-wrap items-center justify-between gap-4 text-xs opacity-70" style="border-color: var(--sg-border);">
        <p>© {{ current_year }} {{ site.get('nom', '') }}. {{ ui.get('rights', 'Tous droits réservés.') }}</p>
        {% if i18n_actif and langues %}
        <div class="flex flex-wrap items-center gap-3">
          {% for lang_item in langues %}
          <a href="{{ current_path }}?lang={{ lang_item.code }}" class="hover:underline {{ 'font-semibold opacity-100' if lang_item.code == active_lang else '' }}">{{ lang_item.nom }}</a>
          {% endfor %}
        </div>
        {% endif %}
      </div>
    </div>
  </footer>

  {% if bulle.get('active', True) and chatbot.get('actif', True) %}
  <!-- Bulle Chatbot IA Visiteur -->
  <div id="sg-chat-widget" class="fixed bottom-5 right-5 z-50">
    <button id="sg-chat-toggle" type="button"
            aria-label="Ouvrir l'assistant"
            class="sg-btn-primary rounded-full px-4 py-3 text-sm shadow-lg whitespace-nowrap">
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path stroke-linecap="round" stroke-linejoin="round" d="M8 10h8M8 14h5m8-2a9 9 0 11-18 0 9 9 0 0118 0z"/>
      </svg>
      <span>{{ bulle.get('label', 'Poser une question') }}</span>
    </button>

    <section id="sg-chat-panel" class="hidden mt-3 w-[min(92vw,380px)] rounded-2xl border shadow-2xl overflow-hidden flex flex-col"
             style="background-color: var(--sg-surface); border-color: var(--sg-border); max-height: 72vh;">
      <header class="flex items-center justify-between px-4 py-3 border-b" style="border-color: var(--sg-border);">
        <div>
          <h2 class="font-display text-sm font-semibold">{{ chatbot.get('nom_assistant', 'Assistant Site') }}</h2>
          <p class="text-[11px] opacity-65">{{ ui.get('chat_subtitle', 'Réponses instantanées basées sur le site') }}</p>
        </div>
        <button id="sg-chat-close" type="button" aria-label="Fermer" class="rounded-md p-1.5 opacity-70 hover:opacity-100">✕</button>
      </header>

      <div id="sg-chat-messages" class="flex-1 overflow-y-auto p-4 space-y-3 text-sm">
        <div class="rounded-xl border p-3 text-xs leading-relaxed" style="border-color: var(--sg-border);">
          {{ chatbot.get('message_accueil', 'Bonjour ! Comment puis-je vous aider ?') }}
        </div>
        {% if chatbot.get('suggestions') %}
        <div id="sg-chat-suggestions" class="flex flex-wrap gap-1.5">
          {% for sug in chatbot.get('suggestions', [])[:3] %}
          <button type="button" class="sg-chat-sug rounded-lg border px-2.5 py-1 text-xs text-left hover:opacity-80" style="border-color: var(--sg-border);">{{ sug }}</button>
          {% endfor %}
        </div>
        {% endif %}
      </div>

      <form id="sg-chat-form" class="flex items-center gap-2 border-t p-3" style="border-color: var(--sg-border);">
        <input id="sg-chat-input" type="text" required placeholder="{{ ui.get('chat_placeholder', 'Votre question...') }}"
               class="flex-1 rounded-lg border px-3 py-2 text-sm bg-transparent" style="border-color: var(--sg-border);" />
        <button type="submit" class="sg-btn-primary px-3.5 py-2 text-xs shrink-0">{{ ui.get('send', 'Envoyer') }}</button>
      </form>
    </section>
  </div>
  {% endif %}

  <div id="sg-rgpd-banner" role="dialog" aria-label="Préférences de confidentialité"
       class="hidden fixed bottom-5 left-5 z-50 w-[min(92vw,380px)] rounded-2xl border p-4 shadow-xl text-xs space-y-3"
       style="background-color: var(--sg-surface); border-color: var(--sg-border);">
    <p class="font-display font-semibold text-sm">Respect de votre vie privée</p>
    <p class="opacity-80 leading-relaxed">
      Nous utilisons une mesure d'audience anonyme pour améliorer le site. Aucun suivi sans votre consentement.
    </p>
    <div class="flex items-center justify-end gap-2">
      <button id="sg-rgpd-decline" type="button" class="sg-btn-secondary px-3 py-1.5 text-xs">Refuser</button>
      <button id="sg-rgpd-accept" type="button" class="sg-btn-primary px-3.5 py-1.5 text-xs">Accepter</button>
    </div>
  </div>

  <script src="/static/js/site.js" defer></script>
</body>
</html>
'''
