'use client';

import { useRouter } from 'next/navigation';
import RepoInput from '@/components/RepoInput';

export default function HomePage() {
  const router = useRouter();

  const handleJobCreated = (jobId: string) => {
    router.push(`/review/${jobId}`);
  };

  return (
    <main className="min-h-screen bg-void relative overflow-hidden">
      {/* Background effects */}
      <div className="absolute inset-0 bg-grid opacity-100" />
      <div
        className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[400px] rounded-full opacity-20 blur-3xl pointer-events-none"
        style={{ background: 'radial-gradient(ellipse, #6366f1 0%, transparent 70%)' }}
      />
      <div
        className="absolute bottom-0 right-0 w-[600px] h-[400px] rounded-full opacity-10 blur-3xl pointer-events-none"
        style={{ background: 'radial-gradient(ellipse, #8b5cf6 0%, transparent 70%)' }}
      />

      <div className="relative z-10 flex flex-col items-center justify-center min-h-screen px-4 py-20">
        {/* Hero */}
        <div className="text-center mb-12 animate-slide-up">
          <h1 className="text-5xl sm:text-6xl lg:text-7xl font-bold tracking-tight mb-6">
            <span className="text-text-bright">Agentic</span>{' '}
            <span className="text-gradient-accent">Code Review</span>
          </h1>
          <p className="text-xl text-text-dim max-w-2xl mx-auto leading-relaxed mb-4">
            Paste a GitHub repo URL. The AI agent clones it, analyzes the code,
            generates docstrings, detects bugs, and opens a{' '}
            <span className="text-text-bright font-semibold">real Pull Request</span> — automatically.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-4 text-sm text-muted">
            <span className="flex items-center gap-1.5">
              <span className="text-green-400">✓</span> Python AST analysis
            </span>
            <span className="flex items-center gap-1.5">
              <span className="text-green-400">✓</span> Google-style docstrings
            </span>
            <span className="flex items-center gap-1.5">
              <span className="text-green-400">✓</span> Rule-based bug detection
            </span>
            <span className="flex items-center gap-1.5">
              <span className="text-green-400">✓</span> GitHub PR creation
            </span>
          </div>
        </div>

        {/* Input */}
        <div className="w-full animate-slide-up" style={{ animationDelay: '0.1s' }}>
          <RepoInput onJobCreated={handleJobCreated} />
        </div>

        {/* Feature Pills */}
        <div className="mt-20 grid grid-cols-1 sm:grid-cols-3 gap-6 max-w-4xl w-full animate-fade-in" style={{ animationDelay: '0.2s' }}>
          {[
            {
              icon: '🔍',
              title: 'Deep Analysis',
              desc: 'AST parsing extracts every function, class, and method. Tracks docstring coverage before and after.',
            },
            {
              icon: '🛡️',
              title: 'Safe by Design',
              desc: 'Never touches lockfiles, binaries, or secrets. Validates every patch before writing. Skips ambiguous changes.',
            },
            {
              icon: '🔀',
              title: 'Real GitHub PR',
              desc: 'Clones locally, commits to a new branch, pushes, and opens a structured PR with full review notes.',
            },
          ].map((feature) => (
            <div key={feature.title} className="glass-card glass-card-hover p-6 text-center">
              <div className="text-3xl mb-3">{feature.icon}</div>
              <h3 className="text-text-bright font-semibold mb-2">{feature.title}</h3>
              <p className="text-text-dim text-sm leading-relaxed">{feature.desc}</p>
            </div>
          ))}
        </div>

        {/* Pipeline diagram */}
        <div className="mt-16 max-w-4xl w-full animate-fade-in" style={{ animationDelay: '0.3s' }}>
          <p className="text-center text-xs text-muted font-mono uppercase tracking-widest mb-6">Pipeline</p>
          <div className="flex flex-wrap items-center justify-center gap-2 text-xs font-mono">
            {[
              'Clone', 'Filter', 'AST Parse', 'Plan Docs',
              'Patch', 'Bug Scan', 'Explain', 'README',
              'Verify', 'Git Push', 'Open PR', 'Report',
            ].map((step, idx, arr) => (
              <span key={step} className="flex items-center gap-2">
                <span className="px-3 py-1.5 bg-surface-2 border border-border rounded-lg text-text-dim hover:border-indigo-500/40 hover:text-indigo-300 transition-colors">
                  {step}
                </span>
                {idx < arr.length - 1 && (
                  <span className="text-border-bright">→</span>
                )}
              </span>
            ))}
          </div>
        </div>
      </div>
    </main>
  );
}
