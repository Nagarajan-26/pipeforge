"""Evidence-contract checks for visually answerable benchmark questions.

These checks verify the deterministic renderer's content contract. They are
not OCR, image-quality, or human-legibility certification.
"""

from __future__ import annotations

from collections import defaultdict

from pipeforge.models import FaultType, PipelineScenario
from pipeforge.renderer.incident_board import _topology_positions

_FAULT_METRIC = {
    FaultType.INGESTION_FAILURE: "row_count",
    FaultType.SCHEMA_DRIFT: "schema_version",
    FaultType.TRANSFORMATION_FAILURE: "freshness_minutes",
    FaultType.DATA_QUALITY_ANOMALY: "invalid_record_count",
}


def _is_abnormal(signal) -> bool:
    return (
        (signal.expected_min is not None
         and signal.observed_value < signal.expected_min)
        or (signal.expected_max is not None
            and signal.observed_value > signal.expected_max)
    )


def build_visual_evidence_manifest(scenario: PipelineScenario) -> dict:
    """Describe semantic facts the current renderer places into each panel."""
    events = {event.node_id: event for event in scenario.execution_events}
    impacts = scenario.business_impacts
    return {
        "pipeline_topology": {
            "node_ids": [node.node_id for node in scenario.nodes],
            "edge_pairs": [
                [edge.source_node_id, edge.target_node_id] for edge in scenario.edges
            ],
        },
        "execution_timeline": {
            "node_status": {
                node_id: event.status.value for node_id, event in events.items()
            },
            "ordered_node_ids": [
                event.node_id for event in sorted(
                    scenario.execution_events,
                    key=lambda item: (item.started_at, item.event_id),
                )
            ],
        },
        "data_health": {
            "signal_ids": [signal.signal_id for signal in scenario.data_quality_signals],
            "abnormal_root_signal_ids": [
                signal.signal_id for signal in scenario.data_quality_signals
                if signal.node_id == scenario.fault.target_node_id and _is_abnormal(signal)
            ],
            "root_abnormal_metrics": sorted({
                signal.metric.value for signal in scenario.data_quality_signals
                if signal.node_id == scenario.fault.target_node_id and _is_abnormal(signal)
            }),
        },
        "business_impact": {
            "consumer_node_ids": sorted({item.consumer_node_id for item in impacts}),
            "impact_ids": [item.impact_id for item in impacts],
        },
    }


def validate_visual_answerability(
    scenario: PipelineScenario,
    questions: list[dict],
    manifest: dict | None = None,
) -> dict:
    """Check question evidence references against deterministic render content."""
    visible = manifest or build_visual_evidence_manifest(scenario)
    question_map = {item["question_id"]: item for item in questions}
    checks: list[dict] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": passed, "details": detail})

    expected_ids = {
        "Q_ROOT_CAUSE", "Q_FAILURE_MECHANISM", "Q_AFFECTED_NODES",
        "Q_EXECUTION_STATUS", "Q_IMPACTED_CONSUMERS",
    }
    add(
        "question_set_complete",
        set(question_map) == expected_ids,
        "The expected five baseline reasoning questions are present.",
    )

    root_id = scenario.fault.target_node_id
    timeline = visible["execution_timeline"]
    add(
        "root_cause_visible_in_timeline",
        root_id in timeline["node_status"]
        and root_id in question_map.get("Q_ROOT_CAUSE", {}).get("evidence_refs", []),
        "Root-cause node and its final status are represented in the timeline.",
    )
    add(
        "failure_mechanism_visually_supported",
        visible["data_health"]["root_abnormal_metrics"]
        == [_FAULT_METRIC[scenario.fault.fault_type]]
        and bool(visible["data_health"]["abnormal_root_signal_ids"])
        and set(question_map.get("Q_FAILURE_MECHANISM", {}).get("evidence_refs", []))
        == set(visible["data_health"]["abnormal_root_signal_ids"]),
        "Exactly one fault-specific abnormal metric is visible on the root node.",
    )
    affected_refs = set(question_map.get("Q_AFFECTED_NODES", {}).get("evidence_refs", []))
    add(
        "affected_nodes_grounded_in_topology",
        affected_refs.issubset(set(visible["pipeline_topology"]["node_ids"]))
        and root_id in affected_refs
        and bool(visible["pipeline_topology"]["edge_pairs"]),
        "Affected-node answers refer to visible nodes in the rendered dependency graph.",
    )
    add(
        "execution_status_grounded",
        question_map.get("Q_EXECUTION_STATUS", {}).get("evidence_refs") == [root_id]
        and root_id in timeline["node_status"],
        "Execution-status answer references the root node shown in the timeline.",
    )
    consumer_refs = set(
        question_map.get("Q_IMPACTED_CONSUMERS", {}).get("evidence_refs", [])
    )
    add(
        "consumer_impacts_visible",
        consumer_refs == set(visible["business_impact"]["consumer_node_ids"]),
        "Every impacted-consumer answer is represented in the business-impact panel.",
    )

    geometry = audit_renderer_geometry(scenario)
    add(
        "topology_boxes_non_overlapping",
        geometry["passed"],
        geometry["details"],
    )

    passed = all(check["passed"] for check in checks)
    return {
        "passed": passed,
        "checks": checks,
        "geometry": geometry,
        "verification_boundary": (
            "Deterministic renderer-content and bounding-box geometry contracts checked; "
            "external OCR evaluation is not performed."
        ),
    }


def audit_renderer_geometry(
    scenario: PipelineScenario,
    positions: dict[str, tuple[float, float]] | None = None,
) -> dict:
    """Verify node boxes lie inside panel bounds with zero pairwise box collisions."""
    coords = positions or _topology_positions(scenario)
    layer_counts: dict[float, int] = defaultdict(int)
    for px, _ in coords.values():
        layer_counts[round(px, 3)] += 1
    num_layers = max(len(layer_counts), 1)
    max_per_layer = max(layer_counts.values(), default=1)
    node_width = min(0.205, max(0.17, 0.72 / num_layers))
    node_height = min(0.26, max(0.17, 0.58 / max_per_layer))

    boxes: dict[str, tuple[float, float, float, float]] = {}
    out_of_bounds: list[str] = []
    for node_id, (x, y) in coords.items():
        x0, x1 = x - node_width / 2, x + node_width / 2
        y0, y1 = y - node_height / 2, y + node_height / 2
        boxes[node_id] = (x0, y0, x1, y1)
        if x0 < 0.0 or x1 > 1.0 or y0 < 0.0 or y1 > 1.0:
            out_of_bounds.append(node_id)

    overlaps: list[tuple[str, str]] = []
    ids = sorted(boxes)
    for idx, first_id in enumerate(ids):
        ax0, ay0, ax1, ay1 = boxes[first_id]
        for second_id in ids[idx + 1:]:
            bx0, by0, bx1, by1 = boxes[second_id]
            if ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0:
                overlaps.append((first_id, second_id))

    passed = not out_of_bounds and not overlaps
    details = (
        f"Verified {len(boxes)} node boxes within [0,1]^2 with zero overlaps."
        if passed
        else f"Out-of-bounds={out_of_bounds}; overlaps={overlaps}."
    )
    return {
        "passed": passed,
        "node_count": len(boxes),
        "out_of_bounds": out_of_bounds,
        "overlaps": overlaps,
        "details": details,
    }
