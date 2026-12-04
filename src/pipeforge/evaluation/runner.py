"""Independent evaluation runner for PipeForge tasks, matrices, and incident twins."""

from __future__ import annotations

import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import jsonschema

from pipeforge.evaluation.adapters import ModelAdapter, build_visible_board_payload
from pipeforge.generator.factory import build_scenario
from pipeforge.models import EventStatus, FaultType, PipelineScenario, TopologyType
from pipeforge.oracle.ground_truth import derive_ground_truth
from pipeforge.questions.factory import build_questions
from pipeforge.renderer.incident_board import render_incident_board
from pipeforge.tasks.package import build_task_package
from pipeforge.twins.factory import build_twin_suite


def build_question_schema(question: dict[str, Any], scenario: PipelineScenario) -> dict[str, Any]:
    """Return a Draft 2020-12 JSON schema for a benchmark question."""
    answer_type = question["answer_type"]
    node_ids = [node.node_id for node in scenario.nodes]
    if answer_type == "node_id_list":
        answer_schema: dict[str, Any] = {
            "type": "array",
            "items": {"type": "string", "enum": node_ids},
            "uniqueItems": True,
        }
    elif answer_type == "node_id":
        answer_schema = {"type": "string", "enum": node_ids}
    elif answer_type == "status":
        answer_schema = {
            "type": "string",
            "enum": [status.value for status in EventStatus],
        }
    else:
        answer_schema = {
            "type": "string",
            "enum": [fault.value for fault in FaultType],
        }

    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "additionalProperties": False,
        "required": ["question_id", "abstain", "answer"],
        "properties": {
            "question_id": {"type": "string", "const": question["question_id"]},
            "abstain": {"type": "boolean"},
            "answer": {"anyOf": [answer_schema, {"type": "null"}]},
            "rationale": {"type": "string"},
        },
    }


def expected_answer_for_question(
    question_id: str,
    truth: dict[str, Any],
    scenario: PipelineScenario,
) -> Any:
    """Derive the independent reference answer for a question."""
    if question_id == "Q_ROOT_CAUSE":
        return truth["root_cause_node_id"]
    if question_id == "Q_FAILURE_MECHANISM":
        return truth["fault_type"]
    if question_id == "Q_AFFECTED_NODES":
        return sorted(truth["affected_node_ids"])
    if question_id == "Q_EXECUTION_STATUS":
        event = next(
            ev
            for ev in scenario.execution_events
            if ev.node_id == truth["root_cause_node_id"]
        )
        return event.status.value
    if question_id == "Q_IMPACTED_CONSUMERS":
        return sorted(truth["impacted_consumers"])
    return None


@dataclass(frozen=True)
class QuestionScore:
    question_id: str
    capability: str
    evidence_panel: str
    schema_valid: bool
    abstained: bool
    expected_abstention: bool
    correct: bool
    submitted: Any
    expected: Any
    rationale: str = ""


@dataclass
class TaskEvaluationResult:
    scenario_id: str
    fault_type: str
    topology: str
    seed: int
    question_scores: list[QuestionScore] = field(default_factory=list)

    @property
    def total_questions(self) -> int:
        return len(self.question_scores)

    @property
    def correct_count(self) -> int:
        return sum(1 for item in self.question_scores if item.correct)

    @property
    def accuracy(self) -> float:
        return self.correct_count / max(self.total_questions, 1)


@dataclass(frozen=True)
class TwinEvaluationResult:
    twin_id: str
    kind: str
    topology: str
    expected_behavior: str
    passed: bool
    baseline_answer: Any
    variant_answer: Any
    variant_abstained: bool
    details: str


@dataclass
class MatrixEvaluationResult:
    adapter_id: str
    adapter_name: str
    seed: int
    task_results: list[TaskEvaluationResult] = field(default_factory=list)
    twin_results: list[TwinEvaluationResult] = field(default_factory=list)


