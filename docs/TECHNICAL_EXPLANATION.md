# PipeForge / PipeSight Ops — Technical Explanation

**Competition:** Innodata AI Hackathon 2026 — **Track 2: Visual Problem & Model Evaluation (`Visual Task Factory`)**  
**Repository:** `pipeforge` · **Studio Product:** `PipeSight Ops`

---

## 1. Problem Framing & Core Thesis

Enterprise data pipelines fail across multiple interconnected surfaces: pipeline topology (`DAG`), chronological execution events, data-health signals (`row_count`, `null_rate`, `freshness_minutes`, `schema_version`), and downstream consumer SLA alerts. Standard dashboard QA benchmarks often allow Vision-Language Models (VLMs) to score artificially high via shortcut heuristics—matching `FAILED` badges or echoing prominent node names—without understanding causal direction, fault mechanisms, or evidence sufficiency.

**PipeForge** resolves this by generating **deterministic, visual-first causal benchmarks** and **Incident Twin Challenges** where superficial heuristics break (`95.0%` base accuracy collapses to `0.0%` on Twins) while genuine visual causal reasoning achieves `100.0%`.

---

## 2. System Architecture

| Layer | Module Path | Responsibility |
|---|---|---|
| Domain Models | `src/pipeforge/models/` | Pydantic-validated schemas for DAG nodes, dependency policies (`ALL_REQUIRED`, `ANY_AVAILABLE`), faults, signals, events, impacts, and twins |
| Scenario Factory | `src/pipeforge/generator/factory.py` | Deterministic builder for any `(seed, FaultType, TopologyType)` using simulated upstream-to-downstream fault propagation |
| Visual Renderer | `src/pipeforge/renderer/incident_board.py` | Renders fixed-contract 4-panel PNG incident boards (`01 Topology`, `02 Execution Timeline`, `03 Data Health Signals`, `04 Business Impact`) |
| Design Tokens | `src/pipeforge/design_tokens.py` | Single palette/typography/severity token source shared identically across PNG renderer, HTML/CSS UI, and canvas |
| Independent Oracle | `src/pipeforge/oracle/ground_truth.py` | Computes ground-truth answers independently via BFS reachability without reading generator internal propagation notes |
| Question Factory | `src/pipeforge/questions/factory.py` | Generates 5 structured JSON-Schema-backed questions per scenario across 5 reasoning capabilities + `abstain` support |
| 3-Layer Validation | `src/pipeforge/validation/` | Causal/chronological checks, visual-answerability checks, bounding-box geometry collision audit, and 6-case mutation self-proof |
| Incident Twins | `src/pipeforge/twins/` | Generates 3 controlled counterfactual pairs per topology (`cause_change`, `evidence_removal`, `distractor`) |
| Evaluation & Reporting | `src/pipeforge/evaluation/`, `src/pipeforge/reporting/` | Evaluates adapters against Draft 2020-12 schemas and exports JSON + Markdown leaderboards |
| Interactive Studio | `app/streamlit_app.py` | Enterprise UI (`Workbench`, `Model Task`, `Evaluator`, `Incident Twins`, `Benchmark`, `Execution Trace`, `Ask PipeSight`, `Audit & Export`) |

---

## 3. Core Design Decisions & Assumptions

1. **Deterministic Seeded Generation (Zero LLM Dependency for Task Factory):**  
   Scenario structure, execution timestamps, metric breaches, visual layouts, and twin mutations are 100% deterministic from `(seed, fault_type, topology)`. This guarantees bit-for-bit repeatability in Docker and local verification without external API latency or drift.
2. **Independent Oracle Separation:**  
   `oracle/ground_truth.py` independently computes impacted nodes and consumer exposure from the scenario DAG and execution status, rather than trusting generator bookkeeping. Ground truth is strictly isolated from `Model-Facing Task` views and `build_visible_board_payload()`.
3. **Visual Contract & Non-Overlapping Geometry Audit:**  
   Every benchmark question points to an evidence panel (`pipeline_topology`, `execution_timeline`, `data_health_signals`, `business_impacts`). `audit_renderer_geometry()` mathematically verifies zero node bounding-box overlaps and frame bounds, while `validate_visual_answerability()` proves decisive values appear cleanly on the rendered board.
