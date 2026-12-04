# PipeForge Validator Mutation Proof

- **Seed:** `4201`
- **Defects Detected:** `6 / 6`
- **All Mutations Rejected:** `True`

| Mutation ID | Layer | Injected Defect | Detected | Validator Output |
|---|---|---|---|---|
| `MUT-01-TOPOLOGY-MISMATCH` | `scenario_structure` | Declared BRANCHING topology on a LINEAR DAG. | CAUGHT | scenario_structure: branching topology must contain a node with multiple downstream edges |
| `MUT-02-WRONG-EXECUTION-STATUS` | `execution_consistency` | Set blocked downstream orders_mart to SUCCESS. | CAUGHT | execution_consistency: node orders_mart status is success; expected blocked |
| `MUT-03-CHRONOLOGY-VIOLATION` | `execution_consistency` | Downstream transform_orders starts before upstream completes. | CAUGHT | execution_consistency: downstream event transform_orders starts before upstream source_orders finishes |
| `MUT-04-NONFINITE-SIGNAL` | `scenario_structure` | Injected NaN observed_value into data-quality signal. | CAUGHT | scenario_structure: signal SIGNAL-004201-01 has a non-finite value |
| `MUT-05-UNANSWERABLE-BOARD` | `visual_answerability` | Stripped decisive signals & impacts while keeping baseline questions. | CAUGHT | Failed visual checks: failure_mechanism_visually_supported, consumer_impacts_visible |
| `MUT-06-NODE-BOX-COLLISION` | `renderer_geometry` | Forced all node cards onto overlapping coordinates (0.5, 0.5). | CAUGHT | Out-of-bounds=[]; overlaps=[('orders_mart', 'sales_dashboard'), ('orders_mart', 'source_orders'), ('orders_mart', 'transform_orders'), ('sales_dashboard', 'source_orders'), ('sales_dashboard', 'transform_orders'), ('source_orders', 'transform_orders')]. |
