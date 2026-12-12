/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import { useCallback, useMemo, useState } from 'react';
import { ArchitectureSection } from './components/ArchitectureSection';
import { CommandBuilder } from './components/CommandBuilder';
import { Footer } from './components/Footer';
import { Header } from './components/Header';
import { Hero } from './components/Hero';
import { SecuritySection } from './components/SecuritySection';
import { PRESETS } from './data/presets';
import { useClipboardCopy } from './hooks/useClipboardCopy';
import { buildGenerateCommand } from './lib/commands';
import type { CliConfig } from './types/cli';

export default function App() {
  const [config, setConfig] = useState<CliConfig>({
    presetId: 'saas',
    backend: 'django',
    mode: 'dev',
    withZip: false,
    dryRun: false,
    showDiff: false,
  });

  const { status, copyText } = useClipboardCopy();

  const preset = useMemo(
    () => PRESETS.find((p) => p.id === config.presetId) ?? PRESETS[0],
    [config.presetId],
  );

  const handleChangeConfig = useCallback((patch: Partial<CliConfig>) => {
    setConfig((prev) => ({ ...prev, ...patch }));
  }, []);

  const headerCommand = useMemo(
    () => buildGenerateCommand(preset, config),
    [preset, config],
  );

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <Header
        onCopyCommand={() => void copyText('header', headerCommand)}
        isCopied={status.copiedKey === 'header'}
      />

      <main className="flex-1 mx-auto max-w-6xl w-full px-4 sm:px-6 py-10 sm:py-14 space-y-16">
        <Hero backend={config.backend} />
        <ArchitectureSection />
        <CommandBuilder
          config={config}
          preset={preset}
          clipboardStatus={status}
          onChangeConfig={handleChangeConfig}
          onCopy={(key, text) => void copyText(key, text)}
        />
        <SecuritySection />
      </main>

      <Footer />
    </div>
  );
}
