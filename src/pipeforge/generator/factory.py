from datetime import UTC, datetime, timedelta

import networkx as nx

from pipeforge.generator.causal import evaluate_causal_impact
from pipeforge.models import (
    BusinessImpact,
    DataQualitySignal,
    EventStatus,
    ExecutionEvent,
    FaultInjection,
    FaultType,
    ImpactType,
    NodeType,
    PipelineEdge,
    PipelineNode,
    PipelineScenario,
    Severity,
    SignalMetric,
    TopologyType,
)


def _node(
    node_id: str,
    name: str,
    node_type: NodeType,
    system: str,
    criticality: Severity = Severity.MEDIUM,
) -> PipelineNode:
    return PipelineNode(
        node_id=node_id,
        name=name,
        node_type=node_type,
        system=system,
        criticality=criticality,
    )


def _build_topology(topology: TopologyType) -> tuple[list[PipelineNode], list[PipelineEdge]]:
    """Return a deterministic enterprise pipeline graph for the selected topology."""
    if topology == TopologyType.LINEAR:
        nodes = [
            _node("source_orders", "Orders Source", NodeType.SOURCE, "ORDER_OLTP", Severity.HIGH),
            _node(
                "transform_orders", "Load Orders", NodeType.TRANSFORMATION,
                "AIRFLOW", Severity.HIGH,
            ),
            _node(
                "orders_mart", "Orders Mart", NodeType.DATASET,
                "DATA_WAREHOUSE", Severity.CRITICAL,
            ),
            _node(
                "sales_dashboard", "Sales Dashboard", NodeType.CONSUMER,
                "BI", Severity.CRITICAL,
            ),
        ]
        pairs = [
            ("source_orders", "transform_orders"),
            ("transform_orders", "orders_mart"),
            ("orders_mart", "sales_dashboard"),
        ]
    elif topology == TopologyType.BRANCHING:
        nodes = [
            _node("source_orders", "Orders Source", NodeType.SOURCE, "ORDER_OLTP", Severity.HIGH),
            _node(
                "transform_orders", "Prepare Orders", NodeType.TRANSFORMATION,
                "AIRFLOW", Severity.HIGH,
            ),
            _node(
                "sales_mart", "Sales Mart", NodeType.DATASET,
                "DATA_WAREHOUSE", Severity.CRITICAL,
            ),
            _node(
                "finance_mart", "Finance Mart", NodeType.DATASET,
                "DATA_WAREHOUSE", Severity.HIGH,
            ),
            _node(
                "sales_dashboard", "Sales Dashboard", NodeType.CONSUMER,
                "BI", Severity.CRITICAL,
            ),
            _node(
                "finance_dashboard", "Finance Dashboard", NodeType.CONSUMER,
                "BI", Severity.HIGH,
            ),
        ]
        pairs = [
            ("source_orders", "transform_orders"),
            ("transform_orders", "sales_mart"),
            ("transform_orders", "finance_mart"),
            ("sales_mart", "sales_dashboard"),
            ("finance_mart", "finance_dashboard"),
        ]
    elif topology == TopologyType.MULTI_SOURCE_CONVERGENCE:
        nodes = [
            _node("source_orders", "Orders Source", NodeType.SOURCE, "ORDER_OLTP", Severity.HIGH),
            _node(
                "source_customers", "Customer Source", NodeType.SOURCE,
                "CRM", Severity.HIGH,
            ),
            _node(
                "transform_customer_orders", "Join Customer Orders",
                NodeType.TRANSFORMATION, "AIRFLOW", Severity.HIGH,
            ),
            _node(
                "customer_orders_mart", "Customer Orders Mart",
                NodeType.DATASET, "DATA_WAREHOUSE", Severity.CRITICAL,
            ),
            _node(
                "customer_360_dashboard", "Customer 360 Dashboard",
                NodeType.CONSUMER, "BI", Severity.CRITICAL,
            ),
        ]
        pairs = [
            ("source_orders", "transform_customer_orders"),
            ("source_customers", "transform_customer_orders"),
            ("transform_customer_orders", "customer_orders_mart"),
            ("customer_orders_mart", "customer_360_dashboard"),
        ]
    else:
        raise ValueError(f"Unsupported topology: {topology}")

    edges = [
        PipelineEdge(source_node_id=source, target_node_id=target)
        for source, target in pairs
    ]
    return nodes, edges


