"""Git service — clone, branch, commit, and push using GitPython."""
from __future__ import annotations

import shutil
from pathlib import Path

import git
from git import Repo, GitCommandError

from app.utils.config import settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


def _authenticated_url(url: str, token: str | None = None) -> str:
    """Inject GitHub token into an HTTPS clone URL."""
    actual_token = token or settings.github_token
    username = settings.github_username
    if url.startswith("https://") and actual_token:
        # https://github.com/... → https://USERNAME:TOKEN@github.com/...
        if username:
            return url.replace("https://", f"https://{username}:{actual_token}@", 1)
        else:
            return url.replace("https://", f"https://{actual_token}@", 1)
    return url
    return url




def clone_repository(clone_url: str, dest: Path, token: str | None = None) -> Repo:
    """
    Clone a repository to the destination path.
    Injects authentication if available.
    """
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)

    auth_url = _authenticated_url(clone_url, token)
    logger.debug("Cloning repository", clone_url=clone_url, dest=str(dest))

    repo = Repo.clone_from(
        auth_url,
        str(dest),
        depth=1,  # Shallow clone for speed
        single_branch=True,
    )
    logger.info("Clone complete", path=str(dest))
    return repo


def create_branch(repo: Repo, branch_name: str) -> None:
    """
    Create and checkout a new branch in a local repo.

    Args:
        repo: GitPython Repo object.
        branch_name: Name of the new branch to create.

    Raises:
        GitCommandError: If branch creation fails.
    """
    logger.info("Creating branch", branch=branch_name)
    repo.git.checkout("-b", branch_name)


def stage_and_commit(repo: Repo, message: str) -> str:
    """
    Stage all changed files and create a commit.

    Args:
        repo: GitPython Repo object.
        message: Commit message.

    Returns:
        The new commit SHA.
    """
    # Configure author
    with repo.config_writer() as cw:
        cw.set_value("user", "name", settings.git_author_name)
        cw.set_value("user", "email", settings.git_author_email)

    repo.git.add("-A")
    repo.index.commit(message)
    head_sha = repo.head.commit.hexsha
    logger.info("Committed changes", sha=head_sha[:8], message=message[:60])
    return head_sha


def push_branch(repo: Repo, branch_name: str, remote_url: str) -> None:
    """
    Push a local branch to the GitHub remote.

    Args:
        repo: GitPython Repo object.
        branch_name: Branch to push.
        remote_url: Authenticated remote URL.

    Raises:
        GitCommandError: If the push fails.
    """
    auth_url = _authenticated_url(remote_url)

    # Ensure 'origin' points to the authenticated URL
    if "origin" in [r.name for r in repo.remotes]:
        repo.remotes.origin.set_url(auth_url)
    else:
        repo.create_remote("origin", auth_url)

    logger.info("Pushing branch", branch=branch_name)
    repo.remotes.origin.push(refspec=f"{branch_name}:{branch_name}", force=False)
    logger.info("Push complete")


def has_changes(repo: Repo) -> bool:
    """Return True if there are staged or unstaged changes in the working tree."""
    return repo.is_dirty(untracked_files=True)


def cleanup_repo(path: Path) -> None:
    """Remove the cloned repository directory."""
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)
        logger.info("Cleaned up repo", path=str(path))
