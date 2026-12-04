# PipeForge / PipeSight Ops
## Project Master Brief — Autonomous Engineering Handoff

**Project identity:** PipeForge  
**Product identity:** PipeSight Ops  
**Competition:** Innodata AI Hackathon 2026  
**Track:** Visual Task Factory  
**Project owner:** Solo developer  
**Document date:** 27 November 2026  
**Prototype submission deadline:** 6 December 2026  
**Grand finale:** 20 December 2026, New Delhi  
**Repository:** https://github.com/Nagarajan-26/pipeforge

---

# 1. Problem Statement & Vision

## 1.1 Problem statement

Enterprise data operations rely on multiple interconnected systems, including ingestion pipelines, transformations, datasets, quality checks, reporting layers and downstream business consumers.

When an incident occurs, its evidence is distributed across multiple operational signals:

- Pipeline dependencies and topology.
- Execution history and state transitions.
- Data-quality metrics.
- Data freshness and row counts.
- Schema versions and anomalies.
- Downstream business impact.

Understanding the actual root cause requires reasoning across these different evidence sources rather than interpreting a single chart, alert or dashboard.

Multimodal AI models may successfully extract individual visual labels and values but still fail to reconstruct the actual incident, understand dependencies, distinguish correlation from causation, determine the blast radius or recognize when the available evidence is insufficient.

There is a need for a controlled, reproducible benchmark that evaluates whether multimodal AI systems can genuinely reason about enterprise data-pipeline incidents from visual evidence.

## 1.2 Product vision

PipeSight Ops is a Visual Reasoning Benchmark Studio that generates, validates and evaluates synthetic enterprise data-pipeline incident scenarios.

It creates visually rich incident boards containing multiple interconnected evidence panels and tests whether multimodal AI models can correctly interpret them.

The platform must evaluate more than visual extraction. It must test:

1. Root-cause identification.
2. Dependency and topology understanding.
3. Execution-state reasoning.
4. Temporal reasoning.
5. Downstream impact identification.
6. Evidence-grounded explanations.
7. Counterfactual consistency.
8. Appropriate abstention when decisive evidence is unavailable.

## 1.3 Core benchmark question

"Can a multimodal AI model correctly diagnose an enterprise data incident when evidence is distributed across pipeline dependencies, execution history, data-quality signals, freshness metrics and business-impact indicators?"

## 1.4 Product positioning

PipeSight Ops is a benchmark factory, not a production incident-management or remediation platform.

It must demonstrate a reusable engineering pipeline that:

- Generates synthetic scenarios.
- Renders controlled visual evidence.
- Generates benchmark questions.
- Produces independently verifiable reference answers.
- Validates task quality.
- Introduces controlled visual mutations.
- Evaluates multimodal model responses.
- Produces reproducible performance results.

Product tagline:

**"We don't just test what AI sees. We test how AI reasons."**

Alternative product messaging used in the interface:

"See the incident. Test the reasoning."

## 1.5 Differentiation

Do not claim that generic graph reasoning, multi-hop reasoning, evidence grounding, dashboard QA, counterfactual reasoning or root-cause analysis are individually novel.

The defensible contribution is their integration into a focused benchmark engineering system combining:

- Enterprise data-pipeline operational semantics.
- Multi-panel visual evidence.
- Controlled causal incident scenarios.
- Independent answer verification.
- Cause-changing incident twins.
- Evidence-removal and distractor mutations.
- Explicit answerability and abstention evaluation.
- Reproducible generation and evaluation.

Position this as a focused benchmark engineering contribution rather than claiming it is the first system of its kind.

---

# 2. Target Users & User Flows

## 2.1 Primary personas

### Persona A — Benchmark Engineer

Responsible for creating benchmark scenarios and validating their quality.

Needs:
- Generate reproducible incidents.
- Select fault category and topology.
- Inspect generated visual boards.
- Review questions and expected evidence.
- Verify oracle correctness.
- Export complete benchmark packages.

### Persona B — Multimodal AI Evaluator

Uses generated scenarios to assess a vision-language model.

Needs:
- Access model-facing task descriptions.
- View incident-board images.
- Submit structured model responses.
- Inspect evaluation results.
- Compare model capabilities across fault types and topologies.
- Measure abstention and counterfactual consistency.

### Persona C — Data Engineering / Platform Engineer

Reviews whether scenarios represent realistic enterprise operational problems.

Needs:
- Understand pipeline dependencies.
- Interpret execution events.
- Inspect health metrics.
- Trace affected downstream datasets and consumers.
- Assess whether a diagnosis is supported by the visible evidence.

