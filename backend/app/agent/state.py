"""
LangGraph agent state definition.
The state is a TypedDict that flows through all pipeline nodes.
"""
from __future__ import annotations

from typing import Any, Optional, TypedDict


class AgentState(TypedDict):
    """Shared state that flows between all LangGraph nodes."""

    # ── Job Identity ────────────────────────────────────────────────────────
    job_id: str
    repo_url: str
    github_token: Optional[str]

    # ── Repo Info ────────────────────────────────────────────────────────────
    owner: str
    repo_name: str
    full_name: str
    default_branch: str
    head_sha: str
    clone_url: str
    description: str
    language: str
    is_private: bool

    # ── Local Workspace ──────────────────────────────────────────────────────
    clone_path: str          # Absolute path to the cloned repo

    # ── File Tree ────────────────────────────────────────────────────────────
    file_records: list[dict]     # FileRecord serialized as dict
    analyzable_files: list[str]  # Paths of Python files to analyze

    # ── AST Analysis ─────────────────────────────────────────────────────────
    function_inventory: list[dict]  # FunctionInfo serialized

    # ── Docstring Planning ───────────────────────────────────────────────────
    docstring_plan: list[dict]   # {function_name, file_path, line_start, ...}

    # ── Docstring Patches ────────────────────────────────────────────────────
    docstring_patches: list[dict]  # {file_path, function_name, docstring, applied, verified}

    # ── Bug Scan ─────────────────────────────────────────────────────────────
    raw_findings: list[dict]     # From rule scanner

    # ── Bug Explanations ─────────────────────────────────────────────────────
    findings: list[dict]         # With LLM explanations added

    # ── README ───────────────────────────────────────────────────────────────
    readme_path: Optional[str]
    readme_original: Optional[str]
    readme_improved: Optional[str]
    readme_was_weak: bool

    # ── Verification ─────────────────────────────────────────────────────────
    verification_results: list[dict]
    verification_passed: bool

    # ── Git / PR ─────────────────────────────────────────────────────────────
    branch_name: str
    commit_sha: str
    pr_number: Optional[int]
    pr_url: Optional[str]

    # ── Error Handling ────────────────────────────────────────────────────────
    error: Optional[str]

    # ── Summary Stats ─────────────────────────────────────────────────────────
    stats: dict[str, Any]
