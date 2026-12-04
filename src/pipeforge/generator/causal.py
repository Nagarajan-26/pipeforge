from dataclasses import dataclass

import networkx as nx

from pipeforge.models import (
    DependencyPolicy,
    EventStatus,
    FaultType,
    PipelineScenario,
)

FAULT_OUTCOME = {
    FaultType.INGESTION_FAILURE: EventStatus.FAILED,
    FaultType.SCHEMA_DRIFT: EventStatus.FAILED,
    FaultType.TRANSFORMATION_FAILURE: EventStatus.FAILED,
    FaultType.DATA_QUALITY_ANOMALY: EventStatus.PARTIAL,
}


@dataclass(frozen=True)
class CausalEvaluation:
    """Causal exposure and expected execution outcomes for one incident."""

    affected_node_ids: list[str]
    execution_status_by_node: dict[str, EventStatus]


def evaluate_causal_impact(scenario: PipelineScenario) -> CausalEvaluation:
    """Evaluate fault exposure and execution outcomes across the dependency DAG.

    The fault's target node receives a fault-specific outcome. Downstream nodes
    are evaluated using their own dependency policy. PARTIAL is usable but
    incomplete; ALL_REQUIRED nodes require SUCCESS from every parent.
    """

    graph = scenario.dependency_graph()
    node_map = {node.node_id: node for node in scenario.nodes}
    fault_target = scenario.fault.target_node_id

    if scenario.fault.fault_type not in FAULT_OUTCOME:
        raise ValueError(f"Unsupported fault type: {scenario.fault.fault_type}")

    affected = {fault_target}
    affected.update(nx.descendants(graph, fault_target))

    statuses = {node.node_id: EventStatus.SUCCESS for node in scenario.nodes}
    statuses[fault_target] = FAULT_OUTCOME[scenario.fault.fault_type]

    for node_id in nx.topological_sort(graph):
        if node_id == fault_target or node_id not in affected:
            continue

        upstream_statuses = [
            statuses[parent_id] for parent_id in graph.predecessors(node_id)
        ]
        policy = node_map[node_id].dependency_policy

        if not upstream_statuses or all(
            status == EventStatus.SUCCESS for status in upstream_statuses
        ):
            statuses[node_id] = EventStatus.SUCCESS
        elif policy == DependencyPolicy.ALL_REQUIRED:
            statuses[node_id] = EventStatus.BLOCKED
        elif policy == DependencyPolicy.ANY_AVAILABLE:
            available = {
                EventStatus.SUCCESS,
                EventStatus.PARTIAL,
            }.intersection(upstream_statuses)
            if not available:
                statuses[node_id] = EventStatus.BLOCKED
            else:
                statuses[node_id] = EventStatus.PARTIAL
        else:
            raise ValueError(f"Unsupported dependency policy {policy} on node {node_id}")

    ordered_affected = [
        node.node_id for node in scenario.nodes if node.node_id in affected
    ]
    return CausalEvaluation(
        affected_node_ids=ordered_affected,
        execution_status_by_node=statuses,
    )


def propagate_fault(scenario: PipelineScenario) -> list[str]:
    """Backward-compatible API returning only causally affected node IDs."""
    return evaluate_causal_impact(scenario).affected_node_ids