def _fault_target(nodes: list[PipelineNode], fault_type: FaultType) -> str:
    required_type = {
        FaultType.INGESTION_FAILURE: NodeType.SOURCE,
        FaultType.SCHEMA_DRIFT: NodeType.TRANSFORMATION,
        FaultType.TRANSFORMATION_FAILURE: NodeType.TRANSFORMATION,
        FaultType.DATA_QUALITY_ANOMALY: NodeType.DATASET,
    }[fault_type]
    return next(node.node_id for node in nodes if node.node_type == required_type)


def _build_fault_signal(
    seed: int,
    fault_type: FaultType,
    target_node_id: str,
    dataset_node_id: str,
    base_time: datetime,
) -> list[DataQualitySignal]:
    common = {
        "observed_at": base_time + timedelta(minutes=12),
        "severity": Severity.CRITICAL,
    }
    if fault_type == FaultType.INGESTION_FAILURE:
        return [
            DataQualitySignal(
                signal_id=f"SIGNAL-{seed:06d}-01",
                node_id=target_node_id,
                metric=SignalMetric.ROW_COUNT,
                observed_value=0,
                expected_min=8000,
                expected_max=12000,
                unit="rows",
                **common,
            ),
            DataQualitySignal(
                signal_id=f"SIGNAL-{seed:06d}-02",
                node_id=dataset_node_id,
                metric=SignalMetric.FRESHNESS_MINUTES,
                observed_value=240,
                expected_max=60,
                unit="minutes",
                **common,
            ),
        ]
    if fault_type == FaultType.SCHEMA_DRIFT:
        return [
            DataQualitySignal(
                signal_id=f"SIGNAL-{seed:06d}-01",
                node_id=target_node_id,
                metric=SignalMetric.SCHEMA_VERSION,
                observed_value=2,
                expected_min=1,
                expected_max=1,
                unit="version",
                **common,
            )
        ]
    if fault_type == FaultType.TRANSFORMATION_FAILURE:
        return [
            DataQualitySignal(
                signal_id=f"SIGNAL-{seed:06d}-01",
                node_id=target_node_id,
                metric=SignalMetric.FRESHNESS_MINUTES,
                observed_value=240,
                expected_max=60,
                unit="minutes",
                **common,
            )
        ]
    return [
        DataQualitySignal(
            signal_id=f"SIGNAL-{seed:06d}-01",
            node_id=target_node_id,
            metric=SignalMetric.INVALID_RECORD_COUNT,
            observed_value=250,
            expected_max=20,
            unit="records",
            **common,
        )
    ]


def _impact_types(signals: list[DataQualitySignal]) -> list[ImpactType]:
    mapping = {
        SignalMetric.FRESHNESS_MINUTES: ImpactType.STALE_DATA,
        SignalMetric.ROW_COUNT: ImpactType.INCOMPLETE_DATA,
        SignalMetric.SCHEMA_VERSION: ImpactType.INCORRECT_METRIC,
        SignalMetric.NULL_RATE: ImpactType.INCORRECT_METRIC,
        SignalMetric.DUPLICATE_RATE: ImpactType.INCORRECT_METRIC,
        SignalMetric.INVALID_RECORD_COUNT: ImpactType.INCORRECT_METRIC,
    }
    result = set()
    for signal in signals:
        abnormal = (
            (signal.expected_min is not None and signal.observed_value < signal.expected_min)
            or (signal.expected_max is not None and signal.observed_value > signal.expected_max)
        )
        if abnormal:
            result.add(mapping[signal.metric])
    return sorted(result, key=lambda item: item.value)


def _event_message(status: EventStatus, fault_type: FaultType, is_target: bool) -> str:
    if is_target:
        return {
            FaultType.INGESTION_FAILURE: "Ingestion failed: source connection timed out.",
            FaultType.SCHEMA_DRIFT: "Schema validation failed: source column type changed.",
            FaultType.TRANSFORMATION_FAILURE: "Transformation failed: execution raised an error.",
            FaultType.DATA_QUALITY_ANOMALY: (
                "Quality gate detected excessive invalid records; output is partial."
            ),
        }[fault_type]
    return {
        EventStatus.FAILED: "Execution failed.",
        EventStatus.BLOCKED: "Execution blocked because required upstream input was unavailable.",
        EventStatus.PARTIAL: "Execution completed with partial input availability.",
        EventStatus.SUCCESS: "Execution completed successfully.",
        EventStatus.RUNNING: "Execution is still running.",
    }[status]


