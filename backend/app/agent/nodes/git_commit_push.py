"""Node 10: Git commit and push — create branch, commit all changes, push to GitHub."""
from __future__ import annotations

from pathlib import Path

from git import Repo

from app.agent.state import AgentState
from app.db.crud import create_pr_meta, update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.services.git_service import create_branch, has_changes, push_branch, stage_and_commit
from app.utils.logging import get_logger

logger = get_logger(__name__)


def git_commit_push(state: AgentState) -> AgentState:
    """
    Create a new branch, commit all changes, and push to GitHub.

    Branch name format: codex/review-<job_id_prefix>

    Args:
        state: Agent state with clone_path, job_id, clone_url.

    Returns:
        Updated state with branch_name and commit_sha.
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    clone_path = state["clone_path"]
    clone_url = state.get("clone_url", "")
    default_branch = state.get("default_branch", "main")

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.PUSHING, "Preparing commit...", 82)

        repo = Repo(clone_path)
        branch_name = f"codex/review-{job_id[:8]}"

        # Check if there are any changes to commit
        if not has_changes(repo):
            logger.info("No changes to commit — skipping push")
            update_job_status(
                db, job_id, JobStatus.PUSHING,
                "No file changes detected — nothing to commit.", 85
            )
            # Create PR meta placeholder
            create_pr_meta(
                db,
                job_id=job_id,
                branch_name=default_branch,
                base_branch=default_branch,
            )
            return {
                **state,
                "branch_name": default_branch,
                "commit_sha": state.get("head_sha", ""),
            }

        # Create new branch
        create_branch(repo, branch_name)

        # Build commit message
        patches = state.get("docstring_patches", [])
        findings = state.get("findings", [])
        readme_was_weak = state.get("readme_was_weak", False)
        applied = sum(1 for p in patches if p.get("applied"))

        msg_parts = ["chore(codex): automated code review improvements\n"]
        if applied:
            msg_parts.append(f"- Added {applied} Google-style docstrings")
        if findings:
            msg_parts.append(f"- Detected {len(findings)} code issues (see PR description)")
        if readme_was_weak:
            msg_parts.append("- Improved README.md")
        msg_parts.append(f"\nJob ID: {job_id}")

        commit_message = "\n".join(msg_parts)

        # Stage and commit
        commit_sha = stage_and_commit(repo, commit_message)

        update_job_status(db, job_id, JobStatus.PUSHING, f"Pushing branch {branch_name}...", 87)

        # Push to remote
        push_branch(repo, branch_name, clone_url)

        # Store branch info in DB
        create_pr_meta(
            db,
            job_id=job_id,
            branch_name=branch_name,
            base_branch=default_branch,
        )

        update_job_status(
            db, job_id, JobStatus.PUSHING,
            f"Branch {branch_name} pushed successfully.", 90
        )

        return {
            **state,
            "branch_name": branch_name,
            "commit_sha": commit_sha,
        }

    except Exception as e:
        logger.error("git_commit_push failed", error=str(e))
        return {**state, "error": f"Git push failed: {e}"}
    finally:
        db.close()
