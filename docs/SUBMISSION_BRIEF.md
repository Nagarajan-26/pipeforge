# PipeForge / PipeSight Ops — Hackathon Submission Brief & Demo Guide

## 1. Prototype Brief (Track 2: Visual Task Factory)

**Problem:** Multimodal AI models often extract text and status labels from enterprise dashboards correctly, yet fail causal root-cause diagnosis, counterfactual sensitivity, and abstention when decisive evidence is missing.

**Solution:** **PipeForge** (**PipeSight Ops**) is a deterministic visual benchmark factory for enterprise data-pipeline incidents. For any `(seed, fault_type, topology)`, it generates a causal incident DAG, renders a validated 4-panel visual board (`3300×2200` PNG), derives reference answers from an **independent BFS oracle**, audits visual answerability & box geometry, and generates **Incident Twin Challenges** (`cause_change`, `evidence_removal`, `distractor`) that expose superficial pattern matching.

**Empirical Proof:** On the 12-scenario matrix (`60` questions) + `9` controlled Incident Twins (`seed=4201`), a superficial `Surface-Symptom Baseline` achieves **95.0%** base accuracy but collapses to **0.0%** on Incident Twins, whereas the `Causal Evidence Baseline` achieves **100.0%** on both.

---

## 2. 3-Minute Live Demo Script

1. **0:00 – 0:30 | The Problem & Command Header**
   - Open `PipeSight Ops` (`streamlit run app/streamlit_app.py`).
   - Point out the deterministic configuration (`Seed 42`, `Ingestion Failure`, `Linear`) and semantic validation pills (`5/5 PASS`, `VISUAL CONTRACT PASS`).
2. **0:30 – 1:15 | Interactive Canvas, Replay & Evidence Synchronization**
   - Scrub the **Dynamic Execution Replay** (`◀ Prev` / `Next ▶`) to watch fault propagation unfold chronologically across the DAG.
   - Click nodes directly on the pan/zoom canvas and toggle **Highlight Lineage** to see the **Synchronized Evidence Explorer** update dependencies, threshold bars, and consumer SLA impacts.
   - Switch to **Full-Resolution Benchmark Board (PNG Artifact)** to show the crisp 4-panel image handed to evaluated VLMs.
3. **1:15 – 1:55 | Strict Model-Facing vs. Evaluator Separation**
   - Open **Model-Facing Task**: show zero ground-truth exposure, Draft 2020-12 JSON Schema, and the `Abstain` option. Submit one answer (`schema_validated`).
   - Switch to **Evaluator Workspace**: show the independent oracle scorecard, **Question-to-Evidence Panel Spotlight**, and run **Validator Mutation Self-Proof (`6/6` defects caught)**.
4. **1:55 – 2:35 | Incident Twins & Benchmark Runner (The Differentiator)**
   - Open **Incident Twins**: switch between `Cause Change` (`Schema Drift` vs `Transformation Failure`), `Evidence Removal` (expected: `abstain`), and `Distractor`, highlighting the **Counterfactual Diff Matrix**.
   - Open **Benchmark Runner**: run the **12-Scenario + 9-Twin Suite** to show the live comparison chart (`95.0%` base / `0.0%` twin vs `100.0%` / `100.0%`) and exportable reports.
5. **2:35 – 3:00 | Reproducible 7-Artifact Package**
   - Open **Audit & Export** to show the 7-file deterministic bundle ready for any benchmark pipeline.

---

## 3. Official Deck Slide Outline (Aligned to Judging Weights)

1. **Title & Hook**: *"We don't just test what AI sees. We test how AI reasons."*
2. **The Enterprise Multimodal Gap**: Why OCR/chart QA != causal incident diagnosis.
3. **System Architecture**: Scenario Factory -> Topology Renderer -> Independent BFS Oracle -> Kahn + Geometry Validators -> Twins -> Evaluation Runner.
4. **Meaningful Variation (20%)**: `4 Faults × 3 Topologies` + `3 Incident Twin Families`.
5. **Validity & Validation Proof (25%)**: Independent oracle + `6/6` Mutation Proof + non-overlapping geometry audit + `122` automated tests.
6. **Live Demo & Empirical Findings (25% + 15%)**: `95.0% -> 0.0%` collapse of surface symptom matching on twins (+ live VLM run results if executed).
7. **Practical Impact & Roadmap**: Reusable local-first factory, extensible to custom enterprise DAGs and additional VLM providers.
