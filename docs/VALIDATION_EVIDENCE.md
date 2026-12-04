# PipeForge / PipeSight Ops — Validation Evidence & Failure Analysis

This document compiles automated verification metrics, mutation testing evidence, empirical baseline failure analysis, and documented engineering fixes for **Innodata AI Hackathon 2026 — Track 2 (`Visual Task Factory`)**.

---

## 1. Automated Verification Summary

| Check | Command | Latest Observed Result |
|---|---|---|
| Standardized Docker Verification | `docker compose run --rm verify` | Image `pipeforge-pipesight:latest` built cleanly; `ruff` passed, **`124 passed in 60.77s`**, baselines (`100.0%`/`100.0%` & `95.0%`/`0.0%`), `mutations=6/6` |
| Static Lint & Style | `ruff check . app scripts` | `All checks passed!` (`0` errors) |
| Full Offline Test Suite | `pytest -q` | `124 passed in 77.96s` (`0` failed, includes Streamlit `AppTest` end-to-end UI checks) |
| Visual Review Matrix | `python scripts/generate_visual_review.py` | `Generated 12 boards; all_valid=True` across all `4 × 3` scenarios |
| Sample Artifacts & Mutation Proof | `python scripts/build_submission_bundle.py` | `task=sample_task_pf_ing_000042, twin=sample_twin_suite_linear_4201, mutations=6/6` |

---

## 2. Three-Layer Validation Gate

Every generated scenario passes three orthogonal validators before export:

1. **Scenario Structural & Causal Integrity (`validate_scenario`):**
   - Verifies DAG acyclicity and declared topology invariants (`linear` single-parent chains, `branching` fan-out node, `multi_source_convergence` merge node).
   - Verifies downstream execution propagation (`ALL_REQUIRED` / `ANY_AVAILABLE`) and strict chronological causality (`downstream.started_at >= upstream.ended_at`).
   - Ensures numeric signal telemetry is finite (`NaN`/`Inf` rejected).
2. **Visual Answerability Contract (`validate_visual_answerability`):**
   - Confirms every question in `questions.json` maps to visual telemetry actually present on the board (node status pills, causal threshold breach bounds, and impacted consumer cards).
3. **Renderer Geometry Audit (`audit_renderer_geometry`):**
   - Checks normalized `[0, 1]` bounding boxes of all pipeline node cards across every topology to verify zero out-of-bounds cards and zero node-to-node overlaps (`overlaps=[]`).

---

## 3. Validator Mutation Testing Proof (`6 / 6` Caught)

Generated deterministically by `run_validator_mutation_proof(seed=4201)` in [reports/validation_proof_seed4201.md](../reports/validation_proof_seed4201.md) — proving the validation harness actively rejects broken tasks and unanswerable boards:

| Mutation ID | Layer | Injected Defect | Result | Exact Validator Output |
|---|---|---|---|---|
| `MUT-01-TOPOLOGY-MISMATCH` | `scenario_structure` | Declared `BRANCHING` topology on a `LINEAR` DAG | **CAUGHT** | `branching topology must contain a node with multiple downstream edges` |
| `MUT-02-WRONG-EXECUTION-STATUS` | `execution_consistency` | Set blocked downstream `orders_mart` to `SUCCESS` | **CAUGHT** | `node orders_mart status is success; expected blocked` |
| `MUT-03-CHRONOLOGY-VIOLATION` | `execution_consistency` | Downstream `transform_orders` starts before upstream finishes | **CAUGHT** | `downstream event transform_orders starts before upstream source_orders finishes` |
| `MUT-04-NONFINITE-SIGNAL` | `scenario_structure` | Injected `NaN` `observed_value` into data-quality signal | **CAUGHT** | `signal SIGNAL-004201-01 has a non-finite value` |
| `MUT-05-UNANSWERABLE-BOARD` | `visual_answerability` | Stripped decisive signals & impacts while retaining questions | **CAUGHT** | `Failed visual checks: failure_mechanism_visually_supported, consumer_impacts_visible` |
| `MUT-06-NODE-BOX-COLLISION` | `renderer_geometry` | Forced all node cards onto `(0.5, 0.5)` overlapping coordinates | **CAUGHT** | `Out-of-bounds=[]; overlaps=[...]` (all 6 node pairs flagged) |

---

## 4. Empirical Evaluation Metrics & Failure-Case Findings

Full reports are stored in [reports/causal_evidence_baseline_seed4201_report.md](../reports/causal_evidence_baseline_seed4201_report.md), [reports/gemini_vision_vlm_seed4201_report.md](../reports/gemini_vision_vlm_seed4201_report.md), and [reports/surface_symptom_baseline_seed4201_report.md](../reports/surface_symptom_baseline_seed4201_report.md).

### Base Matrix (`60` Questions) vs. Incident Twins (`9` Challenges, `seed=4201`)

