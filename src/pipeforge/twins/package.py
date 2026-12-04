"""Write reproducible visual artifacts for a controlled twin suite."""

from __future__ import annotations

import json
from pathlib import Path

from pipeforge.models import TopologyType
from pipeforge.renderer.incident_board import render_incident_board
from pipeforge.twins.factory import build_twin_suite
from pipeforge.twins.validation import validate_twin_suite


def build_twin_suite_package(
    output_dir: str | Path,
    seed: int = 4201,
    topology: TopologyType = TopologyType.LINEAR,
) -> dict:
    """Render both sides of every twin and write their expected-behaviour contract."""
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    cases = build_twin_suite(seed=seed, topology=topology)
    suite_report = validate_twin_suite(cases)
    if not suite_report["passed"]:
        raise ValueError("Twin suite failed validation")

    case_artifacts = []
    for case in cases:
        case_dir = destination / case.twin_id
        case_dir.mkdir(parents=True, exist_ok=True)
        for label, scenario in (
            ("baseline", case.baseline_scenario),
            ("variant", case.variant_scenario),
        ):
            render_incident_board(scenario, case_dir / f"{label}.png")
            (case_dir / f"{label}.json").write_text(
                json.dumps(
                    scenario.model_dump(mode="json"),
                    indent=2,
                    sort_keys=True,
                    ensure_ascii=False,
                ) + "\n",
                encoding="utf-8",
            )
        contract = {
            **case.contract(),
            "validation": next(
                item for item in suite_report["case_reports"]
                if item["twin_id"] == case.twin_id
            ),
        }
        (case_dir / "twin_contract.json").write_text(
            json.dumps(contract, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        case_artifacts.append({
            "twin_id": case.twin_id,
            "directory": str(case_dir),
            "expected_behavior": case.expected_behavior,
        })

    report = {
        "suite_validation": suite_report,
        "cases": case_artifacts,
        "verification_boundary": (
            "Twin semantics are checked against structured scenario facts. "
            "Rendered PNGs are deterministic; OCR/human legibility is not certified."
        ),
    }
    (destination / "twin_suite.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report
