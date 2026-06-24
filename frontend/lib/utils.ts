import type { JobStatus, PIPELINE_STAGES } from './types';

/** Map a JobStatus to its 0-based index in the pipeline stages array. */
export function statusToStageIndex(status: JobStatus): number {
  const order: JobStatus[] = [
    'queued', 'cloning', 'analyzing', 'documenting', 'scanning',
    'improving_readme', 'verifying', 'pushing', 'opening_pr', 'completed',
  ];
  const idx = order.indexOf(status);
  return idx === -1 ? 0 : idx;
}

/** Return a severity color class for Tailwind. */
export function severityColor(severity: string): string {
  switch (severity) {
    case 'high': return 'text-red-400 border-red-500/30 bg-red-500/10';
    case 'medium': return 'text-amber-400 border-amber-500/30 bg-amber-500/10';
    case 'low': return 'text-green-400 border-green-500/30 bg-green-500/10';
    default: return 'text-slate-400 border-slate-500/30 bg-slate-500/10';
  }
}

/** Return the emoji icon for a severity. */
export function severityIcon(severity: string): string {
  switch (severity) {
    case 'high': return '🔴';
    case 'medium': return '🟡';
    case 'low': return '🟢';
    default: return '⚪';
  }
}

/** Format a relative file path for display, truncating if long. */
export function formatFilePath(path: string, maxLen = 60): string {
  if (path.length <= maxLen) return path;
  return '…' + path.slice(path.length - maxLen + 3);
}

/** Format a number with commas. */
export function formatNumber(n: number): string {
  return n.toLocaleString();
}

/** Compute docstring coverage percentage as a display string. */
export function formatCoverage(numerator: number, denominator: number): string {
  if (denominator === 0) return '—';
  return `${Math.round((numerator / denominator) * 100)}%`;
}

/** Truncate long text with ellipsis. */
export function truncate(text: string, maxLen: number): string {
  if (!text || text.length <= maxLen) return text;
  return text.slice(0, maxLen) + '…';
}

/** Format timestamp to a human-readable relative string. */
export function timeAgo(isoString: string): string {
  const diff = Date.now() - new Date(isoString).getTime();
  const secs = Math.floor(diff / 1000);
  if (secs < 60) return `${secs}s ago`;
  const mins = Math.floor(secs / 60);
  if (mins < 60) return `${mins}m ago`;
  return `${Math.floor(mins / 60)}h ago`;
}
