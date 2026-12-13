import type { CliConfig, PresetInfo, ValidationIssue } from '../types/cli';

export function buildGenerateCommand(preset: PresetInfo, config: CliConfig): string {
  const parts = [
    'PYTHONPATH=SiteGenAI python3 -m sitegenai.cli generate',
    preset.sourceFile,
    '-o ./site_genere',
    `--backend ${config.backend}`,
    `--mode ${config.mode}`,
  ];
  if (preset.csvFile) {
    parts.push(`--csv ${preset.csvFile}`);
  }
  if (config.dryRun) {
    parts.push('--dry-run');
  }
  if (config.showDiff) {
    parts.push('--diff');
  }
  if (config.withZip) {
    parts.push('--zip');
  }
  return parts.join(' ');
}

export function buildDevCommand(config: CliConfig): string {
  const port = config.backend === 'flask' ? 5000 : 8000;
  return `PYTHONPATH=SiteGenAI python3 -m sitegenai.cli dev ./site_genere --port ${port}`;
}

export function buildDoctorCommand(config: CliConfig): string {
  const strictPart = config.mode === 'prod' ? ' --strict' : '';
  return `PYTHONPATH=SiteGenAI python3 -m sitegenai.cli doctor ./site_genere${strictPart}`;
}

export function buildPreviewCommand(preset: PresetInfo): string | null {
  if (!preset.previewElement) {
    return null;
  }
  return `PYTHONPATH=SiteGenAI python3 -m sitegenai.cli apercu ${preset.sourceFile} --element ${preset.previewElement} --serve`;
}

export function buildDocsCommand(): string {
  return 'PYTHONPATH=SiteGenAI python3 -m sitegenai.cli docs kivy';
}

export function validateCliConfig(preset: PresetInfo, config: CliConfig): ValidationIssue[] {
  const issues: ValidationIssue[] = [];

  if (preset.hasAdminBlock && config.backend === 'statique') {
    issues.push({
      level: 'warning',
      message:
        'Ce modèle contient un bloc Admin: ou BaseDeDonnees en écriture, bloqué en backend statique. Basculez vers Django pour générer ce projet.',
    });
  }

  if (config.backend !== 'statique' && config.mode === 'prod') {
    issues.push({
      level: 'info',
      message:
        'En mode prod, configurez DJANGO_SECRET_KEY / SESSION_SECRET et DATABASE_URL avant le déploiement (vérifié par doctor --strict).',
    });
  }

  if (preset.csvFile) {
    issues.push({
      level: 'info',
      message: `Ce modèle inclut le fichier de traductions ${preset.csvFile} injecté automatiquement via --csv.`,
    });
  }

  return issues;
}
