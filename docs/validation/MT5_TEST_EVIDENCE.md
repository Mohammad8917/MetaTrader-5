# MT5 Validation Evidence Register

This register tracks the evidence behind [MT5_TEST_RESULTS.md](./MT5_TEST_RESULTS.md).

| ID | Evidence item | Reported result | Artifact / traceability status |
|---|---|---|---|
| EV-MT5-001 | Pytest suite | 99/99 PASS | Console output not attached; exact tested commit pending |
| EV-MT5-002 | Coverage | 100.00%; 507 statements, 0 missed; 160 branches, 0 partial | Machine-generated report not attached; exact tested commit pending |
| EV-MT5-003 | Continuous stability | 2 hours; 7,184 reads; 0 failures; 0 timestamp reversals | Raw log not attached |
| EV-MT5-004 | Terminal restart recovery | 20/20 PASS | JSON reported locally as `mt5_recovery_20_cycles_20261204_173205.json`; not yet present in this repository |
| EV-MT5-005 | Network recovery stress | 100/100 PASS; 0 failures; cleanup true; resource guardrails PASS | JSON reported locally as `mt5_network_recovery_100_20261204_174537.json`; not yet present in this repository |
| EV-MT5-006 | Network recovery smoke | 3/3 PASS | Raw log not attached |
| EV-MT5-007 | Manual client reconnect | PASS | Raw log not attached; does not establish all automatic reconnect paths |
| EV-MT5-008 | Separate 30-minute read test | 1,795 reads; 0 failures; 0 timestamp reversals; tracemalloc peak 5.58 MB | Raw log not attached |

## Evidence classification

- **Reported:** The result was supplied from the user's local test output and recorded accurately as reported.
- **Repository-verified:** The original machine-generated artifact and tested source revision have been committed and independently checked.
- Current classification for EV-MT5-001 through EV-MT5-008: **REPORTED; REPOSITORY ARTIFACT VERIFICATION PENDING**.

Do not relabel an item as repository-verified until its original artifact and source revision are available. Do not describe the two-hour stability run as a six-hour test.