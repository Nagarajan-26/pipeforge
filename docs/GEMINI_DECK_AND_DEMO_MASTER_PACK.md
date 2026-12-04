# PipeForge / PipeSight Ops — Master Context Pack for Deck, Diagrams & Demo Video

> **How to use this file with Google Gemini:**  
> Attach/paste this entire document into Google Gemini (alongside your Innodata PPT template and optional PNG screenshots from `visual_review/`). Use the **Copy-Paste Prompt for Gemini** in Section 8 so Gemini uses **100% verified project facts** without inventing features or accidentally leaving Track 1 (`Harbor` / `Claude Code`) template placeholders in your slides.

---

## 0. Critical Alignment Rules (Read First)

1. **Track Identity:** Competing strictly in **Track 2: Visual Problem & Model Evaluation (`Visual Task Factory`)**.  
   - *Do NOT* include Track 1 artifacts (`pallets/click`, `colinhacks/zod`, `jsoncpp`, `Harbor v0.25.x`, or `Claude Code API` mentions from the generic slide template).
2. **Project vs. Product Names:**
   - **Engine / Repository:** **PipeForge** (automated visual benchmark factory & validation engine)
   - **Web Studio UI:** **PipeSight Ops** (enterprise visual reasoning benchmark studio)
   - **Tagline:** *"We don't just test what AI sees. We test how AI reasons."*
3. **Only Cite Verified Numbers (Seed `4201`):** Never invent accuracy figures, model versions, or test counts beyond what is explicitly recorded in Section 3 below.
4. **Personal Fill-Ins Still Needed Before Final Export:**
   - `[Team Name]`
   - `[Team Leader Name]`
   - Optional screenshot captures from running `docker compose up studio` (`http://localhost:8501`) and PNG files from `visual_review/`.

---

## 1. Executive Summary & Core Thesis

### Problem Statement
Enterprise data platforms span ingestion sources, Airflow/warehouse transformations, analytical marts, and BI dashboards. When an incident happens, causal evidence is split across **pipeline topology**, **execution timelines**, **data-health metrics**, and **business impact alerts**. Existing multimodal benchmarks often test isolated chart/OCR reading, allowing Vision-Language Models (VLMs) to score artificially high by matching red `FAILED` badges or memorized node names without causal reasoning, counterfactual sensitivity, or knowing when evidence is missing.

### Our Solution (`PipeForge / PipeSight Ops`)
**PipeForge** is a deterministic, containerized **Visual Reasoning Benchmark Factory**. Given `(seed, fault_type, topology)`, it automatically synthesizes an enterprise data-pipeline incident DAG, renders a leak-free 4-panel visual board (`incident_board.png`), computes ground truth from an **independent BFS oracle**, audits visual answerability & bounding-box geometry, builds controlled counterfactual **Incident Twin Challenges**, evaluates naive vs. live multimodal models (`GeminiVisionAdapter`, `OpenAIVisionAdapter`) with strict JSON Schema validation, and exposes everything through **PipeSight Ops** (an interactive 8-tab Studio).

---

## 2. Complete System & Feature Inventory (Verified Codebase)

### A. Deterministic Scenario Matrix (`src/pipeforge/generator/`)
- **4 Fault Mechanisms (`FaultType`):**
  1. `ingestion_failure` (upstream source failure; breached metric: `row_count`)
  2. `schema_drift` (upstream schema mismatch breaking transform/join; breached metric: `schema_version`)
  3. `transformation_failure` (processing failure/timeout mid-pipeline; breached metric: `freshness_minutes`)
  4. `data_quality_anomaly` (pipeline succeeds/degrades `PARTIAL` while corrupting downstream data; breached metric: `invalid_record_count`)
- **3 Pipeline Topologies (`TopologyType`):**
  1. `linear` (4-stage chain: Source → Transform → Mart → Dashboard)
  2. `branching` (shared source/transform fanning out to independent Finance & Sales marts/dashboards)
  3. `multi_source_convergence` (dual independent CRM + Orders ingestions merging at a join node under `ALL_REQUIRED` / `ANY_AVAILABLE` dependency policies)
- **Scale:** `4 Faults × 3 Topologies = 12` distinct base scenarios per deterministic seed (`5` questions each = **60 baseline questions/seed**), infinitely extensible across arbitrary integer seeds (`0`–`999999`). Zero LLM randomness needed to synthesize scenarios.