### Persona D — Hackathon Judge / Technical Reviewer

Evaluates the engineering quality and practical relevance of the product.

Needs:
- Understand the problem immediately.
- Explore a representative scenario.
- See the visual task-generation workflow.
- Inspect validation evidence.
- Understand why the benchmark is different.
- See meaningful evaluation results rather than decorative dashboards.

## 2.2 Primary user journey

1. Open PipeSight Ops.
2. Navigate to Scenario Builder.
3. Select scenario seed.
4. Select incident category.
5. Select pipeline topology.
6. Generate incident.
7. Inspect the generated incident summary.
8. Explore the interactive pipeline canvas.
9. Select pipeline nodes and inspect associated evidence.
10. Review execution history.
11. Inspect health signals and business impact.
12. Open the model-facing task contract.
13. Submit or inspect a structured answer.
14. Run independent evaluation.
15. Inspect validation and scoring results.
16. Compare incident twins.
17. Export the complete benchmark task package.

## 2.3 Important workflow separation

There must be two logically separate experiences.

**Model-facing workspace**
- Incident-board image.
- Benchmark question.
- Permitted evidence.
- Expected response schema.
- No ground truth or answer key.

**Evaluator-facing workspace**
- Reference answers.
- Evidence map.
- Oracle results.
- Validation results.
- Model response.
- Scoring and explanation.

The model-facing experience must never leak ground-truth answers.

---

# 3. Functional Requirements (MVP vs. Future)

## 3.1 In-Scope — Must-Haves

### A. Scenario Builder

Required inputs:
- Scenario seed.
- Incident category.
- Pipeline topology.

Supported fault categories:

1. INGESTION_FAILURE
2. SCHEMA_DRIFT
3. TRANSFORMATION_FAILURE
4. DATA_QUALITY_ANOMALY

Supported topologies:

1. LINEAR
2. BRANCHING
3. MULTI_SOURCE_CONVERGENCE

This produces 12 basic fault/topology combinations.

Scenario generation must be deterministic for a given seed and configuration.

### B. Visual Incident Board

Every generated board must contain four evidence areas:

1. Pipeline topology.
2. Execution timeline.
3. Data health signals.
4. Business impact.

The visual board must contain enough visible information to answer its benchmark questions.

Hidden metadata must not be the only source of an answer.

The board must be readable at normal desktop viewing sizes.

### C. Question Factory

Generate questions covering:

- Root-cause identification.
- Affected pipeline nodes.
- Downstream impact.
- Execution ordering.
- Health-signal interpretation.
- Recovery ordering where applicable.
- Evidence sufficiency.

Question wording must be precise and unambiguous.

A question must not assume that the presence of a FAILED or PARTIAL execution status alone proves the root cause.

### D. Independent Oracle

Generate reference answers independently of the evaluated model.

The oracle must derive answers from scenario data and graph semantics.

The oracle must not rely on the model's answers.

### E. Validation Engine

Validate:

- Scenario integrity.
- Graph structure.
- Execution consistency.
- Signal consistency.
- Business-impact consistency.
- Oracle consistency.
- Visual answerability.
- Twin consistency.
- Mutation detection.

### F. Incident Twin Challenge

Three mutation families:

1. Cause-changing twin.
2. Evidence-removal twin.
3. Distractor twin.

**Cause-changing twin:** Change the actual root cause while preserving similar downstream symptoms.

**Evidence-removal twin:** Remove decisive visual evidence so the appropriate answer becomes insufficient evidence / abstention.

**Distractor twin:** Change unrelated evidence while the correct diagnosis should remain stable.

The validator must independently verify the expected changes or invariance.

### G. Evidence Explorer

Must allow:
- Pipeline node selection.
- Upstream dependency inspection.
- Downstream dependency inspection.
- Execution-event inspection.
- Associated health-signal inspection.
- Business-impact inspection.

### H. Model-Facing Task Contract

Must support:
- Question selection.
- Task description.
- Permitted evidence references.
- Expected response schema.
- Structured response input.
- Submission.
- Schema validation.
- Independent evaluator comparison.

This must be functional, not a static explanatory text panel.

### I. Task Export

Each generated task package must contain:

- scenario.json
- incident_board.png
- questions.json
- ground_truth.json
- evidence_map.json
- validation.json
- metadata.json

### J. Reproducibility

Same input seed and configuration must produce equivalent scenario data and deterministic benchmark outputs.

### K. Initial Evaluation

Prepare a model adapter architecture with one multimodal model adapter initially.

Model evaluation should be implemented only after the benchmark-generation and answerability layers are reliable.

