"""Regenerate the 12-combination visual review gallery and metadata index."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from pipeforge.generator.factory import build_scenario
from pipeforge.models import FaultType, TopologyType
from pipeforge.oracle.ground_truth import derive_ground_truth
from pipeforge.questions.factory import build_questions
from pipeforge.renderer.incident_board import render_incident_board
from pipeforge.validation.engine import validate_scenario
from pipeforge.validation.visual_quality import validate_visual_answerability


def build_gallery(output_dir: Path, seed: int = 4201) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    thumbs: list[tuple[str, Image.Image]] = []

    for fault in FaultType:
        for topology in TopologyType:
            scenario = build_scenario(seed=seed, fault_type=fault, topology=topology)
            report = validate_scenario(scenario)
            truth = derive_ground_truth(scenario)
            questions = build_questions(scenario)
            visual_audit = validate_visual_answerability(scenario, questions)

            filename = f"{fault.value}_{topology.value}.png"
            out_path = render_incident_board(scenario, output_dir / filename)
            with Image.open(out_path) as img:
                width, height = img.size
                thumb = img.copy()
                thumb.thumbnail((840, 560))
                thumbs.append((filename, thumb))

            records.append(
                {
                    "file": filename,
                    "scenario_id": scenario.scenario_id,
                    "seed": seed,
                    "fault_type": fault.value,
                    "topology": topology.value,
                    "root_cause_node_id": scenario.fault.target_node_id,
                    "affected_node_count": len(truth["affected_node_ids"]),
                    "impacted_consumers": truth["impacted_consumers"],
                    "signal_count": len(scenario.data_quality_signals),
                    "impact_count": len(scenario.business_impacts),
                    "image_dimensions": [width, height],
                    "scenario_validation_passed": report.passed,
                    "visual_answerability_passed": visual_audit["passed"],
                }
            )

    cols = 2
    rows = (len(thumbs) + cols - 1) // cols
    cell_w, cell_h = 860, 610
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "#E9EFF6")
    draw = ImageDraw.Draw(sheet)
    for idx, (label, thumb) in enumerate(thumbs):
        r, c = divmod(idx, cols)
        x0 = c * cell_w + 10
        y0 = r * cell_h + 10
        draw.text((x0 + 6, y0 + 4), label, fill="#101D32")
        sheet.paste(thumb, (x0, y0 + 26))
    sheet.save(output_dir / "contact_sheet.png", format="PNG")

    index_payload = {
        "seed": seed,
        "total_combinations": len(records),
        "all_valid": all(
            r["scenario_validation_passed"] and r["visual_answerability_passed"]
            for r in records
        ),
        "combinations": records,
    }
    (output_dir / "metadata_index.json").write_text(
        json.dumps(index_payload, indent=2) + "\n",
        encoding="utf-8",
    )

    notes = [
        "# Visual Review Gallery — Inspection Notes",
        "",
        f"- **Seed**: `{seed}`",
        f"- **Combinations rendered**: {len(records)} (4 FaultType × 3 TopologyType)",
        f"- **All validation & visual contracts passed**: `{index_payload['all_valid']}`",
        "",
        "| File | Scenario ID | Fault | Topology | Target | Signals | Impacts | Dimensions |",
        "|---|---|---|---|---|---:|---:|---|",
    ]
    for rec in records:
        w, h = rec["image_dimensions"]
        notes.append(
            f"| `{rec['file']}` | `{rec['scenario_id']}` | `{rec['fault_type']}` | "
            f"`{rec['topology']}` | `{rec['root_cause_node_id']}` | "
            f"{rec['signal_count']} | {rec['impact_count']} | {w}×{h} |"
        )
    (output_dir / "INSPECTION_NOTES.md").write_text(
        "\n".join(notes) + "\n",
        encoding="utf-8",
    )
    return index_payload


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    summary = build_gallery(root / "visual_review")
    print(f"Generated {summary['total_combinations']} boards; all_valid={summary['all_valid']}")
