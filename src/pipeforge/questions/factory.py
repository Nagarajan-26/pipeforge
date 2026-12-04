"""Question generation tied to facts visibly rendered on incident boards."""

from __future__ import annotations

from pipeforge.models import PipelineScenario
from pipeforge.oracle.ground_truth import derive_ground_truth


def build_questions(scenario: PipelineScenario) -> list[dict]:
    """Build questions whose required evidence is present in named board panels."""
    truth = derive_ground_truth(scenario)
    root_signals = [
        signal.signal_id
        for signal in scenario.data_quality_signals
        if signal.node_id == scenario.fault.target_node_id
        and (
            (signal.expected_min is not None
             and signal.observed_value < signal.expected_min)
            or (signal.expected_max is not None
                and signal.observed_value > signal.expected_max)
        )
    ]
    return [
        {
            "question_id": "Q_ROOT_CAUSE",
            "capability": "root_cause_identification",
            "question": (
                "Which pipeline node is the earliest failed or partial node "
                "in the execution timeline?"
            ),
            "answer_type": "node_id",
            "evidence_panel": "execution_timeline",
            "evidence_refs": [scenario.fault.target_node_id],
            "answerability": "timeline_status_and_topology",
        },
        {
            "question_id": "Q_FAILURE_MECHANISM",
            "capability": "fault_signature_discrimination",
            "question": (
                "Which fault mechanism is best supported by the abnormal "
                "data-health evidence on the earliest failed or partial node?"
            ),
            "answer_type": "fault_type",
            "evidence_panel": "data_health",
            "evidence_refs": root_signals,
            "answerability": "abnormal_metric_signature",
        },
        {
            "question_id": "Q_AFFECTED_NODES",
            "capability": "dependency_impact_analysis",
            "question": (
                "Which pipeline nodes are affected by the incident, including "
                "the root-cause node?"
            ),
            "answer_type": "node_id_list",
            "evidence_panel": "pipeline_topology",
            "evidence_refs": truth["affected_node_ids"],
            "answerability": "directed_reachability",
        },
        {
            "question_id": "Q_EXECUTION_STATUS",
            "capability": "operational_state_extraction",
            "question": "What is the final execution status of the root-cause node?",
            "answer_type": "status",
            "evidence_panel": "execution_timeline",
            "evidence_refs": [scenario.fault.target_node_id],
            "answerability": "timeline_status",
        },
        {
            "question_id": "Q_IMPACTED_CONSUMERS",
            "capability": "business_impact_analysis",
            "question": "Which downstream consumer nodes are impacted?",
            "answer_type": "node_id_list",
            "evidence_panel": "business_impact",
            "evidence_refs": truth["impacted_consumers"],
            "answerability": "consumer_impact_rows",
        },
    ]