## 3.2 Out-of-Scope / Non-Goals

Do not turn PipeSight Ops into:

- A production data-pipeline orchestration platform.
- An actual incident remediation service.
- A real-time monitoring product.
- A production Airflow replacement.
- A cloud-hosted enterprise observability service.
- A general-purpose BI/dashboard product.
- A full enterprise authentication and authorization platform for the hackathon MVP.
- An automated code-fixing or remediation agent.

Do not introduce cloud infrastructure or paid services without a clear need.

Do not add technologies merely to make the architecture sound sophisticated.

Do not create decorative controls that do not work.

Do not expose ground truth in model-facing views.

Do not spend time on extensive UI animation or branding while the core evidence canvas remains unreliable.

## 3.3 Future enhancements

After the MVP is reliable:

- Multiple multimodal model adapters.
- Model-to-model benchmark comparison.
- Capability-level reporting.
- Larger scenario libraries.
- More complex graph structures.
- Advanced benchmark difficulty controls.
- Persistent benchmark result history.
- Additional fault categories.
- More sophisticated visual mutations.
- Enterprise-oriented benchmark export formats.

These must not delay the MVP.

---

# 4. Non-Functional Requirements & Constraints

## 4.1 Engineering quality

- Deterministic generation.
- Independent oracle.
- Reproducible validation.
- Strong automated test coverage.
- Clean Python code.
- Zero Ruff violations.
- No regression in existing backend behaviour.
- Clear separation of domain, generation, rendering, evaluation and UI layers.

## 4.2 Visual quality

Visual quality is a critical product requirement, not a cosmetic enhancement.

The UI must be:
- Premium.
- Enterprise-oriented.
- Readable.
- Consistent.
- Responsive.
- Information-dense without being cluttered.
- Predictably aligned.
- Free from overlapping or clipped content.

Specific requirements:

1. Sidebar must use the available vertical space effectively.
2. Dropdowns must have readable text, placeholder and selected states.
3. Font sizes must be comfortably readable.
4. Product logo must be visible and consistently sized.
5. Animated logo must be subtle.
6. Main workspace must use screen width effectively.
7. Cards must have consistent alignment.
8. Panels must adapt to content.
9. No blurred or pixelated visual evidence.
10. No graph nodes or labels may overlap.
11. No panels should contain excessive blank space because of fixed layouts.
12. Controls must provide meaningful feedback.
13. Every visible interactive control must work.

Design inspiration:
- Datadog: operational clarity and information density.
- Linear: typography, alignment and restrained styling.
- Figma: interactive canvas and selection behaviour.

These are design references, not interfaces to copy.

## 4.3 Color system

Proposed visual direction:

- Navy: #101D32
- Dark panel: #192B43
- Teal accent: #19A7A1
- Light canvas: #E9EFF6

Semantic states must be consistent across application, renderer and interactive canvas:

- Success: green.
- Failed: red.
- Blocked / warning: amber.
- Running / informational: blue.

Use a centralized design-token system.

## 4.4 Performance and reliability

- Scenario generation should remain lightweight and deterministic.
- Renderer must handle all 12 combinations.
- Graph layouts must handle varying graph widths and depths.
- Image rendering must preserve readability at normal desktop resolutions.
- UI must not collapse when scenario inputs change.
- Empty evidence must have a proper empty state.
- Long labels and multiple signals must not break layout.
- Exported task packages must be complete.

No specific numerical latency target has been agreed; avoid inventing one.

## 4.5 Security and privacy

- Do not expose ground truth to evaluated models.
- Do not include credentials or API keys in the repository.
- Keep model API credentials in environment configuration.
- Avoid sending unnecessary scenario or user information to external APIs.
- No real enterprise production data is required; use synthetic benchmark data.

## 4.6 Budget constraints

The initial implementation should run locally.

No paid cloud infrastructure is required.

No API key should be required for initial scenario generation, rendering or validation.

API usage must be controlled. Start with one model adapter and use model APIs only after the benchmark itself is trustworthy.

## 4.7 Development environment

- Operating system: Windows.
- IDE: VS Code.
- Terminal: Git Bash.
- Python: 3.14.7.
- Git: 2.55.0.windows.5.
- VS Code: 1.146.0.
- Virtual environment: .venv.

The developer prefers Git Bash commands rather than PowerShell.

The developer prefers coherent ZIP packages with multiple related files rather than isolated snippets.

---

# 5. Business Logic & Edge Cases

## 5.1 Domain model

### Enums

TopologyType:
- LINEAR
- BRANCHING
- MULTI_SOURCE_CONVERGENCE

