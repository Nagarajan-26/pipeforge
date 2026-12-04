"""Scenario and visual-evidence validation interfaces."""

from pipeforge.validation.engine import ValidationCheck, ValidationReport, validate_scenario
from pipeforge.validation.mutation_audit import MutationProofCase, run_validator_mutation_proof
from pipeforge.validation.visual_quality import (
    audit_renderer_geometry,
    build_visual_evidence_manifest,
    validate_visual_answerability,
)

__all__ = [
    "MutationProofCase",
    "ValidationCheck",
    "ValidationReport",
    "audit_renderer_geometry",
    "build_visual_evidence_manifest",
    "run_validator_mutation_proof",
    "validate_scenario",
    "validate_visual_answerability",
]
