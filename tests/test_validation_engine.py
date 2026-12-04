from datetime import timedelta

from pipeforge.generator.factory import build_ingestion_failure_scenario
from pipeforge.models import EventStatus
from pipeforge.validation import validate_scenario


def test_generated_scenario_passes_all_validation_layers():
    scenario = build_ingestion_failure_scenario(seed=42)

    report = validate_scenario(scenario)

    assert report.passed
    assert report.total_checks == 5
    assert report.passed_checks == 5
    assert report.issues == []


def test_validation_report_has_machine_readable_summary():
    report = validate_scenario(build_ingestion_failure_scenario(seed=42))

    payload = report.to_dict()

    assert payload["passed"] is True
    assert payload["total_checks"] == 5
    assert all("name" in check and "passed" in check for check in payload["checks"])


def test_detects_missing_execution_event():
    scenario = build_ingestion_failure_scenario(seed=42)
    scenario.execution_events = scenario.execution_events[:-1]

    report = validate_scenario(scenario)

    assert not report.passed
    assert any("expected exactly one" in issue for issue in report.issues)


def test_detects_duplicate_execution_events_for_a_node():
    scenario = build_ingestion_failure_scenario(seed=42)
    scenario.execution_events.append(scenario.execution_events[0].model_copy())

    report = validate_scenario(scenario)

    assert not report.passed
    assert any(
        "not unique" in issue or "has 2 execution events" in issue
        for issue in report.issues
    )


def test_detects_incorrect_execution_status():
    scenario = build_ingestion_failure_scenario(seed=42)
    events = list(scenario.execution_events)
    index = next(i for i, event in enumerate(events) if event.node_id == "orders_mart")
    events[index] = events[index].model_copy(update={"status": EventStatus.SUCCESS})
    scenario.execution_events = events

    report = validate_scenario(scenario)

    assert not report.passed
    assert any("orders_mart status" in issue for issue in report.issues)


def test_detects_execution_order_violation():
    scenario = build_ingestion_failure_scenario(seed=42)
    events = list(scenario.execution_events)
    index = next(i for i, event in enumerate(events) if event.node_id == "transform_orders")
    events[index] = events[index].model_copy(
        update={"started_at": scenario.fault.injected_at - timedelta(minutes=1)}
    )
    scenario.execution_events = events

    report = validate_scenario(scenario)

    assert not report.passed
    assert any("starts before upstream" in issue for issue in report.issues)


def test_detects_business_impact_on_unaffected_consumer():
    scenario = build_ingestion_failure_scenario(seed=42)
    scenario.nodes.append(
        scenario.nodes[-1].model_copy(
            update={"node_id": "other_consumer", "name": "Other Consumer"}
        )
    )
    scenario.business_impacts[0] = scenario.business_impacts[0].model_copy(
        update={"consumer_node_id": "other_consumer"}
    )

    report = validate_scenario(scenario)

    assert not report.passed
    assert any("outside the fault's affected graph" in issue for issue in report.issues)


def test_detects_oracle_output_corruption(monkeypatch):
    scenario = build_ingestion_failure_scenario(seed=42)

    def corrupted_oracle(_scenario):
        return {
            "scenario_id": _scenario.scenario_id,
            "fault_type": _scenario.fault.fault_type.value,
            "root_cause_node_id": "wrong_root",
            "affected_node_ids": [],
            "impacted_consumers": [],
            "business_impact_types": [],
            "evidence_signal_ids": [],
        }

    monkeypatch.setattr(
        "pipeforge.oracle.ground_truth.derive_ground_truth",
        corrupted_oracle,
    )

    report = validate_scenario(scenario)

    assert not report.passed
    assert any("oracle root cause" in issue for issue in report.issues)
    assert any("oracle affected_node_ids" in issue for issue in report.issues)


def test_detects_non_finite_signal_value():
    scenario = build_ingestion_failure_scenario(seed=42)
    signals = list(scenario.data_quality_signals)
    signals[0] = signals[0].model_copy(update={"observed_value": float("nan")})
    scenario.data_quality_signals = signals

    report = validate_scenario(scenario)

    assert not report.passed
    assert any("non-finite value" in issue for issue in report.issues)
