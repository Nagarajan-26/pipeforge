# PipeForge Milestone 3 — Benchmark Quality Engine

## Included

- A fifth baseline question, `Q_FAILURE_MECHANISM`, grounded in abnormal
  data-health metrics visible on the incident board.
- A deterministic visual-evidence manifest and question-to-panel contract audit.
- Explicit disclosure that the audit verifies renderer content, not OCR or
  human visual legibility.
- Three controlled Incident Twin Challenge mutations:
  - Cause-changing twin: schema drift vs transformation failure, same topology,
    root node and execution-status surface.
  - Evidence-removal twin: removes decisive data-health and impact evidence;
    expected behaviour is abstention.
  - Distractor twin: adds a normal signal on an unaffected source; diagnosis
    must remain stable.
- Independent twin-contract validation and paired PNG/JSON artifact packaging.
- Tests for all three topology variants, missing evidence, distractor stability,
  suite completeness and package output.

## Apply

Extract this ZIP into the existing repository root, preserving the folder
structure. It contains only the files changed or added for Milestone 3.

## Verify

```bash
ruff check . --fix
ruff check .
pytest -v
```

Do not commit until local verification is complete and reviewed.

## Important validation boundary

The visual-answerability audit checks the renderer's deterministic content
contract and evidence references. It does not run OCR, assess font legibility
from pixels, or certify human answerability. Those require a later pixel-level
quality gate and human review protocol. Twin validation independently checks
scenario-level controlled changes; it does not evaluate a multimodal model.
