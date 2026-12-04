# PipeSight Ops UI Rebuild — v1

Apply this update to the repository version `PipeForge - Copy(4).zip`.

## Included replacements
- `app/streamlit_app.py` — rebuilt workbench shell, readable controls, improved navigation, embedded visual task evidence, structured answer controls, evaluator separation, evidence explorer.
- `src/pipeforge/renderer/incident_board.py` — topology-aware layout and a larger, more balanced four-panel board.
- `tests/test_renderer_matrix.py` — renderer regression coverage for all 4 fault types × 3 topologies.
- `visual_review/` — 12 generated PNG samples plus a contact sheet.

## Apply
Extract this ZIP into the root of your existing repository, preserving paths and allowing replacement of the three included source/test files.

## Verify in Git Bash
```bash
ruff check .
pytest -v
streamlit run app/streamlit_app.py
```

## Verification performed while preparing this package
- Python compilation: passed for all changed Python files.
- Pytest: 116 passed.
- Renderer matrix: generated all 12 combinations and visually inspected the contact sheet and a full-resolution convergence example.
- Ruff: not run in this environment because the Ruff executable/package is unavailable.
- Streamlit browser launch: not run in this environment because Streamlit is not installed here.

The interactive pipeline canvas is not yet a draggable/zoomable graph component. The current application keeps the generated board as a visual artifact and provides a synchronized node-selection evidence explorer. A dedicated interactive graph component remains a separate next milestone.
