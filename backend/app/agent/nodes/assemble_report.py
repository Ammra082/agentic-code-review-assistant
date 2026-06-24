"""Node 12: Assemble report — build final summary and mark job complete."""
from __future__ import annotations

from datetime import datetime, timezone

from app.agent.state import AgentState
from app.db.crud import complete_job, update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.services.git_service import cleanup_repo
from app.utils.logging import get_logger

logger = get_logger(__name__)


def assemble_report(state: AgentState) -> AgentState:
    """
    Assemble the final review report and mark the job as completed.

    Computes summary statistics, cleans up the local clone (optionally),
    and persists the final job status.

    Args:
        state: Agent state with all review data populated.

    Returns:
        Final state with stats summary and completed status.
    """
    job_id = state["job_id"]

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.COMPLETED, "Assembling final report...", 97)

        patches = state.get("docstring_patches", [])
        findings = state.get("findings", [])
        file_records = state.get("file_records", [])
        verification = state.get("verification_results", [])

        applied_patches = [p for p in patches if p.get("applied")]
        total_files = len(file_records)
        analyzed_files = sum(1 for f in file_records if f.get("should_analyze"))
        total_functions = len(state.get("function_inventory", []))
        undocumented = sum(1 for f in state.get("function_inventory", []) if not f.get("has_docstring"))

        high_findings = [f for f in findings if f.get("severity") == "high"]
        medium_findings = [f for f in findings if f.get("severity") == "medium"]
        low_findings = [f for f in findings if f.get("severity") == "low"]

        ver_checks_passed = sum(1 for v in verification if v.get("passed"))
        ver_total = len(verification)

        stats = {
            "total_files": total_files,
            "analyzed_files": analyzed_files,
            "total_functions": total_functions,
            "undocumented_functions": undocumented,
            "docstrings_added": len(applied_patches),
            "total_findings": len(findings),
            "high_findings": len(high_findings),
            "medium_findings": len(medium_findings),
            "low_findings": len(low_findings),
            "readme_improved": bool(state.get("readme_improved")),
            "verification_passed": state.get("verification_passed", True),
            "verification_checks": ver_total,
            "verification_passed_count": ver_checks_passed,
            "branch_name": state.get("branch_name", ""),
            "pr_url": state.get("pr_url", ""),
            "pr_number": state.get("pr_number"),
            "docstring_coverage_before": (
                round((total_functions - undocumented) / total_functions * 100, 1)
                if total_functions > 0 else 0.0
            ),
            "docstring_coverage_after": (
                round((total_functions - undocumented + len(applied_patches)) / total_functions * 100, 1)
                if total_functions > 0 else 0.0
            ),
        }

        logger.info("Report assembled", **{k: v for k, v in stats.items() if isinstance(v, (int, float, bool))})
        complete_job(db, job_id, stats=stats)
        update_job_status(db, job_id, JobStatus.COMPLETED, "Review complete!", 100)

        # Optionally clean up clone to save disk space
        # clone_path = state.get("clone_path", "")
        # if clone_path:
        #     cleanup_repo(Path(clone_path))

        return {**state, "stats": stats}

    except Exception as e:
        logger.error("assemble_report failed", error=str(e))
        complete_job(db, job_id)
        return {**state, "stats": {}}
    finally:
        db.close()
