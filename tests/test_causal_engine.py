from pipeforge.generator.causal import (
    evaluate_causal_impact,
    propagate_fault,
)
from pipeforge.generator.factory import build_ingestion_failure_scenario
from pipeforge.models import (
    DependencyPolicy,
    EventStatus,
    NodeType,
    PipelineEdge,
    PipelineNode,
    Severity,
)


def build_convergence_scenario(policy: DependencyPolicy):
    """Add a healthy backup source feeding the existing transformation."""

    scenario = build_ingestion_failure_scenario(seed=101)

    backup_source = PipelineNode(
        node_id="source_backup",
        name="Backup Orders Source",
        node_type=NodeType.SOURCE,
        system="BACKUP_OLTP",
        criticality=Severity.HIGH,
    )

    updated_nodes = []
    for node in scenario.nodes:
        if node.node_id == "transform_orders":
            node = node.model_copy(update={"dependency_policy": policy})
        updated_nodes.append(node)

    updated_nodes.append(backup_source)

    updated_edges = [
        *scenario.edges,
        PipelineEdge(
            source_node_id="source_backup",
            target_node_id="transform_orders",
        ),
    ]

    return scenario.model_copy(
        update={
            "nodes": updated_nodes,
            "edges": updated_edges,
        }
    )


def test_linear_ingestion_failure_blocks_all_downstream_nodes():
    scenario = build_ingestion_failure_scenario(seed=101)

    result = evaluate_causal_impact(scenario)

    assert result.affected_node_ids == [
        "source_orders",
        "transform_orders",
        "orders_mart",
        "sales_dashboard",
    ]

    assert result.execution_status_by_node == {
        "source_orders": EventStatus.FAILED,
        "transform_orders": EventStatus.BLOCKED,
        "orders_mart": EventStatus.BLOCKED,
        "sales_dashboard": EventStatus.BLOCKED,
    }


def test_any_available_allows_partial_execution_with_backup_source():
    scenario = build_convergence_scenario(DependencyPolicy.ANY_AVAILABLE)

    result = evaluate_causal_impact(scenario)

    assert result.execution_status_by_node["source_orders"] == EventStatus.FAILED
    assert result.execution_status_by_node["source_backup"] == EventStatus.SUCCESS
    assert result.execution_status_by_node["transform_orders"] == EventStatus.PARTIAL
    assert result.execution_status_by_node["orders_mart"] == EventStatus.BLOCKED
    assert result.execution_status_by_node["sales_dashboard"] == EventStatus.BLOCKED


def test_all_required_blocks_when_one_dependency_fails():
    scenario = build_convergence_scenario(DependencyPolicy.ALL_REQUIRED)

    result = evaluate_causal_impact(scenario)

    assert result.execution_status_by_node["transform_orders"] == EventStatus.BLOCKED


def test_affected_nodes_are_separate_from_execution_outcomes():
    scenario = build_convergence_scenario(DependencyPolicy.ANY_AVAILABLE)

    result = evaluate_causal_impact(scenario)

    assert "transform_orders" in result.affected_node_ids
    assert result.execution_status_by_node["transform_orders"] == EventStatus.PARTIAL


def test_propagate_fault_preserves_legacy_list_interface():
    scenario = build_ingestion_failure_scenario(seed=101)

    assert propagate_fault(scenario) == [
        "source_orders",
        "transform_orders",
        "orders_mart",
        "sales_dashboard",
    ]
