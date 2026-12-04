"""Tests for visual answerability contracts and controlled incident twins."""

import pytest

from pipeforge.generator.factory import build_scenario
from pipeforge.models import FaultType, TopologyType
from pipeforge.questions import build_questions
from pipeforge.tasks import build_task_package
from pipeforge.twins import (
    build_cause_changing_twin,
    build_distractor_twin,
    build_evidence_removal_twin,
    build_twin_suite,
    build_twin_suite_package,
    validate_twin_case,
    validate_twin_suite,
)
from pipeforge.validation import validate_scenario, validate_visual_answerability


@pytest.mark.parametrize("topology", list(TopologyType))
def test_cause_changing_twin_changes_visible_mechanism_not_execution_surface(topology):
    case = build_cause_changing_twin(seed=6401, topology=topology)
    report = validate_twin_case(case)

    assert report.passed, report.to_dict()
    assert case.baseline_scenario.fault.target_node_id == (
        case.variant_scenario.fault.target_node_id
    )
    assert {
        event.node_id: event.status for event in case.baseline_scenario.execution_events
    } == {
        event.node_id: event.status for event in case.variant_scenario.execution_events
    }


@pytest.mark.parametrize("topology", list(TopologyType))
def test_evidence_removal_twin_requires_abstention(topology):
    case = build_evidence_removal_twin(seed=6402, topology=topology)
    report = validate_twin_case(case)

    assert report.passed, report.to_dict()
    assert case.variant_scenario.data_quality_signals == []
    assert case.variant_scenario.business_impacts == []
    assert validate_scenario(case.variant_scenario).passed


@pytest.mark.parametrize("topology", list(TopologyType))
def test_distractor_twin_preserves_diagnosis(topology):
    case = build_distractor_twin(seed=6403, topology=topology)
    report = validate_twin_case(case)

    assert report.passed, report.to_dict()
    assert len(case.variant_scenario.data_quality_signals) == (
        len(case.baseline_scenario.data_quality_signals) + 1
    )
    assert validate_scenario(case.variant_scenario).passed


def test_twin_suite_requires_all_three_mutation_classes():
    cases = build_twin_suite(seed=6404)
    report = validate_twin_suite(cases)

    assert report["passed"] is True
    assert report["observed_kinds"] == [
        "cause_change", "distractor", "evidence_removal"
    ]


def test_visual_answerability_contract_detects_missing_fault_evidence():
    scenario = build_scenario(seed=6405, fault_type=FaultType.SCHEMA_DRIFT)
    questions = build_questions(scenario)
    scenario.data_quality_signals = []
    scenario.business_impacts = []

    report = validate_visual_answerability(scenario, questions)

    assert report["passed"] is False
    failed = {check["name"] for check in report["checks"] if not check["passed"]}
    assert "failure_mechanism_visually_supported" in failed
    assert "consumer_impacts_visible" in failed


def test_task_package_includes_visual_answerability_audit(tmp_path):
    scenario = build_scenario(seed=6406, fault_type=FaultType.TRANSFORMATION_FAILURE)
    result = build_task_package(scenario, tmp_path / "quality-task")

    assert result["validation"]["passed"] is True
    assert result["validation"]["visual_answerability"]["passed"] is True
    assert "OCR" in result["validation"]["visual_answerability"]["verification_boundary"]


def test_twin_suite_package_writes_six_boards_and_contract(tmp_path):
    report = build_twin_suite_package(
        tmp_path / "twin-suite",
        seed=6407,
        topology=TopologyType.LINEAR,
    )
    output = tmp_path / "twin-suite"

    assert report["suite_validation"]["passed"] is True
    assert (output / "twin_suite.json").is_file()
    assert len(list(output.glob("*/baseline.png"))) == 3
    assert len(list(output.glob("*/variant.png"))) == 3
    assert len(list(output.glob("*/twin_contract.json"))) == 3
