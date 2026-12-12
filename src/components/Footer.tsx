export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white py-6 px-4 sm:px-6 text-xs text-slate-500">
      <div className="mx-auto max-w-6xl flex flex-wrap items-center justify-between gap-4">
        <span>SiteGenAI Studio — Moteur Python Django, Flask et Statique</span>
        <span className="font-mono">python3 -m unittest discover -s SiteGenAI/tests</span>
      </div>
    </footer>
  );
}