4. **Offline-Safe Testing (Security Scope Compliance):**  
   All 124 automated tests run strictly offline without network calls or credentials. Optional live VLM adapters (`GeminiVisionAdapter`, `OpenAIVisionAdapter`) activate only when a user provides environment or session keys.
5. **Dual-Resolution Caching:**  
   Interactive studio exploration defaults to `130 DPI` (`1950×1300` px) with bounded `@st.cache_data` caching (`ttl=3600`, `max_entries=64`) and one-click preset warming, while full submission exports render at `200–220 DPI` (`3300×2200` px).

---

## 4. Task Variation Strategy

PipeForge constructs meaningful structural and causal variation rather than surface template rewording:

- **Base Scenario Matrix (`4 Faults × 3 Topologies = 12 Scenarios`, `60 Questions` per seed):**
  - *Fault Mechanisms:* `ingestion_failure`, `schema_drift`, `transformation_failure`, `data_quality_anomaly`
  - *Topologies:* `linear` (4-stage chain), `branching` (shared upstream fan-out to `finance` and `sales` marts/dashboards), `multi_source_convergence` (dual independent ingestions converging at join stage under `ALL_REQUIRED` policy)
  - *Reasoning Capabilities (5 questions per scenario):* `root_cause_identification`, `dependency_impact_analysis`, `fault_signature_discrimination`, `operational_state_extraction`, `business_impact_analysis`
- **Incident Twin Challenges (`3 Families × 3 Topologies = 9 Controlled Twins` per seed):**
  1. **`cause_change`:** Holds pipeline graph and failing node constant (`transform_orders`), switching mechanism from `schema_drift` to `transformation_failure` — only `03 Data Health Signals` reveals the difference.
  2. **`evidence_removal`:** Strips causal signals and business impact cards — tests honest `abstain: true` instead of hallucinated root-cause claims.
  3. **`distractor`:** Injects benign within-bounds upstream signal telemetry (`row_count` inside healthy bounds) to penalize models triggered by presence of extra chart text.

---

## 5. Reused Open-Source Components

- **Python 3.14**, **Pydantic** (strict schema typing), **NetworkX** (DAG construction, BFS traversal, topological sorting)
- **Matplotlib** (`Agg` backend) & **Pillow** (deterministic multi-panel vector-to-PNG board rendering and pixel size checks)
- **jsonschema** (Draft 2020-12 strict output enforcement on model submissions)
- **Streamlit** & **Pandas** / **Altair** (interactive multi-tab benchmark studio and custom HTML/SVG pan/zoom node canvas)
- **pytest**, **Ruff** (offline test suite and linting), **Docker** (standardized judge reproducibility)

---

## 6. Model Choices & Tool Declaration

| Category | Component / Model | Purpose | Execution Mode |
|---|---|---|---|
| Baseline Evaluator A | `CausalEvidenceAdapter` | Reference evidence-grounded multi-panel evaluator | Built-in, deterministic, offline |
| Baseline Evaluator B | `SurfaceSymptomAdapter` | Intentionally naive symptom/shortcut matcher proving Twin discrimination | Built-in, deterministic, offline |
| Live VLM Adapter (Optional) | `GeminiVisionAdapter` (default: `gemini-3.5-flash-lite`, override via `GEMINI_MODEL`) | Evaluates multimodal vision reasoning directly on `incident_board.png` via batched per-board & Twin calls (`24` requests total) | Optional runtime (`GEMINI_API_KEY`) |
| Live VLM Adapter (Optional) | `OpenAIVisionAdapter` (default: `gpt-4o-mini`) | Cross-provider VLM comparison via JSON-schema prompt | Optional runtime (`OPENAI_API_KEY`) |
| Engineering Tooling | Antigravity AI coding assistant | Assisted refactoring, renderer geometry refinement, UI studio enhancements, and test expansion | Development-time only |

---

## 7. Standardized Reproduction Commands

**Docker (Recommended for Judges):**
```bash
docker compose run --rm verify
docker compose up studio
```

**Local Python Environment:**
```bash
pip install -e ".[dev]"
ruff check . app scripts
pytest -q
python scripts/run_benchmark.py --seed 4201
python scripts/build_submission_bundle.py
streamlit run app/streamlit_app.py
```
