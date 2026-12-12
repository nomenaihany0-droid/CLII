"""Templates HTML Django-natifs (sans syntaxe Jinja2) pour le site public."""

SITE_DJANGO_HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="{{ active_lang|default:site.langue|default:'fr' }}" data-sg-lang="{{ active_lang|default:site.langue|default:'fr' }}" class="{% if theme.mode == 'sombre' %}dark{% endif %}">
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

  <style>{{ css_variables|safe }}</style>
  <link rel="stylesheet" href="/static/css/sitegenai.css" />
  <link rel="stylesheet" href="/static/css/animations3d.css" />

  {% for schema_str in json_ld_strings %}
  <script type="application/ld+json">{{ schema_str|safe }}</script>
  {% endfor %}
</head>
<body class="min-h-screen antialiased selection:bg-blue-600/15" data-ga4-id="{{ analytics.ga4_measurement_id|default:'' }}" style="background-color: var(--sg-bg); color: var(--sg-text); font-family: var(--sg-font-body);">
  <a href="#main-content" class="sg-skip-link">Aller au contenu principal</a>

  <header class="sticky top-0 z-40 border-b backdrop-blur-md" style="background-color: color-mix(in srgb, var(--sg-surface) 90%, transparent); border-color: var(--sg-border);">
    <div class="mx-auto flex max-w-6xl items-center justify-between gap-6 px-4 py-3.5 sm:px-6">
      <a href="/{% if i18n_actif %}?lang={{ active_lang }}{% endif %}" class="font-display text-lg font-bold tracking-tight whitespace-nowrap shrink-0" style="font-family: var(--sg-font-display);">
        {{ site.nom|default:"Site" }}
      </a>

      <nav aria-label="Navigation principale" class="hidden md:flex items-center gap-6 text-sm font-medium opacity-80">
        {% for nav_page in nav_pages|slice:":5" %}
        <a href="{% if forloop.first and nav_page.slug == 'accueil' %}/{% else %}/{{ nav_page.slug }}{% endif %}{% if i18n_actif %}?lang={{ active_lang }}{% endif %}"
           class="hover:opacity-100 transition-opacity whitespace-nowrap shrink-0 pb-0.5 {% if nav_page.slug == current_page.slug %}font-semibold opacity-100 border-b-2{% endif %}"
           style="{% if nav_page.slug == current_page.slug %}border-color: var(--sg-accent);{% endif %}">
          {{ nav_page.titre }}
        </a>
        {% endfor %}
      </nav>

      <div class="flex items-center gap-2.5 shrink-0">
        {% if i18n_actif and langues %}
        <div id="sg-lang-bar" class="flex items-center shrink-0">
          <select id="sg-lang-switcher" aria-label="{{ ui.lang_label|default:'Langue' }}"
                  data-current-path="{{ current_path }}"
                  class="rounded-lg border px-2.5 py-1.5 text-xs font-medium bg-transparent cursor-pointer whitespace-nowrap shrink-0"
                  style="border-color: var(--sg-border);">
            {% for lang_item in langues %}
            <option value="{{ lang_item.code }}" {% if lang_item.code == active_lang %}selected{% endif %} style="color: #0f172a; background: #ffffff;">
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
        <a href="{{ contact_cta_href|default:'#contact' }}"
           data-sg-cta="header_contact"
           class="sg-btn-primary hidden sm:inline-flex px-4 py-2 text-xs whitespace-nowrap shrink-0">
          {{ ui.contact_cta|default:"Nous contacter" }}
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

    <div id="sg-mobile-menu" class="hidden md:hidden border-t px-4 py-3 space-y-2" style="background-color: var(--sg-surface); border-color: var(--sg-border);">
      {% for nav_page in nav_pages %}
      <a href="{% if forloop.first and nav_page.slug == 'accueil' %}/{% else %}/{{ nav_page.slug }}{% endif %}{% if i18n_actif %}?lang={{ active_lang }}{% endif %}" class="block rounded-md px-3 py-2.5 text-sm font-medium">
        {{ nav_page.titre }}
      </a>
      {% endfor %}
      {% if i18n_actif and langues %}
      <div class="flex flex-wrap gap-2 px-3 py-2 border-t" style="border-color: var(--sg-border);">
        {% for lang_item in langues %}
        <a href="{{ current_path }}?lang={{ lang_item.code }}"
           class="rounded-md border px-2.5 py-1 text-xs {% if lang_item.code == active_lang %}font-bold underline{% else %}opacity-75{% endif %}"
           style="border-color: var(--sg-border);">
          {{ lang_item.nom }}
        </a>
        {% endfor %}
      </div>
      {% endif %}
      <a href="{{ contact_cta_href|default:'#contact' }}" class="block rounded-md px-3 py-2.5 text-sm font-semibold" style="color: var(--sg-accent);">{{ ui.contact_cta|default:"Nous contacter" }}</a>
    </div>
  </header>

  <main id="main-content" class="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-14 space-y-16">
    {% for bloc in rendered_blocks %}
      {% if bloc.type == 'Hero' %}
      <section class="sg-reveal {{ bloc.anim_class }}"
               data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-elevated overflow-hidden p-8 sm:p-12 lg:p-14 grid gap-10 lg:grid-cols-12 lg:items-center">
          <div class="lg:col-span-7 flex flex-col justify-center space-y-6">
            {% if site.slogan %}
            <p class="font-mono text-xs font-semibold uppercase tracking-widest opacity-70" style="color: var(--sg-accent);">{{ site.nom }}</p>
            {% endif %}
            <h1 class="font-display font-bold tracking-tight text-balance leading-[1.08]"
                style="font-size: clamp(2.25rem, 4.4vw, 3.65rem); font-family: var(--sg-font-display);">
              {{ bloc.props.titre|default:site.nom }}
            </h1>
            {% if bloc.props.sous_titre %}
            <p class="text-base sm:text-lg leading-relaxed opacity-85 max-w-2xl">{{ bloc.props.sous_titre }}</p>
            {% endif %}
            {% if bloc.props.texte %}
            <p class="text-sm sm:text-base leading-relaxed opacity-75 max-w-2xl">{{ bloc.props.texte }}</p>
            {% endif %}
            <div class="pt-2 flex flex-wrap items-center gap-3.5">
              {% if bloc.props.bouton_texte %}
              <a href="{{ bloc.props.bouton_lien|default:contact_cta_href|default:'#contact' }}"
                 data-sg-cta="hero_primary"
                 class="sg-btn-primary px-6 py-3.5 text-sm whitespace-nowrap shrink-0">
                <span>{{ bloc.props.bouton_texte }}</span>
                <span aria-hidden="true">→</span>
              </a>
              {% endif %}
              {% if bloc.props.bouton_secondaire_texte %}
              <a href="{{ bloc.props.bouton_secondaire_lien|default:'#contact' }}"
                 data-sg-cta="hero_secondary"
                 class="sg-btn-secondary px-5 py-3.5 text-sm whitespace-nowrap shrink-0">
                {{ bloc.props.bouton_secondaire_texte }}
              </a>
              {% endif %}
            </div>
            {% if bloc.props.metriques %}
            <div class="pt-4 border-t grid grid-cols-2 sm:grid-cols-3 gap-4 text-xs" style="border-color: var(--sg-border);">
              {% for m_item in bloc.props.metriques|slice:":3" %}
              <div class="space-y-0.5"><p class="font-medium opacity-85">{{ m_item }}</p></div>
              {% endfor %}
            </div>
            {% endif %}
          </div>
          <div class="lg:col-span-5">
            {% if bloc.image_url %}
            <div class="h-full min-h-[260px] lg:min-h-[340px] overflow-hidden rounded-xl border" style="border-color: var(--sg-border);">
              <img src="{{ bloc.image_url }}" alt="{{ bloc.props.titre|default:site.nom }}" referrerpolicy="no-referrer" class="h-full w-full object-cover" />
            </div>
            {% else %}
            <div class="flex h-full min-h-[280px] flex-col justify-between rounded-xl border p-7 relative overflow-hidden"
                 style="border-color: var(--sg-accent-border); background: linear-gradient(145deg, var(--sg-accent-soft), var(--sg-surface));">
              <div class="flex items-center justify-between text-xs font-mono opacity-75">
                <span>{{ site.type_organisation|default:"Entreprise" }}</span>
                <span>{{ site.email }}</span>
              </div>
              <div class="my-8 space-y-3">
                <p class="font-display text-2xl font-bold tracking-tight leading-snug">{{ site.slogan }}</p>
                <p class="text-sm opacity-75 leading-relaxed">{{ site.description }}</p>
              </div>
              <div class="pt-4 border-t flex flex-wrap items-center justify-between gap-2 text-xs opacity-75" style="border-color: var(--sg-border);">
                <span>{{ site.adresse|default:site.email }}</span>
                {% if site.telephone %}<span class="font-mono">{{ site.telephone }}</span>{% endif %}
              </div>
            </div>
            {% endif %}
          </div>
        </div>
      </section>

      {% elif bloc.type == 'Partenaires' %}
      <section class="sg-reveal space-y-5 {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-8 space-y-5">
          {% if bloc.props.titre %}
          <p class="text-center font-mono text-xs font-semibold uppercase tracking-widest opacity-65">{{ bloc.props.titre }}</p>
          {% endif %}
          <div class="sg-logo-strip items-center">
            {% if bloc.enfants_resolus %}
              {% for part in bloc.enfants_resolus %}
              <div class="rounded-lg border px-4 py-3 text-center" style="border-color: var(--sg-border); background-color: var(--sg-bg);">
                <p class="font-display text-sm font-semibold tracking-tight">{{ part.props.nom|default:part.nom }}</p>
                {% if part.props.secteur %}<p class="text-[11px] opacity-65 mt-0.5">{{ part.props.secteur }}</p>{% endif %}
              </div>
              {% endfor %}
            {% else %}
              {% for logo_nom in bloc.props.logos %}
              <div class="rounded-lg border px-4 py-3 text-center" style="border-color: var(--sg-border); background-color: var(--sg-bg);">
                <p class="font-display text-sm font-semibold tracking-tight">{{ logo_nom }}</p>
              </div>
              {% endfor %}
            {% endif %}
          </div>
        </div>
      </section>

      {% elif bloc.type == 'Statistiques' %}
      <section class="sg-reveal space-y-6 {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        {% if bloc.props.titre or bloc.props.sous_titre %}
        <div class="space-y-1.5 max-w-3xl">
          {% if bloc.props.sous_titre %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ bloc.props.sous_titre }}</p>{% endif %}
          {% if bloc.props.titre %}<h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ bloc.props.titre }}</h2>{% endif %}
        </div>
        {% endif %}
        <div class="sg-3d-inner grid gap-5 sm:grid-cols-2 {% if bloc.colonnes_grid == 2 %}lg:grid-cols-2{% elif bloc.colonnes_grid == 3 %}lg:grid-cols-3{% else %}lg:grid-cols-4{% endif %}">
          {% for met in bloc.enfants_resolus %}
          <div class="sg-surface-card p-6 space-y-2">
            <p class="font-mono text-3xl sm:text-4xl font-bold tracking-tight tabular-nums" style="color: var(--sg-accent);" data-sg-count="{{ met.props.valeur }}">
              {{ met.props.valeur }}{{ met.props.unite }}
            </p>
            <p class="font-display text-sm font-semibold">{{ met.props.label|default:met.nom }}</p>
            {% if met.props.detail %}<p class="text-xs opacity-70 leading-relaxed">{{ met.props.detail }}</p>{% endif %}
          </div>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Titre' %}
      <section class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner space-y-2 max-w-3xl">
          <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight text-balance" style="font-family: var(--sg-font-display);">
            {{ bloc.props.texte }}
          </h2>
          {% if bloc.props.sous_titre %}
          <p class="text-base opacity-75 leading-relaxed">{{ bloc.props.sous_titre }}</p>
          {% endif %}
        </div>
      </section>

      {% elif bloc.type == 'Texte' %}
      <section class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner max-w-3xl text-base leading-relaxed opacity-90 space-y-2">
          {% if bloc.props.titre %}<h3 class="font-display text-xl font-semibold">{{ bloc.props.titre }}</h3>{% endif %}
          <p>{{ bloc.props.contenu_resolu|default:bloc.props.contenu }}</p>
        </div>
      </section>

      {% elif bloc.type == 'Liste' %}
      <section class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-8 space-y-4">
          {% if bloc.props.titre %}<h2 class="font-display text-xl font-semibold tracking-tight">{{ bloc.props.titre }}</h2>{% endif %}
          <ul class="grid gap-3 sm:grid-cols-2 text-sm sm:text-base">
            {% for item in bloc.props.elements_resolus %}
            <li class="flex items-start gap-3">
              <span class="mt-2 h-1.5 w-1.5 rounded-full shrink-0" style="background-color: var(--sg-accent);"></span>
              <span>{{ item }}</span>
            </li>
            {% endfor %}
          </ul>
        </div>
      </section>

      {% elif bloc.type == 'Image' %}
      <figure class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card overflow-hidden">
          {% if bloc.image_url %}
          <img src="{{ bloc.image_url }}" alt="{{ bloc.props.alt|default:bloc.props.legende }}" loading="lazy" referrerpolicy="no-referrer" class="w-full max-h-[460px] object-cover" />
          {% endif %}
          {% if bloc.props.legende %}
          <figcaption class="px-5 py-3 text-xs opacity-70 border-t" style="border-color: var(--sg-border);">{{ bloc.props.legende }}</figcaption>
          {% endif %}
        </div>
      </figure>

      {% elif bloc.type == 'Bouton' %}
      <div class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <a href="{{ bloc.props.lien|default:'#contact' }}"
           data-sg-cta="inline_button"
           class="sg-3d-inner sg-btn-primary px-5 py-2.5 text-sm whitespace-nowrap shrink-0">
          {{ bloc.props.texte|default:"Découvrir" }}
        </a>
      </div>

      {% elif bloc.type == 'Produits' %}
      <section class="sg-reveal space-y-6">
        {% if bloc.props.titre %}
        <div class="space-y-1.5 max-w-3xl">
          {% if bloc.props.sous_titre %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ bloc.props.sous_titre }}</p>{% endif %}
          <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ bloc.props.titre }}</h2>
          {% if bloc.props.description %}<p class="text-sm sm:text-base opacity-75">{{ bloc.props.description }}</p>{% endif %}
        </div>
        {% endif %}
        <div class="grid gap-6 sm:grid-cols-2 {% if bloc.colonnes_grid == 1 %}lg:grid-cols-1{% elif bloc.colonnes_grid == 2 %}lg:grid-cols-2{% elif bloc.colonnes_grid == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %}">
          {% for prod in bloc.enfants_resolus %}
          {% if prod.props.disponible != False %}
          <article class="flex flex-col {{ prod.anim_class }}" data-sg-trigger="{{ prod.style.declencheur|default:'survol' }}">
            <div class="sg-3d-inner sg-surface-card p-6 flex-1 flex flex-col justify-between gap-4">
              <div class="space-y-3">
                {% if prod.image_url %}
                <div class="aspect-[4/3] overflow-hidden rounded-lg border" style="border-color: var(--sg-border);">
                  <img src="{{ prod.image_url }}" alt="{{ prod.props.nom }}" loading="lazy" referrerpolicy="no-referrer" class="h-full w-full object-cover" />
                </div>
                {% endif %}
                <div class="flex items-baseline justify-between gap-3">
                  <h3 class="font-display text-lg font-semibold tracking-tight">{{ prod.props.nom|default:prod.nom }}</h3>
                  <span class="font-mono text-base font-bold tabular-nums shrink-0" style="color: var(--sg-accent);">
                    {{ prod.prix_resolu }} {{ site.symbole_devise|default:"€" }}{% if prod.props.unite %} / {{ prod.props.unite }}{% endif %}
                  </span>
                </div>
                {% if prod.props.categorie %}
                <div class="text-xs opacity-65">{{ prod.props.categorie }}{% if prod.props.badge %} · {{ prod.props.badge }}{% endif %}</div>
                {% endif %}
                {% if prod.props.description %}
                <p class="text-sm leading-relaxed opacity-80">{{ prod.props.description_resolue|default:prod.props.description }}</p>
                {% endif %}
              </div>
              {% if prod.props.bouton_texte %}
              <div class="pt-2">
                <a href="{{ prod.props.bouton_lien|default:contact_cta_href|default:'#contact' }}"
                   data-sg-cta="product_{{ forloop.counter }}"
                   class="text-xs font-semibold hover:underline underline-offset-4" style="color: var(--sg-accent);">
                  {{ prod.props.bouton_texte }} →
                </a>
              </div>
              {% endif %}
            </div>
          </article>
          {% endif %}
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Cartes' or bloc.type == 'Grille' %}
      <section class="sg-reveal space-y-6 {{ bloc.anim_class }}"
               data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        {% if bloc.props.titre or bloc.props.sous_titre_resolu or bloc.props.description_resolue %}
        <div class="space-y-1.5 max-w-3xl">
          {% if bloc.props.sous_titre_resolu %}
          <p class="font-mono text-xs font-semibold uppercase tracking-wider opacity-80" style="color: var(--sg-accent);">{{ bloc.props.sous_titre_resolu }}</p>
          {% endif %}
          {% if bloc.props.titre %}
          <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight" style="font-family: var(--sg-font-display);">{{ bloc.props.titre }}</h2>
          {% endif %}
          {% if bloc.props.description_resolue %}
          <p class="text-sm sm:text-base leading-relaxed opacity-75">{{ bloc.props.description_resolue }}</p>
          {% endif %}
        </div>
        {% endif %}
        <div class="grid gap-6 sm:grid-cols-2 {% if bloc.colonnes_grid == 1 %}lg:grid-cols-1{% elif bloc.colonnes_grid == 2 %}lg:grid-cols-2{% elif bloc.colonnes_grid == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %}">
          {% for card in bloc.enfants_resolus %}
          <article class="flex flex-col {{ card.anim_class }}" data-sg-trigger="{{ card.style.declencheur|default:'survol' }}">
            <div class="sg-3d-inner sg-surface-card p-6 flex-1 flex flex-col justify-between gap-4">
              <div class="space-y-3">
                {% if card.image_url %}
                <div class="aspect-[16/10] overflow-hidden rounded-lg border" style="border-color: var(--sg-border);">
                  <img src="{{ card.image_url }}" alt="{{ card.props.titre_resolu }}" loading="lazy" referrerpolicy="no-referrer" class="h-full w-full object-cover" />
                </div>
                {% endif %}
                {% if card.props.numero or card.props.badge or card.props.icone %}
                <div class="flex items-center justify-between gap-2 text-xs">
                  <div class="flex items-center gap-2">
                    {% if card.props.numero %}
                    <span class="font-mono text-sm font-bold tabular-nums" style="color: var(--sg-accent);">{{ card.props.numero }}</span>
                    {% endif %}
                    {% if card.props.icone %}
                    <span class="font-mono text-xs opacity-75">{{ card.props.icone }}</span>
                    {% endif %}
                  </div>
                  {% if card.props.badge %}
                  <span class="rounded border px-2 py-0.5 font-mono text-[11px] font-medium opacity-85" style="border-color: var(--sg-border);">{{ card.props.badge }}</span>
                  {% endif %}
                </div>
                {% endif %}
                {% if card.props.titre_resolu %}
                <h3 class="font-display text-lg font-semibold tracking-tight">{{ card.props.titre_resolu }}</h3>
                {% endif %}
                {% if card.props.sous_titre_resolu %}
                <p class="text-xs font-medium opacity-70">{{ card.props.sous_titre_resolu }}</p>
                {% endif %}
                {% if card.props.description_resolue %}
                <p class="text-sm leading-relaxed opacity-80">{{ card.props.description_resolue }}</p>
                {% endif %}
                {% if card.props.elements_resolus %}
                <ul class="space-y-2 pt-1 text-sm opacity-85">
                  {% for el in card.props.elements_resolus %}
                  <li class="flex items-start gap-2.5">
                    <span class="mt-2 h-1.5 w-1.5 rounded-full shrink-0" style="background-color: var(--sg-accent);"></span>
                    <span>{{ el }}</span>
                  </li>
                  {% endfor %}
                </ul>
                {% endif %}
              </div>
              {% if card.props.bouton_texte or card.props.bouton_lien or card.props.lien %}
              <div class="pt-2">
                <a href="{{ card.props.bouton_lien|default:card.props.lien|default:'#contact' }}"
                   data-sg-cta="card_{{ forloop.counter }}"
                   class="inline-flex items-center gap-1.5 text-xs font-semibold hover:underline underline-offset-4"
                   style="color: var(--sg-accent);">
                  <span>{{ card.props.bouton_texte|default:"Découvrir →" }}</span>
                </a>
              </div>
              {% endif %}
            </div>
          </article>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Tarifs' %}
      <section id="tarifs" class="sg-reveal sg-pricing-section space-y-8 {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="flex flex-wrap items-end justify-between gap-6">
          <div class="space-y-1.5 max-w-2xl">
            {% if bloc.props.sous_titre %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ bloc.props.sous_titre }}</p>{% endif %}
            <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ bloc.props.titre|default:"Des formules adaptées à votre croissance" }}</h2>
            {% if bloc.props.description %}<p class="text-sm sm:text-base opacity-75">{{ bloc.props.description }}</p>{% endif %}
          </div>
          <div class="sg-pricing-switch inline-flex items-center rounded-xl border p-1 text-xs font-semibold"
               role="group" aria-label="Périodicité de facturation"
               style="background-color: var(--sg-surface); border-color: var(--sg-border);">
            <button type="button" data-billing="mensuel" aria-pressed="true"
                    class="sg-billing-btn rounded-lg px-4 py-2 transition-colors text-white"
                    style="background-color: var(--sg-accent);">
              {{ bloc.props.label_mensuel|default:ui.monthly|default:"Mensuel" }}
            </button>
            <button type="button" data-billing="annuel" aria-pressed="false"
                    class="sg-billing-btn rounded-lg px-4 py-2 transition-colors opacity-80 hover:opacity-100">
              {{ bloc.props.label_annuel|default:ui.yearly|default:"Annuel" }}{% if bloc.props.remise_annuelle %} ({{ bloc.props.remise_annuelle }}){% endif %}
            </button>
          </div>
        </div>

        <div class="grid gap-6 sm:grid-cols-2 {% if bloc.colonnes_grid == 1 %}lg:grid-cols-1{% elif bloc.colonnes_grid == 2 %}lg:grid-cols-2{% elif bloc.colonnes_grid == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %} items-stretch">
          {% for plan in bloc.enfants_resolus %}
          <article class="flex flex-col {{ plan.anim_class }}" data-sg-trigger="{{ plan.style.declencheur|default:'survol' }}">
            <div class="sg-3d-inner sg-surface-card flex-1 flex flex-col justify-between p-7 space-y-6"
                 style="{% if plan.props.recommande %}border: 2px solid var(--sg-accent); background: linear-gradient(180deg, var(--sg-accent-soft) 0%, var(--sg-surface) 38%);{% endif %}">
              <div class="space-y-4">
                <div class="flex items-center justify-between gap-2">
                  <h3 class="font-display text-lg font-bold tracking-tight">{{ plan.props.nom|default:plan.nom }}</h3>
                  {% if plan.props.recommande or plan.props.badge %}
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded border"
                        style="{% if plan.props.recommande %}border-color: var(--sg-accent); color: var(--sg-accent);{% else %}border-color: var(--sg-border);{% endif %}">
                    {{ plan.props.badge|default:ui.recommended|default:"Recommandée" }}
                  </span>
                  {% endif %}
                </div>
                {% if plan.props.description or plan.props.cible %}
                <p class="text-xs opacity-75 leading-relaxed">{{ plan.props.description|default:plan.props.cible }}</p>
                {% endif %}
                <div class="pt-1 flex items-baseline gap-1.5">
                  <span class="sg-plan-price font-mono text-3xl sm:text-4xl font-bold tracking-tight tabular-nums"
                        data-mensuel="{{ plan.props.prix_mensuel|default:plan.props.prix|default:'0' }}"
                        data-annuel="{{ plan.props.prix_annuel|default:plan.props.prix_mensuel|default:plan.props.prix|default:'0' }}">
                    {{ plan.props.prix_mensuel|default:plan.props.prix|default:"0" }}
                  </span>
                  <span class="text-sm font-medium opacity-70">{{ site.symbole_devise|default:"€" }} / {{ plan.props.unite|default:"mois" }}</span>
                </div>
                {% if plan.props.elements_resolus %}
                <ul class="space-y-2.5 pt-3 border-t text-sm" style="border-color: var(--sg-border);">
                  {% for feat in plan.props.elements_resolus %}
                  <li class="flex items-start gap-2.5">
                    <span class="font-bold shrink-0" style="color: var(--sg-accent);">✓</span>
                    <span class="opacity-85">{{ feat }}</span>
                  </li>
                  {% endfor %}
                </ul>
                {% endif %}
              </div>
              <a href="{{ plan.props.bouton_lien|default:contact_cta_href|default:'#contact' }}"
                 data-sg-cta="plan_{{ plan.props.nom|default:plan.nom }}"
                 class="{% if plan.props.recommande %}sg-btn-primary{% else %}sg-btn-secondary{% endif %} w-full py-3 px-4 text-xs">
                {{ plan.props.bouton_texte|default:"Choisir cette formule" }}
              </a>
            </div>
          </article>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Comparatif' %}
      <section class="sg-reveal space-y-6 {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="space-y-1.5 max-w-3xl">
          {% if bloc.props.sous_titre %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ bloc.props.sous_titre }}</p>{% endif %}
          {% if bloc.props.titre %}<h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ bloc.props.titre }}</h2>{% endif %}
          {% if bloc.props.description %}<p class="text-sm opacity-75">{{ bloc.props.description }}</p>{% endif %}
        </div>
        <div class="sg-3d-inner sg-surface-card overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="border-b text-xs uppercase tracking-wider opacity-75" style="border-color: var(--sg-border);">
              <tr>
                <th class="px-6 py-4 font-semibold">Critère</th>
                <th class="px-6 py-4 font-bold" style="color: var(--sg-accent);">{{ bloc.props.colonne_nous|default:site.nom }}</th>
                <th class="px-6 py-4 font-medium">{{ bloc.props.colonne_autre|default:"Approche classique" }}</th>
              </tr>
            </thead>
            <tbody class="divide-y" style="border-color: var(--sg-border);">
              {% for crit in bloc.enfants_resolus %}
              <tr>
                <td class="px-6 py-4">
                  <p class="font-medium">{{ crit.props.nom|default:crit.nom }}</p>
                  {% if crit.props.detail %}<p class="text-xs opacity-65 mt-0.5">{{ crit.props.detail }}</p>{% endif %}
                </td>
                <td class="px-6 py-4 font-semibold" style="color: var(--sg-accent);">{{ crit.props.nous|default:"Inclus" }}</td>
                <td class="px-6 py-4 opacity-70">{{ crit.props.autre|default:"Optionnel" }}</td>
              </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
      </section>

      {% elif bloc.type == 'Equipe' %}
      <section class="sg-reveal space-y-6 {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="space-y-1.5 max-w-3xl">
          {% if bloc.props.sous_titre %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ bloc.props.sous_titre }}</p>{% endif %}
          {% if bloc.props.titre %}<h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ bloc.props.titre }}</h2>{% endif %}
          {% if bloc.props.description %}<p class="text-sm opacity-75">{{ bloc.props.description }}</p>{% endif %}
        </div>
        <div class="grid gap-6 sm:grid-cols-2 {% if bloc.colonnes_grid == 2 %}lg:grid-cols-2{% elif bloc.colonnes_grid == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %}">
          {% for mem in bloc.enfants_resolus %}
          <article class="flex flex-col {{ mem.anim_class }}" data-sg-trigger="{{ mem.style.declencheur|default:'survol' }}">
            <div class="sg-3d-inner sg-surface-card p-6 flex-1 space-y-4">
              <div class="flex items-center gap-4">
                {% if mem.image_url %}
                <img src="{{ mem.image_url }}" alt="{{ mem.props.nom|default:mem.nom }}" loading="lazy" referrerpolicy="no-referrer" class="h-14 w-14 rounded-full object-cover border" style="border-color: var(--sg-border);" />
                {% else %}
                <div class="h-14 w-14 rounded-full flex items-center justify-center font-display text-lg font-bold text-white shrink-0" style="background-color: var(--sg-accent);">
                  {{ mem.props.nom|default:mem.nom|slice:":1" }}
                </div>
                {% endif %}
                <div>
                  <h3 class="font-display text-base font-bold">{{ mem.props.nom|default:mem.nom }}</h3>
                  {% if mem.props.role %}<p class="text-xs font-medium" style="color: var(--sg-accent);">{{ mem.props.role }}</p>{% endif %}
                </div>
              </div>
              {% if mem.props.bio %}<p class="text-sm opacity-80 leading-relaxed">{{ mem.props.bio }}</p>{% endif %}
              {% if mem.props.specialite %}<p class="font-mono text-[11px] opacity-65">{{ mem.props.specialite }}</p>{% endif %}
            </div>
          </article>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Temoignages' %}
      <section class="sg-reveal space-y-6 {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="space-y-1.5 max-w-3xl">
          {% if bloc.props.sous_titre %}<p class="font-mono text-xs font-semibold uppercase tracking-wider" style="color: var(--sg-accent);">{{ bloc.props.sous_titre }}</p>{% endif %}
          {% if bloc.props.titre %}<h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight">{{ bloc.props.titre }}</h2>{% endif %}
        </div>
        <div class="grid gap-6 sm:grid-cols-2 {% if bloc.colonnes_grid == 2 %}lg:grid-cols-2{% else %}lg:grid-cols-3{% endif %}">
          {% for av in bloc.enfants_resolus %}
          <article class="flex flex-col {{ av.anim_class }}" data-sg-trigger="{{ av.style.declencheur|default:'survol' }}">
            <div class="sg-3d-inner sg-surface-card p-6 flex-1 flex flex-col justify-between gap-4">
              <p class="text-sm sm:text-base leading-relaxed">« {{ av.props.commentaire|default:av.props.texte }} »</p>
              <div class="pt-3 border-t text-xs opacity-75 flex flex-wrap items-center justify-between gap-2" style="border-color: var(--sg-border);">
                <div>
                  <span class="font-semibold opacity-100">{{ av.props.auteur|default:"Client" }}</span>
                  {% if av.props.role %}<span> · {{ av.props.role }}</span>{% endif %}
                  {% if av.props.entreprise %}<span> · {{ av.props.entreprise }}</span>{% endif %}
                </div>
                {% if av.props.resultat %}<span class="font-mono font-semibold" style="color: var(--sg-accent);">{{ av.props.resultat }}</span>{% endif %}
              </div>
            </div>
          </article>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Legales' %}
      <section class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-10 space-y-5 max-w-4xl">
          <h2 class="font-display text-2xl font-bold tracking-tight">{{ bloc.props.titre|default:"Informations légales" }}</h2>
          <div class="text-sm leading-relaxed opacity-85 space-y-3 whitespace-pre-line">{{ bloc.props.contenu }}</div>
          <div class="pt-4 border-t grid gap-3 sm:grid-cols-2 text-xs opacity-75" style="border-color: var(--sg-border);">
            {% if bloc.props.editeur or site.nom %}
            <p><strong>Éditeur :</strong> {{ bloc.props.editeur|default:site.raison_sociale|default:site.nom }}</p>
            {% endif %}
            {% if bloc.props.siret or site.siret %}
            <p><strong>SIRET :</strong> {{ bloc.props.siret|default:site.siret }}</p>
            {% endif %}
            {% if bloc.props.hebergeur or site.hebergeur %}
            <p><strong>Hébergeur :</strong> {{ bloc.props.hebergeur|default:site.hebergeur }}</p>
            {% endif %}
            {% if bloc.props.dpo_email or site.email %}
            <p><strong>Contact RGPD / DPO :</strong> {{ bloc.props.dpo_email|default:site.dpo_email|default:site.email }}</p>
            {% endif %}
          </div>
        </div>
      </section>

      {% elif bloc.type == 'Devis' %}
      <section id="devis" class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-8 space-y-6">
          <div>
            <h2 class="font-display text-2xl font-bold tracking-tight">{{ bloc.props.titre|default:"Simulateur de devis" }}</h2>
            {% if bloc.props.description %}<p class="mt-1 text-sm opacity-75">{{ bloc.props.description }}</p>{% endif %}
          </div>
          <form class="sg-devis-form grid gap-4 sm:grid-cols-2" data-formule="{{ bloc.props.formule }}" data-titre="{{ bloc.props.titre|default:'Devis' }}">
            {% for ch in bloc.enfants_resolus %}
            <label class="block space-y-1.5 text-sm">
              <span class="font-medium">{{ ch.props.label_resolu }}{% if ch.props.unite %} ({{ ch.props.unite }}){% endif %}</span>
              {% if ch.props.type == 'choix' and ch.props.options_resolues %}
              <select name="{{ ch.props.nom_resolu }}" class="w-full rounded-lg border px-3 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);">
                {% for opt in ch.props.options_resolues %}
                <option value="{{ opt.valeur }}" style="color: #0f172a; background: #ffffff;">{{ opt.label }}</option>
                {% endfor %}
              </select>
              {% else %}
              <input type="number" step="any" name="{{ ch.props.nom_resolu }}"
                     value="{{ ch.props.defaut|default:1 }}"
                     {% if ch.props.has_min %}min="{{ ch.props.min }}"{% endif %}
                     {% if ch.props.has_max %}max="{{ ch.props.max }}"{% endif %}
                     class="w-full rounded-lg border px-3 py-2.5 text-sm font-mono tabular-nums bg-transparent"
                     style="border-color: var(--sg-border);" />
              {% endif %}
            </label>
            {% endfor %}
            <div class="sm:col-span-2 grid gap-4 sm:grid-cols-2 pt-3 border-t" style="border-color: var(--sg-border);">
              <input type="text" name="client_nom" placeholder="Votre nom (optionnel)" class="rounded-lg border px-3 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);" />
              <input type="email" name="client_email" placeholder="Votre email (optionnel)" class="rounded-lg border px-3 py-2.5 text-sm bg-transparent" style="border-color: var(--sg-border);" />
            </div>
            <div class="sm:col-span-2 flex flex-wrap items-center justify-between gap-4 pt-2">
              <div>
                <span class="text-xs opacity-65">{{ ui.quote_estimate|default:"Estimation exacte" }}</span>
                <p class="sg-devis-result font-mono text-2xl font-bold tabular-nums" style="color: var(--sg-accent);">— {{ site.symbole_devise|default:"€" }}</p>
              </div>
              <button type="submit" data-sg-cta="devis_submit" class="sg-btn-primary px-5 py-3 text-sm whitespace-nowrap shrink-0">
                {{ bloc.props.bouton_texte|default:"Calculer & enregistrer le devis" }}
              </button>
            </div>
            <p class="sg-devis-feedback sm:col-span-2 text-xs opacity-80 hidden"></p>
          </form>
        </div>
      </section>

      {% elif bloc.type == 'FAQ' %}
      <section id="faq" class="sg-reveal space-y-4">
        <h2 class="font-display text-2xl font-bold tracking-tight">{{ bloc.props.titre|default:"Questions fréquentes" }}</h2>
        <div class="sg-surface-card divide-y" style="border-color: var(--sg-border);">
          {% for q in bloc.enfants_resolus %}
          <details class="group p-5">
            <summary class="flex cursor-pointer list-none items-center justify-between gap-4 font-medium text-base">
              <span>{{ q.props.question|default:q.nom }}</span>
              <span class="text-lg opacity-60 group-open:rotate-45 transition-transform">+</span>
            </summary>
            <p class="mt-3 text-sm leading-relaxed opacity-80">{{ q.props.reponse }}</p>
          </details>
          {% endfor %}
        </div>
      </section>

      {% elif bloc.type == 'Galerie' %}
      <section class="sg-reveal space-y-6 {{ bloc.anim_class }}"
               data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        {% if bloc.props.titre %}
        <h2 class="font-display text-2xl font-bold tracking-tight">{{ bloc.props.titre }}</h2>
        {% endif %}
        <div class="grid gap-4 sm:grid-cols-2 {% if bloc.colonnes_grid == 1 %}lg:grid-cols-1{% elif bloc.colonnes_grid == 2 %}lg:grid-cols-2{% elif bloc.colonnes_grid == 4 %}lg:grid-cols-4{% else %}lg:grid-cols-3{% endif %}">
          {% for photo in bloc.photos_resolues %}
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
      <section class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-8 space-y-4">
          {% if bloc.props.titre %}<h2 class="font-display text-2xl font-bold tracking-tight">{{ bloc.props.titre }}</h2>{% endif %}
          {% if bloc.props.description %}<p class="text-sm opacity-80 max-w-2xl">{{ bloc.props.description }}</p>{% endif %}
          <div class="flex flex-wrap gap-3">
            {% for plat in bloc.plateformes_resolues %}
            <a href="{{ plat.url }}" target="_blank" rel="noopener noreferrer"
               class="sg-btn-secondary px-4 py-2 text-sm">
              <span>{{ plat.nom }}</span>
              <span aria-hidden="true">↗</span>
            </a>
            {% endfor %}
          </div>
          {% if bloc.props.cta_texte %}
          <p class="text-xs opacity-70">{{ bloc.props.cta_texte }}</p>
          {% endif %}
        </div>
      </section>

      {% elif bloc.type == 'Avis' %}
      <article class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card p-6 space-y-3">
          <p class="text-base leading-relaxed">« {{ bloc.props.commentaire|default:bloc.props.texte }} »</p>
          <div class="text-xs opacity-70 flex flex-wrap items-center gap-2">
            <span class="font-semibold opacity-100">{{ bloc.props.auteur|default:"Client" }}</span>
            {% if bloc.props.role %}<span>·</span><span>{{ bloc.props.role }}</span>{% endif %}
            {% if bloc.props.entreprise %}<span>·</span><span>{{ bloc.props.entreprise }}</span>{% endif %}
            {% if bloc.props.resultat %}<span>·</span><span class="font-medium">{{ bloc.props.resultat }}</span>{% endif %}
          </div>
        </div>
      </article>

      {% elif bloc.type == 'Callout' %}
      <aside class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card p-6 space-y-2" style="background-color: var(--sg-accent-soft); border-color: var(--sg-accent-border);">
          {% if bloc.props.titre %}<h3 class="font-display text-base font-semibold">{{ bloc.props.titre }}</h3>{% endif %}
          <p class="text-sm opacity-85 leading-relaxed">{{ bloc.props.texte|default:bloc.props.contenu }}</p>
        </div>
      </aside>

      {% elif bloc.type == 'Separateur' %}
      <hr style="border-color: var(--sg-border);" />

      {% elif bloc.type == 'Contact' %}
      <section id="contact" class="sg-reveal {{ bloc.anim_class }}" data-sg-trigger="{{ bloc.style.declencheur|default:'survol' }}">
        <div class="sg-3d-inner sg-surface-card p-6 sm:p-10 grid gap-8 md:grid-cols-12">
          <div class="md:col-span-5 space-y-4">
            <h2 class="font-display text-2xl font-bold tracking-tight">{{ bloc.props.titre|default:"Contactez-nous" }}</h2>
            {% if bloc.props.description %}<p class="text-sm opacity-80 leading-relaxed">{{ bloc.props.description }}</p>{% endif %}
            <div class="space-y-2 text-sm opacity-85 pt-2">
              {% if bloc.props.email or site.email %}<p><strong>Email :</strong> {{ bloc.props.email|default:site.email }}</p>{% endif %}
              {% if bloc.props.telephone or site.telephone %}<p><strong>Téléphone :</strong> {{ bloc.props.telephone|default:site.telephone }}</p>{% endif %}
              {% if bloc.props.adresse or site.adresse %}<p><strong>Adresse :</strong> {{ bloc.props.adresse|default:site.adresse }}</p>{% endif %}
              {% if bloc.props.horaires %}<p><strong>Horaires :</strong> {{ bloc.props.horaires }}</p>{% endif %}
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
                {{ bloc.props.bouton_texte|default:"Envoyer le message" }}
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
          <p class="font-display text-base font-bold tracking-tight">{{ site.nom }}</p>
          <p class="text-xs opacity-70 leading-relaxed">{{ site.slogan|default:site.description }}</p>
        </div>
        <div class="space-y-2">
          <p class="font-mono text-xs font-semibold uppercase tracking-wider opacity-60">Navigation</p>
          <ul class="space-y-1.5 text-xs opacity-85">
            {% for nav_page in nav_pages|slice:":5" %}
            <li><a href="{% if forloop.first and nav_page.slug == 'accueil' %}/{% else %}/{{ nav_page.slug }}{% endif %}{% if i18n_actif %}?lang={{ active_lang }}{% endif %}" class="hover:underline">{{ nav_page.titre }}</a></li>
            {% endfor %}
          </ul>
        </div>
        <div class="space-y-2">
          <p class="font-mono text-xs font-semibold uppercase tracking-wider opacity-60">Conformité & Légal</p>
          <ul class="space-y-1.5 text-xs opacity-85">
            <li><a href="/mentions-legales" class="hover:underline">{{ ui.legal_notices|default:"Mentions légales" }}</a></li>
            <li><a href="/confidentialite" class="hover:underline">{{ ui.privacy_policy|default:"Confidentialité (RGPD)" }}</a></li>
            <li><a href="/cgu-cgv" class="hover:underline">{{ ui.terms|default:"CGU / CGV" }}</a></li>
          </ul>
        </div>
        <div class="space-y-2">
          <p class="font-mono text-xs font-semibold uppercase tracking-wider opacity-60">Outils & Administration</p>
          <ul class="space-y-1.5 text-xs opacity-85">
            <li><a href="/dashboard" class="hover:underline font-semibold">{{ ui.owner_space|default:"Administration" }}</a></li>
            <li><a href="/admin/" class="hover:underline">Admin Django</a></li>
            <li><a href="/sitemap.xml" class="hover:underline">Sitemap XML</a></li>
            <li><a href="/llms.txt" class="hover:underline">Index IA (llms.txt)</a></li>
          </ul>
        </div>
      </div>

      <div class="pt-6 border-t flex flex-wrap items-center justify-between gap-4 text-xs opacity-70" style="border-color: var(--sg-border);">
        <p>© {{ current_year }} {{ site.nom }}. {{ ui.rights|default:"Tous droits réservés." }}</p>
        {% if i18n_actif and langues %}
        <div class="flex flex-wrap items-center gap-3">
          {% for lang_item in langues %}
          <a href="{{ current_path }}?lang={{ lang_item.code }}" class="hover:underline {% if lang_item.code == active_lang %}font-semibold opacity-100{% endif %}">{{ lang_item.nom }}</a>
          {% endfor %}
        </div>
        {% endif %}
      </div>
    </div>
  </footer>

  {% if bulle.active and chatbot.actif %}
  <div id="sg-chat-widget" class="fixed bottom-5 right-5 z-50">
    <button id="sg-chat-toggle" type="button" aria-label="Ouvrir l'assistant"
            class="sg-btn-primary rounded-full px-4 py-3 text-sm shadow-lg whitespace-nowrap">
      <span>{{ bulle.label|default:"Poser une question" }}</span>
    </button>
    <section id="sg-chat-panel" class="hidden mt-3 w-[min(92vw,380px)] rounded-2xl border shadow-2xl overflow-hidden flex flex-col"
             style="background-color: var(--sg-surface); border-color: var(--sg-border); max-height: 72vh;">
      <header class="flex items-center justify-between px-4 py-3 border-b" style="border-color: var(--sg-border);">
        <div>
          <h2 class="font-display text-sm font-semibold">{{ chatbot.nom_assistant|default:"Assistant Site" }}</h2>
          <p class="text-[11px] opacity-65">{{ ui.chat_subtitle|default:"Réponses instantanées basées sur le site" }}</p>
        </div>
        <button id="sg-chat-close" type="button" aria-label="Fermer" class="rounded-md p-1.5 opacity-70 hover:opacity-100">✕</button>
      </header>
      <div id="sg-chat-messages" class="flex-1 overflow-y-auto p-4 space-y-3 text-sm">
        <div class="rounded-xl border p-3 text-xs leading-relaxed" style="border-color: var(--sg-border);">
          {{ chatbot.message_accueil|default:"Bonjour ! Comment puis-je vous aider ?" }}
        </div>
        {% if chatbot.suggestions %}
        <div id="sg-chat-suggestions" class="flex flex-wrap gap-1.5">
          {% for sug in chatbot.suggestions|slice:":3" %}
          <button type="button" class="sg-chat-sug rounded-lg border px-2.5 py-1 text-xs text-left hover:opacity-80" style="border-color: var(--sg-border);">{{ sug }}</button>
          {% endfor %}
        </div>
        {% endif %}
      </div>
      <form id="sg-chat-form" class="flex items-center gap-2 border-t p-3" style="border-color: var(--sg-border);">
        <input id="sg-chat-input" type="text" required placeholder="{{ ui.chat_placeholder|default:'Votre question...' }}"
               class="flex-1 rounded-lg border px-3 py-2 text-sm bg-transparent" style="border-color: var(--sg-border);" />
        <button type="submit" class="sg-btn-primary px-3.5 py-2 text-xs shrink-0">{{ ui.send|default:"Envoyer" }}</button>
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
