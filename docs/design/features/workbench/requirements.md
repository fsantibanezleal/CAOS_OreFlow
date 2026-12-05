# Requirements: OreFlow case workbench

The App is an instrument for selecting one processing case, changing its operating state and inspecting computed results with their provenance.

| ID | Requirement | Gate |
|---|---|---|
| OFW-001 | WHEN a reader selects a case, variant or operating control, THE workbench SHALL recompute the case-specific circuit and expose linked process-unit streams, model results, uncertainty and source status for that selected state. | `tests/adversarial/test_oreflow_requirements.py::test_adversarial_wb_016`; `frontend/scripts/gate.mjs` |
| OFW-002 | WHEN tests execute, THE artifact guard SHALL compare committed and compact-derived data against the state at pytest session start, reject in-session creation, deletion, restoration or byte mutation, and ignore an unchanged preexisting Git-dirty deletion. | `tests/adversarial/test_artifact_snapshot.py::test_actual_in_session_mutations_still_fail`; `tests/adversarial/test_artifact_snapshot.py::test_unchanged_preexisting_deletion_is_not_a_test_mutation` |
