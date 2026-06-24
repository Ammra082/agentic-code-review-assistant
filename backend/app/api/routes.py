"""FastAPI route handlers for the review API."""
from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.agent.graph import review_graph
from app.api.schemas import (
    DocstringChangeSchema,
    FindingSchema,
    HealthResponse,
    JobStatusResponse,
    PRMetaSchema,
    ReadmeChangeSchema,
    ReviewJobCreated,
    ReviewRequest,
    ReviewResultsResponse,
    VerificationLogSchema,
)
from app.db.crud import (
    create_job,
    fail_job,
    get_docstring_changes,
    get_findings,
    get_job,
    get_pr_meta,
    get_readme_change,
    get_verification_logs,
)
from app.db.session import get_db
from app.utils.logging import get_logger
from app.utils.text import extract_github_owner_repo

logger = get_logger(__name__)
router = APIRouter()

# Thread pool for running the synchronous LangGraph pipeline
_executor = ThreadPoolExecutor(max_workers=4)


# ──────────────────────────────────────────────────────────────────────────────
# Background Worker
# ──────────────────────────────────────────────────────────────────────────────

def _run_review_pipeline(job_id: str, repo_url: str, github_token: str | None = None) -> None:
    """
    Background worker that executes the LangGraph review pipeline.
    """
    from app.db.crud import fail_job
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        from app.agent.graph import review_graph

        initial_state = {
            "job_id": job_id,
            "repo_url": repo_url,
            "github_token": github_token,
            "owner": "",
            "repo_name": "",
            "full_name": "",
            "default_branch": "",
            "head_sha": "",
            "clone_url": "",
            "description": "",
            "language": "",
            "is_private": False,
            "clone_path": "",
            "file_records": [],
            "analyzable_files": [],
            "function_inventory": [],
            "docstring_plan": [],
            "docstring_patches": [],
            "raw_findings": [],
            "findings": [],
            "readme_path": None,
            "readme_original": None,
            "readme_improved": None,
            "readme_was_weak": False,
            "verification_results": [],
            "verification_passed": True,
            "branch_name": "",
            "commit_sha": "",
            "pr_number": None,
            "pr_url": None,
            "error": None,
            "stage": "started",
            "progress_pct": 5,
            "stats": {},
        }

        logger.info("Starting review pipeline", job_id=job_id)
        review_graph.invoke(initial_state)
        logger.info("Review pipeline complete", job_id=job_id)
    except Exception as e:
        logger.error("Pipeline crashed", job_id=job_id, error=str(e))
        try:
            fail_job(db, job_id, f"Pipeline error: {e}")
        except Exception:
            pass
    finally:
        db.close()



# ──────────────────────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse()



@router.post("/review", response_model=ReviewJobCreated, tags=["review"], status_code=201)
async def create_review(
    request: Request,
    background_tasks: BackgroundTasks,
    payload: ReviewRequest = Body(...),
    db: Session = Depends(get_db),
) -> ReviewJobCreated:
    """
    Submit a GitHub repository URL for automated code review.
    """
    # Extract OAuth token if provided
    auth_header = request.headers.get("Authorization")
    github_token = None
    if auth_header and auth_header.startswith("Bearer "):
        github_token = auth_header.split("Bearer ")[1]

    # Validate URL
    parsed = extract_github_owner_repo(payload.repo_url)
    if not parsed:
        raise HTTPException(status_code=400, detail="Invalid GitHub repository URL")

    # Create job record
    job = create_job(db, payload.repo_url)
    logger.info("Review job created", job_id=job.id, repo=payload.repo_url)

    # Launch pipeline in background thread
    background_tasks.add_task(_run_review_pipeline, job.id, payload.repo_url, github_token)

    return ReviewJobCreated(
        job_id=job.id,
        status=job.status,
    )


@router.get("/review/{job_id}/status", response_model=JobStatusResponse, tags=["review"])
async def get_review_status(job_id: str, db: Session = Depends(get_db)) -> JobStatusResponse:
    """Poll the current status and progress of a review job."""
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id!r} not found")
    return JobStatusResponse.model_validate(job)


