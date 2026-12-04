"""Independent contract checks for PipeForge incident twins."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from pipeforge.models import PipelineScenario
from pipeforge.twins.factory import TwinCase, _abnormal, _status_map


@dataclass(frozen=True)
class TwinCheck:
    name: str
    passed: bool
    detail: str


@dataclass
class TwinValidationReport:
    twin_id: str
    checks: list[TwinCheck]

    @property
    def passed(self) -> bool:
        return bool(self.checks) and all(check.passed for check in self.checks)

    def to_dict(self) -> dict:
        return {
            "twin_id": self.twin_id,
            "passed": self.passed,
            "total_checks": len(self.checks),
            "passed_checks": sum(check.passed for check in self.checks),
            "checks": [asdict(check) for check in self.checks],
        }


def _visible_fault_signature(scenario: PipelineScenario) -> tuple[str, ...]:
    """Facts represented in the renderer's data-health rows, not hidden labels."""
    root_id = scenario.fault.target_node_id
    return tuple(sorted(
        signal.metric.value
        for signal in scenario.data_quality_signals
        if signal.node_id == root_id and _abnormal(signal)
    ))


def validate_twin_case(case: TwinCase) -> TwinValidationReport:
    """Check that the controlled mutation produces its declared behaviour."""
    base = case.baseline_scenario
    variant = case.variant_scenario
    checks: list[TwinCheck] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append(TwinCheck(name, passed, detail))

    add(
        "same_pipeline_context",
        base.topology == variant.topology
        and [n.node_id for n in base.nodes] == [n.node_id for n in variant.nodes]
        and [(e.source_node_id, e.target_node_id) for e in base.edges]
        == [(e.source_node_id, e.target_node_id) for e in variant.edges],
        "Topology, node identities and dependency edges are preserved.",
    )

    if case.kind == "cause_change":
        add(
            "same_execution_surface",
            base.fault.target_node_id == variant.fault.target_node_id
            and _status_map(base) == _status_map(variant),
            "Root node and final execution statuses are held constant.",
        )
        add(
            "diagnostic_evidence_changes",
            _visible_fault_signature(base) != _visible_fault_signature(variant)
            and bool(_visible_fault_signature(base))
            and bool(_visible_fault_signature(variant)),
            "Abnormal data-health metric changes between the two boards.",
        )
        add(
            "declared_response",
            case.expected_behavior == "diagnosis_must_change",
            "The expected answer changes because the visible fault signature changes.",
        )
    elif case.kind == "evidence_removal":
        add(
            "execution_symptoms_preserved",
            base.fault.target_node_id == variant.fault.target_node_id
            and _status_map(base) == _status_map(variant),
            "Failure location and execution symptoms remain unchanged.",
        )
        add(
            "decisive_evidence_removed",
            bool(_visible_fault_signature(base))
            and not _visible_fault_signature(variant)
            and not variant.business_impacts,
            "Root-cause diagnostic signals and impact annotations are absent.",
        )
        add(
            "declared_response",
            case.expected_behavior == "abstain_insufficient_evidence",
            "The correct response is abstention, not a guessed mechanism.",
        )
    elif case.kind == "distractor":
        base_signature = _visible_fault_signature(base)
        variant_signature = _visible_fault_signature(variant)
        added = [
            signal for signal in variant.data_quality_signals
            if signal.signal_id not in {item.signal_id for item in base.data_quality_signals}
        ]
        add(
            "root_cause_evidence_preserved",
            base_signature == variant_signature and bool(base_signature),
            "The abnormal root-cause signature is unchanged.",
        )
        add(
            "distractor_is_irrelevant",
            bool(added)
            and all(not _abnormal(signal) for signal in added)
            and all(signal.node_id != variant.fault.target_node_id for signal in added),
            "Added signal is normal and lies outside the affected root-cause node.",
        )
        add(
            "declared_response",
            case.expected_behavior == "diagnosis_must_remain_stable",
            "The correct diagnosis remains invariant under irrelevant evidence.",
        )
    else:
        add("known_twin_kind", False, f"Unsupported twin kind: {case.kind}")

    return TwinValidationReport(twin_id=case.twin_id, checks=checks)


def validate_twin_suite(cases: list[TwinCase]) -> dict:
    """Validate every case and report suite-level completeness."""
    reports = [validate_twin_case(case) for case in cases]
    required = {"cause_change", "evidence_removal", "distractor"}
    observed = {case.kind for case in cases}
    return {
        "passed": observed == required and all(report.passed for report in reports),
        "required_kinds": sorted(required),
        "observed_kinds": sorted(observed),
        "case_reports": [report.to_dict() for report in reports],
    }
