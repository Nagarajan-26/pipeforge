"""Self-verification mutation suite proving PipeForge validators detect defects."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import timedelta
from typing import Any

from pipeforge.generator.factory import build_scenario
from pipeforge.models import EventStatus, FaultType, TopologyType
from pipeforge.questions.factory import build_questions
from pipeforge.validation.engine import validate_scenario
from pipeforge.validation.visual_quality import (
    audit_renderer_geometry,
    validate_visual_answerability,
)


@dataclass(frozen=True)
class MutationProofCase:
    mutation_id: str
    layer: str
    defect_injected: str
    detected: bool
    validator_output: str


def run_validator_mutation_proof(seed: int = 4201) -> dict[str, Any]:
    """Inject 6 controlled defects and verify independent validators reject every one."""
    cases: list[MutationProofCase] = []

    # 1. Topology label mismatch
    s1 = build_scenario(
        seed=seed, fault_type=FaultType.INGESTION_FAILURE, topology=TopologyType.LINEAR
    )
    s1.topology = TopologyType.BRANCHING
    r1 = validate_scenario(s1)
    cases.append(
        MutationProofCase(
            mutation_id="MUT-01-TOPOLOGY-MISMATCH",
            layer="scenario_structure",
            defect_injected="Declared BRANCHING topology on a LINEAR DAG.",
            detected=not r1.passed,
            validator_output="; ".join(r1.issues) or "No issue reported",
        )
    )

    # 2. Corrupted downstream execution status
    s2 = build_scenario(
        seed=seed, fault_type=FaultType.INGESTION_FAILURE, topology=TopologyType.LINEAR
    )
    events2 = list(s2.execution_events)
    idx2 = next(i for i, ev in enumerate(events2) if ev.node_id == "orders_mart")
    events2[idx2] = events2[idx2].model_copy(update={"status": EventStatus.SUCCESS})
    s2.execution_events = events2
    r2 = validate_scenario(s2)
    cases.append(
        MutationProofCase(
            mutation_id="MUT-02-WRONG-EXECUTION-STATUS",
            layer="execution_consistency",
            defect_injected="Set blocked downstream orders_mart to SUCCESS.",
            detected=not r2.passed,
            validator_output="; ".join(r2.issues) or "No issue reported",
        )
    )

    # 3. Downstream execution starts before upstream finishes
    s3 = build_scenario(
        seed=seed, fault_type=FaultType.INGESTION_FAILURE, topology=TopologyType.LINEAR
    )
    events3 = list(s3.execution_events)
    idx3 = next(i for i, ev in enumerate(events3) if ev.node_id == "transform_orders")
    events3[idx3] = events3[idx3].model_copy(
        update={"started_at": s3.fault.injected_at - timedelta(minutes=2)}
    )
    s3.execution_events = events3
    r3 = validate_scenario(s3)
    cases.append(
        MutationProofCase(
            mutation_id="MUT-03-CHRONOLOGY-VIOLATION",
            layer="execution_consistency",
            defect_injected="Downstream transform_orders starts before upstream completes.",
            detected=not r3.passed,
            validator_output="; ".join(r3.issues) or "No issue reported",
        )
    )

    # 4. Non-finite NaN signal value
    s4 = build_scenario(seed=seed, fault_type=FaultType.SCHEMA_DRIFT, topology=TopologyType.LINEAR)
    sigs4 = list(s4.data_quality_signals)
    sigs4[0] = sigs4[0].model_copy(update={"observed_value": float("nan")})
    s4.data_quality_signals = sigs4
    r4 = validate_scenario(s4)
    cases.append(
        MutationProofCase(
            mutation_id="MUT-04-NONFINITE-SIGNAL",
            layer="scenario_structure",
            defect_injected="Injected NaN observed_value into data-quality signal.",
            detected=not r4.passed,
            validator_output="; ".join(r4.issues) or "No issue reported",
        )
    )

    # 5. Missing visual fault evidence (visual answerability defect)
    s5 = build_scenario(seed=seed, fault_type=FaultType.SCHEMA_DRIFT, topology=TopologyType.LINEAR)
    q5 = build_questions(s5)
    s5.data_quality_signals = []
    s5.business_impacts = []
    v5 = validate_visual_answerability(s5, q5)
    failed5 = [c["name"] for c in v5["checks"] if not c["passed"]]
    cases.append(
        MutationProofCase(
            mutation_id="MUT-05-UNANSWERABLE-BOARD",
            layer="visual_answerability",
            defect_injected="Stripped decisive signals & impacts while keeping baseline questions.",
            detected=not v5["passed"],
            validator_output=f"Failed visual checks: {', '.join(failed5)}",
        )
    )

    # 6. Overlapping node bounding boxes (renderer geometry defect)
    s6 = build_scenario(
        seed=seed, fault_type=FaultType.INGESTION_FAILURE, topology=TopologyType.LINEAR
    )
    colliding = {node.node_id: (0.5, 0.5) for node in s6.nodes}
    g6 = audit_renderer_geometry(s6, positions=colliding)
    cases.append(
        MutationProofCase(
            mutation_id="MUT-06-NODE-BOX-COLLISION",
            layer="renderer_geometry",
            defect_injected="Forced all node cards onto overlapping coordinates (0.5, 0.5).",
            detected=not g6["passed"],
            validator_output=g6["details"],
        )
    )

    caught = sum(1 for c in cases if c.detected)
    return {
        "seed": seed,
        "passed": caught == len(cases),
        "caught_count": caught,
        "total_mutations": len(cases),
        "cases": [asdict(c) for c in cases],
    }
