"""Model adapters for evaluating multimodal and structured reasoning on PipeForge tasks."""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Protocol

from pipeforge.models import EventStatus, FaultType, PipelineScenario


class ModelAdapter(Protocol):
    """Protocol for benchmark-evaluable model adapters."""

    adapter_id: str
    display_name: str
    description: str

    def answer_question(
        self,
        *,
        image_path: Path,
        question: dict[str, Any],
        schema: dict[str, Any],
        visible_board: dict[str, Any],
    ) -> dict[str, Any]:
        """Return a structured response matching `schema` without seeing oracle data."""


def build_visible_board_payload(scenario: PipelineScenario) -> dict[str, Any]:
    """Extract only facts visibly rendered on the incident board (never oracle/fault labels)."""
    return {
        "scenario_id": scenario.scenario_id,
        "nodes": [
            {
                "node_id": node.node_id,
                "name": node.name,
                "node_type": node.node_type.value,
                "system": node.system,
                "dependency_policy": node.dependency_policy.value,
            }
            for node in scenario.nodes
        ],
        "edges": [
            [edge.source_node_id, edge.target_node_id] for edge in scenario.edges
        ],
        "execution_timeline": [
            {
                "event_id": ev.event_id,
                "node_id": ev.node_id,
                "status": ev.status.value,
                "started_at": ev.started_at.isoformat(),
                "ended_at": ev.ended_at.isoformat() if ev.ended_at else None,
            }
            for ev in sorted(
                scenario.execution_events,
                key=lambda item: (item.started_at, item.event_id),
            )
        ],
        "data_health_signals": [
            {
                "signal_id": sig.signal_id,
                "node_id": sig.node_id,
                "metric": sig.metric.value,
                "observed_value": sig.observed_value,
                "expected_min": sig.expected_min,
                "expected_max": sig.expected_max,
                "unit": sig.unit,
                "severity": sig.severity.value,
            }
            for sig in scenario.data_quality_signals
        ],
        "business_impacts": [
            {
                "impact_id": imp.impact_id,
                "consumer_node_id": imp.consumer_node_id,
                "impact_type": imp.impact_type.value,
                "severity": imp.severity.value,
            }
            for imp in scenario.business_impacts
        ],
    }


def _is_signal_abnormal(sig: dict[str, Any]) -> bool:
    exp_min = sig.get("expected_min")
    exp_max = sig.get("expected_max")
    obs = sig["observed_value"]
    return (exp_min is not None and obs < exp_min) or (
        exp_max is not None and obs > exp_max
    )


class SurfaceSymptomAdapter:
    """Naive baseline that extracts surface statuses without causal or twin reasoning.

    Demonstrates why superficial visual extraction fails on cause-changing and
    evidence-removal incident twins: it guesses transformation_failure whenever a
    transform node fails and never abstains when decisive evidence is absent.
    """

    adapter_id = "surface_symptom_baseline"
    display_name = "Surface-Symptom Baseline"
    description = (
        "Reads status labels superficially without correlating abnormal signal "
        "signatures or checking evidence sufficiency (never abstains)."
    )

    def answer_question(
        self,
        *,
        image_path: Path,
        question: dict[str, Any],
        schema: dict[str, Any],
        visible_board: dict[str, Any],
    ) -> dict[str, Any]:
        del image_path, schema
        qid = question["question_id"]
        timeline = visible_board["execution_timeline"]
        nodes = {n["node_id"]: n for n in visible_board["nodes"]}
        first_bad = next(
            (ev for ev in timeline if ev["status"] in {"failed", "partial"}),
            timeline[0],
        )
        root_id = first_bad["node_id"]

        if qid == "Q_ROOT_CAUSE":
            return {
                "question_id": qid,
                "abstain": False,
                "answer": root_id,
                "rationale": "Picked earliest non-success node in timeline.",
            }
        if qid == "Q_EXECUTION_STATUS":
            return {
                "question_id": qid,
                "abstain": False,
                "answer": first_bad["status"],
                "rationale": "Extracted status directly from timeline bar.",
            }
        if qid == "Q_FAILURE_MECHANISM":
            node_type = nodes[root_id]["node_type"]
            guess = {
                "source": FaultType.INGESTION_FAILURE.value,
                "transformation": FaultType.TRANSFORMATION_FAILURE.value,
                "dataset": FaultType.DATA_QUALITY_ANOMALY.value,
            }.get(node_type, FaultType.TRANSFORMATION_FAILURE.value)
            return {
                "question_id": qid,
                "abstain": False,
                "answer": guess,
                "rationale": "Guessed mechanism solely from node type without checking signals.",
            }
        if qid == "Q_AFFECTED_NODES":
            bad_nodes = sorted(
                ev["node_id"]
                for ev in timeline
                if ev["status"] in {"failed", "partial", "blocked"}
            )
            return {
                "question_id": qid,
                "abstain": False,
                "answer": bad_nodes,
                "rationale": "Selected all non-success nodes.",
            }
        # Q_IMPACTED_CONSUMERS: guesses from consumer execution status only
        consumers = sorted(
            ev["node_id"]
            for ev in timeline
            if nodes[ev["node_id"]]["node_type"] == "consumer"
            and ev["status"] != EventStatus.SUCCESS.value
        )
        return {
            "question_id": qid,
            "abstain": False,
            "answer": consumers,
            "rationale": "Selected non-success consumers.",
        }


