# Requirements: OreFlow research notebooks

The notebooks are a two-language research curriculum tied to the actual pipeline, contract inventory and model records.

| ID | Requirement | Gate |
|---|---|---|
| NB-001 | THE English and Spanish notebook trees SHALL remain structurally mirrored, execute against the declared environment, cover the method, contract and pipeline inventories, and meet the quantitative and visible-content floors recorded in `scripts/notebook_bar.json`. | `scripts/check_notebooks.py`; `scripts/check_notebook_depth.py`; `scripts/run_notebooks.py` |
| NB-002 | THE notebook guard SHALL reject disallowed decoded source controls (U+0000 to U+001F except TAB/LF/CR, and U+007F) even when JSON escaping hides them, naming the notebook, one-based cell and code point; literal LaTeX and native text SHALL remain valid. | `tests/test_template_015017_adoption.py::test_adversarial_notebook_guard_rejects_decoded_controls_and_accepts_latex` |
