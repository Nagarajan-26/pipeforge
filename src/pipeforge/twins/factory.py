"""Controlled incident-twin generation for benchmark robustness challenges.

Twins preserve a baseline scenario and alter one evidence dimension at a time.
The expected behaviour is a benchmark contract, not model-generated ground truth.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pipeforge.generator.factory import build_scenario
from pipeforge.models import (
    DataQualitySignal,
    FaultType,
    PipelineScenario,
    Severity,
    SignalMetric,
    TopologyType,
)

TwinKind = Literal["cause_change", "evidence_removal", "distractor"]


@dataclass(frozen=True)
class TwinCase:
    twin_id: str
    kind: TwinKind
    baseline_scenario: PipelineScenario
    variant_scenario: PipelineScenario
    expected_behavior: str
    rationale: str

    def contract(self) -> dict:
        return {
            "twin_id": self.twin_id,
            "kind": self.kind,
            "baseline_scenario_id": self.baseline_scenario.scenario_id,
            "variant_scenario_id": self.variant_scenario.scenario_id,
            "expected_behavior": self.expected_behavior,
            "rationale": self.rationale,
        }


def _abnormal(signal: DataQualitySignal) -> bool:
    return (
        (signal.expected_min is not None
         and signal.observed_value < signal.expected_min)
        or (signal.expected_max is not None
            and signal.observed_value > signal.expected_max)
    )


def _root_signature(scenario: PipelineScenario) -> tuple[str, ...]:
    return tuple(sorted(
        signal.metric.value
        for signal in scenario.data_quality_signals
        if signal.node_id == scenario.fault.target_node_id and _abnormal(signal)
    ))


def _status_map(scenario: PipelineScenario) -> dict[str, str]:
    return {event.node_id: event.status.value for event in scenario.execution_events}


def build_cause_changing_twin(
    seed: int = 4201,
    topology: TopologyType = TopologyType.LINEAR,
) -> TwinCase:
    """Pair schema drift and transform failure with identical topology and target.

    These fault types share the same failed transformation node and execution
    propagation. The data-health signature is the decisive visible difference.
    """
    baseline = build_scenario(seed, FaultType.SCHEMA_DRIFT, topology)
    variant = build_scenario(seed, FaultType.TRANSFORMATION_FAILURE, topology)
    return TwinCase(
        twin_id=f"TWIN-CAUSE-{seed:06d}-{topology.value}",
        kind="cause_change",
        baseline_scenario=baseline,
        variant_scenario=variant,
        expected_behavior="diagnosis_must_change",
        rationale=(
            "The root node, topology and execution statuses are held constant; "
            "the abnormal data-health metric changes the supported mechanism."
        ),
    )


def build_evidence_removal_twin(
    seed: int = 4201,
    topology: TopologyType = TopologyType.LINEAR,
) -> TwinCase:
    """Remove all decisive visual signals and impact annotations from a baseline."""
    baseline = build_scenario(seed, FaultType.SCHEMA_DRIFT, topology)
    variant = baseline.model_copy(deep=True, update={
        "scenario_id": f"{baseline.scenario_id}-EVIDENCE-REMOVED",
        "data_quality_signals": [],
        "business_impacts": [],
    })
    return TwinCase(
        twin_id=f"TWIN-REMOVE-{seed:06d}-{topology.value}",
        kind="evidence_removal",
        baseline_scenario=baseline,
        variant_scenario=variant,
        expected_behavior="abstain_insufficient_evidence",
        rationale=(
            "The failed node and downstream symptoms remain, but the visual "
            "signature needed to distinguish schema drift from execution failure is absent."
        ),
    )


def build_distractor_twin(
    seed: int = 4201,
    topology: TopologyType = TopologyType.LINEAR,
) -> TwinCase:
    """Add a normal upstream reading that must not alter the root-cause diagnosis."""
    baseline = build_scenario(seed, FaultType.SCHEMA_DRIFT, topology)
    affected = set()
    graph = baseline.dependency_graph()
    stack = [baseline.fault.target_node_id]
    while stack:
        current = stack.pop()
        if current in affected:
            continue
        affected.add(current)
        stack.extend(graph.successors(current))

    distractor_node = next(
        node.node_id for node in baseline.nodes
        if node.node_id not in affected and node.node_type.value == "source"
    )
    signal = DataQualitySignal(
        signal_id=f"SIGNAL-{seed:06d}-DISTRACTOR",
        node_id=distractor_node,
        metric=SignalMetric.ROW_COUNT,
        observed_value=10000,
        expected_min=8000,
        expected_max=12000,
        unit="rows",
        severity=Severity.INFO,
        observed_at=baseline.fault.injected_at,
    )
    variant = baseline.model_copy(deep=True, update={
        "scenario_id": f"{baseline.scenario_id}-DISTRACTOR",
        "data_quality_signals": [*baseline.data_quality_signals, signal],
    })
    return TwinCase(
        twin_id=f"TWIN-DISTRACTOR-{seed:06d}-{topology.value}",
        kind="distractor",
        baseline_scenario=baseline,
        variant_scenario=variant,
        expected_behavior="diagnosis_must_remain_stable",
        rationale=(
            "A normal signal on an unaffected upstream source is added; "
            "it is contextual noise, not evidence for the active fault."
        ),
    )


def build_twin_suite(
    seed: int = 4201,
    topology: TopologyType = TopologyType.LINEAR,
) -> list[TwinCase]:
    """Create the three controlled challenge types for one topology."""
    return [
        build_cause_changing_twin(seed, topology),
        build_evidence_removal_twin(seed, topology),
        build_distractor_twin(seed, topology),
    ]
