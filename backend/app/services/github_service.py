"""GitHub API service — repo metadata, PR creation via PyGitHub."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from github import Github, GithubException
from github.Repository import Repository

from app.utils.config import settings
from app.utils.logging import get_logger
from app.utils.text import extract_github_owner_repo

logger = get_logger(__name__)


@dataclass
class RepoInfo:
    owner: str
    name: str
    full_name: str
    default_branch: str
    head_sha: str
    clone_url: str
    ssh_url: str
    description: Optional[str]
    language: Optional[str]
    star_count: int
    is_private: bool


def get_github_client(token: Optional[str] = None) -> Github:
    """Return an authenticated PyGitHub client."""
    return Github(token or settings.github_token)


def resolve_repo_info(repo_url: str, token: Optional[str] = None) -> RepoInfo:
    """
    Resolve repository metadata from a GitHub URL.

    Args:
        repo_url: GitHub repository URL (HTTPS or SSH).
        token: Optional GitHub token.

    Returns:
        RepoInfo with owner, name, branch, and latest SHA.

    Raises:
        ValueError: If URL is not a valid GitHub repo URL.
        GithubException: If the repo cannot be accessed.
    """
    parsed = extract_github_owner_repo(repo_url)
    if not parsed:
        raise ValueError(f"Not a valid GitHub URL: {repo_url!r}")

    owner, repo_name = parsed
    logger.info("Resolving repo", owner=owner, repo=repo_name)

    gh = get_github_client(token)
    try:
        repo: Repository = gh.get_repo(f"{owner}/{repo_name}")
    except GithubException as e:
        raise GithubException(e.status, f"Cannot access {owner}/{repo_name}: {e.data}") from e

    branch = repo.default_branch
    try:
        head_sha = repo.get_branch(branch).commit.sha
    except GithubException:
        head_sha = ""

    return RepoInfo(
        owner=owner,
        name=repo_name,
        full_name=repo.full_name,
        default_branch=branch,
        head_sha=head_sha,
        clone_url=repo.clone_url,
        ssh_url=repo.ssh_url,
        description=repo.description,
        language=repo.language,
        star_count=repo.stargazers_count,
        is_private=repo.private,
    )


def open_pull_request(
    owner: str,
    repo_name: str,
    branch: str,
    base_branch: str,
    title: str,
    body: str,
    token: Optional[str] = None,
) -> tuple[int, str]:
    """
    Open a GitHub Pull Request.

    Args:
        owner: Repository owner.
        repo_name: Repository name.
        branch: Head branch (the branch to merge from).
        base_branch: Target branch (merge into).
        title: PR title.
        body: PR description (Markdown).
        token: Optional GitHub token.

    Returns:
        Tuple of (pr_number, pr_html_url).

    Raises:
        GithubException: If the PR cannot be created.
    """
    gh = get_github_client(token)
    repo = gh.get_repo(f"{owner}/{repo_name}")

    logger.info("Opening PR", branch=branch, base=base_branch)
    pr = repo.create_pull(
        title=title,
        body=body,
        head=branch,
        base=base_branch,
        draft=False,
    )
    logger.info("PR created", number=pr.number, url=pr.html_url)
    return pr.number, pr.html_url
