"""Incident-twin generation and independent mutation validation."""

from pipeforge.twins.factory import (
    TwinCase,
    build_cause_changing_twin,
    build_distractor_twin,
    build_evidence_removal_twin,
    build_twin_suite,
)
from pipeforge.twins.package import build_twin_suite_package
from pipeforge.twins.validation import (
    TwinValidationReport,
    validate_twin_case,
    validate_twin_suite,
)

__all__ = [
    "TwinCase",
    "TwinValidationReport",
    "build_cause_changing_twin",
    "build_distractor_twin",
    "build_evidence_removal_twin",
    "build_twin_suite",
    "build_twin_suite_package",
    "validate_twin_case",
    "validate_twin_suite",
]