NodeType:
- SOURCE
- TRANSFORMATION
- DATASET
- CONSUMER

FaultType:
- INGESTION_FAILURE
- SCHEMA_DRIFT
- TRANSFORMATION_FAILURE
- DATA_QUALITY_ANOMALY

EventStatus:
- SUCCESS
- FAILED
- BLOCKED
- RUNNING
- PARTIAL

SignalMetric:
- ROW_COUNT
- FRESHNESS_MINUTES
- NULL_RATE
- DUPLICATE_RATE
- INVALID_RECORD_COUNT
- SCHEMA_VERSION

Severity:
- INFO
- LOW
- MEDIUM
- HIGH
- CRITICAL

ImpactType:
- STALE_DATA
- INCOMPLETE_DATA
- UNAVAILABLE_REPORT
- INCORRECT_METRIC

DependencyPolicy:
- ALL_REQUIRED
- ANY_AVAILABLE

DependencyRelationship:
- DEPENDS_ON

## 5.2 Graph semantics

Pipeline edge direction:

source_node_id -> target_node_id

This means the target depends on the source.

A node can have one or more upstream dependencies.

### ALL_REQUIRED

Every upstream dependency must be successful.

If any upstream dependency is unavailable, the dependent node becomes BLOCKED.

### ANY_AVAILABLE

A node can execute when at least one upstream dependency is available.

Rules:

- All upstream inputs SUCCESS: downstream SUCCESS.
- At least one available input and at least one unavailable/incomplete input: downstream PARTIAL.
- No available inputs: downstream BLOCKED.

SUCCESS and PARTIAL count as available inputs for the ANY_AVAILABLE policy.

### Partial status

PARTIAL means usable but incomplete output.

A partially successful node remains affected by the incident.

For ALL_REQUIRED, an upstream PARTIAL status causes the downstream node to become BLOCKED.

For ANY_AVAILABLE, PARTIAL may propagate as PARTIAL if at least one input remains available.

RUNNING is not appropriate for deterministic final execution outcomes.

## 5.3 Fault semantics

Initial fault semantics:

| Fault | Target node type | Target status |
|---|---|---|
| Ingestion failure | SOURCE | FAILED |
| Schema drift | TRANSFORMATION | FAILED |
| Transformation failure | TRANSFORMATION | FAILED |
| Data-quality anomaly | DATASET | PARTIAL |

The target node must match the fault category.

The scenario must represent the corresponding failure or partial state.

## 5.4 Causal impact

The causal engine must:

1. Identify the fault target.
2. Identify causally affected nodes.
3. Traverse dependencies in topological order.
4. Calculate deterministic execution outcomes.
5. Respect each node's dependency policy.

Affected nodes include the root-cause node.

Downstream nodes exclude the root-cause node.

The terminology must remain consistent across questions, answers, UI and evaluation.

## 5.5 Ground-truth oracle

The oracle must independently derive:

- Affected node IDs.
- Impacted consumers.
- Abnormal evidence signal IDs.
- Business impact types.

The oracle must use independent graph traversal rather than calling the causal engine.

The oracle must not copy business-impact annotations from the scenario as its source of truth.

This independence is mandatory.

## 5.6 Evidence mapping

Every benchmark answer must be traceable to evidence.

Evidence references must identify the relevant visual information.

A question must not depend solely on hidden metadata.

A board must provide sufficient visible information for an answer.

The system must distinguish:
- Evidence that is present.
- Evidence that is visually readable.
- Evidence that is sufficient.
- Evidence that is ambiguous or missing.

The current evidence map is not automatically proof of pixel-level answerability.

## 5.7 Question design

Avoid ambiguous root-cause wording.

The previous question:

"Which pipeline node records the primary FAILED or PARTIAL execution outcome?"

is potentially insufficient because multiple nodes may have FAILED or PARTIAL outcomes.

Questions must distinguish the root cause from downstream symptoms.

Affected nodes include the root-cause node, while downstream nodes exclude it.

Question answer types should be explicit and structured.

## 5.8 Incident twins

### Cause-changing twin

Root cause changes; similar symptoms remain.

Expected answer must change.

### Evidence-removal twin

Decisive visual evidence is removed.

Expected answer should become insufficient evidence or abstention.

### Distractor twin

Unrelated evidence changes.

Expected diagnosis should remain stable.

The independent validator must verify these expected relationships.

## 5.9 Validation and mutation testing

Validation should include:

- Structural validity.
- Topological validity.
- Execution validity.
- Signal validity.
- Business-impact validity.
- Oracle consistency.
- Visual integrity.
- Answerability.
- Twin consistency.
- Mutation detection.

