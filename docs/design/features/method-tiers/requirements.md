# Requirements: methods and evidence coverage

The ladder identifiers are internal keys that bind implemented methods to bilingual teaching material and manuscript sections. They do not appear in reader-facing titles or prose.

| ID | Requirement | Gate |
|---|---|---|
| MT-001 | THE SDD SHALL map each implemented method to an acceptance criterion, bilingual notebook coverage and a manuscript section; every proposed method SHALL be tested against the declared comparison and report negative results without overstating novelty. | `scripts/check_notebook_depth.py`; `scripts/check_manuscript_depth.py` |
| MT-002 | WHEN a level 3 lesson compares an established published method, its `caos.methods` identity SHALL be accepted only when it names a published `classical` or `sota` row in the SDD ladder; established comparisons SHALL NOT satisfy missing coverage of any current method, and unknown or proposed identifiers SHALL be rejected. | `tests/test_template_015017_adoption.py::test_adversarial_published_method_metadata_accepts_classical_comparators_but_not_proposed_methods`; `scripts/check_notebooks.py` |
