"""Pydantic schemas for API request/response validation."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, HttpUrl, field_validator


# ──────────────────────────────────────────────────────────────────────────────
# Request Schemas
# ──────────────────────────────────────────────────────────────────────────────

class ReviewRequest(BaseModel):
    repo_url: str = Field(..., description="GitHub repository URL", min_length=10, max_length=512)

    @field_validator("repo_url")
    @classmethod
    def validate_github_url(cls, v: str) -> str:
        v = v.strip()
        if "github.com" not in v:
            raise ValueError("Only GitHub repositories are supported")
        return v


# ──────────────────────────────────────────────────────────────────────────────
# Response Schemas
# ──────────────────────────────────────────────────────────────────────────────

class ReviewJobCreated(BaseModel):
    job_id: str
    status: str
    message: str = "Review job created. Poll /review/{job_id}/status for progress."


class JobStatusResponse(BaseModel):
    job_id: str = Field(validation_alias="id")
    repo_url: str
    status: str
    stage_message: Optional[str] = None
    progress_pct: int = 0
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DocstringChangeSchema(BaseModel):
    file_path: str
    function_name: str
    line_number: int
    docstring_content: str
    applied: bool
    verified: bool


class FindingSchema(BaseModel):
    file_path: str
    line_start: int
    line_end: Optional[int] = None
    rule_name: str
    severity: str
    title: str
    explanation: Optional[str] = None
    suggested_fix: Optional[str] = None
    code_snippet: Optional[str] = None


class VerificationLogSchema(BaseModel):
    check_type: str
    file_path: Optional[str] = None
    passed: bool
    output: Optional[str] = None


class PRMetaSchema(BaseModel):
    branch_name: str
    pr_number: Optional[int] = None
    pr_url: Optional[str] = None
    pr_title: Optional[str] = None
    base_branch: Optional[str] = None


class ReadmeChangeSchema(BaseModel):
    original_content: Optional[str] = None
    improved_content: str
    reason: Optional[str] = None
    applied: bool


class ReviewResultsResponse(BaseModel):
    job_id: str = Field(validation_alias="id")
    repo_url: str
    status: str
    stats: dict[str, Any] = {}
    docstring_changes: list[DocstringChangeSchema] = []
    findings: list[FindingSchema] = []
    readme_change: Optional[ReadmeChangeSchema] = None
    verification_logs: list[VerificationLogSchema] = []
    pr_meta: Optional[PRMetaSchema] = None
    error_message: Optional[str] = None

    class Config:
        populate_by_name = True


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "agentic-code-review-assistant"
    version: str = "1.0.0"
