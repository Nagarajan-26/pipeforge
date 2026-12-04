import pytest

from pipeforge.generator import (
    build_ingestion_failure_scenario,
    propagate_fault,
)
from pipeforge.models import (
    DataQualitySignal,
    NodeType,
    PipelineNode,
    Severity,
    SignalMetric,
)
from pipeforge.oracle import derive_ground_truth


def test_factory_builds_valid_ingestion_scenario():
    scenario = build_ingestion_failure_scenario(seed=42)

    assert scenario.scenario_id == "PF-ING-000042"
    assert scenario.fault.target_node_id == "source_orders"
    assert len(scenario.nodes) == 4
    assert len(scenario.edges) == 3


def test_same_seed_produces_identical_scenario():
    first = build_ingestion_failure_scenario(seed=42)
    second = build_ingestion_failure_scenario(seed=42)

    assert first.model_dump(mode="json") == second.model_dump(mode="json")


def test_different_seeds_produce_different_scenarios():
    first = build_ingestion_failure_scenario(seed=42)
    second = build_ingestion_failure_scenario(seed=43)

    assert first.scenario_id != second.scenario_id
    assert first.created_at != second.created_at


def test_ingestion_failure_propagates_to_all_dependent_nodes():
    scenario = build_ingestion_failure_scenario(seed=42)

    assert propagate_fault(scenario) == [
        "source_orders",
        "transform_orders",
        "orders_mart",
        "sales_dashboard",
    ]


def test_only_source_is_failed_downstream_nodes_are_blocked():
    scenario = build_ingestion_failure_scenario(seed=42)

    statuses = {event.node_id: event.status.value for event in scenario.execution_events}

    assert statuses["source_orders"] == "failed"
    assert statuses["transform_orders"] == "blocked"
    assert statuses["orders_mart"] == "blocked"
    assert statuses["sales_dashboard"] == "blocked"


def test_ground_truth_identifies_root_cause_and_impact():
    scenario = build_ingestion_failure_scenario(seed=42)
    truth = derive_ground_truth(scenario)

    assert truth["root_cause_node_id"] == "source_orders"
    assert truth["impacted_consumers"] == ["sales_dashboard"]
    assert set(truth["affected_node_ids"]) == {
        "source_orders",
        "transform_orders",
        "orders_mart",
        "sales_dashboard",
    }
    assert truth["business_impact_types"] == ["incomplete_data", "stale_data"]
    assert truth["evidence_signal_ids"] == [
        "SIGNAL-000042-01",
        "SIGNAL-000042-02",
    ]


def test_oracle_does_not_depend_on_execution_event_status():
    scenario = build_ingestion_failure_scenario(seed=42)
    original = derive_ground_truth(scenario)

    scenario.execution_events = []

    assert derive_ground_truth(scenario) == original


def test_oracle_does_not_copy_business_impact_annotations():
    scenario = build_ingestion_failure_scenario(seed=42)
    original = derive_ground_truth(scenario)

    scenario.business_impacts = []

    assert derive_ground_truth(scenario) == original
    assert original["business_impact_types"] == ["incomplete_data", "stale_data"]


def test_oracle_excludes_normal_signals_from_evidence():
    scenario = build_ingestion_failure_scenario(seed=42)
    scenario.data_quality_signals.append(
        DataQualitySignal(
            signal_id="SIGNAL-NORMAL-01",
            node_id="orders_mart",
            metric=SignalMetric.ROW_COUNT,
            observed_value=10000,
            expected_min=8000,
            expected_max=12000,
            unit="rows",
            severity=Severity.INFO,
            observed_at=scenario.created_at,
        )
    )

    truth = derive_ground_truth(scenario)

    assert "SIGNAL-NORMAL-01" not in truth["evidence_signal_ids"]
    assert truth["evidence_signal_ids"] == [
        "SIGNAL-000042-01",
        "SIGNAL-000042-02",
    ]


def test_oracle_excludes_abnormal_signals_outside_affected_graph():
    scenario = build_ingestion_failure_scenario(seed=42)
    scenario.nodes.append(
        PipelineNode(
            node_id="unrelated_source",
            name="Unrelated Source",
            node_type=NodeType.SOURCE,
            system="CRM",
            criticality=Severity.MEDIUM,
        )
    )
    scenario.data_quality_signals.append(
        DataQualitySignal(
            signal_id="SIGNAL-UNRELATED-01",
            node_id="unrelated_source",
            metric=SignalMetric.ROW_COUNT,
            observed_value=0,
            expected_min=1,
            unit="rows",
            severity=Severity.HIGH,
            observed_at=scenario.created_at,
        )
    )

    truth = derive_ground_truth(scenario)

    assert "SIGNAL-UNRELATED-01" not in truth["evidence_signal_ids"]


def test_negative_seed_is_rejected():
    with pytest.raises(ValueError, match="non-negative"):
        build_ingestion_failure_scenario(seed=-1)


def test_generated_timestamps_are_timezone_aware():
    scenario = build_ingestion_failure_scenario(seed=42)

    assert scenario.created_at.tzinfo is not None
    assert scenario.fault.injected_at.tzinfo is not None
    assert all(event.started_at.tzinfo is not None for event in scenario.execution_events)
