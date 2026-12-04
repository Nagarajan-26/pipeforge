"""Tests for evaluation adapters, matrix runner, reporting, and geometry audit."""

from __future__ import annotations

from pipeforge.evaluation import (
    CausalEvidenceAdapter,
    GeminiVisionAdapter,
    OpenAIVisionAdapter,
    SurfaceSymptomAdapter,
    build_visible_board_payload,
    evaluate_benchmark_matrix,
)
from pipeforge.generator.factory import build_scenario
from pipeforge.models import FaultType, TopologyType
from pipeforge.reporting import (
    build_benchmark_report,
    render_markdown_report,
    save_benchmark_report,
)
from pipeforge.validation import run_validator_mutation_proof
from pipeforge.validation.visual_quality import audit_renderer_geometry


def test_visible_board_payload_does_not_leak_fault_type_or_oracle():
    scenario = build_scenario(seed=4201, fault_type=FaultType.SCHEMA_DRIFT)
    payload = build_visible_board_payload(scenario)

    assert "fault" not in payload
    assert "fault_type" not in payload
    assert "root_cause_node_id" not in payload
    assert len(payload["nodes"]) == len(scenario.nodes)
    assert len(payload["execution_timeline"]) == len(scenario.execution_events)


def test_causal_adapter_beats_surface_adapter_on_matrix_and_twins(tmp_path):
    shared_dir = tmp_path / "shared_eval"
    causal_res = evaluate_benchmark_matrix(
        CausalEvidenceAdapter(),
        seed=4201,
        work_dir=shared_dir,
        board_dpi=100,
    )
    surface_res = evaluate_benchmark_matrix(
        SurfaceSymptomAdapter(),
        seed=4201,
        work_dir=shared_dir,
        reuse_existing_boards=True,
    )

    causal_rep = build_benchmark_report(causal_res)
    surface_rep = build_benchmark_report(surface_res)

    assert causal_rep["summary"]["base_accuracy"] == 1.0
    assert causal_rep["summary"]["schema_validity_rate"] == 1.0
    assert causal_rep["summary"]["twin_robustness_rate"] == 1.0
    assert causal_rep["by_twin_kind"]["evidence_removal"]["pass_rate"] == 1.0
    assert causal_rep["by_twin_kind"]["cause_change"]["pass_rate"] == 1.0

    # Naive surface baseline fails on twin robustness (never abstains / misses cause change)
    assert (
        surface_rep["summary"]["twin_robustness_rate"]
        < causal_rep["summary"]["twin_robustness_rate"]
    )
    assert surface_rep["by_twin_kind"]["evidence_removal"]["pass_rate"] == 0.0

    saved = save_benchmark_report(causal_rep, tmp_path / "reports")
    assert saved["json"].is_file()
    assert saved["markdown"].is_file()
    md = render_markdown_report(causal_rep)
    assert "Causal Evidence Baseline" in md
    assert "100.0%" in md


def test_renderer_geometry_audit_passes_matrix_and_catches_collisions():
    for fault in FaultType:
        for topology in TopologyType:
            scenario = build_scenario(seed=4201, fault_type=fault, topology=topology)
            audit = audit_renderer_geometry(scenario)
            assert audit["passed"] is True, audit["details"]

    # Mutation check: force two nodes onto the exact same coordinates
    sample = build_scenario(seed=4201, fault_type=FaultType.INGESTION_FAILURE)
    colliding = {node.node_id: (0.5, 0.5) for node in sample.nodes}
    mutated = audit_renderer_geometry(sample, positions=colliding)
    assert mutated["passed"] is False
    assert mutated["overlaps"]


def test_validator_mutation_proof_detects_all_six_defects():
    proof = run_validator_mutation_proof(seed=4201)
    assert proof["passed"] is True
    assert proof["caught_count"] == 6
    assert proof["total_mutations"] == 6


def test_live_vlm_adapters_report_unconfigured_without_keys(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert OpenAIVisionAdapter(api_key="").is_configured() is False
    assert GeminiVisionAdapter(api_key="").is_configured() is False
