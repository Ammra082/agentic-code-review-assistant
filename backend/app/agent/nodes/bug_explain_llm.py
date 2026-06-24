"""Node 7: Bug explain — LLM explanations for each rule-detected finding."""
from __future__ import annotations

from app.agent.state import AgentState
from app.db.crud import create_finding, update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.services.llm_service import explain_bug_finding
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Maximum findings to explain via LLM (cost/time control)
MAX_LLM_EXPLANATIONS = 20


def bug_explain_llm(state: AgentState) -> AgentState:
    """
    Generate plain-English explanations and fix suggestions for each finding.

    Calls the LLM for each raw finding, up to a maximum limit.
    Persists all findings to the database.

    Args:
        state: Agent state with raw_findings populated.

    Returns:
        Updated state with findings list (explanations + suggested fixes added).
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    raw = state.get("raw_findings", [])

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.SCANNING, "Explaining findings with LLM...", 67)

        findings: list[dict] = []

        for idx, finding in enumerate(raw):
            explanation = finding.get("explanation", "")
            suggested_fix = finding.get("suggested_fix", "")

            # Use LLM only for the most important findings
            if idx < MAX_LLM_EXPLANATIONS:
                explanation, suggested_fix = explain_bug_finding(
                    rule_name=finding["rule_name"],
                    file_path=finding["file_path"],
                    line_start=finding["line_start"],
                    code_snippet=finding["code_snippet"],
                )

            enriched = {**finding, "explanation": explanation, "suggested_fix": suggested_fix}
            findings.append(enriched)

            # Persist to DB
            create_finding(
                db,
                job_id=job_id,
                file_path=finding["file_path"],
                line_start=finding["line_start"],
                line_end=finding.get("line_end", finding["line_start"]),
                rule_name=finding["rule_name"],
                severity=finding["severity"],
                title=finding["title"],
                explanation=explanation,
                suggested_fix=suggested_fix,
                code_snippet=finding["code_snippet"],
            )

        logger.info("Bug explanation complete", total=len(findings))
        update_job_status(
            db, job_id, JobStatus.SCANNING,
            f"Explained {len(findings)} findings.", 70
        )

        return {**state, "findings": findings}

    except Exception as e:
        logger.error("bug_explain_llm failed", error=str(e))
        # Don't hard-fail on explanation errors — continue with raw findings
        return {**state, "findings": raw, "error": None}
    finally:
        db.close()
