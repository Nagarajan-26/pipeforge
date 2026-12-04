"""Integration tests for deterministic visual task generation."""

import hashlib
import json

import pytest
from PIL import Image

from pipeforge.generator.factory import build_scenario
from pipeforge.models import FaultType, TopologyType
from pipeforge.tasks import build_task_package


@pytest.mark.parametrize("fault_type", list(FaultType))
@pytest.mark.parametrize("topology", list(TopologyType))
def test_all_scenario_combinations_build_complete_task_packages(
    tmp_path, fault_type, topology
):
    scenario = build_scenario(seed=73, fault_type=fault_type, topology=topology)
    result = build_task_package(scenario, tmp_path / f"{topology.value}-{fault_type.value}")

    output = tmp_path / f"{topology.value}-{fault_type.value}"
    expected = {
        "scenario.json", "incident_board.png", "questions.json",
        "ground_truth.json", "evidence_map.json", "validation.json", "metadata.json",
    }
    assert expected == {path.name for path in output.iterdir()}
    assert result["validation"]["passed"] is True

    with Image.open(output / "incident_board.png") as image:
        assert image.format == "PNG"
        assert image.width >= 1200
        assert image.height >= 900

    questions = json.loads((output / "questions.json").read_text(encoding="utf-8"))["questions"]
    truth = json.loads((output / "ground_truth.json").read_text(encoding="utf-8"))
    assert len(questions) == 5
    assert truth["root_cause_node_id"] == scenario.fault.target_node_id
    assert questions[0]["evidence_panel"] == "execution_timeline"
    assert questions[1]["question_id"] == "Q_FAILURE_MECHANISM"
    assert questions[1]["evidence_panel"] == "data_health"
    assert all(question["evidence_panel"] for question in questions)
    assert result["validation"]["visual_answerability"]["passed"] is True


def test_same_scenario_renders_identical_png_bytes(tmp_path):
    scenario = build_scenario(seed=101, fault_type=FaultType.SCHEMA_DRIFT)
    first = build_task_package(scenario, tmp_path / "first")
    second = build_task_package(scenario, tmp_path / "second")

    first_image = tmp_path / "first" / "incident_board.png"
    first_hash = hashlib.sha256(first_image.read_bytes()).hexdigest()
    second_image = tmp_path / "second" / "incident_board.png"
    second_hash = hashlib.sha256(second_image.read_bytes()).hexdigest()
    assert first_hash == second_hash
    assert first["validation"]["passed"] and second["validation"]["passed"]


def test_task_package_refuses_invalid_scenario(tmp_path):
    scenario = build_scenario(seed=11)
    scenario.execution_events[0].node_id = "missing-node"
    with pytest.raises(ValueError, match="Scenario failed validation"):
        build_task_package(scenario, tmp_path / "invalid")
