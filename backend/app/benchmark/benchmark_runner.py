"""
Benchmark runner — submits a local seeded repo to the review agent
and measures key quality metrics.

Usage:
    cd agentic-code-review-assistant/backend
    python -m app.benchmark.benchmark_runner [--repo-url URL]
"""
from __future__ import annotations

import argparse
import time
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.benchmark.metrics import (
    EXPECTED_FINDINGS,
    compute_bug_detection_metrics,
    compute_docstring_metrics,
    format_benchmark_report,
)
from app.db.crud import (
    create_job,
    get_docstring_changes,
    get_findings,
    get_job,
)
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.agent.graph import review_graph
from app.utils.config import settings


def _wait_for_job(job_id: str, timeout: int = 600) -> str:
    """Poll job status until complete or timed out. Returns final status."""
    from app.db.models import JobStatus
    deadline = time.time() + timeout
    db = SessionLocal()
    try:
        while time.time() < deadline:
            job = get_job(db, job_id)
            if job and job.status in (JobStatus.COMPLETED.value, JobStatus.FAILED.value):
                return job.status
            time.sleep(3)
        return "timeout"
    finally:
        db.close()


def run_benchmark(repo_url: str) -> None:
    """
    Run the full review pipeline on a repository and print benchmark metrics.

    Args:
        repo_url: GitHub repository URL to analyze.
    """
    init_db()
    db = SessionLocal()

    print(f"\n🚀 Starting benchmark review of: {repo_url}")
    start_time = time.time()

    # Create job
    job = create_job(db, repo_url)
    job_id = job.id
    db.close()

    print(f"   Job ID: {job_id}")
    print("   Running pipeline (this may take 2–5 minutes)...")

    # Run pipeline synchronously
    initial_state = {
        "job_id": job_id,
        "repo_url": repo_url,
        "owner": "", "repo_name": "", "full_name": "",
        "default_branch": "", "head_sha": "", "clone_url": "",
        "description": "", "language": "", "is_private": False,
        "clone_path": "", "file_records": [], "analyzable_files": [],
        "function_inventory": [], "docstring_plan": [], "docstring_patches": [],
        "raw_findings": [], "findings": [],
        "readme_path": None, "readme_original": None,
        "readme_improved": None, "readme_was_weak": False,
        "verification_results": [], "verification_passed": True,
        "branch_name": "", "commit_sha": "",
        "pr_number": None, "pr_url": None,
        "error": None, "stats": {},
    }

    try:
        final_state = review_graph.invoke(initial_state)
    except Exception as e:
        print(f"❌ Pipeline error: {e}")
        return

    elapsed = time.time() - start_time

    # Gather metrics
    db = SessionLocal()
    try:
        patches = get_docstring_changes(db, job_id)
        findings = get_findings(db, job_id)

        patch_dicts = [
            {"function_name": p.function_name, "applied": p.applied}
            for p in patches
        ]
        finding_dicts = [{"rule_name": f.rule_name, "severity": f.severity} for f in findings]

        func_inventory = final_state.get("function_inventory", [])

        docstring_metrics = compute_docstring_metrics(func_inventory, patch_dicts)
        bug_metrics = compute_bug_detection_metrics(finding_dicts, EXPECTED_FINDINGS)
        pr_url = final_state.get("pr_url")

        report = format_benchmark_report(docstring_metrics, bug_metrics, elapsed, pr_url)
        print("\n" + report)

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Agentic Code Review benchmark")
    parser.add_argument(
        "--repo-url",
        default="https://github.com/encode/httpx",
        help="GitHub repository URL to benchmark (default: httpx)",
    )
    args = parser.parse_args()

    # Load settings
    settings_path = Path(__file__).parent.parent.parent.parent / ".env"
    if settings_path.exists():
        from dotenv import load_dotenv
        load_dotenv(settings_path)

    run_benchmark(args.repo_url)