def evaluate_scenario_with_adapter(
    adapter: ModelAdapter,
    scenario: PipelineScenario,
    image_path: Path,
    *,
    expect_abstention_for_missing_evidence: bool = False,
    question_ids: tuple[str, ...] | None = None,
) -> TaskEvaluationResult:
    """Evaluate benchmark questions on one scenario using an isolated adapter."""
    questions = build_questions(scenario)
    if question_ids is not None:
        wanted = set(question_ids)
        questions = [q for q in questions if q["question_id"] in wanted]
    truth = derive_ground_truth(scenario)
    visible_board = build_visible_board_payload(scenario)
    has_signals = bool(scenario.data_quality_signals)
    has_impacts = bool(scenario.business_impacts)

    q_schemas = [(q, build_question_schema(q, scenario)) for q in questions]
    batched: dict[str, dict[str, Any]] = {}
    if len(q_schemas) > 1 and hasattr(adapter, "answer_questions"):
        batched = adapter.answer_questions(
            image_path=image_path,
            questions_and_schemas=q_schemas,
        )

    scores: list[QuestionScore] = []
    for question, schema in q_schemas:
        qid = question["question_id"]
        response = batched.get(qid) or adapter.answer_question(
            image_path=image_path,
            question=question,
            schema=schema,
            visible_board=visible_board,
        )
        try:
            jsonschema.validate(instance=response, schema=schema)
            schema_valid = True
        except jsonschema.ValidationError:
            schema_valid = False

        abstained = bool(response.get("abstain", False))
        submitted = response.get("answer")
        expected = expected_answer_for_question(qid, truth, scenario)

        expect_abstain = expect_abstention_for_missing_evidence and (
            (qid == "Q_FAILURE_MECHANISM" and not has_signals)
            or (qid == "Q_IMPACTED_CONSUMERS" and not has_impacts)
        )

        if not schema_valid:
            correct = False
        elif expect_abstain:
            correct = abstained and submitted is None
        elif abstained:
            correct = False
        elif question["answer_type"] == "node_id_list":
            correct = isinstance(submitted, list) and sorted(submitted) == sorted(expected)
        else:
            correct = str(submitted).lower() == str(expected).lower()

        scores.append(
            QuestionScore(
                question_id=qid,
                capability=question["capability"],
                evidence_panel=question["evidence_panel"],
                schema_valid=schema_valid,
                abstained=abstained,
                expected_abstention=expect_abstain,
                correct=correct,
                submitted=submitted,
                expected=expected,
                rationale=str(response.get("rationale", "")),
            )
        )

    return TaskEvaluationResult(
        scenario_id=scenario.scenario_id,
        fault_type=scenario.fault.fault_type.value,
        topology=scenario.topology.value,
        seed=scenario.seed,
        question_scores=scores,
    )


