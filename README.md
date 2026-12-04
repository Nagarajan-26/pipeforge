<div align="center">

<img src="assets/pipesight-mark.svg" alt="PipeSight Ops Mark" width="76" height="76" />

# PipeForge / PipeSight Ops

**We don't just test what AI sees. We test how AI reasons.**

*Deterministic Visual Reasoning Benchmark Factory & Enterprise Studio for Multimodal AI*  
**Innodata AI Hackathon 2026 — Track 2: Visual Task Factory**

![Python 3.14+](https://img.shields.io/badge/Python-3.14%2B-101D32?style=flat-square&logo=python&logoColor=white)
![Track 2](https://img.shields.io/badge/Innodata_Hackathon-Track_2_Visual_Task_Factory-19A7A1?style=flat-square)
![Tests](https://img.shields.io/badge/Pytest-124_Passed-16836B?style=flat-square)
![Ruff](https://img.shields.io/badge/Ruff-Clean-0284C7?style=flat-square)
![Mutation Proof](https://img.shields.io/badge/Mutation_Audit-6%2F6_Caught-B45309?style=flat-square)
![Docker](https://img.shields.io/badge/Docker-python%3A3.14--slim-192B43?style=flat-square&logo=docker&logoColor=white)

</div>

---

**PipeForge** (studio product: **PipeSight Ops**) evaluates whether multimodal AI systems can genuinely diagnose enterprise data-pipeline incidents when causal evidence is distributed across **pipeline topology**, **execution timelines**, **data-health gauges**, and **downstream business impact** — rather than guessing from status-label shortcuts.

---

## System Architecture

<div align="center">
  <img src="assets/architecture-diagram.png" alt="PipeForge and PipeSight Ops System Architecture" width="100%" />
</div>

> Full architecture & reproducibility specs: [Technical Explanation](docs/TECHNICAL_EXPLANATION.md) · [Validation Evidence](docs/VALIDATION_EVIDENCE.md) · [Submission Brief](docs/SUBMISSION_BRIEF.md)

---

## Why This Matters (Empirical Benchmark Finding)

Superficial visual models can score high on standard incident QA (`95.0%`) by matching red `FAILED` badges or echoing node names, yet collapse completely (`0.0%`) when causal evidence shifts, disappears, or includes distractors. Across all **12 base scenarios (`4 FaultType × 3 TopologyType`, 60 questions)** and **9 controlled Incident Twin Challenges (`seed=4201`)**:

| Adapter | Base Matrix Accuracy (`60 Qs`) | Schema Validity | Incident Twins (`9`) | Cause Change | Evidence Removal (Abstention) | Distractor Invariance |
|---|---:|---:|---:|---:|---:|---:|
| **Causal Evidence Baseline** | **100.0%** | 100.0% | **100.0%** | 100.0% | 100.0% | 100.0% |
| **Gemini Vision (`gemini-3.5-flash-lite`, leak-free post-fix)** | **100.0%** | 100.0% | **100.0%** | 100.0% | 100.0% | 100.0% |
| *Gemini Vision (initial run prior to board header fix)* | *98.3%* | *100.0%* | *88.9%* | *66.7%* | *100.0%* | *100.0%* |
| **Surface-Symptom Baseline** | 95.0% | 100.0% | **0.0%** | 0.0% | 0.0% | 0.0% |

See generated reports in [reports/](reports) (including `causal_evidence_baseline`, `surface_symptom_baseline`, `gemini_vision_vlm`, and `validation_proof_seed4201`).

---

## Leak-Free 4-Panel Visual Incident Board

Each generated task renders a high-resolution `3300×2200` PNG (`220 DPI`) where ground-truth fault labels are deliberately omitted from the top header banner so evaluated VLMs must synthesize evidence across all four panels:

<div align="center">
  <img src="visual_review/schema_drift_multi_source_convergence.png" alt="Sample Leak-Free 4-Panel Visual Incident Board" width="96%" />
</div>

<details>
<summary><b>Interactive Pipeline Flow (Mermaid)</b></summary>

```mermaid
flowchart LR
    A["FaultType x TopologyType x Seed"] --> B["Deterministic Causal Engine (DAG + Events + Signals + Impacts)"]
    B --> C["Leak-Free 4-Panel Renderer (3300x2200 PNG)"]
    B --> D["Independent BFS Oracle (ground_truth.json)"]
    B --> E["Incident Twin Mutator (Cause Change / Removal / Distractor)"]
    C & D --> F["3-Layer Validation Gate (6/6 Mutation-Proven)"]
    F & E --> G["Batched Schema Runner (Draft 2020-12, 24 Calls/Matrix)"]
    G --> H["PipeSight Ops 8-Tab Studio + Reports + 7-Artifact ZIP"]
```

</details>

---

## Core Engineering Capabilities

1. **Deterministic Scenario & Causal Engine (`src/pipeforge/generator/`)**
   - Generates reproducible enterprise DAGs across **3 topologies** (`linear`, `branching`, `multi_source_convergence`) and **4 fault mechanisms** (`ingestion_failure`, `schema_drift`, `transformation_failure`, `data_quality_anomaly`) with explicit `ALL_REQUIRED` / `ANY_AVAILABLE` propagation.
2. **Topology-Aware 4-Panel Renderer (`src/pipeforge/renderer/`)**
   - Produces deterministic `3300×2200` PNG boards (`01 Pipeline Topology`, `02 Execution Timeline`, `03 Data Health Signals`, `04 Business Impact`) using centralized tokens (`src/pipeforge/design_tokens.py`).
3. **Independent Ground-Truth Oracle (`src/pipeforge/oracle/`)**
   - Computes reference answers independently via BFS reachability — strictly isolated from model-facing views (`build_visible_board_payload`).
4. **3-Layer Validation & Mutation Proof (`src/pipeforge/validation/`)**
   - Kahn topological validation (`validate_scenario`), visual-answerability & bounding-box collision audit (`validate_visual_answerability`, `audit_renderer_geometry`), and 6-case mutation self-proof (`run_validator_mutation_proof` — `6/6` defects caught).
5. **Counterfactual Incident Twin Challenges (`src/pipeforge/twins/`)**
   - **Cause Change:** `schema_drift` vs. `transformation_failure` holding pipeline structure constant.
   - **Evidence Removal:** Strips decisive signals & impacts; expected model behavior is honest **abstention** (`abstain: true`).
   - **Distractor:** Injects benign within-bounds upstream telemetry; diagnosis must stay invariant.
6. **Batched Multimodal Evaluation (`src/pipeforge/evaluation/`, `reporting/`)**
   - Draft 2020-12 JSON Schema verification with built-in baselines plus live **Gemini Vision** (`gemini-3.5-flash-lite`) and **OpenAI Vision** (`gpt-4o-mini`) adapters, batching 5 questions per board and caching Twin baselines (`150 → 24` API calls per matrix run).
7. **PipeSight Ops Studio (`app/streamlit_app.py`)**
   - **8 Workspace Tabs:** `Workbench` (pan/zoom SVG canvas + Dynamic Execution Replay), `Model Task` (zero oracle leakage), `Evaluator` (`6/6` Mutation Proof), `Incident Twins`, `Benchmark`, `Execution Trace`, `Ask PipeSight` (plain-English conversational explainer), and `Audit & Export` (7-Artifact ZIP).
   - **Performance & UX Polish:** Animated base64 SVG telemetry mark, `?` hover self-explanation tooltips, and Dual-DPI caching (`130 DPI` Fast Interactive vs `220 DPI` Hi-Res + `Warm All 4 Presets`).

---

## Quickstart

Requires **Python 3.14+** (or Docker via `docker-compose.yml`).

### Standardized Docker Execution (Recommended for Judges)

```bash
# Build once and run ruff lint + 124 offline tests + benchmark matrix + submission bundle
docker compose run --rm verify

# Launch the interactive PipeSight Ops Studio on http://localhost:8501
docker compose up studio
```

### Local Setup (Git Bash)

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### Launch the Studio & Quality Gates Locally

```bash
streamlit run app/streamlit_app.py
ruff check . app scripts
pytest -q
python scripts/run_benchmark.py --seed 4201
python scripts/generate_visual_review.py
python scripts/build_submission_bundle.py
python scripts/generate_architecture_diagram.py
```

### Optional Live VLM Configuration

Copy `.env.example` to `.env` and supply either `GEMINI_API_KEY` or `OPENAI_API_KEY` (keys are git-ignored and never committed). You can also enter an API key directly inside the **Benchmark** tab in the Streamlit studio.

---

## Verified Benchmark Package (7 Artifacts)

Every exported task ZIP (`src/pipeforge/tasks/package.py`) and sample bundle ([datasets/generated/sample_task_pf_ing_000042](datasets/generated/sample_task_pf_ing_000042)) contains:

- `incident_board.png` — Leak-free 4-panel visual evidence (`3300×2200`)
- `scenario.json` — Synthetic incident DAG, events, health signals, and consumer impacts
- `questions.json` — 5 capability-mapped reasoning questions tied to board panels
- `ground_truth.json` — Evaluator-only reference answers from the independent BFS oracle
- `evidence_map.json` — Visual panel evidence manifest
- `validation.json` — Causal, chronology, geometry, and visual-answerability contract audit
- `metadata.json` — Deterministic seed, task ID, topology, and artifact manifest
