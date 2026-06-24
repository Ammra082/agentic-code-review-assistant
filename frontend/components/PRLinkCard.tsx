'use client';

import type { PRMeta } from '@/lib/types';

interface Props {
  prMeta: PRMeta | null;
  repoUrl?: string;
}

export default function PRLinkCard({ prMeta, repoUrl }: Props) {
  if (!prMeta || !prMeta.pr_url) {
    return (
      <div className="glass-card p-6 border border-border">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-surface-3 border border-border flex items-center justify-center text-xl">
            🔀
          </div>
          <div>
            <p className="text-sm font-semibold text-text-dim">No Pull Request</p>
            <p className="text-xs text-muted">
              {prMeta?.branch_name
                ? `Branch ${prMeta.branch_name} was pushed but no PR was created.`
                : 'No changes were made to create a PR.'}
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      className="glass-card p-6 border transition-all duration-300 hover:shadow-glow-accent"
      style={{
        borderColor: 'rgba(99, 102, 241, 0.3)',
        background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.05) 0%, rgba(15, 15, 26, 0) 100%)',
      }}
    >
      <div className="flex items-start gap-4">
        {/* PR Icon */}
        <div
          className="w-12 h-12 rounded-xl flex items-center justify-center text-2xl flex-shrink-0"
          style={{ background: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)' }}
        >
          🔀
        </div>

        <div className="flex-1 min-w-0">
          {/* Title */}
          <p className="text-text-dim text-xs font-mono uppercase tracking-wider mb-1">
            Pull Request Created
          </p>
          <h3 className="text-text-bright font-semibold text-base leading-snug mb-2">
            {prMeta.pr_title || 'Agentic Code Review'}
          </h3>

          {/* Meta info */}
          <div className="flex flex-wrap gap-3 text-xs font-mono text-muted mb-4">
            {prMeta.pr_number && (
              <span className="flex items-center gap-1">
                <span className="text-indigo-400">#</span>
                {prMeta.pr_number}
              </span>
            )}
            <span className="flex items-center gap-1">
              <span className="text-green-400">←</span>
              <code className="bg-surface-3 px-1.5 py-0.5 rounded">{prMeta.branch_name}</code>
            </span>
            {prMeta.base_branch && (
              <span className="flex items-center gap-1">
                <span className="text-text-dim">→</span>
                <code className="bg-surface-3 px-1.5 py-0.5 rounded">{prMeta.base_branch}</code>
              </span>
            )}
          </div>

          {/* CTA Button */}
          <a
            id="view-pr-btn"
            href={prMeta.pr_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg font-semibold text-sm text-white transition-all duration-200 hover:scale-105 active:scale-95"
            style={{
              background: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
              boxShadow: '0 0 20px rgba(99, 102, 241, 0.4)',
            }}
          >
            <svg viewBox="0 0 24 24" className="w-4 h-4" fill="currentColor">
              <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
            </svg>
            View Pull Request on GitHub
            <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
            </svg>
          </a>
        </div>
      </div>
    </div>
  );
}
