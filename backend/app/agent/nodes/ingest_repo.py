"""Node 1: Ingest repo — validate URL, resolve metadata, clone locally."""
from __future__ import annotations

from pathlib import Path

from app.agent.state import AgentState
from app.db.crud import update_job_status, upsert_repo_meta
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.services.github_service import resolve_repo_info
from app.services.git_service import clone_repository
from app.utils.config import settings
from app.utils.logging import get_logger
from app.utils.text import slugify_repo_url

logger = get_logger(__name__)


def ingest_repo(state: AgentState) -> AgentState:
    """
    Clone the GitHub repository and resolve its metadata.

    Updates the job status to CLONING, resolves repo info via GitHub API,
    clones the repo locally into a unique workspace directory, and stores
    repo metadata in the database.

    Args:
        state: Current agent state with job_id and repo_url set.

    Returns:
        Updated state with clone_path, owner, repo_name, and repo metadata.
    """
    job_id = state["job_id"]
    repo_url = state["repo_url"]

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.CLONING, "Resolving repository...", 10)

        # Resolve repo info via GitHub API
        github_token = state.get("github_token")
        info = resolve_repo_info(repo_url, github_token)
        logger.info("Repo resolved", full_name=info.full_name, branch=info.default_branch)

        # Build unique clone destination
        slug = slugify_repo_url(repo_url)
        dest = Path(settings.temp_repos_dir) / f"{job_id}_{slug}"

        update_job_status(db, job_id, JobStatus.CLONING, f"Cloning {info.full_name}...", 15)

        # Clone the repository
        repo = clone_repository(info.clone_url, dest, github_token)

        # Store repo metadata
        upsert_repo_meta(
            db,
            job_id,
            owner=info.owner,
            repo_name=info.name,
            full_name=info.full_name,
            default_branch=info.default_branch,
            head_sha=info.head_sha,
            clone_path=str(dest),
            language=info.language or "",
            star_count=info.star_count,
            is_private=info.is_private,
            description=info.description or "",
        )

        update_job_status(db, job_id, JobStatus.CLONING, "Repository cloned successfully.", 20)

        return {
            **state,
            "owner": info.owner,
            "repo_name": info.name,
            "full_name": info.full_name,
            "default_branch": info.default_branch,
            "head_sha": info.head_sha,
            "clone_url": info.clone_url,
            "description": info.description or "",
            "language": info.language or "",
            "is_private": info.is_private,
            "clone_path": str(dest),
            "error": None,
        }

    except Exception as e:
        logger.error("ingest_repo failed", error=str(e))
        return {**state, "error": f"Repository ingestion failed: {e}"}
    finally:
        db.close()