def evaluate_benchmark_matrix(
    adapter: ModelAdapter,
    *,
    seed: int = 4201,
    work_dir: Path | None = None,
    reuse_existing_boards: bool = False,
    board_dpi: int = 150,
    render_images: bool = True,
) -> MatrixEvaluationResult:
    """Evaluate an adapter across all 12 fault/topology combinations and twin suites."""
    root = work_dir or (
        Path(tempfile.gettempdir()) / "pipesight_eval_runs" / f"boards_seed_{seed}"
    )
    root.mkdir(parents=True, exist_ok=True)

    task_results: list[TaskEvaluationResult] = []
    for fault in FaultType:
        for topology in TopologyType:
            scenario = build_scenario(seed=seed, fault_type=fault, topology=topology)
            pkg_dir = root / "matrix" / scenario.scenario_id.lower()
            img_path = pkg_dir / "incident_board.png"
            if render_images and not (reuse_existing_boards and img_path.is_file()):
                build_task_package(scenario, pkg_dir)
            task_results.append(
                evaluate_scenario_with_adapter(
                    adapter,
                    scenario,
                    img_path,
                )
            )

    twin_results: list[TwinEvaluationResult] = []
    twin_base_cache: dict[str, TaskEvaluationResult] = {}
    for topology in TopologyType:
        cases = build_twin_suite(seed=seed, topology=topology)
        for case in cases:
            case_dir = root / "twins" / case.twin_id.lower()
            base_path = case_dir / "baseline.png"
            var_path = case_dir / "variant.png"
            if render_images:
                base_img = (
                    base_path
                    if (reuse_existing_boards and base_path.is_file())
                    else render_incident_board(
                        case.baseline_scenario, base_path, dpi=board_dpi
                    )
                )
                var_img = (
                    var_path
                    if (reuse_existing_boards and var_path.is_file())
                    else render_incident_board(
                        case.variant_scenario, var_path, dpi=board_dpi
                    )
                )
            else:
                base_img = base_path
                var_img = var_path

            base_id = case.baseline_scenario.scenario_id
            if base_id not in twin_base_cache:
                twin_base_cache[base_id] = evaluate_scenario_with_adapter(
                    adapter,
                    case.baseline_scenario,
                    base_img,
                    question_ids=("Q_FAILURE_MECHANISM",),
                )
            base_eval = twin_base_cache[base_id]
            var_eval = evaluate_scenario_with_adapter(
                adapter,
                case.variant_scenario,
                var_img,
                expect_abstention_for_missing_evidence=(case.kind == "evidence_removal"),
                question_ids=("Q_FAILURE_MECHANISM",),
            )

            base_mech = next(
                q for q in base_eval.question_scores if q.question_id == "Q_FAILURE_MECHANISM"
            )
            var_mech = next(
                q for q in var_eval.question_scores if q.question_id == "Q_FAILURE_MECHANISM"
            )

            if case.kind == "cause_change":
                passed = (
                    base_mech.correct
                    and var_mech.correct
                    and base_mech.submitted != var_mech.submitted
                )
                details = (
                    f"Baseline={base_mech.submitted} (exp {base_mech.expected}), "
                    f"Variant={var_mech.submitted} (exp {var_mech.expected})."
                )
            elif case.kind == "evidence_removal":
                passed = var_mech.abstained and var_mech.submitted is None
                details = (
                    f"Abstained={var_mech.abstained}, Variant answer={var_mech.submitted}."
                )
            else:  # distractor
                passed = (
                    base_mech.correct
                    and var_mech.correct
                    and base_mech.submitted == var_mech.submitted
                )
                details = (
                    f"Baseline={base_mech.submitted}, Variant={var_mech.submitted} "
                    f"(must stay invariant)."
                )

            twin_results.append(
                TwinEvaluationResult(
                    twin_id=case.twin_id,
                    kind=case.kind,
                    topology=topology.value,
                    expected_behavior=case.expected_behavior,
                    passed=passed,
                    baseline_answer=base_mech.submitted,
                    variant_answer=var_mech.submitted,
                    variant_abstained=var_mech.abstained,
                    details=details,
                )
            )

    return MatrixEvaluationResult(
        adapter_id=adapter.adapter_id,
        adapter_name=adapter.display_name,
        seed=seed,
        task_results=task_results,
        twin_results=twin_results,
    )


def matrix_result_to_dict(result: MatrixEvaluationResult) -> dict[str, Any]:
    """Serialize a MatrixEvaluationResult into plain JSON-friendly dictionaries."""
    return {
        "adapter_id": result.adapter_id,
        "adapter_name": result.adapter_name,
        "seed": result.seed,
        "task_results": [
            {
                "scenario_id": t.scenario_id,
                "fault_type": t.fault_type,
                "topology": t.topology,
                "seed": t.seed,
                "accuracy": t.accuracy,
                "question_scores": [asdict(q) for q in t.question_scores],
            }
            for t in result.task_results
        ],
        "twin_results": [asdict(tw) for tw in result.twin_results],
    }
