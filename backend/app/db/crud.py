"""CRUD helpers for all database models."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.db.models import (
    DocstringChange,
    FileMeta,
    Finding,
    FunctionInventory,
    Job,
    JobStatus,
    PRMeta,
    ReadmeChange,
    RepoMeta,
    VerificationLog,
)


# ──────────────────────────────────────────────────────────────────────────────
# Job CRUD
# ──────────────────────────────────────────────────────────────────────────────

def create_job(db: Session, repo_url: str) -> Job:
    """Create a new review job in QUEUED state."""
    job = Job(
        id=str(uuid.uuid4()),
        repo_url=repo_url,
        status=JobStatus.QUEUED.value,
        progress_pct=0,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def get_job(db: Session, job_id: str) -> Optional[Job]:
    """Retrieve a job by its ID."""
    return db.query(Job).filter(Job.id == job_id).first()


def update_job_status(
    db: Session,
    job_id: str,
    status: JobStatus,
    message: str = "",
    progress_pct: int = 0,
) -> None:
    """Update the status, message, and progress of a job."""
    db.query(Job).filter(Job.id == job_id).update(
        {
            "status": status.value,
            "stage_message": message,
            "progress_pct": progress_pct,
            "updated_at": datetime.now(timezone.utc),
        }
    )
    db.commit()


def fail_job(db: Session, job_id: str, error: str) -> None:
    """Mark a job as failed with an error message."""
    db.query(Job).filter(Job.id == job_id).update(
        {
            "status": JobStatus.FAILED.value,
            "error_message": error,
            "updated_at": datetime.now(timezone.utc),
        }
    )
    db.commit()


def complete_job(db: Session, job_id: str, stats: dict = None) -> None:
    """Mark a job as completed and save summary stats into real columns."""
    now = datetime.now(timezone.utc)
    update_data = {
        "status": JobStatus.COMPLETED.value,
        "progress_pct": 100,
        "completed_at": now,
        "updated_at": now,
        "stage_message": "Review complete!",
    }
    # Store summary counts into existing columns if the model has them
    if stats:
        safe_fields = {
            "total_files", "analyzed_files", "total_functions",
            "docstrings_added", "total_findings"
        }
        from sqlalchemy import inspect as sa_inspect
        from app.db.models import Job as _Job
        job_cols = {c.key for c in sa_inspect(_Job).mapper.columns}
        for k, v in stats.items():
            if k in safe_fields and k in job_cols:
                update_data[k] = v

    db.query(Job).filter(Job.id == job_id).update(update_data)
    db.commit()


# ──────────────────────────────────────────────────────────────────────────────
# Repo Meta CRUD
# ──────────────────────────────────────────────────────────────────────────────

def upsert_repo_meta(db: Session, job_id: str, **kwargs) -> RepoMeta:
    """Create or update repository metadata for a job."""
    existing = db.query(RepoMeta).filter(RepoMeta.job_id == job_id).first()
    if existing:
        for k, v in kwargs.items():
            setattr(existing, k, v)
        db.commit()
        db.refresh(existing)
        return existing
    meta = RepoMeta(job_id=job_id, **kwargs)
    db.add(meta)
    db.commit()
    db.refresh(meta)
    return meta


# ──────────────────────────────────────────────────────────────────────────────
# File Meta CRUD
# ──────────────────────────────────────────────────────────────────────────────

def create_file_meta(db: Session, job_id: str, **kwargs) -> FileMeta:
    meta = FileMeta(job_id=job_id, **kwargs)
    db.add(meta)
    db.commit()
    db.refresh(meta)
    return meta


def get_file_metas(db: Session, job_id: str) -> list[FileMeta]:
    return db.query(FileMeta).filter(FileMeta.job_id == job_id).all()


def update_file_meta(db: Session, meta_id: int, **kwargs) -> None:
    db.query(FileMeta).filter(FileMeta.id == meta_id).update(kwargs)
    db.commit()


# ──────────────────────────────────────────────────────────────────────────────
# Function Inventory CRUD
# ──────────────────────────────────────────────────────────────────────────────

def create_function(db: Session, file_meta_id: int, job_id: str, **kwargs) -> FunctionInventory:
    func = FunctionInventory(file_meta_id=file_meta_id, job_id=job_id, **kwargs)
    db.add(func)
    db.commit()
    db.refresh(func)
    return func


def get_undocumented_functions(db: Session, job_id: str) -> list[FunctionInventory]:
    return (
        db.query(FunctionInventory)
        .filter(FunctionInventory.job_id == job_id, FunctionInventory.has_docstring == False)
        .all()
    )


# ──────────────────────────────────────────────────────────────────────────────
# Findings CRUD
# ──────────────────────────────────────────────────────────────────────────────

def create_finding(db: Session, job_id: str, **kwargs) -> Finding:
    finding = Finding(job_id=job_id, **kwargs)
    db.add(finding)
    db.commit()
    db.refresh(finding)
    return finding


def get_findings(db: Session, job_id: str) -> list[Finding]:
    return db.query(Finding).filter(Finding.job_id == job_id).all()


# ──────────────────────────────────────────────────────────────────────────────
# Docstring Changes CRUD
# ──────────────────────────────────────────────────────────────────────────────

def create_docstring_change(db: Session, job_id: str, **kwargs) -> DocstringChange:
    change = DocstringChange(job_id=job_id, **kwargs)
    db.add(change)
    db.commit()
    db.refresh(change)
    return change


def get_docstring_changes(db: Session, job_id: str) -> list[DocstringChange]:
    return db.query(DocstringChange).filter(DocstringChange.job_id == job_id).all()


def mark_docstring_applied(db: Session, change_id: int, verified: bool = True) -> None:
    db.query(DocstringChange).filter(DocstringChange.id == change_id).update(
        {"applied": True, "verified": verified}
    )
    db.commit()


# ──────────────────────────────────────────────────────────────────────────────
# README Changes CRUD
# ──────────────────────────────────────────────────────────────────────────────

def create_readme_change(db: Session, job_id: str, **kwargs) -> ReadmeChange:
    change = ReadmeChange(job_id=job_id, **kwargs)
    db.add(change)
    db.commit()
    db.refresh(change)
    return change


def get_readme_change(db: Session, job_id: str) -> Optional[ReadmeChange]:
    return db.query(ReadmeChange).filter(ReadmeChange.job_id == job_id).first()


# ──────────────────────────────────────────────────────────────────────────────
# Verification Logs CRUD
# ──────────────────────────────────────────────────────────────────────────────

def create_verification_log(db: Session, job_id: str, **kwargs) -> VerificationLog:
    log = VerificationLog(job_id=job_id, **kwargs)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_verification_logs(db: Session, job_id: str) -> list[VerificationLog]:
    return db.query(VerificationLog).filter(VerificationLog.job_id == job_id).all()


# ──────────────────────────────────────────────────────────────────────────────
# PR Meta CRUD
# ──────────────────────────────────────────────────────────────────────────────

def create_pr_meta(db: Session, job_id: str, **kwargs) -> PRMeta:
    pr = PRMeta(job_id=job_id, **kwargs)
    db.add(pr)
    db.commit()
    db.refresh(pr)
    return pr


def get_pr_meta(db: Session, job_id: str) -> Optional[PRMeta]:
    return db.query(PRMeta).filter(PRMeta.job_id == job_id).first()


def update_pr_meta(db: Session, job_id: str, **kwargs) -> None:
    db.query(PRMeta).filter(PRMeta.job_id == job_id).update(kwargs)
    db.commit()
