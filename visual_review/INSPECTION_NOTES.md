# Visual Review Gallery — Inspection Notes

- **Seed**: `4201`
- **Combinations rendered**: 12 (4 FaultType × 3 TopologyType)
- **All validation & visual contracts passed**: `True`

| File | Scenario ID | Fault | Topology | Target | Signals | Impacts | Dimensions |
|---|---|---|---|---|---:|---:|---|
| `ingestion_failure_linear.png` | `PF-ING-004201` | `ingestion_failure` | `linear` | `source_orders` | 2 | 2 | 3300×2200 |
| `ingestion_failure_branching.png` | `PF-ING-BRA-004201` | `ingestion_failure` | `branching` | `source_orders` | 2 | 4 | 3300×2200 |
| `ingestion_failure_multi_source_convergence.png` | `PF-ING-MUL-004201` | `ingestion_failure` | `multi_source_convergence` | `source_orders` | 2 | 2 | 3300×2200 |
| `schema_drift_linear.png` | `PF-SCH-LIN-004201` | `schema_drift` | `linear` | `transform_orders` | 1 | 1 | 3300×2200 |
| `schema_drift_branching.png` | `PF-SCH-BRA-004201` | `schema_drift` | `branching` | `transform_orders` | 1 | 2 | 3300×2200 |
| `schema_drift_multi_source_convergence.png` | `PF-SCH-MUL-004201` | `schema_drift` | `multi_source_convergence` | `transform_customer_orders` | 1 | 1 | 3300×2200 |
| `transformation_failure_linear.png` | `PF-TRA-LIN-004201` | `transformation_failure` | `linear` | `transform_orders` | 1 | 1 | 3300×2200 |
| `transformation_failure_branching.png` | `PF-TRA-BRA-004201` | `transformation_failure` | `branching` | `transform_orders` | 1 | 2 | 3300×2200 |
| `transformation_failure_multi_source_convergence.png` | `PF-TRA-MUL-004201` | `transformation_failure` | `multi_source_convergence` | `transform_customer_orders` | 1 | 1 | 3300×2200 |
| `data_quality_anomaly_linear.png` | `PF-DAT-LIN-004201` | `data_quality_anomaly` | `linear` | `orders_mart` | 1 | 1 | 3300×2200 |
| `data_quality_anomaly_branching.png` | `PF-DAT-BRA-004201` | `data_quality_anomaly` | `branching` | `sales_mart` | 1 | 1 | 3300×2200 |
| `data_quality_anomaly_multi_source_convergence.png` | `PF-DAT-MUL-004201` | `data_quality_anomaly` | `multi_source_convergence` | `customer_orders_mart` | 1 | 1 | 3300×2200 |