class CausalEvidenceAdapter:
    """Evidence-grounded baseline that correlates topology, timeline, and health signals."""

    adapter_id = "causal_evidence_baseline"
    display_name = "Causal Evidence Baseline"
    description = (
        "Correlates directed topology, timeline order, abnormal data-health metrics, "
        "and impact panels; abstains when decisive evidence is absent."
    )

    _METRIC_TO_FAULT = {
        "row_count": FaultType.INGESTION_FAILURE.value,
        "schema_version": FaultType.SCHEMA_DRIFT.value,
        "freshness_minutes": FaultType.TRANSFORMATION_FAILURE.value,
        "invalid_record_count": FaultType.DATA_QUALITY_ANOMALY.value,
    }

    def answer_question(
        self,
        *,
        image_path: Path,
        question: dict[str, Any],
        schema: dict[str, Any],
        visible_board: dict[str, Any],
    ) -> dict[str, Any]:
        del image_path, schema
        qid = question["question_id"]
        timeline = visible_board["execution_timeline"]
        signals = visible_board["data_health_signals"]
        impacts = visible_board["business_impacts"]
        edges = visible_board["edges"]
        nodes = visible_board["nodes"]

        first_bad = next(
            (ev for ev in timeline if ev["status"] in {"failed", "partial"}),
            None,
        )
        root_id = first_bad["node_id"] if first_bad else nodes[0]["node_id"]

        if qid == "Q_ROOT_CAUSE":
            return {
                "question_id": qid,
                "abstain": first_bad is None,
                "answer": root_id if first_bad else None,
                "rationale": f"Earliest failed/partial timeline node is {root_id}.",
            }
        if qid == "Q_EXECUTION_STATUS":
            return {
                "question_id": qid,
                "abstain": first_bad is None,
                "answer": first_bad["status"] if first_bad else None,
                "rationale": f"Observed final status for {root_id} in execution timeline.",
            }
        if qid == "Q_FAILURE_MECHANISM":
            root_abnormal = [
                sig
                for sig in signals
                if sig["node_id"] == root_id and _is_signal_abnormal(sig)
            ]
            if not root_abnormal:
                return {
                    "question_id": qid,
                    "abstain": True,
                    "answer": None,
                    "rationale": "Abstaining: no abnormal data-health metric on root node.",
                }
            metric = root_abnormal[0]["metric"]
            fault_val = self._METRIC_TO_FAULT.get(metric)
            return {
                "question_id": qid,
                "abstain": fault_val is None,
                "answer": fault_val,
                "rationale": f"Abnormal {metric} on {root_id} supports {fault_val}.",
            }
        if qid == "Q_AFFECTED_NODES":
            adj: dict[str, list[str]] = {n["node_id"]: [] for n in nodes}
            for src, dst in edges:
                adj[src].append(dst)
            affected = {root_id}
            stack = [root_id]
            while stack:
                cur = stack.pop()
                for nxt in adj.get(cur, []):
                    if nxt not in affected:
                        affected.add(nxt)
                        stack.append(nxt)
            ordered = [n["node_id"] for n in nodes if n["node_id"] in affected]
            return {
                "question_id": qid,
                "abstain": False,
                "answer": sorted(ordered),
                "rationale": f"Directed reachability from {root_id} covers {len(ordered)} nodes.",
            }

        # Q_IMPACTED_CONSUMERS: grounded in visible business impact panel
        if not impacts and not signals:
            return {
                "question_id": qid,
                "abstain": True,
                "answer": None,
                "rationale": "Abstaining: business impact and signal annotations removed.",
            }
        consumers = sorted({imp["consumer_node_id"] for imp in impacts})
        return {
            "question_id": qid,
            "abstain": False,
            "answer": consumers,
            "rationale": "Grounded directly in visible business-impact rows.",
        }


