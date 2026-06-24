'use client';

import type { JobStatus, JobStatusResponse } from '@/lib/types';
import { PIPELINE_STAGES } from '@/lib/types';
import { statusToStageIndex } from '@/lib/utils';

interface Props {
  jobStatus: JobStatusResponse | null;
}

function StageIcon({ status }: { status: 'done' | 'active' | 'pending' | 'error' }) {
  if (status === 'done') {
    return (
      <div className="w-6 h-6 rounded-full bg-green-500/20 border border-green-500/50 flex items-center justify-center flex-shrink-0">
        <svg className="w-3 h-3 text-green-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
        </svg>
      </div>
    );
  }
  if (status === 'active') {
    return (
      <div className="w-6 h-6 rounded-full bg-indigo-500/20 border border-indigo-500 flex items-center justify-center flex-shrink-0 relative">
        <div className="w-2 h-2 rounded-full bg-indigo-400 animate-pulse" />
        <div className="absolute inset-0 rounded-full border border-indigo-500/40 animate-ping" />
      </div>
    );
  }
  if (status === 'error') {
    return (
      <div className="w-6 h-6 rounded-full bg-red-500/20 border border-red-500/50 flex items-center justify-center flex-shrink-0">
        <span className="text-red-400 text-xs font-bold">✕</span>
      </div>
    );
  }
  return (
    <div className="w-6 h-6 rounded-full border border-border flex items-center justify-center flex-shrink-0">
      <div className="w-2 h-2 rounded-full bg-subtle" />
    </div>
  );
}

export default function ProgressTracker({ jobStatus }: Props) {
  if (!jobStatus) {
    return (
      <div className="glass-card p-4 animate-pulse">
        <div className="h-4 bg-surface-3 rounded w-32 mb-4" />
        {[...Array(10)].map((_, i) => (
          <div key={i} className="flex items-center gap-3 mb-3">
            <div className="w-6 h-6 rounded-full bg-surface-3" />
            <div className="h-3 bg-surface-3 rounded flex-1" />
          </div>
        ))}
      </div>
    );
  }

  const currentStatus = jobStatus.status;
  const currentIdx = statusToStageIndex(currentStatus);
  const isFailed = currentStatus === 'failed';

  return (
    <div className="glass-card p-5 space-y-1">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-text-bright font-mono uppercase tracking-wider">
          Pipeline
        </h3>
        <span className={`text-xs font-mono px-2 py-1 rounded-full border ${
          isFailed
            ? 'text-red-400 border-red-500/30 bg-red-500/10'
            : currentStatus === 'completed'
            ? 'text-green-400 border-green-500/30 bg-green-500/10'
            : 'text-indigo-400 border-indigo-500/30 bg-indigo-500/10'
        }`}>
          {currentStatus.replace('_', ' ')}
        </span>
      </div>

      {/* Progress bar */}
      <div className="h-1 bg-surface-3 rounded-full mb-4 overflow-hidden">
        <div
          className="progress-bar"
          style={{ width: `${jobStatus.progress_pct}%` }}
        />
      </div>

      {/* Stage list */}
      <div className="space-y-1">
        {PIPELINE_STAGES.filter(s => s.key !== 'failed').map((stage, idx) => {
          let stageStatus: 'done' | 'active' | 'pending' | 'error' = 'pending';

          if (isFailed && idx === currentIdx) {
            stageStatus = 'error';
          } else if (idx < currentIdx || currentStatus === 'completed') {
            stageStatus = 'done';
          } else if (idx === currentIdx) {
            stageStatus = 'active';
          }

          return (
            <div
              key={stage.key}
              className={`flex items-center gap-3 px-2 py-2 rounded-lg transition-all duration-300 ${
                stageStatus === 'active' ? 'bg-indigo-500/5' : ''
              }`}
            >
              <StageIcon status={stageStatus} />
              <div className="flex-1 min-w-0">
                <span className={`text-sm font-medium ${
                  stageStatus === 'done' ? 'text-text-dim' :
                  stageStatus === 'active' ? 'text-text-bright' :
                  stageStatus === 'error' ? 'text-red-400' :
                  'text-subtle'
                }`}>
                  {stage.label}
                </span>
              </div>
              {stageStatus === 'active' && (
                <span className="text-xs text-indigo-400 font-mono">running</span>
              )}
            </div>
          );
        })}
      </div>

      {/* Stage message */}
      {jobStatus.stage_message && (
        <div className="mt-4 pt-4 border-t border-border">
          <p className="text-xs text-muted font-mono leading-relaxed">
            <span className="text-green-400">› </span>
            {jobStatus.stage_message}
          </p>
        </div>
      )}

      {/* Error message */}
      {jobStatus.error_message && (
        <div className="mt-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
          <p className="text-xs text-red-400 font-mono">{jobStatus.error_message}</p>
        </div>
      )}
    </div>
  );
}
