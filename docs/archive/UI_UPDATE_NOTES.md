# PipeSight Ops — Workbench UI update

## Scope
This update replaces `app/streamlit_app.py` and retains the existing benchmark
engine and renderer. It does not change scenario generation, the oracle, task
packaging, twin generation, or validation rules.

## UX changes
- Reworked the application shell with a coherent navy/teal design system.
- Increased typography scale and improved hierarchy and contrast.
- Corrected sidebar select/number input text contrast and control sizing.
- Added a subtle animated brand-mark pulse using CSS around the existing SVG.
- Rebalanced the hero, metric row, workspace tabs, and content spacing.
- Replaced the passive task-contract list with a question selector and response
  submission form. Supports scalar answers and JSON arrays for node lists.
- Added evaluator feedback after submission, with reference answers isolated
  inside an explicitly labelled evaluator-only expander.
- Added a selectable-node evidence explorer showing upstream/downstream
  dependencies, execution event, node-level signals, and applicable impacts.
- Made the execution trace easier to scan.
- Kept the export and validation workflows.

## Important interaction boundary
The incident-board image itself is still a deterministic PNG, not a pan/zoom
canvas. Node selection is implemented in the Evidence Explorer and updates
the displayed dependency and evidence details. A truly draggable graph canvas
requires a dedicated graph component; this update does not pretend that a
static image has those interactions.

## Apply
Extract `app/streamlit_app.py` and `assets/pipesight-mark.svg` into the
repository, preserving the folder structure.

Run from Git Bash:
```bash
ruff check .
pytest -v
streamlit run app/streamlit_app.py
```

## Verification performed for this package
- Python compilation: passed.
- Existing test suite: 104 passed.
- Python source lines over the configured 100-character limit in the updated
  app: none.
- Ruff executable: unavailable in the build environment, and package install
  was blocked by unavailable network access. Therefore a clean Ruff run is
  not claimed.
- Streamlit browser launch: unavailable in the build environment because
  Streamlit is not installed. Verify the interactive UI locally.