### B. Leak-Free 4-Panel Visual Incident Board (`src/pipeforge/renderer/incident_board.py`)
Every board (`3300×2200 px` at `220 DPI`, or `1950×1300 px` fast interactive `130 DPI`) uses centralized brand tokens (`src/pipeforge/design_tokens.py`: Navy `#101D32`, Dark Panel `#192B43`, Teal `#19A7A1`, Light Canvas `#E9EFF6`, semantic Green/Red/Amber cards):
- **Header Banner:** Displays `PIPESIGHT OPS · DETERMINISTIC VISUAL BENCHMARK`, `scenario_id`, topology, and seed (**deliberately omits ground-truth fault label** to guarantee zero prompt leakage).
- **Panel `01 PIPELINE TOPOLOGY`:** Node cards with system labels (`ORDER_OLTP`, `CRM`, `AIRFLOW`, `WAREHOUSE`, `BI`), dependency policies (`ALL` / `ANY`), status pills (`SUCCESS`, `FAILED`, `PARTIAL`, `BLOCKED`), directional causal arrows, and `ROOT CAUSE` focus frame.
- **Panel `02 EXECUTION TIMELINE`:** Chronological Gantt bars rendered cleanly left-to-right with duration labels (`Xm`) and dashed fault-injection timestamp markers.
- **Panel `03 DATA HEALTH SIGNALS`:** White metric cards with observed vs. expected bounds, visual threshold bullet gauges, and severity badges (`CRITICAL · BREACHED` vs. `NORMAL`), or explicit dashed empty state when evidence is stripped.
- **Panel `04 BUSINESS IMPACT`:** Downstream consumer SLA exposure alerts (`Stale Data`, `Incomplete Data`, `Incorrect Metric`).

### C. Independent Oracle & Structured Questions (`src/pipeforge/oracle/`, `questions/`)
- **Independent Ground-Truth Oracle (`derive_ground_truth`):** Computes impacted nodes and consumer exposure independently via **BFS graph reachability** over DAG edges and root execution status without reading generator internal propagation notes.
- **5 Benchmark Questions per Scenario** (each mapped to an explicit `evidence_panel` and Draft 2020-12 JSON Schema with `abstain: boolean`):
  1. `Q_ROOT_CAUSE` (`root_cause_identification` → `execution_timeline`)
  2. `Q_FAILURE_MECHANISM` (`fault_signature_discrimination` → `data_health`)
  3. `Q_AFFECTED_NODES` (`dependency_impact_analysis` → `pipeline_topology`)
  4. `Q_EXECUTION_STATUS` (`operational_state_extraction` → `execution_timeline`)
  5. `Q_IMPACTED_CONSUMERS` (`business_impact_analysis` → `business_impact`)

### D. 3-Layer Validation Gate & 6/6 Mutation Self-Proof (`src/pipeforge/validation/`)
1. `validate_scenario`: Verifies DAG acyclicity (Kahn topological checks), declared topology invariants, finite metrics, propagation semantics, and strict chronological causality (`downstream.started_at >= upstream.ended_at`).
2. `validate_visual_answerability`: Verifies every question's decisive evidence is actually present on the board.
3. `audit_renderer_geometry`: Checks normalized bounding boxes to guarantee zero node overlaps (`overlaps=[]`) and zero out-of-bounds cards.
4. `run_validator_mutation_proof`: Intentionally breaks scenarios in 6 ways and proves validators reject **6 / 6** injected defects.

### E. Signature Differentiator: Incident Twin Challenges (`src/pipeforge/twins/`)
Holds pipeline topology and seed constant while mutating one evidence dimension (`3` twin families × `3` topologies = **9 Twins/seed**):
1. **`cause_change`:** Same failed transform node (`transform_orders`), switches fault from `schema_drift` to `transformation_failure` — diagnosis *must change* purely from Panel `03`.
2. **`evidence_removal`:** Removes causal signals & consumer impacts — model *must honestly abstain* (`abstain: true, answer: null`) instead of hallucinating.
3. **`distractor`:** Injects benign within-bounds upstream signal telemetry — diagnosis *must remain invariant*.