Mutation tests should intentionally corrupt task or evidence data and verify that the validator detects the defect.

---

# 6. Tech Stack & System Architecture

## 6.1 Current technology stack

Language:
- Python 3.14.7.

Core libraries:
- NetworkX 3.7.
- Matplotlib 3.11.2.
- Pandas 3.1.1.
- Pydantic 2.14.4.
- Pillow 13.0.0.
- Streamlit 1.67.0.
- jsonschema 4.26.0.
- python-dotenv 1.2.4.
- pytest 9.2.0.
- pytest-cov 7.1.0.
- Ruff 0.17.6.

The exact installed versions should be checked against the current repository dependency files before making changes.

## 6.2 Existing architecture

Six logical components:

1. Scenario Factory.
2. Visual Board Renderer.
3. Question & Oracle Factory.
4. Validation Engine.
5. Multimodal Evaluation Engine.
6. Results & Demo (Streamlit).

### Scenario Factory

Generates deterministic pipeline incidents.

### Visual Board Renderer

Generates reproducible incident-board images.

### Question & Oracle Factory

Creates benchmark questions and independently derived reference answers.

### Validation Engine

Checks scenario correctness and benchmark integrity.

### Multimodal Evaluation Engine

Accepts model responses and calculates benchmark scores.

### Results & Demo

Provides the interactive Streamlit experience and benchmark inspection.

## 6.3 Existing domain model files

Known repository structure includes:

src/pipeforge/models/enums.py  
src/pipeforge/models/entities.py  
src/pipeforge/models/scenario.py  
src/pipeforge/models/__init__.py

Tests:

tests/test_domain_model.py

## 6.4 Causal engine

File:

src/pipeforge/generator/causal.py

Defines frozen dataclass:

CausalEvaluation:
- affected_node_ids: list[str]
- execution_status_by_node: dict[str, EventStatus]

Functions include:
- evaluate_causal_impact(scenario)
- propagate_fault()

propagate_fault() retains a backward-compatible list interface.

## 6.5 Ground-truth oracle

File:

src/pipeforge/oracle/ground_truth.py

Uses independent BFS graph traversal.

Must not call the causal engine.

## 6.6 Validation engine

File:

src/pipeforge/validation/engine.py

Defines:
- ValidationCheck.
- ValidationReport.
- validate_scenario(scenario).

Uses independent local graph Kahn traversal.

It does not depend on NetworkX for its independent structural validation.

## 6.7 Renderer

Known file:

src/pipeforge/renderer/incident_board.py

Uses:
- Matplotlib.
- NetworkX.

The renderer should remain responsible for deterministic downloadable visual artifacts.

However, the existing fixed-panel approach must be redesigned to support different graph structures and evidence volumes.

## 6.8 UI

Known entry point:

app/streamlit_app.py

The existing application is built using Streamlit.

The current UI has experienced significant visual defects.

An interactive graph component based on React Flow was proposed as a potential solution, but it is not an approved implemented dependency.

If React Flow is selected, isolate it in a small custom frontend component integrated with Streamlit. Do not migrate the entire application to a JavaScript framework without a compelling reason.

## 6.9 Repository

Project directory:

D:\SpendRule\innodata\PipeForge

GitHub:

https://github.com/Nagarajan-26/pipeforge

Known working environment:
- Windows.
- VS Code.
- Git Bash.
- .venv.

Temporary script.sh is ignored by Git and should remain untracked.

Do not commit changes unless the owner explicitly requests it.

---

# 7. Key Decisions & Rationale

## 7.1 Benchmark factory instead of production incident-management product

Reason:
The hackathon track requires a reusable visual task-generation and evaluation pipeline.

A production monitoring or remediation platform would dilute the benchmark objective.

## 7.2 Synthetic data instead of production data

Reason:
Controlled generation provides reproducibility, known ground truth, mutation testing and scalable scenario creation without exposing enterprise production data.

## 7.3 Deterministic rendering instead of generative image AI

Reason:
Generative image tools may alter text, labels, relationships and graph structure.

Matplotlib/NetworkX rendering provides controlled and reproducible visual evidence.

## 7.4 Independent oracle instead of model-generated answers

Reason:
A model must not validate its own answer.

Ground truth must be generated independently from scenario semantics.

## 7.5 Four fault categories and three topologies

Reason:
This creates 12 controlled base combinations and meaningful structural variation.

The initial scope is manageable while still testing different visual reasoning requirements.

## 7.6 Incident Twin Challenge

Reason:
A model may answer a normal question correctly by recognizing superficial patterns.

