# Validation

| requirement | adversarial check | gate |
|---|---|---|
| NB-001 | Remove a required topic from `notebooks/coverage.json`, hide authored prose in HTML or remove sensitivity and adaptation content; the static depth guard must fail without executing the notebook. | `tests/adversarial/test_check_notebook_depth.py::test_adversarial_complete_tool_coverage`; `tests/adversarial/test_check_notebook_depth.py::test_adversarial_hidden_dom_and_unclosed_comments_earn_nothing` |
| NB-002 | Plant a vertical tab in decoded Markdown and a DEL in code; each is named by notebook, cell and code point, including when JSON escapes hide it. Keep literal backslash LaTeX and ordinary multilingual text as positive controls. | `tests/test_template_015017_adoption.py::test_adversarial_notebook_guard_rejects_decoded_controls_and_accepts_latex` |
