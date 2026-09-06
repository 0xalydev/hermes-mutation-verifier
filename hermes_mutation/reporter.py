"""Report generators for GitHub pull requests and CI dashboards."""

from __future__ import annotations

from typing import List
from hermes_mutation.runner import MutationResult


def generate_markdown_matrix(
    results: List[MutationResult],
    target_filename: str,
    test_suite_name: str,
) -> str:
    """Format mutation audit matrix in standard GitHub markdown."""
    total = len(results)
    killed = sum(1 for r in results if r.status == "KILLED")
    survived = sum(1 for r in results if r.status == "SURVIVED")
    score = (killed / total * 100) if total > 0 else 0.0

    lines = [
        f"### Mutation Assurance Matrix: `{target_filename}`",
        f"",
        f"**Mutation Score**: `{score:.1f}%` ({killed} killed, {survived} survivors out of {total} synthetic faults)",
        f"",
        f"| # | Mutation Description | Target Line | Result | Verdict |",
        f"|---|---|---|---|---|",
    ]

    for r in results:
        m = r.mutant
        if r.status == "KILLED":
            badge = "✅ **KILLED** (detected)"
            verdict = "Enforced"
        elif r.status == "SURVIVED":
            badge = "⚠️ **SURVIVED** (unobserved)"
            verdict = "Coverage Gap"
        else:
            badge = f"⏱️ **{r.status}**"
            verdict = "Degraded"

        lines.append(
            f"| {m.mutant_id} | {m.description} | `L{m.line_number}` | {badge} | {verdict} |"
        )

    lines.append("")
    if survived == 0:
        lines.append("> [!TIP]\n> **100% Mutation Resistance**: All injected regressions were caught by the test suite. No false-success vulnerabilities detected.")
    else:
        lines.append(f"> [!WARNING]\n> **{survived} Surviving Mutant(s)** detected. The test suite passes even when behavioral logic is corrupted. Add regression assertions targeting these lines.")

    return "\n".join(lines)
