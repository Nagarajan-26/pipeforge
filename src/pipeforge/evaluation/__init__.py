"""Multimodal evaluation engine for PipeForge benchmark tasks."""

from pipeforge.evaluation.adapters import (
    CausalEvidenceAdapter,
    GeminiVisionAdapter,
    ModelAdapter,
    OpenAIVisionAdapter,
    SurfaceSymptomAdapter,
    available_adapters,
    build_visible_board_payload,
)
from pipeforge.evaluation.runner import (
    MatrixEvaluationResult,
    QuestionScore,
    TaskEvaluationResult,
    TwinEvaluationResult,
    build_question_schema,
    evaluate_benchmark_matrix,
    evaluate_scenario_with_adapter,
    expected_answer_for_question,
    matrix_result_to_dict,
)

__all__ = [
    "CausalEvidenceAdapter",
    "GeminiVisionAdapter",
    "MatrixEvaluationResult",
    "ModelAdapter",
    "OpenAIVisionAdapter",
    "QuestionScore",
    "SurfaceSymptomAdapter",
    "TaskEvaluationResult",
    "TwinEvaluationResult",
    "available_adapters",
    "build_question_schema",
    "build_visible_board_payload",
    "evaluate_benchmark_matrix",
    "evaluate_scenario_with_adapter",
    "expected_answer_for_question",
    "matrix_result_to_dict",
]
