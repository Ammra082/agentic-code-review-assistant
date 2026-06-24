"""
SQLAlchemy ORM models for the Agentic Code Review Assistant.

Tables:
- jobs              — review job lifecycle
- repo_meta         — repository metadata
- file_meta         — per-file metadata
- function_inventory— parsed function/method records
- findings          — bug/code issue detections
- docstring_changes — applied docstring patches
- readme_changes    — README improvement record
- verification_logs — post-patch verification results
- pr_meta           — GitHub PR metadata
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum as PyEnum

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


# ──────────────────────────────────────────────────────────────────────────────
# Enumerations
# ──────────────────────────────────────────────────────────────────────────────

class JobStatus(str, PyEnum):
    QUEUED = "queued"
    CLONING = "cloning"
    ANALYZING = "analyzing"
    DOCUMENTING = "documenting"
    SCANNING = "scanning"
    IMPROVING_README = "improving_readme"
    VERIFYING = "verifying"
    PUSHING = "pushing"
    OPENING_PR = "opening_pr"
    COMPLETED = "completed"
    FAILED = "failed"


class Severity(str, PyEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ──────────────────────────────────────────────────────────────────────────────
# Job
# ──────────────────────────────────────────────────────────────────────────────

class Job(Base):
    __tablename__ = "jobs"

    id: str = Column(String(36), primary_key=True, default=_uuid)
    repo_url: str = Column(String(512), nullable=False)
    status: str = Column(String(32), default=JobStatus.QUEUED.value, nullable=False)
    stage_message: str = Column(String(256), nullable=True)
    progress_pct: int = Column(Integer, default=0)
    error_message: str = Column(Text, nullable=True)
    created_at: datetime = Column(DateTime, default=_now, nullable=False)
    updated_at: datetime = Column(DateTime, default=_now, onupdate=_now, nullable=False)
    completed_at: datetime = Column(DateTime, nullable=True)

    # Relationships
    repo_meta = relationship("RepoMeta", back_populates="job", uselist=False, cascade="all, delete-orphan")
    file_metas = relationship("FileMeta", back_populates="job", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="job", cascade="all, delete-orphan")
    docstring_changes = relationship("DocstringChange", back_populates="job", cascade="all, delete-orphan")
    readme_change = relationship("ReadmeChange", back_populates="job", uselist=False, cascade="all, delete-orphan")
    verification_logs = relationship("VerificationLog", back_populates="job", cascade="all, delete-orphan")
    pr_meta = relationship("PRMeta", back_populates="job", uselist=False, cascade="all, delete-orphan")


# ──────────────────────────────────────────────────────────────────────────────
# Repo Metadata
# ──────────────────────────────────────────────────────────────────────────────

class RepoMeta(Base):
    __tablename__ = "repo_meta"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    job_id: str = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    owner: str = Column(String(128), nullable=False)
    repo_name: str = Column(String(128), nullable=False)
    full_name: str = Column(String(256), nullable=False)
    default_branch: str = Column(String(128), nullable=False)
    head_sha: str = Column(String(40), nullable=True)
    clone_path: str = Column(String(512), nullable=True)
    language: str = Column(String(64), nullable=True)
    star_count: int = Column(Integer, default=0)
    is_private: bool = Column(Boolean, default=False)
    description: str = Column(Text, nullable=True)

    job = relationship("Job", back_populates="repo_meta")


# ──────────────────────────────────────────────────────────────────────────────
# File Metadata
# ──────────────────────────────────────────────────────────────────────────────

class FileMeta(Base):
    __tablename__ = "file_meta"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    job_id: str = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"))
    path: str = Column(String(512), nullable=False)
    extension: str = Column(String(16), nullable=True)
    size_bytes: int = Column(Integer, default=0)
    line_count: int = Column(Integer, default=0)
    is_source: bool = Column(Boolean, default=False)
    should_analyze: bool = Column(Boolean, default=False)
    function_count: int = Column(Integer, default=0)
    documented_count: int = Column(Integer, default=0)

    job = relationship("Job", back_populates="file_metas")
    functions = relationship("FunctionInventory", back_populates="file_meta", cascade="all, delete-orphan")


# ──────────────────────────────────────────────────────────────────────────────
# Function Inventory
# ──────────────────────────────────────────────────────────────────────────────

class FunctionInventory(Base):
    __tablename__ = "function_inventory"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    file_meta_id: int = Column(Integer, ForeignKey("file_meta.id", ondelete="CASCADE"))
    job_id: str = Column(String(36), nullable=False)
    name: str = Column(String(256), nullable=False)
    qualified_name: str = Column(String(512), nullable=True)
    kind: str = Column(String(32), nullable=False)  # function | method | async_function | async_method
    line_start: int = Column(Integer, nullable=False)
    line_end: int = Column(Integer, nullable=False)
    has_docstring: bool = Column(Boolean, default=False)
    signature: str = Column(Text, nullable=True)
    decorators: str = Column(JSON, nullable=True)  # list[str]
    return_annotation: str = Column(String(256), nullable=True)
    args_json: str = Column(JSON, nullable=True)  # list[dict]

    file_meta = relationship("FileMeta", back_populates="functions")


# ──────────────────────────────────────────────────────────────────────────────
# Findings (Bug Detections)
# ──────────────────────────────────────────────────────────────────────────────

class Finding(Base):
    __tablename__ = "findings"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    job_id: str = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"))
    file_path: str = Column(String(512), nullable=False)
    line_start: int = Column(Integer, nullable=False)
    line_end: int = Column(Integer, nullable=True)
    rule_name: str = Column(String(128), nullable=False)
    severity: str = Column(String(16), default=Severity.MEDIUM.value)
    title: str = Column(String(256), nullable=False)
    explanation: str = Column(Text, nullable=True)
    suggested_fix: str = Column(Text, nullable=True)
    code_snippet: str = Column(Text, nullable=True)

    job = relationship("Job", back_populates="findings")


# ──────────────────────────────────────────────────────────────────────────────
# Docstring Changes
# ──────────────────────────────────────────────────────────────────────────────

class DocstringChange(Base):
    __tablename__ = "docstring_changes"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    job_id: str = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"))
    file_path: str = Column(String(512), nullable=False)
    function_name: str = Column(String(256), nullable=False)
    line_number: int = Column(Integer, nullable=False)
    docstring_content: str = Column(Text, nullable=False)
    applied: bool = Column(Boolean, default=False)
    verified: bool = Column(Boolean, default=False)

    job = relationship("Job", back_populates="docstring_changes")


# ──────────────────────────────────────────────────────────────────────────────
# README Changes
# ──────────────────────────────────────────────────────────────────────────────

class ReadmeChange(Base):
    __tablename__ = "readme_changes"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    job_id: str = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    original_content: str = Column(Text, nullable=True)
    improved_content: str = Column(Text, nullable=False)
    reason: str = Column(String(256), nullable=True)
    applied: bool = Column(Boolean, default=False)

    job = relationship("Job", back_populates="readme_change")


# ──────────────────────────────────────────────────────────────────────────────
# Verification Logs
# ──────────────────────────────────────────────────────────────────────────────

class VerificationLog(Base):
    __tablename__ = "verification_logs"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    job_id: str = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"))
    check_type: str = Column(String(64), nullable=False)  # parse | lint | test
    file_path: str = Column(String(512), nullable=True)
    passed: bool = Column(Boolean, nullable=False)
    output: str = Column(Text, nullable=True)
    created_at: datetime = Column(DateTime, default=_now)

    job = relationship("Job", back_populates="verification_logs")


# ──────────────────────────────────────────────────────────────────────────────
# PR Metadata
# ──────────────────────────────────────────────────────────────────────────────

class PRMeta(Base):
    __tablename__ = "pr_meta"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    job_id: str = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    branch_name: str = Column(String(128), nullable=False)
    pr_number: int = Column(Integer, nullable=True)
    pr_url: str = Column(String(512), nullable=True)
    pr_title: str = Column(String(256), nullable=True)
    base_branch: str = Column(String(128), nullable=True)
    created_at: datetime = Column(DateTime, default=_now)

    job = relationship("Job", back_populates="pr_meta")