@router.get("/review/{job_id}/results", response_model=ReviewResultsResponse, tags=["review"])
async def get_review_results(job_id: str, db: Session = Depends(get_db)) -> ReviewResultsResponse:
    """
    Retrieve the full review results for a completed job.

    Includes docstring changes, bug findings, README improvement,
    verification logs, and PR metadata.
    """
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id!r} not found")

    # Gather all sub-records
    docstring_changes = get_docstring_changes(db, job_id)
    findings = get_findings(db, job_id)
    readme_change = get_readme_change(db, job_id)
    verification_logs = get_verification_logs(db, job_id)
    pr_meta = get_pr_meta(db, job_id)

    # Build stats dynamically since it's not stored on Job
    from app.db.models import FileMeta, FunctionInventory

    analyzed_files = db.query(FileMeta).filter(FileMeta.job_id == job_id).count()
    total_functions = db.query(FunctionInventory).filter(FunctionInventory.job_id == job_id).count()
    undocumented_functions = db.query(FunctionInventory).filter(
        FunctionInventory.job_id == job_id,
        FunctionInventory.has_docstring == False
    ).count()

    docstrings_added = len([d for d in docstring_changes if d.applied])
    total_findings = len(findings)
    high_findings = len([f for f in findings if f.severity == "high"])
    medium_findings = len([f for f in findings if f.severity == "medium"])
    low_findings = len([f for f in findings if f.severity == "low"])

    verification_passed_count = sum(1 for v in verification_logs if v.passed)
    verification_checks = len(verification_logs)

    stats = {
        "analyzed_files": analyzed_files,
        "total_files": analyzed_files,
        "total_functions": total_functions,
        "undocumented_functions": undocumented_functions,
        "docstrings_added": docstrings_added,
        "total_findings": total_findings,
        "high_findings": high_findings,
        "medium_findings": medium_findings,
        "low_findings": low_findings,
        "readme_improved": bool(readme_change and readme_change.applied),
        "verification_passed": verification_passed_count == verification_checks and verification_checks > 0,
        "verification_checks": verification_checks,
        "verification_passed_count": verification_passed_count,
        "docstring_coverage_before": (
            round((total_functions - undocumented_functions) / total_functions * 100, 1)
            if total_functions > 0 else 0.0
        ),
        "docstring_coverage_after": (
            round((total_functions - undocumented_functions + docstrings_added) / total_functions * 100, 1)
            if total_functions > 0 else 0.0
        ),
    }

    if pr_meta:
        stats["pr_url"] = pr_meta.pr_url
        stats["branch_name"] = pr_meta.branch_name
        stats["pr_number"] = pr_meta.pr_number

    return ReviewResultsResponse(
        job_id=job.id,
        repo_url=job.repo_url,
        status=job.status,
        stats=stats,
        docstring_changes=[
            DocstringChangeSchema(
                file_path=dc.file_path,
                function_name=dc.function_name,
                line_number=dc.line_number,
                docstring_content=dc.docstring_content,
                applied=dc.applied,
                verified=dc.verified,
            )
            for dc in docstring_changes
        ],
        findings=[
            FindingSchema(
                file_path=f.file_path,
                line_start=f.line_start,
                line_end=f.line_end,
                rule_name=f.rule_name,
                severity=f.severity,
                title=f.title,
                explanation=f.explanation,
                suggested_fix=f.suggested_fix,
                code_snippet=f.code_snippet,
            )
            for f in findings
        ],
        readme_change=(
            ReadmeChangeSchema(
                original_content=readme_change.original_content,
                improved_content=readme_change.improved_content,
                reason=readme_change.reason,
                applied=readme_change.applied,
            )
            if readme_change else None
        ),
        verification_logs=[
            VerificationLogSchema(
                check_type=vl.check_type,
                file_path=vl.file_path,
                passed=vl.passed,
                output=vl.output,
            )
            for vl in verification_logs
        ],
        pr_meta=(
            PRMetaSchema(
                branch_name=pr_meta.branch_name,
                pr_number=pr_meta.pr_number,
                pr_url=pr_meta.pr_url,
                pr_title=pr_meta.pr_title,
                base_branch=pr_meta.base_branch,
            )
            if pr_meta else None
        ),
        error_message=job.error_message,
    )
