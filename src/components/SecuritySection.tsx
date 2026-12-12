import { ShieldCheck } from 'lucide-react';

export function SecuritySection() {
  return (
    <section
      id="securite"
      className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 flex flex-wrap items-start justify-between gap-6"
    >
      <div className="flex items-start gap-4 max-w-3xl">
        <div className="h-10 w-10 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 flex items-center justify-center shrink-0">
          <ShieldCheck className="h-5 w-5" aria-hidden="true" />
        </div>
        <div className="space-y-1.5">
          <h2 className="font-display text-lg font-bold tracking-tight text-slate-900">
            Sécurité applicative et conformité RGPD intégrées
          </h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            Évaluation arithmétique sans <code className="text-xs bg-slate-100 px-1 py-0.5 rounded">eval()</code> via
            parseur AST Decimal, requêtes SQL paramétrées, validation d&apos;images par octets magiques, hachage scrypt,
            jetons HMAC-SHA256 révocables, 2FA TOTP RFC 6238 anti-rejeu et cloisonnement strict des prompts IA.
          </p>
        </div>
      </div>
    </section>
  );
}
