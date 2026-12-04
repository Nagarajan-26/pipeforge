# PipeForge Benchmark Report — Surface-Symptom Baseline

- **Adapter ID:** `surface_symptom_baseline`
- **Seed:** `4201`
- **Base Matrix Accuracy:** `95.0%` (57/60 questions across 12 scenarios)
- **JSON Schema Validity:** `100.0%`
- **Incident Twin Robustness:** `0.0%` (0/9 twin challenges)

## Accuracy by Reasoning Capability

| Capability | Passed | Total | Accuracy |
|---|---:|---:|---:|
| `business_impact_analysis` | 12 | 12 | 100.0% |
| `dependency_impact_analysis` | 12 | 12 | 100.0% |
| `fault_signature_discrimination` | 9 | 12 | 75.0% |
| `operational_state_extraction` | 12 | 12 | 100.0% |
| `root_cause_identification` | 12 | 12 | 100.0% |

## Incident Twin Challenge Robustness

| Twin Family | Passed | Total | Pass Rate |
|---|---:|---:|---:|
| `cause_change` | 0 | 3 | 0.0% |
| `distractor` | 0 | 3 | 0.0% |
| `evidence_removal` | 0 | 3 | 0.0% |

## Accuracy by Topology

| Topology | Passed | Total | Accuracy |
|---|---:|---:|---:|
| `branching` | 19 | 20 | 95.0% |
| `linear` | 19 | 20 | 95.0% |
| `multi_source_convergence` | 19 | 20 | 95.0% |