Controlled twins test whether it responds to actual causal evidence.

This is a major differentiator.

## 7.7 Keep static renderer and interactive canvas separate

Static renderer:
- Reproducible task artifact.
- Downloadable image.
- Model-facing visual input.
- Benchmark package component.

Interactive canvas:
- Node selection.
- Dependency highlighting.
- Evidence exploration.
- Synchronized investigation experience.

They serve different purposes and must not compete.

## 7.8 UI redesign instead of repeated CSS patching

Reason:
Repeated CSS changes did not solve collapsing content, overlay, poor alignment, unreadable text and inconsistent layouts.

The application presentation architecture requires a coherent redesign.

## 7.9 Local-first development

Reason:
No need for cloud infrastructure or paid APIs while the benchmark factory and validation engine are being built.

## 7.10 Large coherent implementation batches, followed by careful review

Developer preference:
- Large implementation batches are acceptable during initial development.
- As components mature, changes should be reviewed more carefully.
- Deliver related files in consolidated ZIP packages.
- Avoid isolated snippets and repeated manual file editing.

---

# 8. Current Progress & Blockers

## 8.1 Completed backend milestones

### Milestone 1 — Scenario expansion

Implemented:
- Four fault types.
- Three topologies.
- Deterministic scenario generation.
- Fault semantics.
- Independent ground-truth expansion.
- Topology-aware validation.
- Backwards-compatible ingestion-failure scenario builder.

Historical local verification:
77 tests passed.

### Milestone 2 — Visual Task Factory

Implemented:
- Incident-board renderer.
- Question factory.
- Evidence mapping.
- Task-package generator.
- Seven-file task package.
- Deterministic generation tests.

Historical local verification:
91 tests passed.

### Milestone 3 — Benchmark Quality Engine

Implemented in a subsequent development batch:
- Evidence contracts.
- Cause-changing twins.
- Evidence-removal mutations.
- Distractor mutations.
- Mutation validation.
- Related tests.

Historical local verification:
104 tests passed.

These milestones represent real backend progress, but their exact current code status must be verified against the authoritative repository.

## 8.2 UI development history

Several UI redesign packages were created and tested incrementally.

Reported test counts:
- 77 tests.
- 91 tests.
- 104 tests.
- A later assistant-generated build reported 116 tests.

The latest reported 116-test result was from the assistant's build environment, not independently confirmed as the user's current local result.

The developer repeatedly reported substantial UI problems, including:

1. Sidebar using only the upper portion of available space.
2. White dropdown backgrounds and unreadable text.
3. Small fonts.
4. Weak product branding.
5. Missing or undersized logo.
6. Broken visual evidence canvas.
7. Overlapping graph labels.
8. Content extending outside panel boundaries.
9. Layout collapse when inputs change.
10. Inconsistent colors between foreground and background.
11. Excessive empty space.
12. Poor alignment.
13. Static, non-functional Model-facing task contract.
14. Blurred or unreadable content.
15. Inconsistent layout across topologies.

The developer explicitly stated that the previous rebuild did not add sufficient real value.

## 8.3 Latest repository and source artifacts

The latest authoritative repository uploaded during the conversation:

**PipeForge - Copy(4).zip**

The latest PDFs used to inspect the broken UI:

- Anamoly.pdf
- Branching(1).pdf
- Multi.pdf

These contain three topology-specific outputs:
- Data-quality anomaly.
- Branching.
- Multi-source convergence.

The spelling `Anamoly.pdf` is the uploaded filename.

The earlier repository versions and PDFs should not be used as the authoritative current state when the latest upload is available.

## 8.4 Current visual status

The latest user feedback explicitly identifies:

- Collapse.
- Overlay.
- Blurred content.
- Worst layouts.
- Failure to respect earlier UI requirements.

Therefore:

**The current UI is not accepted and must not be treated as production-ready or demo-ready.**

The developer wants a genuine redesign, not another cosmetic patch.

## 8.5 Open technical questions

1. What exact CSS or layout rules cause the collapsing and overlay?
2. Is the current static renderer responsible for the unreadable graph, or is the image display scaling also contributing?
3. Which graph-layout strategy best handles all three topologies?
4. Should the interactive canvas use a small React Flow frontend component?
5. How should shared selection state synchronize graph nodes, events, signals and impacts?
6. How should visual answerability be verified beyond evidence IDs?
7. What is the most reliable browser-based visual regression setup compatible with the current Windows environment?

These must be answered through source inspection and implementation tests, not assumptions.

## 8.6 Delivery and verification blockers

Previous packages were delivered with Ruff violations.

