# Validation

| requirement | adversarial check | gate |
|---|---|---|
| OFW-001 | Change the selected case and detach the selected circuit operation from its computed stream and evidence panel; the product acceptance check must identify the disconnected live state. | `tests/adversarial/test_oreflow_requirements.py::test_adversarial_wb_016` |
| OFW-002 | An unchanged staged or unstaged deletion present at session start passes; deleting, creating or restoring an artifact during the session and changing pre-dirty bytes fail the complete session. | `tests/adversarial/test_artifact_snapshot.py::test_unchanged_preexisting_deletion_is_not_a_test_mutation`; `tests/adversarial/test_artifact_snapshot.py::test_actual_in_session_mutations_still_fail`; `tests/adversarial/test_artifact_snapshot.py::test_restoring_exact_original_bytes_is_still_a_creation` |
