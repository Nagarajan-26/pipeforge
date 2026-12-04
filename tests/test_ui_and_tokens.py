"""Tests for centralized design tokens, topology layouts, and Streamlit workbench."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from pipeforge.design_tokens import BRAND, SEVERITY_TOKENS, STATUS_TOKENS
from pipeforge.generator.factory import build_scenario
from pipeforge.models import EventStatus, FaultType, Severity, TopologyType
from pipeforge.renderer.incident_board import _topology_positions

APP_PATH = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"


def test_design_tokens_cover_all_statuses_and_severities():
    assert BRAND["navy"] == "#101D32"
    assert BRAND["dark_panel"] == "#192B43"
    assert BRAND["teal"] == "#19A7A1"
    assert BRAND["light_canvas"] == "#E9EFF6"
    assert set(STATUS_TOKENS) == set(EventStatus)
    assert set(SEVERITY_TOKENS) == set(Severity)


def test_renderer_layouts_separate_nodes_for_all_topologies():
    for topology in TopologyType:
        scenario = build_scenario(seed=4201, fault_type=FaultType.SCHEMA_DRIFT, topology=topology)
        positions = _topology_positions(scenario)
        assert set(positions) == {node.node_id for node in scenario.nodes}
        coords = list(positions.values())
        assert len(coords) == len(set(coords))


def test_streamlit_workbench_views_and_model_evaluator_separation():
    at = AppTest.from_file(APP_PATH, default_timeout=90)
    at.run()
    assert not at.exception

    # Switch across all 8 workspace views cleanly and check hover markers + dynamic logo
    assert any("ps-tip" in h.body for h in at.html)
    assert any("data:image/svg+xml;base64," in h.body for h in at.html)
    for nav_key in [
        "nav_model_task",
        "nav_evaluator",
        "nav_twins",
        "nav_benchmark",
        "nav_trace",
        "nav_ask",
        "nav_export",
        "nav_workbench",
    ]:
        at.button(key=nav_key).click().run()
        assert not at.exception

    # Verify Ask PipeSight conversational Q&A renders plain-English scenario explanations
    at.button(key="nav_ask").click().run()
    assert not at.exception
    faq_btn = next(b for b in at.button if b.key and b.key.startswith("ask_faq_0_"))
    faq_btn.click().run()
    assert not at.exception
    assert len(at.chat_message) >= 3

    # Verify Sidebar cache options: Warm Presets & Board Render Mode toggle
    at.sidebar.button(key="warm_presets_btn").click().run()
    assert not at.exception
    at.sidebar.radio(key="board_dpi").set_value(220).run()
    assert not at.exception

    # Run Benchmark Runner matrix evaluation
    at.button(key="nav_benchmark").click().run()
    at.button(key="run_baseline_matrix_btn").click().run()
    assert not at.exception
    assert len(at.dataframe) >= 1

    # Verify Model-Facing Task isolates ground truth & validates/records submission
    at.button(key="nav_model_task").click().run()
    assert not any("Reference Ground Truth" in h.body for h in at.html)
    submit_btn = next(b for b in at.button if "Validate Schema" in b.label)
    submit_btn.click().run()
    assert not at.exception
    assert len(at.success) >= 1

    # Verify Evaluator Workspace reflects the submitted response & runs mutation proof
    at.button(key="nav_evaluator").click().run()
    assert not at.exception
    assert any(m.label == "Questions Tested" and m.value == "1 / 5" for m in at.metric)
    at.button(key="run_mut_proof_btn").click().run()
    assert not at.exception
    assert any("Detected 6 / 6" in s.value for s in at.success)

    # Switch across all 3 topologies in Incident Workbench
    at.button(key="nav_workbench").click().run()
    for topo in TopologyType:
        at.selectbox(key="scenario_topology").set_value(topo).run()
        assert not at.exception
