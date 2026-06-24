'use client';

import { useState } from 'react';
import type { DocstringChange, Finding, ReadmeChange, ReviewResults, VerificationLog } from '@/lib/types';
import { severityColor, severityIcon, formatFilePath, truncate } from '@/lib/utils';
import CodeDiffViewer from '@/components/CodeDiffViewer';

type TabKey = 'docs' | 'bugs' | 'readme' | 'verification';

const TABS: { key: TabKey; label: string; icon: string }[] = [
  { key: 'docs', label: 'Documentation', icon: '📝' },
  { key: 'bugs', label: 'Bug Findings', icon: '🐛' },
  { key: 'readme', label: 'README', icon: '📖' },
  { key: 'verification', label: 'Verification', icon: '✅' },
];

// ─── Documentation Tab ───────────────────────────────────────────────────────

function DocEntry({ change }: { change: DocstringChange }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="glass-card p-4 glass-card-hover">
      <div
        className="flex items-start justify-between cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={`text-xs px-2 py-0.5 rounded-full font-mono border ${
              change.applied ? 'text-green-400 border-green-500/30 bg-green-500/10' : 'text-red-400 border-red-500/30 bg-red-500/10'
            }`}>
              {change.applied ? '✓ applied' : '✗ skipped'}
            </span>
            <span className="text-xs text-muted font-mono">L{change.line_number}</span>
          </div>
          <p className="text-text-bright font-mono text-sm font-medium">
            {change.function_name}
          </p>
          <p className="text-muted text-xs mt-0.5 font-mono">{formatFilePath(change.file_path)}</p>
        </div>
        <button className="text-muted hover:text-text-bright ml-3 transition-colors">
          {expanded ? '▲' : '▼'}
        </button>
      </div>
      {expanded && (
        <div className="mt-4 pt-4 border-t border-border">
          <pre className="text-xs text-emerald-300 font-mono bg-surface-3 rounded-lg p-4 overflow-x-auto leading-relaxed whitespace-pre-wrap">
            {`"""\n${change.docstring_content}\n"""`}
          </pre>
        </div>
      )}
    </div>
  );
}

// ─── Bug Finding Tab ─────────────────────────────────────────────────────────

function FindingEntry({ finding }: { finding: Finding }) {
  const [expanded, setExpanded] = useState(false);
  const colorCls = severityColor(finding.severity);

  return (
    <div className={`glass-card p-4 glass-card-hover border ${colorCls.split(' ').slice(1).join(' ')}`}>
      <div
        className="flex items-start justify-between cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-2 flex-wrap">
            <span className={`text-xs px-2 py-0.5 rounded-full font-mono border ${colorCls}`}>
              {severityIcon(finding.severity)} {finding.severity}
            </span>
            <code className="text-xs bg-surface-3 text-indigo-300 px-2 py-0.5 rounded border border-border">
              {finding.rule_name}
            </code>
            <span className="text-xs text-muted font-mono">{finding.file_path}:{finding.line_start}</span>
          </div>
          <p className="text-text-bright text-sm font-medium">{finding.title}</p>
        </div>
        <button className="text-muted hover:text-text-bright ml-3 transition-colors flex-shrink-0">
          {expanded ? '▲' : '▼'}
        </button>
      </div>

      {expanded && (
        <div className="mt-4 space-y-4">
          {finding.code_snippet && finding.code_snippet !== '[REDACTED — secret pattern matched]' && (
            <div>
              <p className="text-xs text-muted font-mono uppercase tracking-wider mb-2">Code</p>
              <pre className="text-xs text-slate-300 font-mono bg-surface-3 rounded-lg p-3 overflow-x-auto border border-border">
                {finding.code_snippet}
              </pre>
            </div>
          )}
          {finding.explanation && (
            <div>
              <p className="text-xs text-muted font-mono uppercase tracking-wider mb-2">Explanation</p>
              <p className="text-sm text-text-dim leading-relaxed">{finding.explanation}</p>
            </div>
          )}
          {finding.suggested_fix && (
            <div>
              <p className="text-xs text-muted font-mono uppercase tracking-wider mb-2">Suggested Fix</p>
              <p className="text-sm text-text-dim leading-relaxed bg-surface-3 rounded-lg p-3 border border-border">
                {finding.suggested_fix}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ─── README Tab ──────────────────────────────────────────────────────────────

function ReadmeTab({ change }: { change: ReadmeChange | null }) {
  const [showOriginal, setShowOriginal] = useState(false);

  if (!change) {
    return (
      <div className="text-center py-16 text-muted">
        <div className="text-4xl mb-4">📖</div>
        <p className="text-sm">README was not modified or no README analysis was performed.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <span className={`text-sm px-3 py-1.5 rounded-full font-mono border ${
          change.applied
            ? 'text-green-400 border-green-500/30 bg-green-500/10'
            : 'text-muted border-border bg-surface-2'
        }`}>
          {change.applied ? '✓ README improved' : '— Not applied'}
        </span>
        {change.reason && (
          <span className="text-xs text-muted">{change.reason}</span>
        )}
      </div>

      <div className="mt-4">
        <p className="text-xs text-muted font-mono uppercase tracking-wider mb-2">Original vs Improved</p>
        <CodeDiffViewer 
          oldCode={change.original_content || ''} 
          newCode={change.improved_content || ''} 
        />
      </div>
    </div>
  );
}

// ─── Verification Tab ────────────────────────────────────────────────────────

function VerificationTab({ logs }: { logs: VerificationLog[] }) {
  if (!logs.length) {
    return (
      <div className="text-center py-16 text-muted">
        <div className="text-4xl mb-4">✅</div>
        <p className="text-sm">No verification logs available.</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {logs.map((log, idx) => (
        <div
          key={idx}
          className={`glass-card p-4 border ${
            log.passed
              ? 'border-green-500/20 bg-green-500/5'
              : 'border-red-500/20 bg-red-500/5'
          }`}
        >
          <div className="flex items-center gap-3">
            <span>{log.passed ? '✅' : '❌'}</span>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <code className="text-xs bg-surface-3 text-indigo-300 px-2 py-0.5 rounded border border-border">
                  {log.check_type}
                </code>
                {log.file_path && (
                  <span className="text-xs text-muted font-mono">{formatFilePath(log.file_path, 50)}</span>
                )}
              </div>
              {log.output && log.output !== 'OK' && (
                <pre className="mt-2 text-xs text-text-dim font-mono bg-surface-3 rounded p-2 overflow-x-auto">
                  {truncate(log.output, 400)}
                </pre>
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Main Component ──────────────────────────────────────────────────────────

interface Props {
  results: ReviewResults;
}

export default function FindingsTabs({ results }: Props) {
  const [activeTab, setActiveTab] = useState<TabKey>('docs');

  const tabCounts: Record<TabKey, number> = {
    docs: results.docstring_changes.filter(d => d.applied).length,
    bugs: results.findings.length,
    readme: results.readme_change ? 1 : 0,
    verification: results.verification_logs.length,
  };

  return (
    <div className="glass-card overflow-hidden">
      {/* Tab Header */}
      <div className="flex border-b border-border overflow-x-auto">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            id={`tab-${tab.key}`}
            onClick={() => setActiveTab(tab.key)}
            className={`flex items-center gap-2 px-5 py-4 text-sm font-medium transition-all duration-200 whitespace-nowrap border-b-2 ${
              activeTab === tab.key
                ? 'text-indigo-400 border-indigo-500 bg-indigo-500/5'
                : 'text-muted border-transparent hover:text-text-dim hover:border-border'
            }`}
          >
            <span>{tab.icon}</span>
            <span>{tab.label}</span>
            {tabCounts[tab.key] > 0 && (
              <span className={`text-xs px-1.5 py-0.5 rounded-full font-mono ${
                activeTab === tab.key
                  ? 'bg-indigo-500/20 text-indigo-300'
                  : 'bg-surface-3 text-muted'
              }`}>
                {tabCounts[tab.key]}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="p-5">
        {activeTab === 'docs' && (
          <div className="space-y-3 animate-fade-in">
            {results.docstring_changes.length === 0 ? (
              <div className="text-center py-16 text-muted">
                <div className="text-4xl mb-4">📝</div>
                <p className="text-sm">No docstring changes recorded.</p>
              </div>
            ) : (
              results.docstring_changes.map((dc, idx) => (
                <DocEntry key={idx} change={dc} />
              ))
            )}
          </div>
        )}

        {activeTab === 'bugs' && (
          <div className="space-y-3 animate-fade-in">
            {results.findings.length === 0 ? (
              <div className="text-center py-16 text-muted">
                <div className="text-4xl mb-4">🎉</div>
                <p className="text-sm font-semibold text-text-dim">No bugs detected!</p>
                <p className="text-xs mt-1">The rule-based scanner found no issues in this repository.</p>
              </div>
            ) : (
              <>
                {/* Severity breakdown */}
                <div className="flex gap-3 pb-3 border-b border-border">
                  {(['high', 'medium', 'low'] as const).map((sev) => {
                    const count = results.findings.filter(f => f.severity === sev).length;
                    return count > 0 ? (
                      <span key={sev} className={`text-xs px-3 py-1.5 rounded-full border font-mono ${severityColor(sev)}`}>
                        {severityIcon(sev)} {count} {sev}
                      </span>
                    ) : null;
                  })}
                </div>
                {results.findings.map((f, idx) => (
                  <FindingEntry key={idx} finding={f} />
                ))}
              </>
            )}
          </div>
        )}

        {activeTab === 'readme' && (
          <div className="animate-fade-in">
            <ReadmeTab change={results.readme_change} />
          </div>
        )}

        {activeTab === 'verification' && (
          <div className="animate-fade-in">
            <VerificationTab logs={results.verification_logs} />
          </div>
        )}
      </div>
    </div>
  );
}
