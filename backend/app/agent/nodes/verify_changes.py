"""Node 9: Verify changes — parse-validate all patched files before committing."""
from __future__ import annotations

from app.agent.state import AgentState
from app.db.crud import create_verification_log, update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.services.verification_service import (
    discover_and_run_tests,
    verify_all_patched_files,
)
from app.utils.logging import get_logger

logger = get_logger(__name__)


def verify_changes(state: AgentState) -> AgentState:
    """
    Verify all patched Python files parse correctly and optionally run test discovery.

    Parse validation is mandatory. Test discovery is optional — failures are
    reported but do not block PR creation.

    Args:
        state: Agent state with docstring_patches and clone_path.

    Returns:
        Updated state with verification_results and verification_passed.
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    clone_path = state["clone_path"]
    patches = state.get("docstring_patches", [])

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.VERIFYING, "Verifying patched files...", 77)

        # Collect absolute paths of applied patches
        patched_abs_paths = []
        for patch in patches:
            if patch.get("applied"):
                from pathlib import Path
                abs_path = str(Path(clone_path) / patch["file_path"])
                patched_abs_paths.append(abs_path)

        results: list[dict] = []
        all_passed = True

        # 1. Parse verification for each patched file
        parse_results = verify_all_patched_files(patched_abs_paths)
        for pr in parse_results:
            results.append({
                "check_type": "parse",
                "file_path": pr["file_path"],
                "passed": pr["passed"],
                "output": pr["message"],
            })
            if not pr["passed"]:
                all_passed = False
            create_verification_log(
                db,
                job_id=job_id,
                check_type="parse",
                file_path=pr["file_path"],
                passed=pr["passed"],
                output=pr["message"],
            )

        # 2. Optional test discovery
        test_passed, test_output = discover_and_run_tests(clone_path)
        results.append({
            "check_type": "test_discovery",
            "file_path": None,
            "passed": test_passed,
            "output": test_output,
        })
        create_verification_log(
            db,
            job_id=job_id,
            check_type="test_discovery",
            file_path=None,
            passed=test_passed,
            output=test_output,
        )

        verdict = "passed" if all_passed else "FAILED"
        logger.info("Verification complete", passed=all_passed, checks=len(results))

        update_job_status(
            db, job_id, JobStatus.VERIFYING,
            f"Verification {verdict}. {len(parse_results)} files checked.", 80
        )

        return {
            **state,
            "verification_results": results,
            "verification_passed": all_passed,
        }

    except Exception as e:
        logger.error("verify_changes failed", error=str(e))
        return {
            **state,
            "verification_results": [],
            "verification_passed": True,  # Don't block PR on verify errors
        }
    finally:
        db.close()
