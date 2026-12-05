# Validation

| requirement | adversarial check | gate |
|---|---|---|
| MT-001 | Remove a method's notebook mapping or thin its manuscript section below the evidence floor; the depth guards must reject the missing coverage. | `tests/adversarial/test_check_notebook_depth.py::test_adversarial_complete_tool_coverage`; `tests/adversarial/test_manuscript_depth.py::test_adversarial_a_method_or_contract_left_out_of_the_report_fails` |
| MT-002 | A published `classical` comparator is accepted as a comparison identity, while a proposed identifier is refused; the product-wide checker still reports every current method without level 3 coverage. | `tests/test_template_015017_adoption.py::test_adversarial_published_method_metadata_accepts_classical_comparators_but_not_proposed_methods`; `scripts/check_notebooks.py` |
