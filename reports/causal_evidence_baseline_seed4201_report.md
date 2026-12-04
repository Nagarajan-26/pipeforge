# PipeForge Benchmark Report — Causal Evidence Baseline

- **Adapter ID:** `causal_evidence_baseline`
- **Seed:** `4201`
- **Base Matrix Accuracy:** `100.0%` (60/60 questions across 12 scenarios)
- **JSON Schema Validity:** `100.0%`
- **Incident Twin Robustness:** `100.0%` (9/9 twin challenges)

## Accuracy by Reasoning Capability

| Capability | Passed | Total | Accuracy |
|---|---:|---:|---:|
| `business_impact_analysis` | 12 | 12 | 100.0% |
| `dependency_impact_analysis` | 12 | 12 | 100.0% |
| `fault_signature_discrimination` | 12 | 12 | 100.0% |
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
| `branching` | 20 | 20 | 100.0% |
| `linear` | 20 | 20 | 100.0% |
| `multi_source_convergence` | 20 | 20 | 100.0% |