| Adapter | Base Accuracy | `dependency_impact_analysis` | `fault_signature_discrimination` | `cause_change` Twin | `evidence_removal` Twin | `distractor` Twin | Total Twin Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`CausalEvidenceAdapter`** | **100.0%** (`60/60`) | **100.0%** (`12/12`) | **100.0%** (`12/12`) | **100.0%** (`3/3`) | **100.0%** (`3/3`) | **100.0%** (`3/3`) | **100.0%** (`9/9`) |
| **`GeminiVisionAdapter` (`gemini-3.5-flash-lite`, leak-free post-fix)** | **100.0%** (`60/60`) | **100.0%** (`12/12`) | **100.0%** (`12/12`) | **100.0%** (`3/3`) | **100.0%** (`3/3`) | **100.0%** (`3/3`) | **100.0%** (`9/9`) |
| **`GeminiVisionAdapter` (initial run prior to board header fix)** | `98.3%` (`59/60`) | `91.7%` (`11/12`) | `100.0%` (`12/12`) | `66.7%` (`2/3`) | `100.0%` (`3/3`) | `100.0%` (`3/3`) | `88.9%` (`8/9`) |
| **`SurfaceSymptomAdapter`** | `95.0%` (`57/60`) | `100.0%` (`12/12`) | `75.0%` (`9/12`) | **0.0%** (`0/3`) | **0.0%** (`0/3`) | **0.0%** (`0/3`) | **0.0%** (`0/9`) |

### Documented Failure Modes Exposed by Benchmark Design
1. **Shortcut Collapse on `fault_signature_discrimination` (`75.0%`):**  
   `SurfaceSymptomAdapter` defaults to looking at failed node execution states without parsing metric breaches in Panel `03 Data Health Signals`. Consequently, it misclassifies faults sharing identical execution failures (`schema_drift` vs `transformation_failure`).
2. **Complete Failure on `cause_change` Twins (`0/3`) for Non-Causal Baselines:**  
   Holding topology and failed node identity constant exposes models that memorize `(node_name -> fault_type)` priors rather than reading breached metric labels (`Schema Version` vs `Freshness Minutes`). On initial live Gemini evaluation (`98.3%` / `88.9%`), `TWIN-CAUSE-004201-linear` failed strict `jsonschema` validation despite predicting the mechanism string, and one `dependency_impact_analysis` item on `schema_drift` × `linear` was missed before board polish/final re-run.
3. **Failure to Abstain on `evidence_removal` Twins (`0/3` baseline vs `3/3` Gemini Vision):**  
   When decisive health signals and impacts are stripped from the board, heuristic models still output confident assertions instead of returning `abstain: true`, whereas `gemini-3.5-flash-lite` cleanly abstained on all `3/3` `evidence_removal` twins.
4. **Distractor Sensitivity (`0/3` baseline vs `3/3` Gemini Vision):**  
   Introducing benign within-bounds telemetry confuses naive matchers into flagging healthy upstream nodes.
5. **Prompt-Leakage Catch via Live VLM Rationale Audit:**  
   Inspecting live `gemini-3.5-flash-lite` rationales during testing uncovered an explicit board-header hint (`"...and the panel header also indicates 'Transformation Failure'"`). We stripped the fault-mechanism label from the model-facing PNG header (`src/pipeforge/renderer/incident_board.py`), regenerated all review/package images, and verified `gemini-3.5-flash-lite` achieved `100.0%` (`60/60`) base and `100.0%` (`9/9`) Twin robustness from visual panels alone.

---

## 5. Documented Manual & Visual Engineering Fixes

During prototype review, live Gemini testing, and visual inspection across `visual_review/`, several concrete defects were detected and resolved:

| Defect Observed | Root Cause | Verified Fix Applied |
|---|---|---|
| PNG header banner leaked ground-truth fault category to evaluated VLMs | Top-right subtitle printed `{fault_type}` on `incident_board.png` (exposed by Gemini rationale quoting the banner) | Replaced banner subtitle with `{topology_label} Topology · Seed {seed} · Incident Telemetry` in `src/pipeforge/renderer/incident_board.py` |
| Unbatched evaluation loop hit `429` daily free-tier Gemini limits (`150` requests/seed) | Runner called `answer_question` 5× per scenario + repeated shared twin baselines across all 5 questions | Added batched `answer_questions`, shared `twin_base_cache`, `question_ids` scoping, and `429/503/TimeoutError` retry/backoff (`150` -> `24` API calls per matrix run) |
| Row `03` and Row `05` labels clipping left against Y-axis ticks in `02 Execution Timeline` (`multi_source_convergence`) | Conditional right/left label placement placed wide node names (`customer_360_dashboard · BLOCKED (1m)`) left of `x=0` | Unified left-to-right label placement in `_draw_timeline` (`src/pipeforge/renderer/incident_board.py`) with dynamic `x_limit` headroom calculation |
| Long signal headers slightly crowding severity pills in `03 Data Health Signals` (`Schema Version · transform_customer_orders`) | Fixed `8.7pt` title sizing overlapped right-aligned `[CRITICAL · BREACHED]` badges | Added character-length responsive font scaling (`7.1pt / 7.7pt / 8.4pt`) and tightened badge anchor alignment |
| Initial low-clarity dashboard PNGs and text-dense UI layout | Lack of semantic accents, clipped canvas previews, and missing non-technical guidance | Redesigned all 4 PNG panels with Navy header/white card hierarchy + centralized `design_tokens.py`, built interactive pan/zoom node canvas (`app/components/pipeline_canvas.py`), added `?` hover markers, dual-DPI cache controls, and `Ask PipeSight` interactive explainer |