### F. Multimodal Evaluation & Schema Verification (`src/pipeforge/evaluation/`, `reporting/`)
- Enforces **Draft 2020-12 JSON Schema** validation (`additionalProperties: false`, `abstain` support) on every response.
- **Adapters:**
  - `CausalEvidenceAdapter` (deterministic evidence-grounded reference baseline)
  - `SurfaceSymptomAdapter` (intentionally naive shortcut baseline proving Twin discrimination)
  - `GeminiVisionAdapter` (live REST VLM adapter; default `gemini-3.5-flash-lite`, configurable `GEMINI_MODEL`)
  - `OpenAIVisionAdapter` (live REST VLM adapter; default `gpt-4o-mini`)
- **6× Batching Optimization (`runner.py` + `adapters.py`):** Batches all 5 questions per board image (`answer_questions`), scopes Twins to `Q_FAILURE_MECHANISM`, and caches shared Twin baselines (`twin_base_cache`), cutting live API usage from **150 calls down to 24 calls** per full benchmark matrix run, with retry/backoff (`429/5xx/TimeoutError`) and daily-quota fast-fail.

### G. PipeSight Ops Interactive Studio (`app/streamlit_app.py` — 8 Workspace Tabs)
- **Visual Craft & Brand:** Animated dynamic SVG pipeline-to-sight mark (`_dynamic_logo_svg`, [pipesight-mark.svg](file:///D:/SpendRule/innodata/PipeForge/assets/pipesight-mark.svg)), Navy/Teal executive KPI cards, **`?` hover self-explanation markers** (`ps-tip` dark popovers + `help` tooltips) everywhere.
- **Sidebar Controls:** Scenario Builder (`FaultType`, `TopologyType`, `Seed` + `Randomize`), 4 Quick Matrix Presets, **Cache & Render Speed** controls (`Fast Interactive 130 DPI` vs `Hi-Res Export 220 DPI`, `Warm All 4 Presets` button, `@st.cache_data` TTL/bounds, `Clear Cache`, `Print Page`).
- **8 Workspace Tabs:**
  1. `Workbench`: Custom HTML/SVG pan/zoom/clickable DAG canvas (`app/components/pipeline_canvas.py`), **Dynamic Execution Replay** (`◀ Prev` / `Next ▶` / slider), Synchronized Evidence Explorer, Validation Gate, Full-Resolution PNG Board view.
  2. `Model Task`: Strict model-only workspace (shows PNG board + Question Spotlight + JSON schema + `Abstain` toggle; **zero ground truth / oracle keys**).
  3. `Evaluator`: Independent oracle scorecard, Question-to-Evidence Panel Spotlight, **Run Validator Mutation Proof (`6/6`)**.
  4. `Incident Twins`: Side-by-side baseline vs. variant board diff inspector + Twin Suite ZIP download.
  5. `Benchmark`: One-click 12-Scenario + 9-Twin runner, Altair comparison charts, optional live Gemini/OpenAI API key runner, JSON/Markdown report download.
  6. `Execution Trace`: Full chronological event audit table.
  7. `Ask PipeSight`: Interactive conversational assistant (`Plain-English (Non-Technical)` vs `Technical & Benchmark Detail` toggle, 6 one-click quick questions, `st.chat_input`) explaining failures and metrics cleanly to non-technical judges/visitors.
  8. `Audit & Export`: Manifest and downloadable **7-Artifact Benchmark Package ZIP** (`incident_board.png`, `scenario.json`, `questions.json`, `ground_truth.json`, `evidence_map.json`, `metadata.json`, `validation.json`).

---

## 3. Verified Quantitative Metrics & Empirical Findings (`seed=4201`)

### A. Automated Verification & Docker Reproducibility
- **Standardized Docker Run (`docker compose run --rm verify`):**
  - Container image `pipeforge-pipesight:latest` (`python:3.14-slim`) built and executed cleanly.
  - Static Lint (`ruff check . app scripts`): **`All checks passed!`** (`0` errors)
  - Offline Test Suite (`pytest -q`): **`124 passed in 60.77s`** inside Docker (`77.96s` locally) — includes Streamlit `AppTest` UI & anti-leakage tests, zero network/credential dependencies.
  - Visual Review Matrix (`scripts/generate_visual_review.py`): **`Generated 12 boards; all_valid=True`**
  - Submission Bundle & Mutation Proof (`scripts/build_submission_bundle.py`): `sample_task_pf_ing_000042`, `sample_twin_suite_linear_4201`, **`mutations=6/6`**

### B. Benchmark Leaderboard (12 Scenarios / 60 Base Questions + 9 Incident Twins)

| Adapter | Base Accuracy (`60 Qs`) | Schema Validity | Incident Twins (`9`) | `cause_change` (`3`) | `evidence_removal` (`3`) | `distractor` (`3`) | Key Insight |
|---|---:|---:|---:|---:|---:|---:|---|
| **`CausalEvidenceAdapter`** | **100.0%** (`60/60`) | 100.0% | **100.0%** (`9/9`) | 100.0% | 100.0% | 100.0% | Reference reasoning ceiling |
| **`GeminiVisionAdapter` (`gemini-3.5-flash-lite`, post-fix)** | **100.0%** (`60/60`) | 100.0% | **100.0%** (`9/9`) | 100.0% | 100.0% | 100.0% | Passes when visual hierarchy & schema are clean |
| *`GeminiVisionAdapter` (initial run pre-fix)* | *98.3%* (`59/60`) | *100.0%* | *88.9%* (`8/9`) | *66.7%* (`2/3`) | *100.0%* (`3/3`) | *100.0%* (`3/3`) | Exposed dependency miss (`11/12`), 1 Twin schema fault, & header leakage |
| **`SurfaceSymptomAdapter`** | **95.0%** (`57/60`) | 100.0% | **0.0%** (`0/9`) | **0.0%** | **0.0%** | **0.0%** | Proves shortcut models look strong (`95%`) until Twins expose zero causal reasoning |

### C. Key Engineering & Model Discoveries (High Value for Judges!)
1. **Prompt-Leakage Discovery via Live VLM Rationale Audit:** During live Gemini evaluation, inspecting the model's rationale revealed it quoted `"and the panel header also indicates 'Transformation Failure'"` from the top-right PNG banner. We stripped the fault category from the model-facing PNG header, regenerated all artifacts, and re-verified `100.0%` on leak-free boards.
2. **Validator Mutation Testing (`6 / 6` Caught):** Caught `MUT-01-TOPOLOGY-MISMATCH`, `MUT-02-WRONG-EXECUTION-STATUS`, `MUT-03-CHRONOLOGY-VIOLATION`, `MUT-04-NONFINITE-SIGNAL` (`NaN`), `MUT-05-UNANSWERABLE-BOARD`, and `MUT-06-NODE-BOX-COLLISION`.
3. **Renderer & Quota Refinements:** Fixed timeline label Y-axis collisions (`_draw_timeline`), tightened signal badge spacing (`_draw_signals`), and reduced live VLM evaluation calls by **6.25× (`150` → `24`)**.

---

## 4. Slide-by-Slide Content Mapping (Matches Attached 11-Slide Template)

> **Instructions for Gemini:** Generate polished slide copy, visual callouts, and speaker notes strictly matching each slide title of the attached Innodata AI Hackathon template below. Replace all generic Track 1 wording (`Harbor`, `Claude Code`, `reference code`).

### Slide 1 — Title Slide
- **Team Name:** `[Enter Your Team Name]`
- **Team Leader Name:** `[Enter Your Name]`
- **Problem Statement:** **Track 2 (Visual Task Factory) — PipeForge / PipeSight Ops:** Can multimodal AI models diagnose enterprise data-pipeline root causes, blast radius, and counterfactual evidence shifts solely from visual operational boards rather than superficial status-label shortcuts?

### Slide 2 — Brief about the Idea
- **Headline:** *We don't just test what AI sees. We test how AI reasons.*
- **Clean Track 2 Summary:** **PipeForge / PipeSight Ops** is a deterministic, containerized benchmark factory that generates enterprise data-pipeline incident graphs (`4 faults × 3 topologies`), renders leak-free 4-panel visual evidence boards, computes independent BFS oracle ground truth, builds counterfactual **Incident Twin Challenges**, validates every task with 6-case mutation self-proofs, and benchmarks naive vs. live multimodal VLMs (`Gemini Vision` / `OpenAI Vision`).

### Slide 3 — Opportunity & USP (Differentiation)
- **How different from existing dashboard QA:** Most visual benchmarks test single-chart extraction or leak answers via labels, letting shortcut models score ~95%. PipeForge introduces **Incident Twin Challenges** where superficial symptom matchers collapse from **95.0% → 0.0%**, separating genuine causal reasoning from guesswork.
- **How it solves the problem:** Every incident enforces topology causality, cross-panel evidence synthesis (`Topology + Timeline + Data Health + Business Impact`), explicit `abstain` scoring when evidence is stripped, and strict isolation between `Model-Facing Task` and `Evaluator Oracle`.
- **Core USPs:**
  1. Seeded zero-LLM deterministic generation (`100%` repeatable in Docker)
  2. Independent BFS oracle decoupled from generator logic
  3. Automated 3-layer validation + **6/6 Mutation Testing Proof**
  4. **Incident Twins** (`Cause Change`, `Evidence Removal`, `Distractor`)
  5. **PipeSight Ops Studio** with pan/zoom canvas & non-technical **`Ask PipeSight`** Q&A guide

### Slide 4 — List of Features Offered
*(Pair with visual icons/screenshots from `visual_review/` & Studio tabs)*
1. **Configurable `4×3` Incident Matrix Factory** (`ingestion_failure`, `schema_drift`, `transformation_failure`, `data_quality_anomaly` × `linear`, `branching`, `multi_source_convergence`).
2. **Leak-Free 4-Panel `3300×2200` Board Renderer** (`Pipeline Topology`, `Execution Timeline`, `Data Health Signals`, `Business Impact`).
3. **Counterfactual Incident Twin Suite** (`9` controlled twins/seed testing cause shift, abstention, and distractor invariance).
4. **3-Layer Verification + `6/6` Mutation Self-Proof** (`scenario_structure`, `execution_consistency`, `visual_answerability`, `renderer_geometry`).
5. **Integrated Benchmark Runner & Leaderboards** (`Draft 2020-12` JSON schema verification, `CausalEvidence`, `SurfaceSymptom`, `GeminiVision`, `OpenAIVision` with 6× API call batching).
6. **PipeSight Ops 8-Tab Interactive Studio** (Interactive Canvas + Replay, Strict Model/Evaluator Split, `Ask PipeSight` chat explainer, Dual-DPI Cache Controls, 7-Artifact ZIP Export).

### Slide 5 — Process Flow Diagram *(Render using Mermaid Spec A in Section 5)*
- **Caption:** `(Fault, Topology, Seed)` enters the deterministic causal engine → spawns **12 Base Scenarios + 9 Incident Twins** → splits cleanly between **Leak-Free Model Package (`incident_board.png` + `questions.json` + JSON Schema)** and **Independent BFS Oracle (`ground_truth.json`)** → passes **3-Layer Validation Gate (`6/6` Mutation-Proven)** → evaluates baseline & live VLM adapters → outputs JSON/Markdown reports & 7-Artifact ZIPs.

### Slide 6 — Wireframes / Studio Interface Highlights
*(Capture or frame the 4 hero screens of `PipeSight Ops` at `http://localhost:8501`)*
- **CLI + Docker Interface:** Single-command verification (`docker compose run --rm verify`) & benchmark runner (`scripts/run_benchmark.py --seed 4201`).
- **8-Tab Executive Studio (`PipeSight Ops`):**
  1. Navy/Teal Command Header (animated telemetry logo) + 5 KPI Cards with `?` hover tooltips.
  2. **Workbench:** Pan/zoom interactive DAG canvas + chronological **Dynamic Execution Replay** + Synchronized Evidence Explorer.
  3. **Model Task vs. Evaluator:** Isolated submission workspace (`0` oracle keys) vs. independent oracle scorecard + live `6/6` Mutation Proof trigger.
  4. **Incident Twins & Ask PipeSight:** Side-by-side counterfactual board diff matrix + Plain-English Q&A guide for non-technical stakeholders.

### Slide 7 — Architecture Diagram *(Render using Mermaid Spec B in Section 5)*
- **Caption:** Layered modular Python architecture inside `src/pipeforge/` showing strict isolation boundaries (Domain & Generator → Centralized Design Tokens & 4-Panel Renderer → Independent BFS Oracle → 3-Layer Validators & Mutation Suite → Twin Generator → Batched Evaluation Runner & Adapters → Streamlit 8-Tab Studio → Standardized `python:3.14-slim` Docker container).

### Slide 8 — Technologies Used *(Replace Track 1 Template Placeholders)*
- **Core Language & Modeling:** `Python 3.14`, `Pydantic v2`, `NetworkX` (DAG causality, Kahn topological sort, BFS oracle)
- **Visual & Schema Stack:** `Matplotlib` (`Agg` headless vector rendering), `Pillow`, `jsonschema` (Draft 2020-12 strict validation)
- **Interactive UI Studio:** `Streamlit` (with custom HTML/SVG pan-zoom canvas component, CSS tooltips, bounded `@st.cache_data`, `Ask PipeSight` conversational explainer), `Altair`, `Pandas`
- **Live VLM Evaluation Adapters:** `Gemini Vision REST API` (`gemini-3.5-flash-lite` via `GEMINI_API_KEY`), `OpenAI Vision API` (`gpt-4o-mini` via `OPENAI_API_KEY`)
- **Quality, CI & Packaging:** `Docker` + `Docker Compose` (`python:3.14-slim`), `pytest` (`124` automated offline tests incl. `AppTest`), `Ruff` linter
- **Declared Development Tooling:** Antigravity AI coding assistant (development-time refactoring, UI polish, and verification)

### Slide 9 — Estimated Implementation Cost *(Replace Track 1 Template Placeholders)*
- **Generation, Validation & UI Cost: \$0 (Zero Runtime API Cost):** 100% open-source local/Docker deterministic Python stack (`python:3.14-slim`) generates unlimited scenarios, PNG boards, Twins, and runs all 124 tests completely offline.
- **VLM Benchmark Run Cost (~24 calls/matrix = ~\$0 / < \$0.05 per full seed):** Batching 5 questions per board image and caching shared Twin baselines slashed API usage from **150 calls → 24 calls** per full 12-scenario + 9-twin sweep, enabling full `gemini-3.5-flash-lite` matrix verification even on free-tier/low-credit event API keys.

### Slide 10 — Deliverables & Hackathon Requirements Proof
- **Runnable Source Code:** Clean modular repo + `Dockerfile` + `docker-compose.yml` (`124 passed in 60.77s` inside Docker; `ruff` 0 errors).
- **Sample Task Outputs & Model Findings:** Exportable 7-artifact ZIPs (`datasets/generated/sample_task_pf_ing_000042/`), Twin suite (`sample_twin_suite_linear_4201/`), and verified benchmark findings (`Causal` `100%`/`100%`, `Gemini 3.5 Flash Lite` `98.3% -> 100%` post-fix, `Surface-Symptom` `95% -> 0%` collapse).
- **Validation Evidence:** Complete test logs, prompt-leakage fix evidence, geometry audit, and **`6/6` Validator Mutation Proof** (`docs/VALIDATION_EVIDENCE.md`).
- **Technical Documentation & Live Demo:** `docs/TECHNICAL_EXPLANATION.md`, `docs/SUBMISSION_BRIEF.md`, `README.md`, and interactive Docker-hosted walkthrough.

### Slide 11 — Closing ("Thank You")
- **Tagline Reminder:** *PipeForge / PipeSight Ops — "We don't just test what AI sees. We test how AI reasons."*
- **Footer Link Placeholder:** GitHub Repo (`https://github.com/Nagarajan-26/pipeforge`) · Track 2: Visual Task Factory.

---

## 5. Exact Diagram Specifications for Gemini (Process Flow & Architecture)

Ask Gemini to render clean executive diagrams using the exact specs below (using our brand palette: Navy `#101D32`, Dark Panel `#192B43`, Teal `#19A7A1`, Light Canvas `#E9EFF6`, Semantic Red/Amber/Green).

### Diagram A — End-to-End Process Flow (For Slide 5)

```mermaid
flowchart LR
    A["1. Inputs<br/>FaultType x TopologyType x Seed"] --> B["2. Causal Engine<br/>DAG + Events + Signals + Impacts"]
    B --> C["3. Leak-Free Renderer<br/>4-Panel PNG (3300x2200)<br/>Header Omitting Fault Name"]
    B --> D["4. Independent BFS Oracle<br/>ground_truth.json (Isolated)"]
    B --> E["5. Incident Twin Mutator<br/>Cause Change / Removal / Distractor"]
    C & D --> F["6. 3-Layer Validation Gate<br/>Structure + Visual + Geometry Audit<br/>(6/6 Mutation-Proven)"]
    F & E --> G["7. Evaluation Runner<br/>Schema Check (Draft 2020-12)<br/>Batched 24-Call VLM & Baselines"]
    G --> H["8. Outputs & Studio UI<br/>Leaderboard + 7-Artifact ZIP<br/>PipeSight Ops + Docker Verify"]
```

### Diagram B — Layered System Architecture (For Slide 7)

```mermaid
flowchart TB
    subgraph DOCKER["Standardized Docker Runtime (python:3.14-slim)"]
        subgraph CORE["Deterministic Factory Core (src/pipeforge)"]
            M["models/ (Pydantic Schemas)"] --> G["generator/ (4 Faults x 3 Topologies)"]
            T["design_tokens.py (Unified Theme)"] --> R["renderer/ (4-Panel Matplotlib PNG)"]
            G --> R
            G --> O["oracle/ (Independent BFS Ground Truth)"]
            G --> Q["questions/ (5 Schema-Backed Tasks + Abstain)"]
            G & R --> TW["twins/ (Counterfactual Suite + Packaging)"]
            G & R & Q --> VAL["validation/ (Kahn Causal + Visual Contract + Geometry + 6/6 Mutation Proof)"]
        end
        subgraph EVAL["Evaluation & Reporting Boundary"]
            VB["Visible Board Isolator (Zero Oracle Keys)"] --> RUN["evaluation/runner.py (Batched Per-Board + Cache)"]
            AD["Adapters: Causal | Surface | Gemini 3.5 | OpenAI"] --> RUN
            O --> RUN
            RUN --> REP["reporting/ (JSON + Markdown Leaderboards)"]
        end
        subgraph UI["PipeSight Ops Studio (app/streamlit_app.py)"]
            NAV["8 Tabs: Workbench | Model Task | Evaluator | Twins | Benchmark | Trace | Ask PipeSight | Export"]
            CAN["components/pipeline_canvas.py (Interactive Pan/Zoom SVG Canvas)"]
            CACHE["Bounded Cache (130/220 DPI + Warm 4 Presets) + Hover Tooltips + Ask PipeSight"]
        end
    end
```

---

## 6. Scene-by-Scene 3-Minute Demo Video Script & Production Plan

**Setup before recording (`1280×720` or `1920×1080` screen capture):**
1. Run `docker compose up studio` and open `http://localhost:8501`.
2. Click **Warm All 4 Presets** in the sidebar beforehand so every tab transition in the video is instant (`0` lag). Keep a terminal window open beside/behind the browser ready to show `docker compose run --rm verify`.

| Time | Screen / Action | Exact Narration Key Points |
|---|---|---|
| **0:00 – 0:25** | Show Slide 1 title + switch to `http://localhost:8501` **Workbench** (`Seed 42`, `Ingestion · Linear`) | *"Enterprise data incidents span topology, execution timelines, health signals, and business dashboards. Standard AI benchmarks only test OCR — letting shortcut models guess from status colors. PipeForge and PipeSight Ops solve this with a deterministic, leak-free Visual Task Factory."* Highlight dynamic animated logo, KPI `?` hover tooltips, and green validation badges (`5/5 PASS`, `VISUAL CONTRACT PASS`). |
| **0:25 – 0:55** | Switch preset to **Quality · Convergence** or **Schema Drift · Linear**. Click nodes on interactive canvas, toggle Lineage Highlight, scrub **Dynamic Execution Replay** (`◀ Prev` / `Next ▶`), open **Full-Resolution Benchmark Board (PNG Artifact)**. | *"Here is our live pan/zoom topology canvas. Stepping through chronological replay shows fault propagation in real time. Switching tabs shows the exact leak-free 4-panel PNG passed to multimodal models — notice the banner intentionally hides the ground-truth fault label."* |
| **0:55 – 1:30** | Click **Model Task** tab → point out zero oracle exposure badge → submit one answer with Draft 2020-12 schema → switch to **Evaluator** tab → click **Run Validator Mutation Proof**. | *"To eliminate data leakage, Model Task exposes only the image, question, and Draft 2020-12 JSON Schema. Moving to Evaluator, our independent BFS oracle scores responses, and live Mutation Self-Proof injects 6 synthetic bugs—from NaN metrics to colliding boxes—catching 6 out of 6 automatically."* |
| **1:30 – 2:10** | Click **Incident Twins** tab → toggle `cause_change`, `evidence_removal`, and `distractor` → inspect side-by-side PNG diff. | *"Our key differentiator is Incident Twins. Holding topology constant: Cause Change shifts only Panel 3 metrics; Evidence Removal strips signals so honest models must abstain; Distractor adds healthy noise. Models relying on shortcuts fail completely here."* |
| **2:10 – 2:40** | Click **Benchmark** tab → run **12-Scenario + 9-Twin Suite** → show comparison table/chart (`Causal 100%`, `Gemini 3.5 Flash Lite 100%` leak-free vs `Surface-Symptom 95% -> 0%`) → click **Ask PipeSight** tab and click `Explain this failure simply`. | *"Across 60 base questions and 9 Twins, shortcut matching drops from 95% to 0% on Twins, while batched Gemini 3.5 Flash Lite hits 100% using just 24 API calls. Non-technical reviewers can also use Ask PipeSight for plain-English explanations."* |
| **2:40 – 3:00** | Click **Audit & Export** (show 7-artifact manifest + ZIP button) → quick cut to terminal showing `docker compose run --rm verify` (`All checks passed!`, `124 passed in 60.77s`, `mutations=6/6`). | *"Everything exports as a 7-artifact verifiable package and runs identically in Docker—passing Ruff, 124 offline tests, and 6/6 mutation checks in one command. PipeSight Ops: we don't just test what AI sees, we test how AI reasons."* |

---

## 7. Pre-Submission Gap Audit (Checklist of Potential Pitfalls)

Check these 4 small items before final portal upload:
1. **GitHub Artifact Visibility (`.gitignore`):** `.gitignore` currently ignores `reports/*` and `datasets/generated/*`. That is clean for lightweight code repos if judges run `docker compose run --rm verify`, OR if you want judges inspecting sample outputs/leaderboards directly on GitHub without running Docker, force-stage curated snapshots (`git add -f reports/*.md datasets/generated/...`) — **never stage `.env`**.
2. **Screenshots for Slides 4 & 6:** Open `http://localhost:8501` and grab 4 crisp captures (`Workbench Canvas`, `Incident Twins Diff`, `Benchmark Chart`, `Ask PipeSight`) plus attach [visual_review/schema_drift_multi_source_convergence.png](../visual_review/schema_drift_multi_source_convergence.png) so Gemini or your slide editor can place real high-DPI visuals instead of stock clip-art.
3. **Track 1 Terminology Scrub:** Double-check your final PPT text contains **zero** mentions of `Harbor`, `pallets/click`, `zod`, `jsoncpp`, or `Claude Code API`.
4. **Team Info:** Fill in `[Team Name]` and `[Team Leader Name]` on Slide 1.

---

## 8. Copy-Paste Prompt to Give Google Gemini

```text
I am submitting my Track 2 (Visual Task Factory) project — PipeForge / PipeSight Ops — to the Innodata AI Hackathon 2026.

I have attached:
1. `GEMINI_DECK_AND_DEMO_MASTER_PACK.md` (the single source of truth containing 100% verified metrics, features, architecture, and exact 11-slide mappings)
2. The official 11-slide Innodata AI Hackathon presentation template PDF.

Strict Rules:
- Only state metrics, features, tools, and architectures present in `GEMINI_DECK_AND_DEMO_MASTER_PACK.md`. Do NOT invent numbers or features.
- Our project is STRICTLY Track 2 (Visual Task Factory). Remove ALL Track 1 template placeholders (`Harbor framework`, `Claude Code API`, `reference code`, `fail_to_pass`, `click/zod/jsoncpp`) and use PipeForge's exact verified Track 2 content instead.

Please produce:
1. Final presentation text (headlines, concise bullets, visual placement notes, and speaker notes) for all 11 slides matching the exact official template structure.
2. Clean SVG/vector or high-resolution visual layout specs (using our palette: Navy #101D32, Teal #19A7A1, Light Canvas #E9EFF6) for the Slide 5 Process Flow Diagram and Slide 7 System Architecture Diagram.
3. A polished 3-minute demo video voiceover & shot-list script matching my screen transitions across `http://localhost:8501` and Docker verification.
```