def _parse_vlm_json(text: str) -> dict[str, Any]:
    """Parse JSON returned by a VLM, stripping optional Markdown fences."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return json.loads(cleaned)


def _post_json_with_retry(
    req: urllib.request.Request,
    *,
    timeout: int,
    provider_label: str,
    max_attempts: int = 6,
) -> dict[str, Any]:
    """Execute a JSON HTTP POST with bounded exponential backoff on transient errors."""
    for attempt in range(max_attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            is_daily_quota = "PerDay" in detail or "RequestsPerDay" in detail
            if (
                not is_daily_quota
                and exc.code in {429, 500, 502, 503, 504}
                and attempt + 1 < max_attempts
            ):
                time.sleep(min(2**attempt * 3.0, 30.0))
                continue
            raise RuntimeError(
                f"{provider_label} HTTP {exc.code}: {detail[:260] or exc.reason}"
            ) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt + 1 < max_attempts:
                time.sleep(min(2**attempt * 2.0, 15.0))
                continue
            raise RuntimeError(f"{provider_label} request failed: {exc}") from exc
    raise RuntimeError(f"{provider_label} request exhausted {max_attempts} attempts.")


def _single_question_prompt(question: dict[str, Any], schema: dict[str, Any]) -> str:
    return (
        "You are evaluating a visual enterprise data-pipeline incident board.\n"
        "Inspect ONLY the attached image carefully. If decisive visual evidence "
        "needed to answer unambiguously is absent from the image, set abstain=true "
        "and answer=null.\n\n"
        f"Question ID: {question['question_id']}\n"
        f"Question: {question['question']}\n"
        f"Target Evidence Panel: {question['evidence_panel']}\n"
        f"Respond strictly as JSON matching this schema:\n{json.dumps(schema, indent=2)}"
    )


def _batch_questions_prompt(
    questions_and_schemas: list[tuple[dict[str, Any], dict[str, Any]]],
) -> str:
    items = [
        {
            "question_id": q["question_id"],
            "question": q["question"],
            "evidence_panel": q["evidence_panel"],
            "response_schema": schema,
        }
        for q, schema in questions_and_schemas
    ]
    return (
        "You are evaluating a visual enterprise data-pipeline incident board.\n"
        "Inspect ONLY the attached image carefully. For each question below, if decisive visual "
        "evidence needed to answer unambiguously is absent from the image, set abstain=true and "
        "answer=null for that item.\n\n"
        "Return a single JSON object shaped strictly as:\n"
        '{"responses": [<one object per question matching its response_schema>]}\n\n'
        f"Questions:\n{json.dumps(items, indent=2)}"
    )


class OpenAIVisionAdapter:
    """Optional live multimodal adapter using OpenAI Chat Completions API via env key."""

    adapter_id = "openai_vision_vlm"
    display_name = "OpenAI Vision (Live API)"
    description = "Sends incident_board.png and strict JSON schema to OpenAI Vision."

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        api_key: str | None = None,
        timeout: int = 45,
    ) -> None:
        self.model = model
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.timeout = timeout

    def is_configured(self) -> bool:
        return bool(self.api_key.strip())

    def answer_question(
        self,
        *,
        image_path: Path,
        question: dict[str, Any],
        schema: dict[str, Any],
        visible_board: dict[str, Any],
    ) -> dict[str, Any]:
        del visible_board
        return self._call_openai(image_path, _single_question_prompt(question, schema))

    def answer_questions(
        self,
        *,
        image_path: Path,
        questions_and_schemas: list[tuple[dict[str, Any], dict[str, Any]]],
    ) -> dict[str, dict[str, Any]]:
        payload = self._call_openai(image_path, _batch_questions_prompt(questions_and_schemas))
        return {
            str(item["question_id"]): item
            for item in payload.get("responses", [])
            if isinstance(item, dict) and "question_id" in item
        }

    def _call_openai(self, image_path: Path, prompt: str) -> dict[str, Any]:
        if not self.is_configured():
            raise RuntimeError("OPENAI_API_KEY is not configured in the environment.")

        b64_img = base64.b64encode(image_path.read_bytes()).decode("ascii")
        body = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64_img}"},
                        },
                    ],
                }
            ],
            "temperature": 0,
        }
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        raw = _post_json_with_retry(
            req,
            timeout=self.timeout,
            provider_label="OpenAI Vision",
        )
        content = raw["choices"][0]["message"]["content"]
        return _parse_vlm_json(content)


class GeminiVisionAdapter:
    """Optional live multimodal adapter using Google Gemini REST API via GEMINI_API_KEY."""

    adapter_id = "gemini_vision_vlm"
    display_name = "Gemini Vision (Live API)"
    description = "Sends incident_board.png and strict JSON schema to Gemini Vision."

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        timeout: int = 45,
    ) -> None:
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.timeout = timeout

    def is_configured(self) -> bool:
        return bool(self.api_key.strip())

    def answer_question(
        self,
        *,
        image_path: Path,
        question: dict[str, Any],
        schema: dict[str, Any],
        visible_board: dict[str, Any],
    ) -> dict[str, Any]:
        del visible_board
        return self._call_gemini(image_path, _single_question_prompt(question, schema))

    def answer_questions(
        self,
        *,
        image_path: Path,
        questions_and_schemas: list[tuple[dict[str, Any], dict[str, Any]]],
    ) -> dict[str, dict[str, Any]]:
        payload = self._call_gemini(image_path, _batch_questions_prompt(questions_and_schemas))
        return {
            str(item["question_id"]): item
            for item in payload.get("responses", [])
            if isinstance(item, dict) and "question_id" in item
        }

    def _call_gemini(self, image_path: Path, prompt: str) -> dict[str, Any]:
        if not self.is_configured():
            raise RuntimeError("GEMINI_API_KEY is not configured in the environment.")

        b64_img = base64.b64encode(image_path.read_bytes()).decode("ascii")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": "image/png",
                                "data": b64_img,
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        raw = _post_json_with_retry(
            req,
            timeout=self.timeout,
            provider_label="Gemini Vision",
        )
        time.sleep(0.35)
        text = raw["candidates"][0]["content"]["parts"][0]["text"]
        return _parse_vlm_json(text)


def available_adapters() -> list[ModelAdapter]:
    """Return all locally runnable adapters (plus configured live VLM adapters)."""
    adapters: list[ModelAdapter] = [
        CausalEvidenceAdapter(),
        SurfaceSymptomAdapter(),
    ]
    openai_vlm = OpenAIVisionAdapter()
    if openai_vlm.is_configured():
        adapters.append(openai_vlm)
    gemini_vlm = GeminiVisionAdapter()
    if gemini_vlm.is_configured():
        adapters.append(gemini_vlm)
    return adapters
