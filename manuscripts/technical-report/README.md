# Technical report

The authored source is `main.tex`, compiled directly with XeLaTeX.
`zenodo.json` records the report metadata. The version DOI, date, author,
title and concept DOI must agree with the publication record and product
identity.

## Generated inputs

From the repository root, use the project Python environment:

```powershell
& .venv-gpu/Scripts/python.exe scripts/generate_report_contracts.py --check
& .venv-gpu/Scripts/python.exe manuscripts/technical-report/generate_evidence.py
```

The contract generator writes `contracts.tex` when run without
`--check`. The evidence generator writes `evidence.tex` and vector PDFs
in `figures/`. Review changes to these generated inputs before building.

## Build and review

Install XeLaTeX and Poppler on PATH. Set `CAOS_TEMP_ROOT` to an external
scratch directory. Supply the actual reserved version DOI, publication
date and reviewed page count:

```powershell
& .venv-gpu/Scripts/python.exe scripts/build_technical_report.py --help
```

The builder snapshots and hashes its inputs, compiles three passes, checks
the log, verifies the PDF identity and checks text bounds on every page.
Its receipt and candidate remain in external scratch. `--write` installs
only the verified TeX and PDF. A build does not reserve or publish a DOI.

Run the local content gate with
`scripts/check_manuscript_depth.py --report`. Independent scientific
review, rendered-page inspection and publication checksum verification
remain separate acceptance steps.
