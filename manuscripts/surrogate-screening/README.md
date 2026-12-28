# Constrained search and surrogate evaluation

The public Zenodo article v1.2 evaluates the screened and unscreened searches across twelve authored scenarios. `main.tex` is now an unreleased v1.3 research draft that adds an exact-engine pilot of confidence-ranked polling. Its single-case result is negative for elapsed-time cost and is not a plant-performance study or a novelty claim. The v1.2 public PDF and Zenodo metadata remain unchanged; `publication-gate.json` lists the work required before any v1.3 deposit.

## Rebuild

From the repository root, with the pinned notebook environment installed:

```powershell
E:\_venvs\CAOS_OreFlow-notebooks\Scripts\python.exe manuscripts\surrogate-screening\run_guard_ablations.py models manuscripts\surrogate-screening\guard-ablation.json
E:\_venvs\CAOS_OreFlow-notebooks\Scripts\python.exe manuscripts\surrogate-screening\generate_evidence.py --guard-ablation manuscripts\surrogate-screening\guard-ablation.json
Set-Location manuscripts\surrogate-screening
latexmk -pdf -halt-on-error -interaction=nonstopmode main.tex
```

The evidence generator checks the 72 paired records and derives seven vector
figures, four result tables and the summary from the same case records and
committed nominal radius ablation. The optimizer counters measure distinct
cached trial states in fixed-weight multistart runs, including refusals. They
exclude the later weight path, uncached base/endpoint audits, model fitting and
screening inference. They do not instrument every simulator invocation or
measure elapsed time. A separate four-case filter-removal run checks all twenty case-policy rows and is reported outside the paired result. The source
uses pdfLaTeX-compatible packages because the CAOS publication workflow rebuilds
the manuscript with pdfLaTeX after reserving its version DOI.

The results, source TeX and figure generator are released with OreFlow under the
repository's MIT license. The deposited article PDF is CC BY 4.0.

Draft deposition metadata is staged in `zenodo-v1.3-draft.json`; it is not a published record.
