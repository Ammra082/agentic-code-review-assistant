'use client';

import { useState, useEffect, useCallback } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { getJobStatus, getJobResults } from '@/lib/api';
import type { JobStatusResponse, ReviewResults } from '@/lib/types';
import ProgressTracker from '@/components/ProgressTracker';
import ResultCards from '@/components/ResultCards';
import FindingsTabs from '@/components/FindingsTabs';
import PRLinkCard from '@/components/PRLinkCard';
import TerminalLogs from '@/components/TerminalLogs';

const POLL_INTERVAL_MS = 2500;
const TERMINAL_STATUSES = new Set(['completed', 'failed']);

export default function ReviewPage() {
  const params = useParams();
  const router = useRouter();
  const jobId = params.jobId as string;

  const [jobStatus, setJobStatus] = useState<JobStatusResponse | null>(null);
  const [results, setResults] = useState<ReviewResults | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [polling, setPolling] = useState(true);

  const fetchStatus = useCallback(async () => {
    try {
      const status = await getJobStatus(jobId);
      setJobStatus(status);

      if (TERMINAL_STATUSES.has(status.status)) {
        setPolling(false);
        // Fetch full results
        const res = await getJobResults(jobId);
        setResults(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch status');
      setPolling(false);
    }
  }, [jobId]);

  useEffect(() => {
    fetchStatus();
    const interval = polling ? setInterval(fetchStatus, POLL_INTERVAL_MS) : null;
    return () => { if (interval) clearInterval(interval); };
  }, [fetchStatus, polling]);

  const isCompleted = jobStatus?.status === 'completed';
  const isFailed = jobStatus?.status === 'failed';

  return (
    <div className="min-h-screen bg-void relative">
      {/* Background */}
      <div className="absolute inset-0 bg-grid opacity-50" />
      <div
        className="absolute top-0 right-0 w-[500px] h-[300px] rounded-full opacity-10 blur-3xl pointer-events-none"
        style={{ background: 'radial-gradient(ellipse, #6366f1 0%, transparent 70%)' }}
      />

      {/* Top Navigation */}
      <nav className="relative z-10 border-b border-border bg-surface/80 backdrop-blur-xl sticky top-0">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5 group">
            <div
              className="w-7 h-7 rounded-lg flex items-center justify-center text-sm font-bold"
              style={{ background: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)' }}
            >
              A
            </div>
            <span className="text-text-bright font-semibold text-sm">Agentic Review</span>
          </Link>

          <div className="flex items-center gap-3">
            {/* Job ID badge */}
            <code className="text-xs text-muted bg-surface-3 border border-border px-3 py-1.5 rounded-full">
              {jobId.slice(0, 8)}
            </code>

            {/* Status badge */}
            {jobStatus && (
              <span className={`text-xs px-3 py-1.5 rounded-full font-mono border flex items-center gap-1.5 ${
                isCompleted
                  ? 'text-green-400 border-green-500/30 bg-green-500/10'
                  : isFailed
                  ? 'text-red-400 border-red-500/30 bg-red-500/10'
                  : 'text-indigo-400 border-indigo-500/30 bg-indigo-500/10'
              }`}>
                {!isCompleted && !isFailed && (
                  <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse" />
                )}
                {jobStatus.status.replace(/_/g, ' ')}
              </span>
            )}

            <Link
              href="/"
              className="text-xs text-muted hover:text-text-bright transition-colors px-3 py-1.5 rounded-lg border border-border hover:border-border-bright"
            >
              ← New Review
            </Link>
          </div>
        </div>
      </nav>

      {/* Main content */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 py-8">
        {/* Repo URL header */}
        {jobStatus && (
          <div className="mb-8 animate-fade-in">
            <p className="text-xs text-muted font-mono uppercase tracking-wider mb-2">Reviewing</p>
            <div className="flex items-center gap-3">
              <h1 className="text-xl sm:text-2xl font-bold text-text-bright font-mono">
                {jobStatus.repo_url.replace('https://github.com/', '')}
              </h1>
              <a
                href={jobStatus.repo_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-muted hover:text-indigo-400 transition-colors"
              >
                ↗
              </a>
            </div>
          </div>
        )}

        {/* Error state */}
        {error && (
          <div className="glass-card p-6 border border-red-500/30 bg-red-500/5 mb-6 animate-fade-in">
            <p className="text-red-400 font-mono text-sm">⚠ {error}</p>
          </div>
        )}

        {/* Layout: sidebar + main */}
        <div className="flex flex-col lg:flex-row gap-6">
          {/* Left: Progress sidebar */}
          <div className="lg:w-72 xl:w-80 flex-shrink-0">
            <div className="sticky top-20">
              <ProgressTracker jobStatus={jobStatus} />
            </div>
          </div>

          {/* Right: Results */}
          <div className="flex-1 min-w-0 space-y-6">
            {/* In progress message */}
            {!isCompleted && !isFailed && (
              <div className="glass-card p-6 border border-indigo-500/20 bg-indigo-500/5 animate-fade-in">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin flex-shrink-0" />
                  <div>
                    <p className="text-text-bright font-semibold text-sm">Review in Progress</p>
                    <p className="text-muted text-xs mt-0.5 font-mono">
                      {jobStatus?.stage_message || 'Initializing pipeline...'}
                    </p>
                  </div>
                </div>
                <div className="mt-4 h-1 bg-surface-3 rounded-full overflow-hidden">
                  <div
                    className="progress-bar h-full"
                    style={{ width: `${jobStatus?.progress_pct || 0}%` }}
                  />
                </div>
                <p className="text-xs text-muted font-mono mt-2 text-right">
                  {jobStatus?.progress_pct || 0}%
                </p>
              </div>
            )}
            
            {!isCompleted && !isFailed && (
              <TerminalLogs jobId={jobId} />
            )}

            {/* Completed: PR Card first */}
            {isCompleted && results && (
              <>
                <div className="animate-slide-up">
                  <PRLinkCard prMeta={results.pr_meta} repoUrl={results.repo_url} />
                </div>

                <div className="animate-slide-up" style={{ animationDelay: '0.05s' }}>
                  <ResultCards stats={results.stats} />
                </div>

                <div className="animate-slide-up" style={{ animationDelay: '0.1s' }}>
                  <FindingsTabs results={results} />
                </div>
              </>
            )}

            {/* Failed state */}
            {isFailed && (
              <div className="glass-card p-8 border border-red-500/30 bg-red-500/5 text-center animate-fade-in">
                <div className="text-4xl mb-4">❌</div>
                <h2 className="text-text-bright font-bold text-xl mb-2">Review Failed</h2>
                <p className="text-red-400 text-sm font-mono mb-6">
                  {jobStatus?.error_message || 'An unexpected error occurred during the review pipeline.'}
                </p>
                <Link
                  href="/"
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-lg font-semibold text-sm text-white"
                  style={{ background: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)' }}
                >
                  ← Try Another Repository
                </Link>
              </div>
            )}

            {/* Loading placeholder */}
            {!jobStatus && !error && (
              <div className="space-y-4 animate-pulse">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="glass-card h-24 shimmer" />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
