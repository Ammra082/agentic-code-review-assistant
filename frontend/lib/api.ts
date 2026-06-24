// Typed API client for the FastAPI backend

import type {
  JobStatusResponse,
  ReviewJobCreated,
  ReviewResults,
} from './types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const { headers: extraHeaders, ...restOptions } = options ?? {};
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(extraHeaders as Record<string, string>),
    },
    ...restOptions,
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }

  return res.json() as Promise<T>;
}

/** Submit a GitHub repo URL for review. Returns job_id immediately. */
export async function submitReview(repoUrl: string, token?: string): Promise<ReviewJobCreated> {
  const headers: Record<string, string> = {};
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return apiFetch<ReviewJobCreated>('/review', {
    method: 'POST',
    headers,
    body: JSON.stringify({ repo_url: repoUrl }),
  });
}

/** Poll the current pipeline status of a review job. */
export async function getJobStatus(jobId: string): Promise<JobStatusResponse> {
  return apiFetch<JobStatusResponse>(`/review/${jobId}/status`);
}

/** Fetch the full review results (all findings, diffs, PR link). */
export async function getJobResults(jobId: string): Promise<ReviewResults> {
  return apiFetch<ReviewResults>(`/review/${jobId}/results`);
}

/** Health check. */
export async function healthCheck(): Promise<{ status: string }> {
  return apiFetch<{ status: string }>('/health');
}