At one point:
- Ruff reported 42 errors.
- One was fixed automatically.
- 41 remained.

This damaged confidence in the delivery process.

A later assistant stated Ruff was unavailable in its environment.

The developer requires all feasible checks to be performed before delivery.

Do not claim:
- Ruff passed when it was not executed.
- Browser testing passed when the browser was not launched.
- UI is fixed merely because Python tests passed.

---

# 9. Actionable Execution Roadmap

## Immediate task — Repository Audit and UI Recovery

This is the exact next task.

Do not immediately start adding features.

First, inspect the authoritative `PipeForge - Copy(4).zip`.

### Step 1 — Establish baseline

- Extract repository.
- Inspect all source and configuration files.
- Identify current dependency versions.
- Inspect application entry point.
- Inspect current CSS.
- Inspect the renderer.
- Inspect graph generation.
- Inspect current tests.
- Inspect assets and logo files.
- Reproduce the current UI.
- Record the exact defects.

Create a baseline report before making changes.

### Step 2 — Diagnose visual failures

Determine the real cause of:

- Container collapse.
- Content overflow.
- Graph overlap.
- Image blur.
- Dropdown contrast.
- Excessive whitespace.
- Sidebar height and alignment.
- Inconsistent component dimensions.

Do not make arbitrary CSS changes before identifying the underlying issue.

### Step 3 — Establish a design system

Create centralized tokens for:

- Brand colors.
- Semantic status colors.
- Backgrounds.
- Borders.
- Typography.
- Spacing.
- Corner radii.
- Shadows.
- Component sizes.
- Interactive states.

Apply the same design language to:
- Streamlit.
- Static incident renderer.
- Interactive canvas.
- Logo and icons.

### Step 4 — Rebuild the application shell

Implement:

- Full-height responsive sidebar.
- Proper brand identity.
- Larger, readable hero.
- Balanced workspace.
- Consistent content width.
- Readable dropdowns.
- Proper form controls.
- Functional buttons.
- Loading and success states.
- Empty and error states.

Avoid excessive decoration.

### Step 5 — Rebuild static renderer

Implement separate layout strategies for:

1. LINEAR.
2. BRANCHING.
3. MULTI_SOURCE_CONVERGENCE.

Preserve:
- Four-panel evidence structure.
- Deterministic rendering.
- Scenario semantics.
- Evidence mapping.
- Existing artifact format.

Improve:
- Graph dimensions.
- Node spacing.
- Edge routing.
- Label readability.
- Panel sizing.
- Signal presentation.
- Business-impact presentation.

### Step 6 — Generate a complete visual review gallery

Generate all 12 combinations:

4 fault categories × 3 topologies.

Create:
- Full-resolution PNG files.
- A contact sheet.
- A scenario metadata index.
- Visual inspection notes.

Do not approve the renderer after inspecting only one linear scenario.

### Step 7 — Implement interactive graph canvas

First inspect whether the existing Streamlit architecture can support a reliable interactive component.

If appropriate, use React Flow in an isolated component.

Required behaviours:
- Pan.
- Zoom.
- Node selection.
- Edge visibility.
- Dependency highlighting.
- Root-cause highlighting.
- Affected-node highlighting.
- Unaffected-node distinction.
- Evidence synchronization.

Do not introduce an entire new frontend architecture unnecessarily.

### Step 8 — Rebuild evidence and task workspaces

Implement:

**Evidence Explorer**
- Selected node.
- Upstream dependencies.
- Downstream dependencies.
- Execution events.
- Health signals.
- Business impact.

**Model-facing Task Contract**
- Question selection.
- Question text.
- Permitted visual evidence.
- Answer schema.
- Structured input.
- Submission.
- Schema validation.

**Evaluator workspace**
- Independent reference answer.
- Oracle result.
- Validation details.
- Scoring.
- Evidence-grounding feedback.

Keep the two experiences logically separated.

### Step 9 — Visual and functional QA

Test:
- All 12 scenario combinations.
- Linear layout.
- Branching layout.
- Multi-source convergence.
- Long node labels.
- Large evidence counts.
- Empty evidence panels.
- Multiple health signals.
- Browser resizing.
- Sidebar controls.
- Node selection.
- Dependency highlighting.
- Task submission.
- Export.

Capture actual browser screenshots.

### Step 10 — Technical quality gates

Mandatory release checks:

1. Python compilation.
2. Ruff with zero violations.
3. Complete pytest suite.
4. Renderer matrix generation.
5. Visual collision checks.
6. Image readability checks.
7. Browser interaction checks.
8. Responsive layout checks.
9. ZIP integrity.
10. No unrelated backend regression.

