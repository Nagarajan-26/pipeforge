# PipeForge Benchmark Report — Gemini Vision (Live API)

- **Adapter ID:** `gemini_vision_vlm`
- **Seed:** `4201`
- **Base Matrix Accuracy:** `95.0%` (57/60 questions across 12 scenarios)
- **JSON Schema Validity:** `100.0%`
- **Incident Twin Robustness:** `100.0%` (9/9 twin challenges)

## Accuracy by Reasoning Capability

| Capability | Passed | Total | Accuracy |
|---|---:|---:|---:|
| `business_impact_analysis` | 12 | 12 | 100.0% |
| `dependency_impact_analysis` | 11 | 12 | 91.7% |
| `fault_signature_discrimination` | 10 | 12 | 83.3% |
| `operational_state_extraction` | 12 | 12 | 100.0% |
| `root_cause_identification` | 12 | 12 | 100.0% |

## Incident Twin Challenge Robustness

| Twin Family | Passed | Total | Pass Rate |
|---|---:|---:|---:|
| `cause_change` | 3 | 3 | 100.0% |
| `distractor` | 3 | 3 | 100.0% |
| `evidence_removal` | 3 | 3 | 100.0% |

## Accuracy by Topology

| Topology | Passed | Total | Accuracy |
|---|---:|---:|---:|
| `branching` | 19 | 20 | 95.0% |
| `linear` | 18 | 20 | 90.0% |
| `multi_source_convergence` | 20 | 20 | 100.0% |
