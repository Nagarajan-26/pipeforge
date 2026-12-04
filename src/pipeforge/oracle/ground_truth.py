from collections import deque

from pipeforge.models import (
    DependencyRelationship,
    ImpactType,
    PipelineScenario,
    SignalMetric,
)


def _is_abnormal(signal) -> bool:
    """Return whether an observed signal violates its declared bounds."""
    if signal.expected_min is not None and signal.observed_value < signal.expected_min:
        return True
    if signal.expected_max is not None and signal.observed_value > signal.expected_max:
        return True
    return False


def derive_ground_truth(scenario: PipelineScenario) -> dict:
    """Independently derive answers from the graph, fault declaration and signals.

    The oracle deliberately ignores execution events and business-impact
    annotations. It does not call the causal engine or NetworkX.
    """
    node_map = {node.node_id: node for node in scenario.nodes}
    adjacency: dict[str, list[str]] = {node_id: [] for node_id in node_map}

    for edge in scenario.edges:
        if edge.relationship == DependencyRelationship.DEPENDS_ON:
            adjacency[edge.source_node_id].append(edge.target_node_id)

    affected = {scenario.fault.target_node_id}
    queue = deque([scenario.fault.target_node_id])
    while queue:
        current = queue.popleft()
        for downstream in adjacency[current]:
            if downstream not in affected:
                affected.add(downstream)
                queue.append(downstream)

    ordered_affected = [
        node.node_id for node in scenario.nodes if node.node_id in affected
    ]
    impacted_consumers = sorted(
        node_id
        for node_id in affected
        if node_map[node_id].node_type.value == "consumer"
    )

    abnormal_signals = [
        signal
        for signal in scenario.data_quality_signals
        if signal.node_id in affected and _is_abnormal(signal)
    ]
    evidence_signal_ids = sorted(
        signal.signal_id for signal in abnormal_signals
    )

    impact_by_metric = {
        SignalMetric.FRESHNESS_MINUTES: ImpactType.STALE_DATA,
        SignalMetric.ROW_COUNT: ImpactType.INCOMPLETE_DATA,
        SignalMetric.SCHEMA_VERSION: ImpactType.INCORRECT_METRIC,
        SignalMetric.NULL_RATE: ImpactType.INCORRECT_METRIC,
        SignalMetric.DUPLICATE_RATE: ImpactType.INCORRECT_METRIC,
        SignalMetric.INVALID_RECORD_COUNT: ImpactType.INCORRECT_METRIC,
    }
    business_impact_types = sorted(
        {impact_by_metric[signal.metric].value for signal in abnormal_signals}
    )

    return {
        "scenario_id": scenario.scenario_id,
        "fault_type": scenario.fault.fault_type.value,
        "root_cause_node_id": scenario.fault.target_node_id,
        "affected_node_ids": ordered_affected,
        "impacted_consumers": impacted_consumers,
        "business_impact_types": business_impact_types,
        "evidence_signal_ids": evidence_signal_ids,
    }
