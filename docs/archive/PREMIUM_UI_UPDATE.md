# PipeSight Ops — Premium Workbench Update

## Included
- `app/streamlit_app.py`: redesigned interactive benchmark workbench with a cohesive navy/teal design system, improved navigation, compact scenario metrics, incident brief, validation and evidence tabs, and reproducible task export.
- `src/pipeforge/renderer/incident_board.py`: redesigned deterministic incident board with a consistent semantic status/severity palette, larger typography, compact evidence rows, improved spacing and alignment.
- `assets/pipesight-mark.svg`: original PipeSight brand mark.
- `preview_incident_board.png`: rendered preview using seed 42, ingestion failure, linear topology.

## Apply
Extract these files into the repository root, preserving the folder structure and replacing the two Python files.

Run:
```bash
ruff check . --fix
ruff check .
pytest -v
streamlit run app/streamlit_app.py
```

## Verification
The complete existing test suite passed in the build environment: **104 passed**.
Python compilation was checked. Streamlit is not installed in the build environment, so the live browser UI must be verified in the user's local environment.

## Design notes
- The application is still a benchmark authoring and inspection workbench, not a production monitoring console.
- Ground truth remains author-only and separate from the model-facing question set.
- The board remains deterministic; no generated imagery or external image dependency is used.
- Google Fonts are an optional enhancement; local fallback fonts remain defined.
