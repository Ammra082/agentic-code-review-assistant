// TypeScript types matching backend Pydantic schemas

export type JobStatus =
  | 'queued'
  | 'cloning'
  | 'analyzing'
  | 'documenting'
  | 'scanning'
  | 'improving_readme'
  | 'verifying'
  | 'pushing'
  | 'opening_pr'
  | 'completed'
  | 'failed';

export interface JobStatusResponse {
  job_id: string;
  repo_url: string;
  status: JobStatus;
  stage_message: string | null;
  progress_pct: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocstringChange {
  file_path: string;
  function_name: string;
  line_number: number;
  docstring_content: string;
  applied: boolean;
  verified: boolean;
}

export interface Finding {
  file_path: string;
  line_start: number;
  line_end: number | null;
  rule_name: string;
  severity: 'low' | 'medium' | 'high';
  title: string;
  explanation: string | null;
  suggested_fix: string | null;
  code_snippet: string | null;
}

export interface VerificationLog {
  check_type: string;
  file_path: string | null;
  passed: boolean;
  output: string | null;
}

export interface PRMeta {
  branch_name: string;
  pr_number: number | null;
  pr_url: string | null;
  pr_title: string | null;
  base_branch: string | null;
}

export interface ReadmeChange {
  original_content: string | null;
  improved_content: string;
  reason: string | null;
  applied: boolean;
}

export interface ReviewResults {
  job_id: string;
  repo_url: string;
  status: JobStatus;
  stats: Record<string, unknown>;
  docstring_changes: DocstringChange[];
  findings: Finding[];
  readme_change: ReadmeChange | null;
  verification_logs: VerificationLog[];
  pr_meta: PRMeta | null;
  error_message: string | null;
}

export interface ReviewJobCreated {
  job_id: string;
  status: string;
  message: string;
}

export const PIPELINE_STAGES: { key: JobStatus; label: string; icon: string }[] = [
  { key: 'queued', label: 'Queued', icon: '⏳' },
  { key: 'cloning', label: 'Cloning Repository', icon: '📦' },
  { key: 'analyzing', label: 'Analyzing Code', icon: '🔍' },
  { key: 'documenting', label: 'Generating Docstrings', icon: '📝' },
  { key: 'scanning', label: 'Scanning for Bugs', icon: '🐛' },
  { key: 'improving_readme', label: 'Improving README', icon: '📖' },
  { key: 'verifying', label: 'Verifying Changes', icon: '✅' },
  { key: 'pushing', label: 'Pushing Branch', icon: '🚀' },
  { key: 'opening_pr', label: 'Opening Pull Request', icon: '🔀' },
  { key: 'completed', label: 'Completed', icon: '🎉' },
];
