"""
Benchmark metrics computation.

Computes docstring coverage, bug detection rate, false positive rate,
and total processing time for a completed review job.
"""
from __future__ import annotations

from typing import Any

# ── Known ground truth for the seeded repo ────────────────────────────────────

# Functions that SHOULD get docstrings (undocumented in seeded_repo)
EXPECTED_DOCUMENTED = {
    "calculate_total",
    "fetch_user_data",
    "DataProcessor.__init__",
    "DataProcessor.process",
    "DataProcessor.aggregate",
    "DataProcessor.fetch_and_process",
    "risky_operation",
    "append_items",
    "check_value",
    "debug_function",
    "load_config",
    "validate_input",
}

# Bug rules that SHOULD fire on the seeded repo
EXPECTED_FINDINGS = {
    "bare_except",
    "mutable_default_argument",
    "none_comparison_with_eq",
    "hardcoded_secret",
    "debug_print_statement",
    "swallowed_exception",
    "assert_in_production",
}

# Rules that should NOT fire (false positive check)
SHOULD_NOT_FIRE = {
    "unreachable_code",  # Not seeded
}


def compute_docstring_metrics(
    function_inventory: list[dict],
    docstring_patches: list[dict],
) -> dict[str, Any]:
    """
    Compute docstring coverage before and after patching.

    Args:
        function_inventory: List of function dicts with has_docstring flag.
        docstring_patches: List of patch dicts with function_name and applied flag.

    Returns:
        Dict with coverage_before, coverage_after, functions_documented, total_functions.
    """
    total = len(function_inventory)
    if total == 0:
        return {"coverage_before": 0.0, "coverage_after": 0.0, "total_functions": 0, "functions_documented": 0}

    documented_before = sum(1 for f in function_inventory if f.get("has_docstring"))
    applied_count = sum(1 for p in docstring_patches if p.get("applied"))

    coverage_before = (documented_before / total) * 100
    coverage_after = min(100.0, ((documented_before + applied_count) / total) * 100)

    return {
        "total_functions": total,
        "documented_before": documented_before,
        "functions_documented": applied_count,
        "coverage_before": round(coverage_before, 1),
        "coverage_after": round(coverage_after, 1),
        "coverage_gain": round(coverage_after - coverage_before, 1),
    }


def compute_bug_detection_metrics(
    findings: list[dict],
    expected: set[str] | None = None,
) -> dict[str, Any]:
    """
    Compute bug detection rate and false positive rate.

    Args:
        findings: List of finding dicts with rule_name and severity.
        expected: Set of rule names that SHOULD be found (ground truth).

    Returns:
        Dict with detection_rate, false_positive_rate, precision, recall.
    """
    expected = expected or EXPECTED_FINDINGS
    found_rules = {f["rule_name"] for f in findings}

    true_positives = found_rules & expected
    false_positives = found_rules - expected
    false_negatives = expected - found_rules

    precision = len(true_positives) / max(len(found_rules), 1)
    recall = len(true_positives) / max(len(expected), 1)

    return {
        "total_findings": len(findings),
        "true_positives": len(true_positives),
        "false_positives": len(false_positives),
        "false_negatives": len(false_negatives),
        "detection_rate": round(recall * 100, 1),
        "false_positive_rate": round((len(false_positives) / max(len(found_rules), 1)) * 100, 1),
        "precision": round(precision * 100, 1),
        "recall": round(recall * 100, 1),
        "found_rules": sorted(found_rules),
        "missed_rules": sorted(false_negatives),
        "extra_rules": sorted(false_positives),
    }


def format_benchmark_report(
    docstring_metrics: dict,
    bug_metrics: dict,
    elapsed_seconds: float,
    pr_url: str | None,
) -> str:
    """
    Format a human-readable benchmark report.

    Args:
        docstring_metrics: Output from compute_docstring_metrics.
        bug_metrics: Output from compute_bug_detection_metrics.
        elapsed_seconds: Total seconds from job submission to completion.
        pr_url: GitHub PR URL if created.

    Returns:
        Formatted report string.
    """
    lines = [
        "=" * 60,
        "AGENTIC CODE REVIEW — BENCHMARK RESULTS",
        "=" * 60,
        "",
        "📝 DOCSTRING COVERAGE",
        f"  Functions total:     {docstring_metrics.get('total_functions', 0)}",
        f"  Coverage before:     {docstring_metrics.get('coverage_before', 0)}%",
        f"  Coverage after:      {docstring_metrics.get('coverage_after', 0)}%",
        f"  Coverage gain:       +{docstring_metrics.get('coverage_gain', 0)}%",
        f"  Docstrings added:    {docstring_metrics.get('functions_documented', 0)}",
        "",
        "🐛 BUG DETECTION",
        f"  Total findings:      {bug_metrics.get('total_findings', 0)}",
        f"  True positives:      {bug_metrics.get('true_positives', 0)}",
        f"  False positives:     {bug_metrics.get('false_positives', 0)}",
        f"  False negatives:     {bug_metrics.get('false_negatives', 0)}",
        f"  Detection rate:      {bug_metrics.get('detection_rate', 0)}%",
        f"  Precision:           {bug_metrics.get('precision', 0)}%",
        f"  Recall:              {bug_metrics.get('recall', 0)}%",
        "",
        "⏱️  PERFORMANCE",
        f"  Total time:          {elapsed_seconds:.1f}s",
        "",
        "🔀 PULL REQUEST",
        f"  PR URL:              {pr_url or 'Not created'}",
        "",
        "=" * 60,
    ]
    return "\n".join(lines)
