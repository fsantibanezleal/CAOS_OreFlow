"""Product regressions for the adopted CAOS Product Template 0.15.017 guards."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_guard():
    spec = importlib.util.spec_from_file_location("oreflow_check_notebooks", ROOT / "scripts/check_notebooks.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _checked_notebook(module, notebook: dict, topic: str, filename: str, *,
                      ladder: dict[str, str] | None = None) -> list[str]:
    findings: list[str] = []
    claims, _ = module.sdd_claims(ROOT)
    module.check_notebook(ROOT, "en", topic, filename, notebook, module.read_pins(ROOT), claims,
                          module.engine_names(ROOT), module.sdd_sources(ROOT), findings,
                          ladder if ladder is not None else module.sdd_ladder(ROOT))
    return findings


def test_adversarial_published_method_metadata_accepts_classical_comparators_but_not_proposed_methods() -> None:
    module = _load_guard()
    path = ROOT / "notebooks/en/05-uncertainty/03-research-comparison.ipynb"
    original = json.loads(path.read_text(encoding="utf-8"))
    assert original["metadata"]["caos"]["level"] == 3

    classical = copy.deepcopy(original)
    classical["metadata"]["caos"]["methods"] = ["PUBLISHED-CLASSICAL"]
    allowed = _checked_notebook(module, classical, "05-uncertainty", path.name,
                                ladder={"PUBLISHED-CLASSICAL": "classical"})
    assert not any("PUBLISHED-CLASSICAL" in finding and "not a published method" in finding
                   for finding in allowed), allowed

    proposed = copy.deepcopy(original)
    proposed["metadata"]["caos"]["methods"] = ["BS-99"]
    refused = _checked_notebook(module, proposed, "05-uncertainty", path.name, ladder={"BS-99": "beyond"})
    assert any("BS-99" in finding and "not a published method" in finding for finding in refused), refused


def test_adversarial_notebook_guard_rejects_decoded_controls_and_accepts_latex() -> None:
    module = _load_guard()
    path = ROOT / "notebooks/en/01-comminution/01-the-record.ipynb"
    original = json.loads(path.read_text(encoding="utf-8"))
    control = copy.deepcopy(original)
    source = module.text_of(control["cells"][0]["source"]) + "\nCorrupt source: \u000b"
    control["cells"][0]["source"] = source
    findings = _checked_notebook(module, control, "01-comminution", path.name)
    assert any("cell 1" in finding and "U+000B" in finding for finding in findings), findings

    latex = copy.deepcopy(original)
    source = module.text_of(latex["cells"][0]["source"])
    latex["cells"][0]["source"] = source + "\nInline equation: " + r"$\bar{x}=\frac{\sum_i x_i}{n}$."
    findings = _checked_notebook(module, latex, "01-comminution", path.name)
    assert not any("disallowed decoded control" in finding for finding in findings), findings