### Step 11 — Consolidated delivery

Provide one coherent package containing:

- Updated application.
- Updated renderer.
- Frontend component if implemented.
- Assets and logo.
- Design tokens.
- Tests.
- Configuration updates.
- Visual gallery.
- README/update instructions.
- Verification report.

Do not require the developer to manually fix lint errors.

Do not claim checks passed unless they were actually executed.

---

# Competition Context and Submission Requirements

## Official track

Track 2: Visual Task Factory.

The track requires:
- Selecting an image family and visual-understanding problem.
- Generating synthetic images.
- Generating image questions.
- Producing independently verifiable reference answers.
- Ensuring image-visible evidence is sufficient.
- Demonstrating practical impact.
- Delivering a reusable generation/evaluation pipeline.
- Demonstrating model findings and validation.

## Judging criteria

| Criterion | Weight |
|---|---:|
| Working implementation and repeatability | 25% |
| Validity and validation evidence | 25% |
| Meaningful variation | 20% |
| Originality and engineering judgement | 15% |
| Practical impact and communication | 15% |

Implementation and validation together account for 50% of the score.

Do not prioritize visual polish at the expense of benchmark validity. However, the current UI must become credible enough to communicate the engineering work.

## Submission requirements

Expected deliverables:
- Prototype brief.
- Technology stack.
- Public GitHub repository URL.
- Demo video.
- Presentation using the official template.
- Runnable source.
- Clean setup instructions.
- Sample outputs.
- Validation evidence.
- Technical explanation.
- Demonstration with meaningful scoring.

## Timeline

- Prototype submission: 6 December 2026.
- Final event: 20 December 2026.
- Final event location: New Delhi.
- Prize pool: ₹10 lakh.
- First prize: ₹5 lakh.
- Second prize: ₹3 lakh.
- Third prize: ₹2 lakh.

Timeline announcements in the official materials have differing finalist announcement dates; verify the exact schedule from the latest organizer communication before relying on it.

---

# Autonomous Agent Operating Instructions

The coding agent must follow these instructions throughout the project.

## 1. Role

Act as:
- Principal Software Architect.
- Senior Python Engineer.
- Enterprise Product UI Engineer.
- Visual QA Engineer.
- Test Automation Engineer.

Do not behave as a code generator that simply produces files from feature descriptions.

## 2. Preserve working business logic

Before modifying any existing module:
- Inspect it.
- Understand its contracts.
- Identify dependencies.
- Identify test coverage.
- Preserve backward compatibility where possible.

Do not rewrite the domain engine unnecessarily.

## 3. Challenge assumptions

If a proposed feature does not contribute to the benchmark's core purpose, challenge it.

If an existing design is fundamentally flawed, recommend replacing it rather than repeatedly patching it.

## 4. Deliver working functionality

Every button, dropdown, tab, selector and interaction must perform its advertised action.

Do not implement fake interactions.

Do not present future features as completed.

## 5. Visual quality is a release requirement

Never declare the UI finished based on Python tests alone.

Generate screenshots, inspect them and test the application at different viewport sizes.

Check all three topologies.

## 6. Code quality

- Follow Ruff.
- Avoid unnecessary dependencies.
- Keep modules maintainable.
- Add tests for new functionality.
- Preserve deterministic generation.
- Avoid hidden coupling between UI and domain logic.

## 7. Development workflow

The developer prefers:
- Git Bash commands.
- Large coherent implementation batches where appropriate.
- Consolidated ZIP updates.
- Actual file inspection before editing.
- Careful review of mature components.
- No commits without explicit permission.

Temporary `script.sh` should remain ignored and untracked.

## 8. Communication

Report:
- What changed.
- Why it changed.
- Which files changed.
- What tests were run.
- What passed.
- What failed.
- What remains incomplete.

Never overstate completion.

## 9. Delivery discipline

Do not hand over incomplete or unverified packages.

If a verification tool is unavailable, state that clearly.

Do not ask the developer to repair avoidable lint or syntax errors.

## 10. Primary success criterion

PipeSight Ops must demonstrate a real, reusable visual reasoning benchmark factory.

It must look credible to experienced data engineers, AI engineers and hackathon judges.

The central experience must make it immediately clear:

- What incident occurred.
- How the pipeline is structured.
- What evidence is available.
- Why a diagnosis is correct or uncertain.
- How the benchmark tests model reasoning.

The product must be technically sound, visually coherent, reproducible and demonstrable.

**Final product principle: Build a trustworthy benchmark first, make its evidence understandable, and make its evaluation independently verifiable.**