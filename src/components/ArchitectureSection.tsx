import { ARCHITECTURES } from '../data/presets';

export function ArchitectureSection() {
  return (
    <section id="architecture" className="space-y-6">
      <div className="space-y-1.5">
        <p className="font-mono text-xs font-semibold tracking-wider text-blue-700">
          Architecture générée
        </p>
        <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 text-balance">
          Quatre couches intégrées dans chaque projet généré
        </h2>
      </div>

      <div className="grid gap-6 sm:grid-cols-2">
        {ARCHITECTURES.map((item) => (
          <article
            key={item.title}
            className="rounded-xl border border-slate-200 bg-white p-6 space-y-2.5"
          >
            <p className="font-mono text-xs font-semibold text-blue-700 tabular-nums">{item.index}</p>
            <h3 className="font-display text-lg font-bold tracking-tight text-slate-900">{item.title}</h3>
            <p className="text-sm text-slate-600 leading-relaxed">{item.summary}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
