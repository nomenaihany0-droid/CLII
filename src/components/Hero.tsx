import { Terminal } from 'lucide-react';
import type { Backend } from '../types/cli';

interface HeroProps {
  backend: Backend;
}

export function Hero({ backend }: HeroProps) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-8 sm:p-12 grid gap-10 lg:grid-cols-12 items-stretch">
      <div className="lg:col-span-7 flex flex-col justify-center space-y-5">
        <p className="font-mono text-xs font-semibold tracking-wider text-blue-700">
          Générateur Web Python · Django, Flask et Statique
        </p>
        <h1 className="font-display text-3xl sm:text-5xl font-bold tracking-tight leading-[1.08] text-slate-900 text-balance">
          Générez des sites multipages animés avec back-office 2FA et agent IA.
        </h1>
        <p className="text-base text-slate-600 leading-relaxed max-w-2xl">
          À partir d&apos;un fichier <code className="text-xs bg-slate-100 px-1.5 py-0.5 rounded">.kivy</code>,{' '}
          <code className="text-xs bg-slate-100 px-1.5 py-0.5 rounded">.txt</code> ou{' '}
          <code className="text-xs bg-slate-100 px-1.5 py-0.5 rounded">.json</code>, SiteGenAI compile un projet autonome
          avec pages légales RGPD, simulateur de tarifs, CRM CSV et supervision IA temps réel.
        </p>
        <div className="pt-2 flex flex-wrap gap-3">
          <a
            href="#generateur"
            className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-5 py-3 text-sm font-semibold text-white hover:bg-blue-800 transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
          >
            <Terminal className="h-4 w-4" aria-hidden="true" />
            <span>Configurer la génération</span>
          </a>
          <a
            href="#architecture"
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-800 hover:bg-slate-50 transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
          >
            <span>Découvrir les 4 couches</span>
          </a>
        </div>
      </div>

      <div className="lg:col-span-5 rounded-xl border border-slate-200 bg-slate-900 text-slate-100 p-6 flex flex-col justify-between space-y-5">
        <div className="flex items-center justify-between text-xs font-mono text-slate-400">
          <span>Cycle CLI complet</span>
          <span>SiteGenAI</span>
        </div>
        <div className="space-y-2.5 font-mono text-xs">
          <div className="rounded-lg bg-slate-800/90 px-3.5 py-2.5 text-amber-300">
            sitegenai docs kivy
          </div>
          <div className="rounded-lg bg-slate-800/90 px-3.5 py-2.5 text-blue-300">
            sitegenai init mon_site.kivy --kit v7
          </div>
          <div className="rounded-lg bg-slate-800/90 px-3.5 py-2.5 text-emerald-300">
            sitegenai generate mon_site.kivy -o ./client --backend {backend}
          </div>
          <div className="rounded-lg bg-slate-800/90 px-3.5 py-2.5 text-slate-200">
            sitegenai doctor ./client --strict
          </div>
          <div className="rounded-lg bg-slate-800/90 px-3.5 py-2.5 text-slate-300">
            sitegenai dev ./client
          </div>
        </div>
        <p className="text-xs text-slate-300 leading-relaxed">
          Cette interface prépare et valide vos commandes CLI locales ; le moteur Python exécute ensuite la génération,
          la vérification des conflits et le serveur de prévisualisation.
        </p>
      </div>
    </section>
  );
}
