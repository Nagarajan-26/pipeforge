"""Generate reproducible sample task, twin suite, and validation-proof artifacts."""

from __future__ import annotations

import json
from pathlib import Path

from pipeforge.generator.factory import build_scenario
from pipeforge.models import FaultType, TopologyType
from pipeforge.tasks.package import build_task_package
from pipeforge.twins.package import build_twin_suite_package
from pipeforge.validation import run_validator_mutation_proof


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    datasets_dir = root / "datasets" / "generated"
    reports_dir = root / "reports"
    datasets_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    # 1. Sample 7-artifact task package
    sample_scenario = build_scenario(
        seed=42,
        fault_type=FaultType.INGESTION_FAILURE,
        topology=TopologyType.LINEAR,
    )
    task_out = datasets_dir / "sample_task_pf_ing_000042"
    build_task_package(sample_scenario, task_out)

    # 2. Sample Twin Suite package (Linear, seed 4201)
    twin_out = datasets_dir / "sample_twin_suite_linear_4201"
    build_twin_suite_package(twin_out, seed=4201, topology=TopologyType.LINEAR)

    # 3. Validator Mutation Proof report
    proof = run_validator_mutation_proof(seed=4201)
    (reports_dir / "validation_proof_seed4201.json").write_text(
        json.dumps(proof, indent=2) + "\n",
        encoding="utf-8",
    )
    md_lines = [
        "# PipeForge Validator Mutation Proof",
        "",
        f"- **Seed:** `{proof['seed']}`",
        f"- **Defects Detected:** `{proof['caught_count']} / {proof['total_mutations']}`",
        f"- **All Mutations Rejected:** `{proof['passed']}`",
        "",
        "| Mutation ID | Layer | Injected Defect | Detected | Validator Output |",
        "|---|---|---|---|---|",
    ]
    for c in proof["cases"]:
        md_lines.append(
            f"| `{c['mutation_id']}` | `{c['layer']}` | {c['defect_injected']} | "
            f"{'CAUGHT' if c['detected'] else 'MISSED'} | {c['validator_output']} |"
        )
    (reports_dir / "validation_proof_seed4201.md").write_text(
        "\n".join(md_lines) + "\n",
        encoding="utf-8",
    )
    print(
        f"Sample artifacts built: task={task_out.name}, twin={twin_out.name}, "
        f"mutations={proof['caught_count']}/{proof['total_mutations']}"
    )


if __name__ == "__main__":
    main()
