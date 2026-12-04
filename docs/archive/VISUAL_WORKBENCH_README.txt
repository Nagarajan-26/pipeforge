PIPESIGHT OPS — VISUAL BENCHMARK WORKBENCH

This update replaces app/streamlit_app.py with an interactive benchmark workbench.
It uses the existing PipeForge scenario factory, independent validator, question factory,
and task-package generator. It does not add dependencies beyond the existing Streamlit
requirement.

INSTALL / RUN (Git Bash)

1. Activate your existing virtual environment.
2. From the PipeForge repository root, run:

   python -m pip install -e ".[dev]"
   streamlit run app/streamlit_app.py

If dependencies are already installed, the install command can be skipped.

WHAT TO EXPLORE

- Change incident category and pipeline topology in the sidebar.
- Generate a scenario with a reproducible seed.
- Inspect the rendered four-panel incident board.
- Review scenario validation and question set.
- Inspect the visible data-health evidence and ordered execution trace.
- Export the complete benchmark task package as a ZIP.

GROUND-TRUTH SAFETY

The Export task tab includes a ground-truth inspection expander for benchmark-author
review. Do not expose that answer key to the multimodal model during evaluation.

SCOPE

This is a benchmark-generation and evaluation workbench. It does not connect to or
operate production data pipelines, and it does not perform incident remediation.
