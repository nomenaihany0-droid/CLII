import { AlertTriangle, Check, Copy, Info } from 'lucide-react';
import { BACKEND_DESCRIPTIONS, PRESETS } from '../data/presets';
import type { ClipboardStatus } from '../hooks/useClipboardCopy';
import {
  buildDevCommand,
  buildDocsCommand,
  buildDoctorCommand,
  buildGenerateCommand,
  buildPreviewCommand,
  validateCliConfig,
} from '../lib/commands';
import type { Backend, BuildMode, CliConfig, PresetInfo } from '../types/cli';

interface CommandBuilderProps {
  config: CliConfig;
  preset: PresetInfo;
  clipboardStatus: ClipboardStatus;
  onChangeConfig: (patch: Partial<CliConfig>) => void;
  onCopy: (key: string, text: string) => void;
}

export function CommandBuilder({
  config,
  preset,
  clipboardStatus,
  onChangeConfig,
  onCopy,
}: CommandBuilderProps) {
  const generateCmd = buildGenerateCommand(preset, config);
  const devCmd = buildDevCommand(config);
  const doctorCmd = buildDoctorCommand(config);
  const previewCmd = buildPreviewCommand(preset);
  const docsCmd = buildDocsCommand();
  const issues = validateCliConfig(preset, config);

  const renderCopyButton = (key: string, value: string, label: string) => {
    const isCopied = clipboardStatus.copiedKey === key;
    const isError = clipboardStatus.errorKey === key;
    return (
      <button
        type="button"
        onClick={() => onCopy(key, value)}
        aria-label={label}
        className="inline-flex items-center gap-1.5 text-xs text-blue-300 hover:text-white cursor-pointer whitespace-nowrap shrink-0 rounded px-1.5 py-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400"
      >
        {isCopied ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : <Copy className="h-3.5 w-3.5" aria-hidden="true" />}
        <span>{isCopied ? 'Copié' : isError ? 'Sélectionner' : 'Copier'}</span>
      </button>
    );
  };

  return (
    <section id="generateur" className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-10 space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div className="space-y-1.5">
          <p className="font-mono text-xs font-semibold tracking-wider text-blue-700">
            Constructeur interactif
          </p>
          <h2 className="font-display text-2xl font-bold tracking-tight text-slate-900 text-balance">
            Configurer et copier vos commandes CLI
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex items-center rounded-lg border border-slate-200 bg-slate-50 p-1" role="group" aria-label="Backend cible">
            {(['django', 'flask', 'statique'] as Backend[]).map((b) => (
              <button
                key={b}
                type="button"
                aria-pressed={config.backend === b}
                onClick={() => onChangeConfig({ backend: b })}
                className={`rounded-md px-3.5 py-2 text-xs font-semibold capitalize transition-colors cursor-pointer whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 ${
                  config.backend === b
                    ? 'bg-blue-700 text-white'
                    : 'text-slate-700 hover:text-slate-900 hover:bg-white'
                }`}
              >
                {b}
              </button>
            ))}
          </div>

          <div className="inline-flex items-center rounded-lg border border-slate-200 bg-slate-50 p-1" role="group" aria-label="Mode d'exécution">
            {(['dev', 'prod'] as BuildMode[]).map((m) => (
              <button
                key={m}
                type="button"
                aria-pressed={config.mode === m}
                onClick={() => onChangeConfig({ mode: m })}
                className={`rounded-md px-3 py-2 text-xs font-semibold transition-colors cursor-pointer whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 ${
                  config.mode === m
                    ? 'bg-slate-900 text-white'
                    : 'text-slate-700 hover:text-slate-900 hover:bg-white'
                }`}
              >
                Mode {m}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4 border-y border-slate-200 py-3.5 text-xs text-slate-600">
        <p>{BACKEND_DESCRIPTIONS[config.backend]}</p>
        <div className="flex flex-wrap items-center gap-4">
          <label className="inline-flex items-center gap-2 font-medium text-slate-700 cursor-pointer min-h-[40px]">
            <input
              type="checkbox"
              checked={config.dryRun}
              onChange={(e) => onChangeConfig({ dryRun: e.target.checked })}
              className="accent-blue-700 h-4 w-4"
            />
            <span>Simulation (--dry-run)</span>
          </label>
          <label className="inline-flex items-center gap-2 font-medium text-slate-700 cursor-pointer min-h-[40px]">
            <input
              type="checkbox"
              checked={config.showDiff}
              onChange={(e) => onChangeConfig({ showDiff: e.target.checked })}
              className="accent-blue-700 h-4 w-4"
            />
            <span>Comparer (--diff)</span>
          </label>
          <label className="inline-flex items-center gap-2 font-medium text-slate-700 cursor-pointer min-h-[40px]">
            <input
              type="checkbox"
              checked={config.withZip}
              onChange={(e) => onChangeConfig({ withZip: e.target.checked })}
              className="accent-blue-700 h-4 w-4"
            />
            <span>Archive .zip</span>
          </label>
        </div>
      </div>

      {issues.length > 0 && (
        <div className="space-y-2" aria-live="polite">
          {issues.map((issue) => (
            <div
              key={issue.message}
              role={issue.level === 'warning' ? 'alert' : 'status'}
              className={`flex items-start gap-2.5 rounded-xl border px-4 py-3 text-xs ${
                issue.level === 'warning'
                  ? 'border-amber-200 bg-amber-50 text-amber-900'
                  : 'border-slate-200 bg-slate-50 text-slate-700'
              }`}
            >
              {issue.level === 'warning' ? (
                <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" aria-hidden="true" />
              ) : (
                <Info className="h-4 w-4 shrink-0 mt-0.5 text-blue-700" aria-hidden="true" />
              )}
              <span>{issue.message}</span>
            </div>
          ))}
        </div>
      )}

      {clipboardStatus.errorMessage && (
        <div
          role="alert"
          aria-live="assertive"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-900"
        >
          {clipboardStatus.errorMessage}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-5 space-y-4">
          <p className="text-xs font-semibold tracking-wider text-slate-500">Modèle source</p>
          <div className="space-y-2">
            {PRESETS.map((item) => {
              const selected = item.id === preset.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => onChangeConfig({ presetId: item.id })}
                  className={`w-full text-left rounded-xl border p-4 transition-colors cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 ${
                    selected ? 'border-blue-600 bg-blue-50/60' : 'border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-display text-sm font-bold text-slate-900">{item.label}</p>
                    <span className="text-xs text-slate-500 whitespace-nowrap shrink-0">{item.formatLabel}</span>
                  </div>
                  <p className="font-mono text-xs text-slate-500 mt-1 truncate">{item.sourceFile}</p>
                </button>
              );
            })}
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2 text-xs">
            <p className="font-semibold text-slate-800">Pages générées automatiquement</p>
            <p className="text-slate-600 leading-relaxed">{preset.pages.join(' · ')}</p>
            <p className="font-semibold text-slate-800 pt-1">Blocs et capacités</p>
            <p className="text-slate-600 leading-relaxed">{preset.blocks.join(' · ')}</p>
          </div>
        </div>

        <div className="lg:col-span-7 space-y-4">
          <div className="rounded-xl border border-slate-200 bg-slate-900 text-slate-100 p-5 space-y-4">
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-slate-400">
                  1. Génération du projet ({config.backend})
                </span>
                {renderCopyButton('gen', generateCmd, 'Copier la commande de génération')}
              </div>
              <pre className="font-mono text-xs text-emerald-300 whitespace-pre-wrap break-all select-all">
                {generateCmd}
              </pre>
            </div>

            <div className="pt-3 border-t border-slate-800 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-slate-400">
                  2. Diagnostic de conformité CI
                </span>
                {renderCopyButton('doc', doctorCmd, 'Copier la commande doctor')}
              </div>
              <pre className="font-mono text-xs text-blue-300 whitespace-pre-wrap break-all select-all">
                {doctorCmd}
              </pre>
            </div>

            <div className="pt-3 border-t border-slate-800 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-slate-400">
                  3. Prévisualisation locale
                </span>
                {renderCopyButton('dev', devCmd, 'Copier la commande dev')}
              </div>
              <pre className="font-mono text-xs text-slate-200 whitespace-pre-wrap break-all select-all">
                {devCmd}
              </pre>
            </div>

            {previewCmd && (
              <div className="pt-3 border-t border-slate-800 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-slate-400">
                    4. Aperçu instantané d&apos;un composant
                  </span>
                  {renderCopyButton('apercu', previewCmd, 'Copier la commande apercu')}
                </div>
                <pre className="font-mono text-xs text-slate-300 whitespace-pre-wrap break-all select-all">
                  {previewCmd}
                </pre>
              </div>
            )}

            <div className="pt-3 border-t border-slate-800 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-slate-400">
                  {previewCmd ? '5.' : '4.'} Tutoriel Web interactif Kivy v7 (sitegenai docs kivy)
                </span>
                {renderCopyButton('docs', docsCmd, 'Copier la commande docs kivy')}
              </div>
              <pre className="font-mono text-xs text-amber-300 whitespace-pre-wrap break-all select-all">
                {docsCmd}
              </pre>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-5 space-y-2">
            <p className="font-mono text-xs font-semibold text-slate-500">Extrait syntaxe source</p>
            <pre className="font-mono text-xs text-slate-800 overflow-x-auto leading-relaxed">
              {preset.snippet}
            </pre>
          </div>
        </div>
      </div>

      <span className="sr-only" aria-live="polite">
        {clipboardStatus.copiedKey ? 'Commande copiée dans le presse-papiers.' : ''}
      </span>
    </section>
  );
}
