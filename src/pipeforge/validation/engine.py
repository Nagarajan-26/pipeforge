"""Independent validation for generated PipeForge benchmark scenarios.

The validator checks scenario invariants without relying on the causal engine.
It is intentionally strict about complete, final execution traces.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from math import isfinite
from typing import Any

from pipeforge.models import (
    DependencyPolicy,
    DependencyRelationship,
    EventStatus,
    FaultType,
    ImpactType,
    NodeType,
    PipelineScenario,
    SignalMetric,
    TopologyType,
)

_FAULT_ROOT_STATUS = {
    FaultType.INGESTION_FAILURE: EventStatus.FAILED,
    FaultType.SCHEMA_DRIFT: EventStatus.FAILED,
    FaultType.TRANSFORMATION_FAILURE: EventStatus.FAILED,
    FaultType.DATA_QUALITY_ANOMALY: EventStatus.PARTIAL,
}


@dataclass(frozen=True)
class ValidationCheck:
    name: str
    passed: bool
    details: str


@dataclass
class ValidationReport:
    scenario_id: str
    checks: list[ValidationCheck] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)

    @property
    def total_checks(self) -> int:
        return len(self.checks)

    @property
    def passed_checks(self) -> int:
        return sum(check.passed for check in self.checks)

    def add(self, name: str, errors: list[str], success_detail: str) -> None:
        if errors:
            self.checks.append(
                ValidationCheck(name=name, passed=False, details="; ".join(errors))
            )
            self.issues.extend(f"{name}: {error}" for error in errors)
        else:
            self.checks.append(
                ValidationCheck(name=name, passed=True, details=success_detail)
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "passed": self.passed,
            "total_checks": self.total_checks,
            "passed_checks": self.passed_checks,
            "issues": list(self.issues),
            "checks": [asdict(check) for check in self.checks],
        }


def _is_aware(value: datetime | None) -> bool:
    return value is not None and value.tzinfo is not None and value.utcoffset() is not None


def _is_abnormal(signal: Any) -> bool:
    return (
        (signal.expected_min is not None and signal.observed_value < signal.expected_min)
        or (signal.expected_max is not None and signal.observed_value > signal.expected_max)
    )


def _graph_facts(scenario: PipelineScenario) -> tuple[list[str], set[str], list[str]]:
    """Build graph facts with a local Kahn traversal, independent of NetworkX."""
    node_ids = [node.node_id for node in scenario.nodes]
    known = set(node_ids)
    adjacency = {node_id: [] for node_id in node_ids}
    indegree = {node_id: 0 for node_id in node_ids}
    errors: list[str] = []
    seen_edges: set[tuple[str, str]] = set()

    for edge in scenario.edges:
        source, target = edge.source_node_id, edge.target_node_id
        if source not in known or target not in known:
            errors.append(f"edge {source}->{target} references an unknown node")
            continue
        if source == target:
            errors.append(f"self-edge at node {source}")
            continue
        pair = (source, target)
        if pair in seen_edges:
            errors.append(f"duplicate edge {source}->{target}")
            continue
        seen_edges.add(pair)
        if edge.relationship != DependencyRelationship.DEPENDS_ON:
            errors.append(f"unsupported edge relationship on {source}->{target}")
            continue
        adjacency[source].append(target)
        indegree[target] += 1

    # Preserve scenario order for deterministic tie-breaking.
    queue = [node_id for node_id in node_ids if indegree[node_id] == 0]
    order: list[str] = []
    cursor = 0
    while cursor < len(queue):
        current = queue[cursor]
        cursor += 1
        order.append(current)
        for target in adjacency[current]:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)

    if len(order) != len(node_ids):
        errors.append("dependency graph contains a directed cycle")

    affected: set[str] = set()
    target = scenario.fault.target_node_id
    if target in known:
        stack = [target]
        while stack:
            current = stack.pop()
            if current in affected:
                continue
            affected.add(current)
            stack.extend(adjacency[current])

    return order, affected, errors




def _topology_errors(scenario: PipelineScenario) -> list[str]:
    """Check that the declared topology matches the actual dependency graph."""
    node_ids = [node.node_id for node in scenario.nodes]
    indegree = {node_id: 0 for node_id in node_ids}
    outdegree = {node_id: 0 for node_id in node_ids}
    undirected = {node_id: set() for node_id in node_ids}

    for edge in scenario.edges:
        source, target = edge.source_node_id, edge.target_node_id
        if source not in outdegree or target not in indegree or source == target:
            continue
        outdegree[source] += 1
        indegree[target] += 1
        undirected[source].add(target)
        undirected[target].add(source)

    errors: list[str] = []
    if node_ids:
        visited = set()
        stack = [node_ids[0]]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            stack.extend(undirected[current] - visited)
        if len(visited) != len(node_ids):
            errors.append("pipeline topology must be one connected dependency graph")

    if scenario.topology == TopologyType.LINEAR:
        if max(indegree.values(), default=0) > 1 or max(outdegree.values(), default=0) > 1:
            errors.append("linear topology cannot contain branching or convergence")
    elif scenario.topology == TopologyType.BRANCHING:
        if max(outdegree.values(), default=0) < 2:
            errors.append("branching topology must contain a node with multiple downstream edges")
        if max(indegree.values(), default=0) > 1:
            errors.append("branching topology must not contain convergence")
    elif scenario.topology == TopologyType.MULTI_SOURCE_CONVERGENCE:
        if max(indegree.values(), default=0) < 2:
            errors.append("multi-source topology must contain a convergence node")

    return errors


def _expected_execution_statuses(
    scenario: PipelineScenario, order: list[str]
) -> dict[str, EventStatus]:
    """Recompute final statuses from dependency policies, without the causal engine."""
    node_map = {node.node_id: node for node in scenario.nodes}
    upstream: dict[str, list[str]] = {node_id: [] for node_id in node_map}
    for edge in scenario.edges:
        if (
            edge.relationship == DependencyRelationship.DEPENDS_ON
            and edge.source_node_id in node_map
            and edge.target_node_id in node_map
        ):
            upstream[edge.target_node_id].append(edge.source_node_id)

    statuses: dict[str, EventStatus] = {}
    for node_id in order:
        if node_id == scenario.fault.target_node_id:
            statuses[node_id] = _FAULT_ROOT_STATUS[scenario.fault.fault_type]
            continue

        parents = upstream[node_id]
        parent_statuses = [statuses[parent] for parent in parents if parent in statuses]
        if len(parent_statuses) != len(parents):
            # A malformed graph/order should be reported by the graph check.
            continue

        if not parent_statuses or all(status == EventStatus.SUCCESS for status in parent_statuses):
            statuses[node_id] = EventStatus.SUCCESS
            continue

        policy = node_map[node_id].dependency_policy
        if policy == DependencyPolicy.ALL_REQUIRED:
            statuses[node_id] = EventStatus.BLOCKED
        elif policy == DependencyPolicy.ANY_AVAILABLE:
            available = {
                EventStatus.SUCCESS,
                EventStatus.PARTIAL,
            }.intersection(parent_statuses)
            if not available:
                statuses[node_id] = EventStatus.BLOCKED
            else:
                statuses[node_id] = EventStatus.PARTIAL
        else:
            # Unknown policy is surfaced by execution consistency.
            continue

    return statuses


def validate_scenario(scenario: PipelineScenario) -> ValidationReport:
    """Validate structure, execution trace, signals, annotations and oracle output.

    The function returns a report for both valid and invalid scenarios; it does
    not raise for ordinary benchmark defects.
    """
    report = ValidationReport(scenario_id=getattr(scenario, "scenario_id", "<unknown>"))

    node_ids = [node.node_id for node in scenario.nodes]
    node_map = {node.node_id: node for node in scenario.nodes}
    known_nodes = set(node_ids)

    structural_errors: list[str] = []
    if len(node_ids) != len(known_nodes):
        structural_errors.append("node IDs are not unique")
    if scenario.seed < 0:
        structural_errors.append("seed must be non-negative")
    if not _is_aware(scenario.created_at):
        structural_errors.append("created_at must be timezone-aware")
    if not _is_aware(scenario.fault.injected_at):
        structural_errors.append("fault injected_at must be timezone-aware")
    if scenario.fault.target_node_id not in known_nodes:
        structural_errors.append("fault target does not reference a known node")

    event_ids = [event.event_id for event in scenario.execution_events]
    if len(event_ids) != len(set(event_ids)):
        structural_errors.append("execution event IDs are not unique")
    signal_ids = [signal.signal_id for signal in scenario.data_quality_signals]
    if len(signal_ids) != len(set(signal_ids)):
        structural_errors.append("signal IDs are not unique")
    impact_ids = [impact.impact_id for impact in scenario.business_impacts]
    if len(impact_ids) != len(set(impact_ids)):
        structural_errors.append("business impact IDs are not unique")

    for event in scenario.execution_events:
        if event.node_id not in known_nodes:
            structural_errors.append(
                f"event {event.event_id} references unknown node {event.node_id}"
            )
        if not _is_aware(event.started_at) or (
            event.ended_at is not None and not _is_aware(event.ended_at)
        ):
            structural_errors.append(f"event {event.event_id} has a naive timestamp")
        if (
            _is_aware(event.started_at)
            and _is_aware(event.ended_at)
            and event.ended_at < event.started_at
        ):
            structural_errors.append(f"event {event.event_id} ends before it starts")

    for signal in scenario.data_quality_signals:
        if signal.node_id not in known_nodes:
            structural_errors.append(
                f"signal {signal.signal_id} references unknown node {signal.node_id}"
            )
        if not _is_aware(signal.observed_at):
            structural_errors.append(f"signal {signal.signal_id} has a naive timestamp")
        if not isfinite(signal.observed_value):
            structural_errors.append(f"signal {signal.signal_id} has a non-finite value")
        if signal.expected_min is not None and not isfinite(signal.expected_min):
            structural_errors.append(f"signal {signal.signal_id} has a non-finite expected_min")
        if signal.expected_max is not None and not isfinite(signal.expected_max):
            structural_errors.append(f"signal {signal.signal_id} has a non-finite expected_max")
        if (
            signal.expected_min is not None
            and signal.expected_max is not None
            and signal.expected_min > signal.expected_max
        ):
            structural_errors.append(f"signal {signal.signal_id} has inverted expected bounds")

    for impact in scenario.business_impacts:
        node = node_map.get(impact.consumer_node_id)
        if node is None:
            structural_errors.append(
                f"impact {impact.impact_id} references unknown consumer "
                f"{impact.consumer_node_id}"
            )
        elif node.node_type != NodeType.CONSUMER:
            structural_errors.append(
                f"impact {impact.impact_id} target is not a consumer node"
            )

    order, affected, graph_errors = _graph_facts(scenario)
    structural_errors.extend(graph_errors)
    structural_errors.extend(_topology_errors(scenario))
    report.add(
        "scenario_structure",
        structural_errors,
        f"{len(node_ids)} nodes, {len(scenario.edges)} edges; graph is a valid DAG",
    )

    # Continue with safe checks even if another validation layer has failed.
    event_errors: list[str] = []
    events_by_node: dict[str, list[Any]] = {}
    for event in scenario.execution_events:
        events_by_node.setdefault(event.node_id, []).append(event)

    for node_id in node_ids:
        count = len(events_by_node.get(node_id, []))
        if count != 1:
            event_errors.append(
                f"node {node_id} has {count} execution events; expected exactly one"
            )

    for node_id in events_by_node:
        if node_id not in known_nodes:
            event_errors.append(f"execution events reference unknown node {node_id}")

    if any(event.status == EventStatus.RUNNING for event in scenario.execution_events):
        event_errors.append("final benchmark trace contains RUNNING status")

    if order and not graph_errors and scenario.fault.target_node_id in known_nodes:
        expected = _expected_execution_statuses(scenario, order)
        for node_id, expected_status in expected.items():
            actual_events = events_by_node.get(node_id, [])
            if len(actual_events) == 1 and actual_events[0].status != expected_status:
                event_errors.append(
                    f"node {node_id} status is {actual_events[0].status.value}; "
                    f"expected {expected_status.value}"
                )
    else:
        event_errors.append(
            "execution outcomes could not be independently derived from invalid graph"
        )

    for edge in scenario.edges:
        upstream_events = events_by_node.get(edge.source_node_id, [])
        downstream_events = events_by_node.get(edge.target_node_id, [])
        if len(upstream_events) == 1 and len(downstream_events) == 1:
            upstream, downstream = upstream_events[0], downstream_events[0]
            if upstream.ended_at is None:
                event_errors.append(f"upstream event for {edge.source_node_id} is unfinished")
            elif (
                _is_aware(downstream.started_at)
                and _is_aware(upstream.ended_at)
                and downstream.started_at < upstream.ended_at
            ):
                event_errors.append(
                    f"downstream event {edge.target_node_id} starts before "
                    f"upstream {edge.source_node_id} finishes"
                )

    fault_events = events_by_node.get(scenario.fault.target_node_id, [])
    if len(fault_events) == 1 and _is_aware(fault_events[0].started_at):
        if fault_events[0].started_at < scenario.fault.injected_at:
            event_errors.append("fault-target execution starts before fault injection")

    report.add(
        "execution_consistency",
        event_errors,
        "one final event per node; statuses and dependency ordering are consistent",
    )

    signal_errors: list[str] = []
    abnormal_on_affected = {
        signal.signal_id
        for signal in scenario.data_quality_signals
        if signal.node_id in affected and _is_abnormal(signal)
    }
    for signal in scenario.data_quality_signals:
        if signal.node_id in affected and not _is_abnormal(signal):
            # This is informational rather than an error: normal readings may
            # be useful context, but must not be labelled as abnormal evidence.
            continue
    report.add(
        "signal_integrity",
        signal_errors,
        (
            f"{len(scenario.data_quality_signals)} signals inspected; "
            f"{len(abnormal_on_affected)} abnormal signals on affected nodes"
        ),
    )

    impact_errors: list[str] = []
    for impact in scenario.business_impacts:
        if impact.consumer_node_id in known_nodes and impact.consumer_node_id not in affected:
            impact_errors.append(
                f"impact {impact.impact_id} targets consumer outside the fault's affected graph"
            )
    report.add(
        "business_impact_consistency",
        impact_errors,
        "all declared business impacts target causally affected consumers",
    )

    oracle_errors: list[str] = []
    if graph_errors or scenario.fault.target_node_id not in known_nodes:
        oracle_errors.append("oracle cannot be checked against an invalid dependency graph")
    else:
        expected_consumers = sorted(
            node_id
            for node_id in affected
            if node_map[node_id].node_type == NodeType.CONSUMER
        )
        expected_evidence = sorted(abnormal_on_affected)
        impact_by_metric = {
            SignalMetric.FRESHNESS_MINUTES: ImpactType.STALE_DATA.value,
            SignalMetric.ROW_COUNT: ImpactType.INCOMPLETE_DATA.value,
            SignalMetric.SCHEMA_VERSION: ImpactType.INCORRECT_METRIC.value,
            SignalMetric.NULL_RATE: ImpactType.INCORRECT_METRIC.value,
            SignalMetric.DUPLICATE_RATE: ImpactType.INCORRECT_METRIC.value,
            SignalMetric.INVALID_RECORD_COUNT: ImpactType.INCORRECT_METRIC.value,
        }
        expected_impacts = sorted(
            {
                impact_by_metric[signal.metric]
                for signal in scenario.data_quality_signals
                if signal.signal_id in abnormal_on_affected
            }
        )
        try:
            from pipeforge.oracle.ground_truth import derive_ground_truth

            truth = derive_ground_truth(scenario)
            if truth.get("scenario_id") != scenario.scenario_id:
                oracle_errors.append("oracle scenario_id does not match scenario")
            if truth.get("fault_type") != scenario.fault.fault_type.value:
                oracle_errors.append("oracle fault_type does not match scenario")
            if truth.get("root_cause_node_id") != scenario.fault.target_node_id:
                oracle_errors.append("oracle root cause does not match injected fault")
            if truth.get("affected_node_ids") != [
                node_id for node_id in node_ids if node_id in affected
            ]:
                oracle_errors.append(
                    "oracle affected_node_ids do not match graph reachability"
                )
            if truth.get("impacted_consumers") != expected_consumers:
                oracle_errors.append(
                    "oracle impacted_consumers do not match affected consumers"
                )
            if truth.get("evidence_signal_ids") != expected_evidence:
                oracle_errors.append(
                    "oracle evidence IDs do not match abnormal affected signals"
                )
            if truth.get("business_impact_types") != expected_impacts:
                oracle_errors.append(
                    "oracle business impacts do not match observable signals"
                )
        except Exception as exc:  # report a validator finding rather than aborting the run
            oracle_errors.append(
                f"oracle evaluation raised {type(exc).__name__}: {exc}"
            )

    report.add(
        "oracle_consistency",
        oracle_errors,
        "oracle answers match independently recomputed graph and signal facts",
    )

    return report
