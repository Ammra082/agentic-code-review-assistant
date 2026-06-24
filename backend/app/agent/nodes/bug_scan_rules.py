"""
Node 6: Bug scan — rule-based static analysis scanner.

Conservative and explainable only: flags issues that are clearly wrong
and avoids speculative detection.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.agent.state import AgentState
from app.db.crud import update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.utils.logging import get_logger

logger = get_logger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Secret Detection Patterns
# ──────────────────────────────────────────────────────────────────────────────

SECRET_PATTERNS = [
    (r'(?i)(api_key|apikey|secret_key|secret|password|passwd|token|auth_token|access_token)\s*=\s*["\']([A-Za-z0-9_\-]{16,})["\']', "hardcoded_secret"),
    (r'(?i)(sk-[a-zA-Z0-9]{32,})', "openai_api_key"),
    (r'(?i)(gh[ps]_[A-Za-z0-9]{36,})', "github_token"),
    (r'(?i)(gsk_[A-Za-z0-9]{40,})', "groq_api_key"),
    (r'(?i)(bearer\s+[A-Za-z0-9\-_\.]{20,})', "bearer_token"),
]


@dataclass
class RawFinding:
    file_path: str
    line_start: int
    line_end: int
    rule_name: str
    severity: str
    title: str
    code_snippet: str


# ──────────────────────────────────────────────────────────────────────────────
# AST-Based Rules
# ──────────────────────────────────────────────────────────────────────────────

class BugScanner(ast.NodeVisitor):
    """AST visitor that applies conservative bug detection rules."""

    def __init__(self, source_lines: list[str], file_path: str):
        self.source_lines = source_lines
        self.file_path = file_path
        self.findings: list[RawFinding] = []

    def _snippet(self, line: int, context: int = 2) -> str:
        start = max(0, line - context - 1)
        end = min(len(self.source_lines), line + context)
        return "\n".join(self.source_lines[start:end])

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        """Detect bare except clauses."""
        if node.type is None:
            self.findings.append(RawFinding(
                file_path=self.file_path,
                line_start=node.lineno,
                line_end=node.end_lineno or node.lineno,
                rule_name="bare_except",
                severity="medium",
                title="Bare except clause catches all exceptions including SystemExit and KeyboardInterrupt",
                code_snippet=self._snippet(node.lineno),
            ))
        self.generic_visit(node)

    def visit_ExceptHandler_swallowed(self, node: ast.ExceptHandler) -> None:
        """Detect except blocks that swallow exceptions without logging or re-raising."""
        if node.body and all(isinstance(s, ast.Pass) for s in node.body):
            self.findings.append(RawFinding(
                file_path=self.file_path,
                line_start=node.lineno,
                line_end=node.end_lineno or node.lineno,
                rule_name="swallowed_exception",
                severity="medium",
                title="Exception handler silently passes without logging or re-raising",
                code_snippet=self._snippet(node.lineno),
            ))

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check_mutable_defaults(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._check_mutable_defaults(node)
        self.generic_visit(node)

    def _check_mutable_defaults(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> None:
        """Detect mutable default arguments (list, dict, set literals)."""
        for default in node.args.defaults + node.args.kw_defaults:
            if default is None:
                continue
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                type_name = type(default).__name__.lower()
                self.findings.append(RawFinding(
                    file_path=self.file_path,
                    line_start=node.lineno,
                    line_end=node.lineno,
                    rule_name="mutable_default_argument",
                    severity="high",
                    title=f"Mutable default argument ({type_name} literal) — shared across all calls",
                    code_snippet=self._snippet(node.lineno, 1),
                ))

    def visit_Compare(self, node: ast.Compare) -> None:
        """Detect comparisons against None using == instead of 'is'."""
        for op, comparator in zip(node.ops, node.comparators):
            if (
                isinstance(op, (ast.Eq, ast.NotEq))
                and isinstance(comparator, ast.Constant)
                and comparator.value is None
            ):
                self.findings.append(RawFinding(
                    file_path=self.file_path,
                    line_start=node.lineno,
                    line_end=node.lineno,
                    rule_name="none_comparison_with_eq",
                    severity="low",
                    title="Use 'is None' / 'is not None' instead of == / != for None comparisons",
                    code_snippet=self._snippet(node.lineno, 1),
                ))
        self.generic_visit(node)

    def visit_Assert(self, node: ast.Assert) -> None:
        """Detect assert statements in non-test files (stripped by optimization)."""
        # Only flag in non-test files
        if "test" not in self.file_path.lower():
            self.findings.append(RawFinding(
                file_path=self.file_path,
                line_start=node.lineno,
                line_end=node.lineno,
                rule_name="assert_in_production",
                severity="low",
                title="Assert statements are removed when Python runs with -O (optimization flag)",
                code_snippet=self._snippet(node.lineno, 1),
            ))
        self.generic_visit(node)


# ──────────────────────────────────────────────────────────────────────────────
# Text-Based Rules (regex scan)
# ──────────────────────────────────────────────────────────────────────────────

def _scan_text_rules(file_path: str, source: str) -> list[RawFinding]:
    findings: list[RawFinding] = []
    lines = source.splitlines()

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()

        # Skip comment lines
        if stripped.startswith("#"):
            continue

        # Detect print() debug statements in non-test files
        if "test" not in file_path.lower() and re.search(r'\bprint\s*\(', line):
            # Only flag if it looks like a debug print (not in __main__ guard)
            context_window = "\n".join(lines[max(0, lineno - 3):lineno + 1])
            if '__main__' not in context_window:
                findings.append(RawFinding(
                    file_path=file_path,
                    line_start=lineno,
                    line_end=lineno,
                    rule_name="debug_print_statement",
                    severity="low",
                    title="print() statement detected in production code — use logging instead",
                    code_snippet=line.strip()[:200],
                ))

        # Secret detection
        for pattern, rule_name in SECRET_PATTERNS:
            if re.search(pattern, line):
                # Skip if clearly in a comment or example
                if any(marker in line.lower() for marker in ("example", "placeholder", "your_", "xxx", "<", ">")):
                    continue
                findings.append(RawFinding(
                    file_path=file_path,
                    line_start=lineno,
                    line_end=lineno,
                    rule_name=rule_name,
                    severity="high",
                    title=f"Possible hardcoded secret or token detected ({rule_name})",
                    code_snippet="[REDACTED — secret pattern matched]",
                ))
                break  # One secret finding per line

    return findings


# ──────────────────────────────────────────────────────────────────────────────
# Node Entry Point
# ──────────────────────────────────────────────────────────────────────────────

def bug_scan_rules(state: AgentState) -> AgentState:
    """
    Run rule-based static analysis across all Python source files.

    Applies both AST-based rules and text-based regex patterns.
    Only flags clear, defensible issues (no speculative detection).

    Args:
        state: Agent state with analyzable_files and clone_path.

    Returns:
        Updated state with raw_findings list.
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    analyzable = state.get("analyzable_files", [])
    clone_path = state["clone_path"]

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.SCANNING, "Running bug detection rules...", 62)

        all_findings: list[dict] = []

        for file_path in analyzable:
            path = Path(file_path)
            try:
                source = path.read_text(encoding="utf-8", errors="replace")
                source_lines = source.splitlines()
            except Exception:
                continue

            try:
                tree = ast.parse(source)
            except SyntaxError:
                continue

            # Relative path for display
            rel_path = str(path.relative_to(clone_path)).replace("\\", "/")

            # AST-based rules
            scanner = BugScanner(source_lines, rel_path)
            scanner.visit(tree)

            # Also check swallowed exceptions manually
            for node in ast.walk(tree):
                if isinstance(node, ast.ExceptHandler):
                    scanner.visit_ExceptHandler_swallowed(node)

            # Text-based rules
            text_findings = _scan_text_rules(rel_path, source)

            for f in scanner.findings + text_findings:
                all_findings.append({
                    "file_path": f.file_path,
                    "line_start": f.line_start,
                    "line_end": f.line_end,
                    "rule_name": f.rule_name,
                    "severity": f.severity,
                    "title": f.title,
                    "code_snippet": f.code_snippet,
                    "explanation": "",
                    "suggested_fix": "",
                })

        logger.info("Bug scan complete", findings=len(all_findings))
        update_job_status(
            db, job_id, JobStatus.SCANNING,
            f"Found {len(all_findings)} potential issues.", 65
        )

        return {**state, "raw_findings": all_findings}

    except Exception as e:
        logger.error("bug_scan_rules failed", error=str(e))
        return {**state, "error": f"Bug scan failed: {e}", "raw_findings": []}
    finally:
        db.close()
