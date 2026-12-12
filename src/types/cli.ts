export type Backend = 'django' | 'flask' | 'statique';
export type BuildMode = 'dev' | 'prod';

export interface PresetInfo {
  id: string;
  label: string;
  formatLabel: string;
  sourceFile: string;
  csvFile?: string;
  hasAdminBlock: boolean;
  previewElement?: string;
  pages: string[];
  blocks: string[];
  snippet: string;
}

export interface CliConfig {
  presetId: string;
  backend: Backend;
  mode: BuildMode;
  withZip: boolean;
  dryRun: boolean;
  showDiff: boolean;
}

export interface ValidationIssue {
  level: 'warning' | 'info';
  message: string;
}
