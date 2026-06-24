'use client';

import { useState } from 'react';
import { useSession } from 'next-auth/react';
import { submitReview } from '@/lib/api';

const SAMPLE_REPOS = [
  { url: 'https://github.com/pallets/flask', label: 'Flask', desc: 'Python web framework' },
  { url: 'https://github.com/tiangolo/fastapi', label: 'FastAPI', desc: 'Modern Python API framework' },
  { url: 'https://github.com/psf/requests', label: 'Requests', desc: 'HTTP library for Python' },
  { url: 'https://github.com/encode/httpx', label: 'HTTPX', desc: 'Async HTTP client' },
];

interface Props {
  onJobCreated: (jobId: string) => void;
}

export default function RepoInput({ onJobCreated }: Props) {
  const { data: session } = useSession();
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (repoUrl: string = url) => {
    const trimmed = repoUrl.trim();
    if (!trimmed) return;
    if (!trimmed.includes('github.com')) {
      setError('Please enter a valid GitHub repository URL');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const token = session?.accessToken as string | undefined;
      const result = await submitReview(trimmed, token);
      onJobCreated(result.job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit review');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto space-y-6">
      {/* URL Input */}
      <div className="glass-card p-1 flex items-center gap-2">
        {/* GitHub Icon */}
        <div className="flex-shrink-0 pl-4">
          <svg viewBox="0 0 24 24" className="w-5 h-5 text-text-dim" fill="currentColor">
            <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
          </svg>
        </div>

        <input
          id="repo-url-input"
          type="url"
          value={url}
          onChange={(e) => { setUrl(e.target.value); setError(null); }}
          onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
          placeholder="https://github.com/owner/repository"
          className="flex-1 bg-transparent text-text-bright placeholder-muted font-mono text-sm py-4 outline-none"
          disabled={loading}
          autoComplete="off"
          spellCheck={false}
        />

        <button
          id="analyze-btn"
          onClick={() => handleSubmit()}
          disabled={loading || !url.trim()}
          className="flex-shrink-0 mr-1 px-6 py-3 rounded-lg font-semibold text-sm transition-all duration-200 disabled:opacity-40 disabled:cursor-not-allowed"
          style={{
            background: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
            boxShadow: loading ? 'none' : '0 0 20px rgba(99, 102, 241, 0.4)',
          }}
        >
          {loading ? (
            <span className="flex items-center gap-2">
              <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              Starting...
            </span>
          ) : (
            <span className="flex items-center gap-2">
              <span>Analyze</span>
              <span>→</span>
            </span>
          )}
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 px-4 py-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-sm animate-fade-in">
          <span>⚠</span>
          <span>{error}</span>
        </div>
      )}

      {/* Sample Repos */}
      <div>
        <p className="text-xs text-muted font-mono mb-3 uppercase tracking-wider">
          — Try with a sample repository
        </p>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {SAMPLE_REPOS.map((repo) => (
            <button
              key={repo.url}
              id={`sample-${repo.label.toLowerCase()}`}
              onClick={() => {
                setUrl(repo.url);
                handleSubmit(repo.url);
              }}
              disabled={loading}
              className="glass-card glass-card-hover text-left p-3 disabled:opacity-40 disabled:cursor-not-allowed group"
            >
              <div className="text-text-bright text-sm font-semibold group-hover:text-accent-bright transition-colors">
                {repo.label}
              </div>
              <div className="text-muted text-xs mt-0.5">{repo.desc}</div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
