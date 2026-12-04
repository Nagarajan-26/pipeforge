# PipeForge / PipeSight Ops

**We don't just test what AI sees. We test how AI reasons.**

**PipeForge** (product: **PipeSight Ops**) is a reproducible **Visual Reasoning Benchmark Factory** built for **Innodata AI Hackathon 2026 — Track 2: Visual Task Factory**. It evaluates whether multimodal AI systems can genuinely diagnose enterprise data-pipeline incidents when causal evidence is distributed across topology, execution timelines, data-health signals, and downstream business impact — rather than guessing from surface status labels.

---

## Why This Matters (Core Empirical Finding)

Superficial visual models can score high on standard incident QA by matching `FAILED` labels or node names, yet collapse when causal evidence changes or disappears. Across all **12 base scenarios (`4 FaultType × 3 TopologyType`)** and **9 controlled Incident Twin Challenges (`seed=4201`)**:

| Adapter | Base Matrix Accuracy (60 Qs) | JSON Schema Validity | Incident Twin Robustness (9 Twins) | Cause Change | Evidence Removal (Abstention) | Distractor Invariance |
|---|---:|---:|---:|---:|---:|---:|
| **Causal Evidence Baseline** | **100.0%** | **100.0%** | **100.0%** | 100.0% | 100.0% | 100.0% |
| **Gemini Vision (`gemini-3.5-flash-lite`, live VLM)** | **100.0%** | **100.0%** | **100.0%** | 100.0% | 100.0% | 100.0% |
| **Surface-Symptom Baseline** | 95.0% | 100.0% | **0.0%** | 0.0% | 0.0% | 0.0% |

See generated reports in [reports/](reports), technical architecture in [docs/TECHNICAL_EXPLANATION.md](docs/TECHNICAL_EXPLANATION.md), and validation/mutation logs in [docs/VALIDATION_EVIDENCE.md](docs/VALIDATION_EVIDENCE.md).

---

## Architecture & Key Capabilities

1. **Deterministic Scenario & Causal Engine (`src/pipeforge/generator/`)**
   - Generates reproducible enterprise DAGs across **3 topologies** (`linear`, `branching`, `multi_source_convergence`) and **4 fault mechanisms** (`ingestion_failure`, `schema_drift`, `transformation_failure`, `data_quality_anomaly`) with explicit `ALL_REQUIRED` / `ANY_AVAILABLE` dependency propagation.
2. **Topology-Aware 4-Panel Renderer (`src/pipeforge/renderer/`)**
   - Produces deterministic `3300×2200` PNG incident boards (`01 Pipeline Topology`, `02 Execution Timeline`, `03 Data Health Signals`, `04 Business Impact`) using centralized tokens (`src/pipeforge/design_tokens.py`).
3. **Independent Ground-Truth Oracle (`src/pipeforge/oracle/`)**
   - Computes reference answers via independent BFS reachability — deliberately decoupled from the causal engine, execution events, and business-impact annotations.
4. **3-Layer Validation & Mutation Proof (`src/pipeforge/validation/`)**
   - Independent Kahn topological validation (`validate_scenario`), visual-answerability & bounding-box collision audit (`validate_visual_answerability`, `audit_renderer_geometry`), and 6-case self-verification (`run_validator_mutation_proof` — `6/6` defects caught).
5. **Incident Twin Challenges (`src/pipeforge/twins/`)**
   - Controlled counterfactual mutations holding pipeline context constant:
     - **Cause Change**: `schema_drift` vs. `transformation_failure` (same root node & execution status; different abnormal data-health metric).
     - **Evidence Removal**: Strips decisive signals & impacts; expected model behavior is **abstention**.
     - **Distractor**: Adds a healthy upstream reading; diagnosis must remain invariant.
6. **Multimodal Evaluation & Reporting (`src/pipeforge/evaluation/`, `reporting/`)**
   - Schema-validated evaluation (`Draft 2020-12` via `jsonschema`) with built-in baselines plus live **Gemini Vision** (`GEMINI_API_KEY`) and **OpenAI Vision** (`OPENAI_API_KEY`) adapters.
7. **PipeSight Ops Studio (`app/streamlit_app.py`)**
   - **Incident Workbench**: Isolated pan/zoom/clickable DAG canvas synchronized with Evidence Explorer + chronological execution replay.
   - **Model-Facing Task vs. Evaluator Workspace**: Strict isolation preventing ground-truth leakage, paired with independent scoring, Question-to-Evidence Spotlight, and Validator Mutation Proof.
   - **Incident Twins**, **Benchmark Runner**, **Execution Trace**, and **7-Artifact ZIP Export**.

---

## Quickstart

Requires **Python 3.14+** (or Docker via `docker-compose.yml`).

### Standardized Docker Execution (Recommended for Judges)

```bash
# Build once and run lint + 124 tests + benchmark matrix + submission bundle
docker compose run --rm verify

# Or launch the interactive PipeSight Ops Studio on http://localhost:8501
docker compose up studio
```

### Local Setup (Git Bash)

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### Launch the Studio

```bash
streamlit run app/streamlit_app.py
```

### Run Quality Gates & Generators

```bash
ruff check . app scripts
pytest -v
python scripts/run_benchmark.py --seed 4201
python scripts/generate_visual_review.py
python scripts/build_submission_bundle.py
```

### Optional Live VLM Configuration

Copy `.env.example` to `.env` and supply either `GEMINI_API_KEY` or `OPENAI_API_KEY` (keys are never stored or committed). You can also enter an API key directly inside the **Benchmark Runner** tab in the Streamlit studio.

---

## 7-Artifact Benchmark Package

Every exported task ZIP (`src/pipeforge/tasks/package.py`) contains:

- `incident_board.png` — Deterministic 4-panel visual evidence
- `scenario.json` — Full synthetic incident graph, events, signals, and impacts
- `questions.json` — 5 structured reasoning questions mapped to board panels
- `ground_truth.json` — Evaluator-only reference answers from the independent oracle
- `evidence_map.json` — Visual panel bindings and manifest
- `validation.json` — Scenario validation + geometry & visual-answerability checks
- `metadata.json` — Deterministic seed, task ID, topology, and image metadata
