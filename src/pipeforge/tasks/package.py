"""Build complete, reproducible visual benchmark task packages."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import Image

from pipeforge.models import PipelineScenario
from pipeforge.oracle.ground_truth import derive_ground_truth
from pipeforge.questions.factory import build_questions
from pipeforge.renderer.incident_board import render_incident_board
from pipeforge.validation.engine import validate_scenario
from pipeforge.validation.visual_quality import (
    build_visual_evidence_manifest,
    validate_visual_answerability,
)


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def build_task_package(
    scenario: PipelineScenario,
    output_dir: str | Path,
    *,
    dpi: int = 200,
) -> dict[str, Any]:
    """Create the seven-artifact benchmark package for one scenario.

    Validation is performed before writing the package. The image evidence map
    records identifiers visibly rendered in the corresponding board panels;
    it is not a claim that the renderer has performed OCR-based legibility QA.
    """
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)

    scenario_report = validate_scenario(scenario)
    if not scenario_report.passed:
        raise ValueError(
            "Scenario failed validation; refusing to package: "
            + "; ".join(scenario_report.issues)
        )

    image_path = destination / "incident_board.png"
    render_incident_board(scenario, image_path, dpi=dpi)
    with Image.open(image_path) as image:
        image_width, image_height = image.size
        image_format = image.format

    questions = build_questions(scenario)
    ground_truth = derive_ground_truth(scenario)
    visual_manifest = build_visual_evidence_manifest(scenario)
    visual_quality = validate_visual_answerability(
        scenario, questions, visual_manifest
    )
    evidence_map = {
        "pipeline_topology": {
            "visible_node_ids": [node.node_id for node in scenario.nodes],
            "visible_edge_pairs": [
                [edge.source_node_id, edge.target_node_id] for edge in scenario.edges
            ],
        },
        "execution_timeline": {
            "visible_event_ids": [event.event_id for event in scenario.execution_events],
            "visible_node_ids": [event.node_id for event in scenario.execution_events],
        },
        "data_health": {
            "visible_signal_ids": [signal.signal_id for signal in scenario.data_quality_signals],
            "visible_node_ids": [signal.node_id for signal in scenario.data_quality_signals],
        },
        "business_impact": {
            "visible_consumer_node_ids": sorted(
                {impact.consumer_node_id for impact in scenario.business_impacts}
            ),
            "visible_impact_ids": [impact.impact_id for impact in scenario.business_impacts],
        },
        "visual_manifest": visual_manifest,
    }
    validation = {
        "passed": scenario_report.passed,
        "scenario_validation": scenario_report.to_dict(),
        "artifact_checks": [
            {"name": "image_exists", "passed": image_path.is_file()},
            {"name": "image_is_png", "passed": image_format == "PNG"},
            {
                "name": "image_dimensions",
                "passed": image_width >= 1200 and image_height >= 900,
            },
            {
                "name": "question_evidence_panels_exist",
                "passed": all(
                    question["evidence_panel"] in evidence_map for question in questions
                ),
            },
            {
                "name": "visual_answerability_contract",
                "passed": visual_quality["passed"],
            },
        ],
        "visual_answerability": visual_quality,
    }
    validation["passed"] = validation["passed"] and all(
        check["passed"] for check in validation["artifact_checks"]
    )
    if not validation["passed"]:
        raise RuntimeError("Generated task package failed artifact validation")

    metadata = {
        "task_id": f"TASK-{scenario.scenario_id}",
        "scenario_id": scenario.scenario_id,
        "seed": scenario.seed,
        "fault_type": scenario.fault.fault_type.value,
        "topology": scenario.topology.value,
        "difficulty": "baseline",
        "renderer": "pipeforge.renderer.incident_board.render_incident_board",
        "image": {
            "file": image_path.name,
            "format": image_format,
            "width": image_width,
            "height": image_height,
        },
    }
    artifacts = {
        "scenario.json": scenario.model_dump(mode="json"),
        "questions.json": {"questions": questions},
        "ground_truth.json": ground_truth,
        "evidence_map.json": evidence_map,
        "validation.json": validation,
        "metadata.json": metadata,
    }
    for filename, payload in artifacts.items():
        _write_json(destination / filename, payload)

    return {
        "task_id": metadata["task_id"],
        "output_dir": str(destination),
        "image_path": str(image_path),
        "artifact_paths": [str(destination / name) for name in artifacts]
        + [str(image_path)],
        "validation": validation,
    }
