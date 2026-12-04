import pytest

from pipeforge.generator import build_scenario
from pipeforge.generator.causal import evaluate_causal_impact
from pipeforge.models import (
    EventStatus,
    FaultType,
    NodeType,
    TopologyType,
)
from pipeforge.oracle import derive_ground_truth
from pipeforge.validation import validate_scenario


@pytest.mark.parametrize("fault_type", list(FaultType))
@pytest.mark.parametrize("topology", list(TopologyType))
def test_all_fault_topology_combinations_generate_valid_scenarios(fault_type, topology):
    scenario = build_scenario(seed=2026, fault_type=fault_type, topology=topology)

    report = validate_scenario(scenario)
    truth = derive_ground_truth(scenario)

    assert report.passed, report.issues
    assert truth["fault_type"] == fault_type.value
    assert truth["root_cause_node_id"] == scenario.fault.target_node_id
    assert truth["affected_node_ids"]
    assert truth["impacted_consumers"]


@pytest.mark.parametrize(
    ("fault_type", "expected_root_status"),
    [
        (FaultType.INGESTION_FAILURE, EventStatus.FAILED),
        (FaultType.SCHEMA_DRIFT, EventStatus.FAILED),
        (FaultType.TRANSFORMATION_FAILURE, EventStatus.FAILED),
        (FaultType.DATA_QUALITY_ANOMALY, EventStatus.PARTIAL),
    ],
)
def test_fault_type_has_explicit_execution_semantics(fault_type, expected_root_status):
    scenario = build_scenario(seed=2027, fault_type=fault_type)
    result = evaluate_causal_impact(scenario)

    assert result.execution_status_by_node[scenario.fault.target_node_id] == expected_root_status


def test_branching_quality_anomaly_only_affects_its_downstream_branch():
    scenario = build_scenario(
        seed=2028,
        fault_type=FaultType.DATA_QUALITY_ANOMALY,
        topology=TopologyType.BRANCHING,
    )
    truth = derive_ground_truth(scenario)

    assert truth["impacted_consumers"] == ["sales_dashboard"]
    assert "finance_dashboard" not in truth["affected_node_ids"]


def test_multi_source_ingestion_failure_exposes_converged_pipeline():
    scenario = build_scenario(
        seed=2029,
        fault_type=FaultType.INGESTION_FAILURE,
        topology=TopologyType.MULTI_SOURCE_CONVERGENCE,
    )
    result = evaluate_causal_impact(scenario)

    assert result.execution_status_by_node["source_orders"] == EventStatus.FAILED
    assert result.execution_status_by_node["source_customers"] == EventStatus.SUCCESS
    assert result.execution_status_by_node["transform_customer_orders"] == EventStatus.BLOCKED


def test_topology_shapes_are_structurally_distinct():
    linear = build_scenario(topology=TopologyType.LINEAR)
    branching = build_scenario(topology=TopologyType.BRANCHING)
    convergence = build_scenario(topology=TopologyType.MULTI_SOURCE_CONVERGENCE)

    linear_graph = linear.dependency_graph()
    branching_graph = branching.dependency_graph()
    convergence_graph = convergence.dependency_graph()

    assert max(dict(linear_graph.out_degree()).values()) == 1
    assert max(dict(branching_graph.out_degree()).values()) >= 2
    assert max(dict(convergence_graph.in_degree()).values()) >= 2

    assert any(node.node_type == NodeType.CONSUMER for node in branching.nodes)


def test_validator_rejects_topology_label_that_disagrees_with_graph():
    scenario = build_scenario(topology=TopologyType.LINEAR)
    scenario.topology = TopologyType.BRANCHING

    report = validate_scenario(scenario)

    assert not report.passed
    assert any("branching topology" in issue for issue in report.issues)


@pytest.mark.parametrize("fault_type", list(FaultType))
@pytest.mark.parametrize("topology", list(TopologyType))
def test_each_matrix_combination_is_seed_reproducible(fault_type, topology):
    first = build_scenario(seed=3030, fault_type=fault_type, topology=topology)
    second = build_scenario(seed=3030, fault_type=fault_type, topology=topology)
    different_seed = build_scenario(seed=3031, fault_type=fault_type, topology=topology)

    assert first.model_dump(mode="json") == second.model_dump(mode="json")
    assert first.model_dump(mode="json") != different_seed.model_dump(mode="json")
