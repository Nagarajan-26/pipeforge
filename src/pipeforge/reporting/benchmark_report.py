"""Capability-level and twin-robustness reporting for PipeForge evaluations."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any

from pipeforge.evaluation.runner import MatrixEvaluationResult


def _rate(passed: int, total: int) -> float:
    return round(passed / total, 4) if total else 0.0


def build_benchmark_report(result: MatrixEvaluationResult) -> dict[str, Any]:
    """Aggregate matrix and twin evaluation outcomes into structured metrics."""
    all_questions = [q for task in result.task_results for q in task.question_scores]
    total_q = len(all_questions)
    correct_q = sum(1 for q in all_questions if q.correct)
    valid_q = sum(1 for q in all_questions if q.schema_valid)

    by_capability: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "total": 0})
    by_topology: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "total": 0})
    by_fault: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "total": 0})

    for task in result.task_results:
        for q in task.question_scores:
            by_capability[q.capability]["total"] += 1
            by_topology[task.topology]["total"] += 1
            by_fault[task.fault_type]["total"] += 1
            if q.correct:
                by_capability[q.capability]["passed"] += 1
                by_topology[task.topology]["passed"] += 1
                by_fault[task.fault_type]["passed"] += 1

    twin_by_kind: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "total": 0})
    for twin in result.twin_results:
        twin_by_kind[twin.kind]["total"] += 1
        if twin.passed:
            twin_by_kind[twin.kind]["passed"] += 1

    total_twins = len(result.twin_results)
    passed_twins = sum(1 for t in result.twin_results if t.passed)

    return {
        "adapter_id": result.adapter_id,
        "adapter_name": result.adapter_name,
        "seed": result.seed,
        "summary": {
            "scenarios_evaluated": len(result.task_results),
            "total_questions": total_q,
            "correct_questions": correct_q,
            "base_accuracy": _rate(correct_q, total_q),
            "schema_validity_rate": _rate(valid_q, total_q),
            "twin_cases_evaluated": total_twins,
            "twin_cases_passed": passed_twins,
            "twin_robustness_rate": _rate(passed_twins, total_twins),
        },
        "by_capability": {
            k: {**v, "accuracy": _rate(v["passed"], v["total"])}
            for k, v in sorted(by_capability.items())
        },
        "by_topology": {
            k: {**v, "accuracy": _rate(v["passed"], v["total"])}
            for k, v in sorted(by_topology.items())
        },
        "by_fault_type": {
            k: {**v, "accuracy": _rate(v["passed"], v["total"])}
            for k, v in sorted(by_fault.items())
        },
        "by_twin_kind": {
            k: {**v, "pass_rate": _rate(v["passed"], v["total"])}
            for k, v in sorted(twin_by_kind.items())
        },
        "twin_details": [asdict(twin) for twin in result.twin_results],
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    """Format a structured benchmark report as clean Markdown."""
    s = report["summary"]
    lines = [
        f"# PipeForge Benchmark Report — {report['adapter_name']}",
        "",
        f"- **Adapter ID:** `{report['adapter_id']}`",
        f"- **Seed:** `{report['seed']}`",
        f"- **Base Matrix Accuracy:** `{s['base_accuracy']:.1%}` "
        f"({s['correct_questions']}/{s['total_questions']} questions across "
        f"{s['scenarios_evaluated']} scenarios)",
        f"- **JSON Schema Validity:** `{s['schema_validity_rate']:.1%}`",
        f"- **Incident Twin Robustness:** `{s['twin_robustness_rate']:.1%}` "
        f"({s['twin_cases_passed']}/{s['twin_cases_evaluated']} twin challenges)",
        "",
        "## Accuracy by Reasoning Capability",
        "",
        "| Capability | Passed | Total | Accuracy |",
        "|---|---:|---:|---:|",
    ]
    for cap, stats in report["by_capability"].items():
        lines.append(
            f"| `{cap}` | {stats['passed']} | {stats['total']} | {stats['accuracy']:.1%} |"
        )

    lines.extend([
        "",
        "## Incident Twin Challenge Robustness",
        "",
        "| Twin Family | Passed | Total | Pass Rate |",
        "|---|---:|---:|---:|",
    ])
    for kind, stats in report["by_twin_kind"].items():
        lines.append(
            f"| `{kind}` | {stats['passed']} | {stats['total']} | {stats['pass_rate']:.1%} |"
        )

    lines.extend([
        "",
        "## Accuracy by Topology",
        "",
        "| Topology | Passed | Total | Accuracy |",
        "|---|---:|---:|---:|",
    ])
    for topo, stats in report["by_topology"].items():
        lines.append(
            f"| `{topo}` | {stats['passed']} | {stats['total']} | {stats['accuracy']:.1%} |"
        )

    return "\n".join(lines) + "\n"


def save_benchmark_report(
    report: dict[str, Any],
    output_dir: str | Path,
) -> dict[str, Path]:
    """Write JSON and Markdown benchmark reports to `output_dir`."""
    dest = Path(output_dir)
    dest.mkdir(parents=True, exist_ok=True)
    stem = f"{report['adapter_id']}_seed{report['seed']}"
    json_path = dest / f"{stem}_report.json"
    md_path = dest / f"{stem}_report.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown_report(report), encoding="utf-8")
    return {"json": json_path, "markdown": md_path}