def _build_execution_events(scenario: PipelineScenario) -> list[ExecutionEvent]:
    evaluation = evaluate_causal_impact(scenario)
    graph = scenario.dependency_graph()
    events = []
    for sequence, node_id in enumerate(nx.topological_sort(graph), start=1):
        status = evaluation.execution_status_by_node[node_id]
        started_at = scenario.fault.injected_at + timedelta(minutes=4 * (sequence - 1))
        duration = 3 if status in {EventStatus.FAILED, EventStatus.PARTIAL} else 1
        events.append(
            ExecutionEvent(
                event_id=f"EVENT-{scenario.seed:06d}-{sequence:02d}",
                node_id=node_id,
                status=status,
                started_at=started_at,
                ended_at=started_at + timedelta(minutes=duration),
                message=_event_message(
                    status,
                    scenario.fault.fault_type,
                    node_id == scenario.fault.target_node_id,
                ),
            )
        )
    return events


def build_scenario(
    seed: int = 42,
    fault_type: FaultType = FaultType.INGESTION_FAILURE,
    topology: TopologyType = TopologyType.LINEAR,
) -> PipelineScenario:
    """Generate one deterministic scenario for a fault-type/topology combination."""
    if seed < 0:
        raise ValueError("seed must be non-negative")

    fault_type = FaultType(fault_type)
    topology = TopologyType(topology)
    base_time = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=seed)
    nodes, edges = _build_topology(topology)
    target_node_id = _fault_target(nodes, fault_type)

    descriptions = {
        FaultType.INGESTION_FAILURE: "Source ingestion failed; expected records did not arrive.",
        FaultType.SCHEMA_DRIFT: "An upstream schema change violated the transformation contract.",
        FaultType.TRANSFORMATION_FAILURE: "A transformation task failed during execution.",
        FaultType.DATA_QUALITY_ANOMALY: (
            "The dataset breached its invalid-record quality threshold."
        ),
    }
    fault = FaultInjection(
        fault_id=f"FAULT-{seed:06d}",
        fault_type=fault_type,
        target_node_id=target_node_id,
        injected_at=base_time + timedelta(minutes=5),
        description=descriptions[fault_type],
    )

    dataset_node_id = next(
        node.node_id for node in nodes if node.node_type == NodeType.DATASET
    )
    signals = _build_fault_signal(
        seed, fault_type, target_node_id, dataset_node_id, base_time
    )
    graph = nx.DiGraph()
    graph.add_nodes_from(node.node_id for node in nodes)
    graph.add_edges_from(
        (edge.source_node_id, edge.target_node_id) for edge in edges
    )
    affected = {target_node_id, *nx.descendants(graph, target_node_id)}
    consumers = [
        node.node_id
        for node in nodes
        if node.node_type == NodeType.CONSUMER and node.node_id in affected
    ]
    impacts = [
        BusinessImpact(
            impact_id=f"IMPACT-{seed:06d}-{index:02d}",
            consumer_node_id=consumer_id,
            affected_asset=consumer_id.replace("_", " ").title(),
            impact_type=impact_type,
            severity=Severity.CRITICAL,
            description=f"{impact_type.value.replace('_', ' ').title()} affects this consumer.",
        )
        for index, (consumer_id, impact_type) in enumerate(
            (
                (consumer_id, impact_type)
                for consumer_id in consumers
                for impact_type in _impact_types(signals)
            ),
            start=1,
        )
    ]

    scenario_data = {
        "scenario_id": (
            f"PF-ING-{seed:06d}"
            if fault_type == FaultType.INGESTION_FAILURE
            and topology == TopologyType.LINEAR
            else (
                f"PF-{fault_type.value[:3].upper()}-"
                f"{topology.value[:3].upper()}-{seed:06d}"
            )
        ),
        "seed": seed,
        "topology": topology,
        "created_at": base_time,
        "nodes": nodes,
        "edges": edges,
        "fault": fault,
        "data_quality_signals": signals,
        "business_impacts": impacts,
    }
    shell = PipelineScenario(**scenario_data)
    return PipelineScenario(
        **scenario_data,
        execution_events=_build_execution_events(shell),
    )


def build_ingestion_failure_scenario(seed: int = 42) -> PipelineScenario:
    """Backward-compatible builder for the original linear ingestion scenario."""
    return build_scenario(
        seed=seed,
        fault_type=FaultType.INGESTION_FAILURE,
        topology=TopologyType.LINEAR,
    )
