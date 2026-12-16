# Release verification record

This file is the release gate for OreFlow. It separates reproducibility evidence from serving evidence so a green local build is not mistaken for a live deployment. The newest release is first; each section records what was checked, where and when.


## 0.11.004, released and deployed, 2026-12-16

### Research and local checks

- The exact-engine COBYQA service passed eight focused solver and study tests. The service response schema, independent endpoint recomputation, SDD, artifact checks, notebook parity and depth, and frontend typecheck/build passed. The English and Spanish optimization lessons were executed in fresh kernels.
- The endpoint-defined local poll pilot on GeoMet lct-2 missed the target for GPS and local polling at 255 and 254 evaluations. COBYQA reached the target at call 29 of 235. This single pilot does not establish a timing advantage. Issue #156 remains open.
- The [technical report](https://doi.org/10.5281/zenodo.25290459) and [software record](https://doi.org/10.5281/zenodo.25292593) are published on Zenodo. The report PDF checksum matched the public record.

### Promotion and serving

- [PR #215](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/215), [#216](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/216) and [#217](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/217) promoted the validated changes to develop. [Develop CI](https://github.com/fsantibanezleal/CAOS_OreFlow/actions/runs/49802680006) and [main CI](https://github.com/fsantibanezleal/CAOS_OreFlow/actions/runs/49802881631) passed after [release PR #218](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/218).
- Tag [v0.11.004](https://github.com/fsantibanezleal/CAOS_OreFlow/releases/tag/v0.11.004) points to `111ac98541cf6073983af524713d7b42eb6daf4d`. The VPS checkout reports that SHA and `oreflow.service` is active. Public HTTPS returned version 0.11.004 from both health and build endpoints and HTTP 200 for the root.
- The first public COBYQA request encountered nginx's default read timeout. The live configuration now permits 600 seconds for the solver endpoint alone. `nginx -t` passed and nginx was reloaded. The repeat HTTPS solve on fixed GeoMet lct-2 returned a feasible endpoint, 237 evaluations and 62.66 seconds. [PR #219](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/219) records the matching deployment templates.

## 0.11.003, released and deployed, 2026-12-16

### Scientific and local verification

- The source-derived bake completed for 12 cases and 96 variants. All 15 evaluation jobs and 65 neural seed jobs ran fresh on the recorded CUDA configuration. The artifact guard verified the committed records and balances.
- The technical report is published at [10.5281/zenodo.25272282](https://doi.org/10.5281/zenodo.25272282). Its 52-page PDF was downloaded from the public record and matched SHA-256 ffc18c640c8ff4df8c4549ab3aa01c04d43b347f10f2667ea3ed97c672713e90. The source was independently reviewed; the final PDF has no clipped text boxes. Pages 2 through 52 match the reviewed rendering and the final title page was inspected separately.
- The report distinguishes the 66-pair confidence-ranked polling comparison from the earlier 72-variant screening experiment. Neither establishes a robust efficiency advantage. The measured-data cohort and controlled timing remain open in [issue 156](https://github.com/fsantibanezleal/CAOS_OreFlow/issues/156).
- CI runs static guards and the web build on the integration branches. Full training, simulation bakes and Python suites run locally. Recent develop CI runs took 27 to 38 seconds; the source-derived bake took hours on the workstation.
- The full Python suite and framework examples passed locally before the final report assertions were updated; the affected report tests then passed (73 tests). The frontend suite passed all 653 tests and the production build passed.
- The browser matrix covered 16 desktop combinations and four phone/tablet combinations in four disjoint groups. Three groups passed outright. The fourth found a tab-loading race in the benchmark census; the gate now waits for the rendered tabs and the affected combination was rechecked successfully, including the full benchmark page. The remaining checks in that group passed.

### Serving verification

- Task PR [#210](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/210) and promotion PR [#211](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/211) merged. Develop [CI](https://github.com/fsantibanezleal/CAOS_OreFlow/actions/runs/49736288306) and exact main [CI](https://github.com/fsantibanezleal/CAOS_OreFlow/actions/runs/49737046255) passed. Tag [v0.11.003](https://github.com/fsantibanezleal/CAOS_OreFlow/releases/tag/v0.11.003) points to `1e61f7d9b34c5b9fce05af4d96ffb6ab8d03bffc`.
- The ML VPS checkout at `/opt/fasl-apps/CAOS_OreFlow` is clean at the tagged commit. The frontend was rebuilt, `oreflow.service` is active and `nginx -t` passed. The public [HTTPS site](https://oreflow.ml.fasl-work.com/) reports 0.11.003 at `/healthz`; `/api/cases` returns 12 cases and `/api/benchmark` returns `oreflow.benchmark/v2`. The contract digest is `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`.
- Direct application and documentation routes returned HTTP 200. A nominal simulation returned HTTP 200 with `oreflow.live/v2` on `live-api`; the known infeasible classifier state returned HTTP 422 with `power_unreachable_at_cut`.
- The software archive is published as [Zenodo 25273879](https://doi.org/10.5281/zenodo.25273879). A fresh download of the 12,822,902-byte ZIP matched Zenodo's MD5 `7a4e9e7e74a97d1365f0c446a5eddabb`; SHA-256 is `98c5999f1226631813deee284a6e864be4babffae153465ba61097e5db0c983a`. The archive root identifies commit `1e61f7d` and its VERSION is 0.11.003.

## 0.11.002, released and deployed, 2026-12-12

### Scientific and reproducibility record

- `VERSION` is 0.11.002 and `.template-version` records CAOS Product Template 0.15.017 (`v0.15.017`). The release uses the ML VPS deployment class and the product domain `oreflow.ml.fasl-work.com`; the frontend pins `@fasl-work/caos-app-shell@0.26.4`.
- The release contains 12 process cases and 96 controlled case/variant runs. The pipeline supports restartable, fingerprint-checked checkpoints for expensive stages; the measured iron-plant lane evaluates lag-aware forward forecasts under its chronological embargo; sample-specific GeoMet optimization uses the exact engine and keeps the learned screen disabled outside its training envelope. Negative candidates and split rules remain represented in the records and report.
- The 40-page technical report is published as [Zenodo record 24690915](https://doi.org/10.5281/zenodo.24690915), under concept DOI [10.5281/zenodo.23783845](https://doi.org/10.5281/zenodo.23783845). Its frozen PDF is 366,361 bytes, MD5 `30a314800dc0ef82db0396cb1cbbd73e`, SHA-256 `d9e6cc151217fccf208c1c928c8c8fb5c10d05e1204f6fe47d13f29529f50cbc`; a fresh unauthenticated download matched the frozen file.
- The surrogate-screening manuscript is published as [Zenodo record 23895650](https://doi.org/10.5281/zenodo.23895650), under concept DOI [10.5281/zenodo.23833134](https://doi.org/10.5281/zenodo.23833134). The GitHub release archive is indexed as [Zenodo software record 25137703](https://zenodo.org/records/25137703), under software concept DOI [10.5281/zenodo.23862388](https://doi.org/10.5281/zenodo.23862388), for tag `v0.11.002`.

### Local verification

- Develop release commit `14b81a50c40188ed177261d0aafde6a14d07742a` passed CI run [49029741349](https://github.com/fsantibanezleal/CAOS_OreFlow/actions/runs/49029741349); release-record correction commit `1d547ec2fbe57ba19c828fadfc7c586c8b08c882` passed [49033158936](https://github.com/fsantibanezleal/CAOS_OreFlow/actions/runs/49033158936). Exact main commit `2ce81f61b352fb616f912dd0b62cb703f21bf8ef` passed [49033599108](https://github.com/fsantibanezleal/CAOS_OreFlow/actions/runs/49033599108); all required checks, web and guards passed, with product-plants skipped by the workflow for this release promotion.
- The full local Python test suite, framework examples, API examples, Ruff, contract/artifact/release guards, TypeScript, production build and 653 frontend tests passed. All 32 EN/ES notebooks executed in fresh kernels; four generated outputs were refreshed against current committed records.
- The local production-built app passed the full browser gate: **1,346/1,346 checks**, zero failures. It covered desktop resolutions 1280×800, 1600×900, 1920×1080 and 2560×1440, plus four phone/tablet states, both themes and languages, all content routes, workbench and Focus controls, accessibility/layout probes, state transitions, mathematical render checks and browser console. Captures were reviewed; the machine-local capture directory is intentionally not part of the repository.
- The production build emits the existing advisory that the main JavaScript chunk exceeds 500 kB; typecheck, build and tests pass. This is recorded as a bundle-size advisory, not a failed build.

### Public deployment verification

- Promotion PR [#151](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/151) merged `develop` to `main`. Tag [`v0.11.002`](https://github.com/fsantibanezleal/CAOS_OreFlow/releases/tag/v0.11.002) points to exact main commit `2ce81f61b352fb616f912dd0b62cb703f21bf8ef`. The ML VPS checkout is clean at that SHA and tag; `oreflow.service` is active and `nginx -t` passes.
- The public HTTPS site [oreflow.ml.fasl-work.com](https://oreflow.ml.fasl-work.com/) has a valid certificate and serves `/healthz` with version 0.11.002. `/api/cases` reports 12 cases and 96 variants; `/api/benchmark` returns `oreflow.benchmark/v2`; contract digest is `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`. A nominal `POST /api/simulate` returns `oreflow.live/v2` on `live-api` with maximum circuit relative balance error `1.5237194222411034e-13`. The known infeasible classifier/power state returns HTTP 422 `oreflow.rejection/v1` with `power_unreachable_at_cut`. Ten direct routes, including slash variants, return HTTP 200.
- The complete public browser gate passed **1,346/1,346 checks**, zero failures, across desktop and phone/tablet sizes, both themes and languages. Captures were visually inspected for the process circuit at 2560×1440, Spanish Focus at 2560×1440, the English introduction at 390×844, Spanish methodology at 768×1024, and the live optimizer. A live 390×844 Playwright check loaded `/introduction/` at 3,070 document pixels and confirmed a 650-pixel wheel scroll changes the document scroll position; `/methodology/` also loaded its expected heading directly. Thus the public narrow-page content is reachable by normal scrolling.
- Deployment npm audit reported one high `react-router@8.3.1` advisory. The reviewed advisories cover Framework-mode SSR route discovery and Framework/RSC deserialization, plus an RSC redirect issue ([DoS](https://github.com/advisories/GHSA-2rq8-3rm6-2w8f), [prototype pollution](https://github.com/advisories/GHSA-qhgm-jj2j-75wj), [RSC redirect XSS](https://github.com/advisories/GHSA-mjj8-rxh9-q8f5)). The deployed Vite SPA uses browser `BrowserRouter`, is served as static output by FastAPI, and has no React Router SSR, Framework mode or RSC endpoint. The finding is therefore non-applicable to the current deployed architecture; it is disclosed as a triaged audit finding, not represented as a zero-vulnerability audit.

## 0.11.001, maintenance verification, 2026-11-30

### Maintained behavior

- The published scientific release remains 0.11.001. Its tag `v0.11.001` points to release commit `1587e9fbdd72968cc9c74417f23d78a5ed2ef924`; the technical report remains Zenodo record 24676727 (version DOI `10.5281/zenodo.24676727`, concept DOI `10.5281/zenodo.23783845`) and the software archive remains record 24677707 (version DOI `10.5281/zenodo.24677707`, software concept DOI `10.5281/zenodo.23862388`). These workbench layout changes do not alter the engine, data, report, or archive; no new scientific version or Zenodo record was created.
- The repository remains adopted on CAOS Product Template 0.15.016 (`.template-version`) and pins CAOS App Shell 0.26.4 exactly in `frontend/package.json` and the lockfile. The shell update adds executive schema 2.1.0 support for causes whose weights are explicitly unquantified; OreFlow's scientific content continues to use quantified weights, and its engine, baked data, manuscripts and Zenodo records are unchanged.
- The 0.11.001 follow-up corrected four 2560×1440 uncertainty-panel fill failures (PRs #128/#129), compact workbench chart fill (PRs #131/#132), and compact-rail readability for the case picker, sample source, Sobol table and gravity response (PRs #134/#136). The latter also keeps fixed sample explanations available to assistive technology while visually limiting them to two lines at the compact viewport. All changes preserve the scientific record and the release version.

### Local verification

- Production build and TypeScript typecheck pass; `python scripts/check_web_baseline.py` passes with 114 source files, 55 tokens and 617 classes; `npm run contracts:check` reports both schemas fresh.
- `scripts/check_tech_matrix.py` confirms all 40 dependency pins match the SDD; `scripts/check_sdd.py` passes all 190 live requirements. Develop CI `46446622426` passed all four jobs at `851b63d3e9adce9b5eba44551ded9ba0a49b8fca`, including the frontend unit suite and planted-defect product guards.
- npm exposes `@fasl-work/caos-app-shell@0.26.4` as public with `gitHead` `e26616e0e6deb85c10437b7adecb0071d4059a3a`; the consumer install, schema validation and production build pass. The Shell publish workflow's byte-integrity step still reports that its Linux-built tarball differs from the directly published Windows-packed tarball; this does not change the published `gitHead`, but reproducible cross-platform packaging remains an open release-process item.
- The OreFlow browser gate passes 81 checks for the gold case at 1280×800 dark English, 79 for gold at 1280×800 dark Spanish, 79 for gold at 1280×800 light Spanish, and 81 for fine magnetite at 1280×800 dark English. These runs cover the named cases, viewport, theme and language combinations.
- The full local frontend run reported 649 passing tests and two test files unable to initialize because this workstation had no `CAOS_TEMP_ROOT`. With `CAOS_TEMP_ROOT` set to the external validation directory, the focused five-file rerun passed 33/33 tests, including both affected initialization paths. Develop CI `46423905277` and exact-main CI `46424721848` each passed all four jobs.

### Remote verification

- PR #134 merged the compact-rail correction to `develop`; PR #136 fixed the shell-boundary baseline findings and merged to `develop` at `27cf7d2ef54eaf18cb5ab28278149200113958e3`. Develop CI `46423905277` passed all four jobs. Promotion PR #135 merged to `main` at `f66c9126b25d92d90edc184ebbacf99e329fcdeb`; exact-main CI `46424721848` passed all four jobs, and that exact commit is deployed to the VPS.
- On 2026-11-30, the production VPS checkout was clean at `f66c9126b25d92d90edc184ebbacf99e329fcdeb`; `oreflow.service` was active and `nginx -t` passed. `/healthz` returned `ok`, service `oreflow`, version `0.11.001`; `/api/cases` returned 12 cases / 96 variants and contract digest `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`. The public routes `/`, `/introduction`, `/methodology`, `/implementation`, `/experiments`, `/benchmark`, `/workbench` and `/focus` all returned HTTP 200. A nominal `POST /api/simulate` returned `oreflow.live/v2` on `live-api`; an out-of-range throughput was rejected with HTTP 422.
- The installed shared-shell public gate passed 160 measured states at its default settle interval for the 1280×800 dark English combination. A separate broad 250-state run using a 3-second settle interval recorded two transient G3 WASM streaming-fetch errors on `/story/compare`; direct page recheck loaded its CDN assets successfully and the default-settle run passed. The 3-second settle run remains recorded as failed; broad public-shell coverage is not claimed as fully passing.

## 0.10.010, 2026-11-03

### Local verification

- Fresh GPU bake: 12 authored cases and 96 variants; all study, benchmark and measured-data lanes validated. `validation.json` records `passed: true`, no errors, and contract digest `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`. The learned lane ran on the RTX 4070 Laptop GPU; all 15 evaluation jobs and 65 neural-seed jobs ran fresh with no resumed checkpoints. Independent `scripts/check_artifacts.py` recomputed balances and method records.
- The direct pipeline entry now stages the committed HZDR particle, iron-plant soft-sensor and particle-model inputs when absent, without overwriting run-specific inputs. Its regression test passes.
- Readiness is current for 17 contracts. All repository guards, artifact checks, version coherence, manuscript release/Zenodo checks, 32-notebook structure checks, and use-case page generation checks pass. The full Python test suite passes when run with the documented external `CAOS_DATA_ROOT` and `CAOS_MODELS_ROOT`; the repository smoke guards and Ruff also pass.
- All 32 bilingual notebooks were executed in fresh kernels. `scripts/run_notebooks.py --check --tmp E:\\_Temp\\oreflow-notebooks-check-010` then passed the strict no-write comparison with no stale notebook outputs.
- All scientific framework examples completed, including a fresh 12-case learned-design comparison, fresh PyTorch/ONNX training and parity, SALib's 1,536-run committed sensitivity reproduction, GeoMet fold reproduction and accepted/rejected API examples. The GPU example reports its measured magnetite transfer rejection.
- Frontend contract generation, typecheck, all 606 tests and production build pass. The test suite was run with an external `CAOS_TEMP_ROOT`; there were zero skips in the successful run. The build emits the existing advisory for the 518 kB main JavaScript chunk.
- Shared-shell browser gate passed 1,412 measured states on the rebuilt bundle. OreFlow's browser gate passed 248 checks; the Focus walkthrough advanced, played, paused and verified all 12 case circuits (7 topology families, 12 result signatures) with no browser-console errors.
- The 38-page technical report for 0.10.010 is published at version DOI `10.5281/zenodo.23905019`, concept DOI `10.5281/zenodo.23783845`. The public file was freshly downloaded and SHA-256 verified as `a9a35dceaadba42fdc76efad0560c57d6023d3ccbffe774dfef33f2e65b2ab0c` (344,698 bytes). Manuscript checks read the published Zenodo record.

### Remote verification

- Release commit `19ef16b311521e6afcd51128ca0d8e2b513fd262` was promoted through PR [#122](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/122) to `develop` and PR [#123](https://github.com/fsantibanezleal/CAOS_OreFlow/pull/123) to `main`. Develop CI run `41601808048` and main CI run `41602406577` passed. Tag and GitHub release [`v0.10.010`](https://github.com/fsantibanezleal/CAOS_OreFlow/releases/tag/v0.10.010) point to exact main commit `b03620d03acbebf9095f230de4c5642bb2ac1e30`.
- The GitHub software archive is published by the Zenodo integration as [record 23911495](https://zenodo.org/records/23911495), version DOI `10.5281/zenodo.23911495`, under concept DOI `10.5281/zenodo.23862388`. The public 11,359,629-byte ZIP was downloaded fresh; its MD5 matches Zenodo (`171becbfeab00f4824df6c57349bd03f`) and SHA-256 is `480e49d2864a38afdb49bdf52b4b83d86a7c3f4ae3f0ba0211e836644040fbc1`.
- The ML VPS checkout at `/opt/fasl-apps/CAOS_OreFlow` is clean at the tagged main commit; `oreflow.service` is active and `nginx -t` passes. Public `/healthz` reports 0.10.010, and `/api/cases` reports 12 cases and 96 variants with the expected contract digest. Routes `/`, `/introduction`, `/methodology`, `/implementation`, `/experiments`, `/benchmark`, and `/focus/copper_porphyry_soft` return HTTP 200. Public API simulations for soft copper and fine magnetite return live results; an out-of-contract 50,000 t/h request returns 422.
- On `https://oreflow.ml.fasl-work.com`, the OreFlow browser gate passed 248 checks and the Focus walkthrough exercised all 12 circuits (7 topology families and 12 distinct result signatures) without browser-console errors. The complete public shared-shell gate passed all 1,412 measured states with zero failures. Captures were inspected for the desktop workbench, Focus, methodology and narrow phone layout.

## 0.10.009 release candidate, 2026-11-02

### Local verification

- Promoted a fresh, source-bound CUDA bake: 12 authored cases, 96 variants, all studies and measured-data lanes; `validation.json` reports `passed: true`, no errors, and contract digest `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`. HZDR particle training and the learned final fit ran on the RTX 4070 Laptop GPU. The 15 evaluation and 65 neural seed jobs were verified; checkpoint reuse is same-candidate only.
- Executed all 32 English and Spanish notebooks top to bottom in fresh kernels. Four generated learning/screening comparison notebooks were refreshed against the candidate record; no authored experiment source changed.
- `scripts/check_artifacts.py`, document/readiness checks, all repository guards, Ruff, the full Python suite and all framework examples passed. Framework examples recomputed the 12-case learning comparisons, ran CUDA training and ONNX parity, recalculated GeoMet samples, and checked API success and rejection behavior.
- Frontend: 606 tests passed with zero skips, typecheck passed, production build passed. The exact pinned Playwright Chromium was installed because the initial local environment lacked it. The build emits the existing >500 kB main-chunk advisory; build and tests pass.
- Complete optimizer parity passed: 96/96 exact case/variant IDs over eight shards, with unchanged input hashes.
- Application browser matrix passed 1,346 checks across 1280x800, 1600x900, 1920x1080, 2560x1440, phone 390x844 and tablet 768x1024, English/Spanish, light/dark, all routes and analytical controls. The shared-shell gate passed all 1,412 measured states, including Focus. Captures were inspected; there were zero gate failures.
- Rebuilt the 12-page technical report for v0.10.009, DOI `10.5281/zenodo.23864184`, from the validated record. The release tool froze 111,976 bytes with SHA-256 `de3a016545ac1c4618329fe907746292ce305efe64ee1df021a69fe3baa99172`; the reserved Zenodo draft was verified read-only and has zero files before upload.

### Remote verification

The technical report is published as [v0.10.009](https://doi.org/10.5281/zenodo.23864184), record 23864184 under concept DOI `10.5281/zenodo.23783845`. Its public file inventory contains exactly the frozen 111,976-byte PDF; Zenodo verified the MD5 and a fresh unauthenticated download against SHA-256 `de3a016545ac1c4618329fe907746292ce305efe64ee1df021a69fe3baa99172`. Pending: exact-commit CI, governed promotion to main, VPS deployment, and live HTTPS/API/browser verification. No software release or 0.10.009 deployment is claimed yet.

## Local optimizer parity protocol

CI still runs the same three nominal variants by default. The existing serial release command remains
available by setting `OF_PARITY=full` and running `npm --prefix frontend test -- src/test/optimizer-parity.test.ts`.
The release-only process runner partitions all 96 declared case/variant IDs deterministically; each child
is one Vitest process with one worker and a validated `OF_PARITY_SHARD=index/count`. It does not train models.

```powershell
# Use a fresh absolute output directory outside the repository; its parent must already exist.
$env:OF_PARITY_TIMEOUT='900000'
node frontend/scripts/optimizer-parity.mjs --workers 8 --out "$env:CAOS_TEMP_ROOT/optimizer-parity-release"
```

`--workers` defaults to 2 and accepts 1 through 8. `--plan` writes only inventory, assignments and
input hashes, explicitly without claiming parity. The output directory must be new. Alternate
`OF_DERIVED`/`OF_MODELS` roots remain supported; missing artifacts/models fail. Each shard writes a bounded
log and its actual Vitest JSON report. The aggregate admits only exact, unique, completed passing coverage
with zero child exits, no pending/failed/unexpected assertions, and identical before/after input hashes.
`result.json` records success only after all those checks; a plan or individual green exit is insufficient.
Source snapshots include engine/learning/test sources, runner, Python pipeline, contracts, data/models,
version, frontend configuration and package metadata/lock. Python cache directories are excluded.
Do not change these inputs during a run, including package metadata. Main owns the complete release run.

The original 2026-11-01 serial run completed 95/96 variants: its sole discrepancy was a dimensionless
runner-up margin, JavaScript zero versus Python `1.1102230246251565e-16` at a selected normalized objective
of `0.999379591139013`. Both formulas subtract selected and runner-up predicted objectives. Only margins
and differences within `2 * Number.EPSILON * S` (S: largest absolute objective operand across both runtimes)
receive the diagnostic-zero allowance. Four rounded operands contribute at most four unit roundoffs at
this local operand scale; near-equal subtraction itself is exact. This does not bound upstream model error.
The existing relative checks still apply to the objective operands, physical values and meaningful nonzero
margins. Nulls never equal finite values; iteration/count/status/proposal flags stay exact. Full release
success must be observed independently after this comparator change; the old 95/96 is not a passing run.

## 0.10.008 release, 2026-11-01

### Local verification

- The complete `scripts/smoke.ps1` run exits 0 and prints its final passed marker: all repository,
  contract, artifact, manuscript, notebook, readiness and design guards; Ruff; 1,304 Python tests with
  zero skips; all ten framework examples, including actual CUDA training and ONNX inference;
  603 frontend tests; type checking; and the production build.
- The final development-only ONNX serving correction passes the complete 604-test frontend suite
  and build, including an actual Vite exact-byte and unrelated-module rejection regression. All 134
  production files remain byte-identical. The canonical numbered developer launch passes seventeen
  API/artifact checks and twenty-nine browser interaction checks; owned shutdown preserves the
  independent service. This correction changes no scientific engine, model or runtime bytes.
- The current scientific bake computed all 3,072 design rows, fifteen evaluation jobs and sixty-five
  seed jobs on the RTX 4070 Laptop CUDA environment. Twelve authored cases and 96 variants validate
  without errors. Rejected transfer forecasts retain null scores, planned denominators, diagnostics
  and matched-fold comparisons. These simulator experiments do not establish operating-plant accuracy.
- All 32 bilingual notebooks execute in fresh kernels: 396 code cells, 76 PNG outputs and 174 checked
  numeric answer bindings. The higher uncertainty lessons compare recovery and energy sensitivities.
  Source experiments and interpreted results were independently reviewed.
- The complete optimizer parity run admits all 96 exact case/variant IDs across eight isolated
  workers, all exiting 0. All 305 before/after input hashes agree. The original 95/96 run remains
  failed evidence; its bounded diagnostic-margin correction is described above. Subsequent display,
  dependency and workflow adoption changes preserve the scientific engines, contracts, artifacts and
  models; their own frontend, browser and repository checks remain separate.
- The unmodified installed shell 0.19.11 gate passes 1,412 measured states with zero failures. The
  application matrix passes 1,346 checks plus 76 checks for the remaining small-screen combinations,
  with unchanged source and build: sixteen desktop modes and all eight phone/tablet modes, both
  languages and themes, all routes, Focus and return state, process controls, optimization, uncertainty,
  measured sources, chart navigation and browser console. Captures were inspected.
- Adopt the published `CAOS_PRODUCT_TEMPLATE 0.14.002 (tag v0.14.002)` record and exact shell package
  0.19.11. Product guard plants run in their own bounded CI job. Numbered local initialization,
  sandbox generation and owned development-process workflows are documented in `scripts/local/README.md`.
- The [technical report v0.10.008](https://doi.org/10.5281/zenodo.23850020) and
  [screening article v1.1](https://doi.org/10.5281/zenodo.23852504) are published under CC BY 4.0,
  each with exactly its reviewed PDF. Public metadata, downloaded hashes and release manuscript
  checks pass. The screening comparison retains its adverse result: 17.25% more recorded cached
  trial-state evaluations, with no simulator-cost reduction claim.

### Remote verification

The complete public installed-shell gate recorded 14 failures in 1,412 measured states: thirteen G8
events during pending-content arrival and one G4 artifact read interrupted by navigation. The separate
complete application matrix passed 1,422 checks. Publication preceded completion of the public shell
gate, so this release has no overall public-gate clearance. The
[release notice](https://github.com/fsantibanezleal/CAOS_OreFlow/releases/tag/v0.10.008) records that
result. Corrective work addresses explicit pending-content readiness and complete artifact transport
verification; the latter is tracked in [shared-shell issue 174](https://github.com/fsantibanezleal/CAOS_APP_SHELL/issues/174).

Source commit `a0a0c4a32c244747818df4f7826e0a872757965f` passed its
[exact-main CI](https://github.com/fsantibanezleal/CAOS_OreFlow/actions/runs/41324054715).
The [software archive](https://doi.org/10.5281/zenodo.23862389) retains the tagged source.
The deployed checkout was verified independently, and all seventeen public API checks passed against
fresh references computed in the native Linux runtime, using absolute tolerance 1e-12 and exact discrete
comparisons. That check covers the four nominal circuit families; it does not establish bit-identical
Windows-bake and Linux results. The ML VPS remains the product's sole deployment.

## 0.10.007 release, 2026-10-31

### Local gate

- Rebuilt the 12 authored process cases and 96 variants on the RTX 4070 Laptop GPU. CUDA training/export, ONNX parity, measured-sample, benchmark, learning, study, contract and manifest lanes passed. The committed contract digest is `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`.
- Regenerated and checked all 13 case pages. Record-based timing and methodology claims were reconciled in the bake guides, optimization methodology and digital-twin manuscript. The report PDF is the reviewed 10-page 0.10.007 artifact; the separate optimizer-screening paper is five pages and names the measured negative result.
- Repository guards passed, including the 124 live SDD requirements, artifact recomputation, readiness and contract checks, manuscript voice/tier-name rules, all 32 bilingual notebook structures, the three language-specific executive illustrations, and README coverage. `ruff` passed.
- The full Python suite passed: 884 tests in 2,285.36 seconds (one upstream Starlette deprecation warning). All nine framework examples passed, including CUDA training on the RTX 4070 Laptop GPU, ONNX parity, GeoMet recalculation and valid/invalid API examples. The dedicated framework pytest example passed 16 tests.
- The 32 notebooks passed static checks and fresh-kernel execution. The English/Spanish level-4 optimizer lessons checked selected saved decisions with the circuit engine and explained the paired benchmark. Those checks established reproduction and execution freshness; they did not establish that each comparison lesson ran every method it named. The subsequent release addresses that teaching gap.
- Frontend typecheck, 53 test files / 505 tests and production build passed. The full browser gate passed 1,346 checks across 1280×800, 1600×900, 1920×1080 and 2560×1440, phone 390×844 and tablet 768×1024; both themes and languages; all app views, content tabs, Focus, optimizer and uncertainty reruns, source views, architecture modal, case topologies, and browser console. Captures were read. The test specifically verified that a case/control change clears stale sweeps, infeasible states are surfaced, and the mobile flowsheet is keyboard-scrollable.

### Remote gate

- Release PR #113 merged to `develop` at `2adb91177e8dcca6298b822e221ec3e16280c0d4`; exact-candidate CI run `41209090180` passed its web, checks and guards jobs. Promotion PR #114 merged to `main` at `a6c98f0fa56cefa3c8d1fc3e7ef34d27c7a36d7a`; promotion CI run `41209424374` passed the same jobs. Annotated tag `v0.10.007` and the GitHub Release point to that `main` commit.
- Both authorized Zenodo records are published under CC BY 4.0. The [technical report](https://doi.org/10.5281/zenodo.23837152) is record 23837152 (concept DOI `10.5281/zenodo.23783845`); its PDF is 93,593 bytes, MD5 `5d2f837adbfd9f7b7e16cb71828f5753`, SHA-256 `9dd06dea388d40ae2742b02be810372be53e3c5e61e37943ea8dc29087d6997b`. The [optimizer-screening article](https://doi.org/10.5281/zenodo.23833135) is record 23833135 (concept DOI `10.5281/zenodo.23833134`); its PDF is 84,930 bytes, MD5 `586fdef3416ec3324b2d6a09d77fd3e8`, SHA-256 `8ab1916ea7ada63ae055e019390811dca72393765b2f8da0f35783433ea3f388`. Public record metadata and file checksums were read back after publication.
- `deploy/setup-vps.sh` completed with exit code 0 on 2026-10-31 after feeding the script through a CRLF-safe SSH input stream. The ML VPS checkout at `/opt/fasl-apps/CAOS_OreFlow` is on `main` at `a6c98f0fa56cefa3c8d1fc3e7ef34d27c7a36d7a`; the service is enabled and active, the checkout is clean, frontend build passed and `nginx -t` passed.
- Post-deployment public HTTPS checks on 2026-10-31: `/healthz` reports 0.10.007; `/api/cases` reports 12 cases / 96 variants and contract digest `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`; nominal `POST /api/simulate` returns the `oreflow.live/v2` schema on `live-api`; an out-of-range 50,000 t/h request returns HTTP 422. `/`, `/introduction`, `/methodology`, `/implementation`, `/experiments`, `/benchmark` and `/focus/copper_porphyry_soft` all return HTTP 200.
- The full public browser gate (`OF_BASE=https://oreflow.ml.fasl-work.com`, `OF_MATRIX=full`) passed **1,346 checks**, exit code 0, on 2026-10-31. It covered desktop viewports 1280×800, 1600×900, 1920×1080 and 2560×1440, phone 390×844, tablet 768×1024, both themes and languages, Focus and return state, all routes and content tabs, simulator/optimizer/uncertainty/source interactions, five architecture diagrams, stale-sweep invalidation, infeasible-state messaging, and browser console. Captures were inspected, including the public Focus and phone workbench views.

## 0.10.004, 2026-10-27

### Local gate

- Expanded the applied notebook curriculum to 30 lessons: five topics (comminution, flotation kinetics, ML validation, constrained optimization, uncertainty and sensitivity), three levels, and English/Spanish mirrors. The notebooks use OreFlow's production APIs and records, carry sourced explanations and limitations, and include seeded SALib Sobol studies. Fixed the generator's reversed language-specific instructions.
- `scripts/check_notebooks.py` passes; all 30 notebooks execute in place and in fresh kernels from a clean temporary copy.
- Rebuilt all release artifacts for engine 0.10.004 on an RTX 4070 Laptop GPU. Validation passed for 12 cases / 96 variants, learning, benchmark, studies and measured-sample lanes; CUDA training/export and ONNX parity completed. Bake timings: learning 11397.0 s, cases 5786.6 s on 12 workers, studies 536.4 s and real samples 145.1 s. Contract digest `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`.
- Regenerated all 13 use-case pages and refreshed the manuscript and bake guides from the 0.10.004 records. Updated benchmark claims and record-derived assertions to the new deterministic bake.
- The complete `scripts/smoke.ps1` gate passed: repository guards, SDD (124 requirements), artifact and generated-page checks, Ruff, full Python suite, nine framework/API examples including CUDA and ONNX, frontend typecheck, 53 files / 505 tests, and production build. The standalone notebook runner also passed all 30 notebooks in fresh kernels.
- The full local browser gate passed 1,314 checks across 1280x800, 1600x900 and 2560x1440 desktop sizes, 390x844 phone and 768x1024 tablet; both themes and languages; every content tab; workbench, Focus, optimizer, uncertainty, data sources and the calculated Focus walkthrough. No layout, data-load, equation, interaction or browser-console failures were recorded. The first run exposed a gate locator using visible text for accessible-name-only icon buttons; the locator was corrected, and the complete rerun passed.

### Remote gate

- Release PR #104 merged to `develop` at `a700d67121bca75fa25c823895ff8b9f5bef8b0f`; develop CI run `40499568969` passed. Promotion PR #105 merged to `main` at `f1ee2339d8fb4ac31879909f64a6bde47fb514c7`; main CI run `40499951157` passed. Immutable tag `v0.10.004` and the GitHub Release were created at that main commit.
- The VPS deployment script fast-forwarded `/opt/fasl-apps/CAOS_OreFlow` from `c2cee174e04066d5e3b02c3f76760b7db96a6629` to the tagged commit, installed runtime requirements, rebuilt the frontend, passed `nginx -t`, restarted `oreflow.service` and passed the retrying local health and catalog checks. The brief connection-refused retry after restart recovered; the service then reported 0.10.004. The checkout and build are owned by `fasl:fasl`, the checkout is clean and the temporary deployment script was removed.
- External HTTPS verification: public `/healthz` reports 0.10.004; `/api/cases` reports 12 cases / 96 variants and the expected contract digest; nominal `POST /api/simulate` for soft copper porphyry, fine magnetite, free-milling gold and phosphate matches each baked recovery within `1.8e-13` absolute. Phosphate is served by the deslime-rougher family. A 50,000 t/h request returns HTTP 422. `/`, all five content routes and `/focus/copper_porphyry_soft` return HTTP 200.
- The public browser gate (`OF_BASE=https://oreflow.ml.fasl-work.com`) passed 244 checks covering its desktop smoke combinations, content tabs, phone and tablet layouts, Focus, live optimizer and uncertainty reruns, source records, walkthrough, language/theme rendering and browser console. The 1,314-check full matrix passed against the same production bundle locally before release.

## 0.10.002, 2026-10-25

### Local gate

- Corrected the GeoMet source-sample selector's 1 px text clipping at 1280x800 without changing the shared shell; the CSS ownership guard passes.
- Rebuilt all release artifacts for engine 0.10.002: 12 cases / 96 variants, 3,072-state learning design, benchmark, studies, GeoMet real-sample lane, manifests and validation. The RTX 4070 Laptop MLP ran 3,000 epochs on CUDA. Validation passed with no errors; contract digest `0d2b65d272f3abcc6adffbf0f734c985cb002ab5cb665c109b8e8e9e31cecbd7`.
- Bake timings: learning 3,576.9 s; cases 3,517.3 s on 4 workers; studies 315.8 s; real samples 124.4 s. The final fitted model identity records `torch.nn.Sequential (cuda)`.
- Regenerated 13 use-case pages and the manuscript's version and bake measurements from the committed records.
- The complete `scripts/smoke.ps1` gate passed: 877 Python tests, nine numerical/API framework examples including CUDA and ONNX, 52 frontend test files / 503 tests, typecheck, and production build. Three record-based documentation assertions found old timing/version claims on the first run; all three passed after correcting the guide and manuscript.
- The full local product browser gate passed 1,312 checks over 1280×800, 1600×900, 1920×1080 and 2560×1440 desktop sizes, plus 390×844 phone and 768×1024 tablet combinations; it checked light/dark, English/Spanish, all routes, process views, Focus entry/return, optimizer and uncertainty runs, sample selection, and browser console errors. The previously clipped Spanish GeoMet sample option passes.

### Remote gate

- Release PR #96 merged to `develop` at `1724669bdce199fb67cdcfbb3da7a62c52d0489e`; develop CI run `40205279623` passed. Promotion PR #97 merged to `main` at `db94f4b6f1abdd985005f297ca9293ddebce48ae`; main CI run `40205616785` passed.
- Immutable tag `v0.10.002` and the GitHub release were created at the main release commit. The ML VPS deployment script fast-forwarded `/opt/fasl-apps/CAOS_OreFlow`, rebuilt the frontend, validated nginx configuration, restarted the service, and passed its retrying health check. Public `/healthz` reports version 0.10.002; public `/api/cases` reports 12 cases, 96 variants, and the expected contract digest.
- Public `/`, `/introduction`, `/methodology`, `/benchmark`, `/implementation`, `/experiments`, and `/focus/copper_porphyry_soft` all returned HTTP 200. Public nominal simulations for soft porphyry, fine magnetite, and free-milling gold returned HTTP 200.
- The full public browser gate passed 1,312 checks across desktop, phone and tablet, both themes and languages, all five content routes, Focus, optimizer, uncertainty, source selection, and browser-console checks. The previously clipped Spanish GeoMet selector passes on the deployed site.

## 0.10.000, 2026-10-24

### Local gate

- Shared-base review: OreFlow already pins the latest published shell, `@fasl-work/caos-app-shell` 0.19.1, and contains the template 0.11.001 lazy routes, shared vendor chunks, chart interaction work and Vite 8.3.5. Adopted template 0.11.002's UTF-8 guard diagnostics and recorded `.template-version`; the adversarial Windows `cp1252` pipe regression check passes.
- The corrected 0.10.000 bake completed on the RTX 4070 Laptop workstation: learning 3590.0 s, cases 2892.7 s on 4 workers, studies 238.9 s, real samples 107.0 s; contract, benchmark, manifests and final validation completed in under one second each. `validation.json` records `passed: true`, CUDA for final MLP training and exported ONNX parity checks.
- The new artifacts contain 12 authored cases and 96 variants. All case records, manifests, benchmark, learning, studies and measured-sample artifacts carry engine version 0.10.000 and the same contract digest. `scripts/check_readiness.py` reports current.
- Manuscript and learned-lane findings were refreshed against the new records. `tests/test_manuscript_claims.py`, `tests/test_learning_findings.py`, `tests/test_docs_counts.py` and the nominal kinetics findings test pass after those updates.
- The canonical `scripts/smoke.ps1` release gate passed: repository/readiness/SDD/contracts/artifact guards, the complete Python suite (877 collected), all framework examples (including PyTorch 2.12 CUDA execution on the NVIDIA RTX 4070 Laptop GPU and ONNX parity), API examples, and frontend typecheck, 52 test files / 503 tests, and production build.
- Browser release gate passed: the full matrix recorded 1,224 desktop checks across 16 viewport/theme/language combinations and 12/12 interaction-review checks. The screenshot review caught a phone-only flowsheet that was clipped without a clear pan affordance. After adding a focusable horizontal scroller, keyboard arrows, a visible pan indicator, and correcting the gate to visit the app-owned Case and Methods tabs, the responsive gate passed 76/76 checks across phone and tablet in both tested theme/language combinations. A corrected 1280x800 desktop gate passed 77/77 checks, including all four app-owned Methods and Case tabs, the focus route and its return path. The browser gate measured the phone flowsheet at 356 px viewport width and 700 px drawing width; ArrowRight moved the drawing 256 px. Captures of the workbench, optimizer, focus view, phone circuit and phone benchmark were inspected.

## 0.10.001, 2026-10-25

### Local gate

- Synced against the current CAOS bases: Shell 0.19.2 and Product Template 0.11.002. OreFlow now consumes the shell's G5 correction for controls inside static content headers; no local shell fork or template override is used.
- Repaired the app-owned rail and stage sizing, focus-action placement, tab-content fit and chart bounds; corrected narrow-screen introduction width, chart clipping, Spanish licensing text and the selector's small-screen label fit. The normal app remains tabbed, and Focus is directly reachable from the rail.
- The full release bake passed for engine 0.10.001: 12 cases / 96 variants, benchmark, studies, real-sample lane, manifests and artifact validation. The learning record confirms CUDA training on the RTX 4070 Laptop GPU (3,000 epochs); PyTorch-to-ONNX maximum absolute differences were 1.55e-6 (surrogate) and 3.46e-6 (guard), within the 1e-5 tolerance. The bake took 6,901 seconds for learning, 7,611 seconds for cases, 623 seconds for studies and 320 seconds for real samples. The candidate's validation record reports `passed: true` and no errors.
- After adopting the baked artifacts, `scripts/check_artifacts.py` and `scripts/check_version_coherence.py` passed. `npm test` passed 52 files / 503 tests, and `npm run build` passed typecheck and production build.
- The complete `scripts/smoke.ps1` release gate passed: all repository guards, 877 Python tests, all nine framework examples (including CUDA and ONNX), FastAPI examples and endpoint assertions, 52 frontend test files / 503 tests, typecheck and production build. The first smoke attempt caught stale generated case pages and four mismatched release-version/timing references; these were regenerated or corrected, the four targeted tests passed, and the full clean rerun passed.
- The post-bake product browser gate passed 32 checks at 1280x800 dark/English against the 0.10.001 API. It exercised every workbench view and content route, focus entry/return, a live optimizer run, uncertainty rerun/revert, sample-backed engine view, classifier-cut mode, and browser console errors. All 12 cases rendered and produced seven distinct unit/stream topology signatures.
- The current shell gate passed 680 measured states with zero failures and 71 captures: 768x1024 and 1280x800 in both themes and languages, plus 390x844 and 1280x800 wide-font passes. The stage's limiting measured fill was 86.31%; the minimum workbench instrument share was 50.01%. Captures of the phone, workbench and Focus layouts were inspected.
- Promotion, VPS deployment and public-host verification are pending; the local results above are not recorded as a live release.

### Remote gate

- Release and promotion PRs, trunk CI, tag and VPS deployment: pending completion.
- Public API, direct-route and browser checks: pending completion.

## 0.09.000, 2026-10-05

The fixes of the adversarial validation of the implementation (issue #82): every equation, model and piece of logic
checked against its source and against every input the contract admits, each finding verified before it was fixed,
each fix with a test that fails on 0.08.001.

### Local gate

- The first release bake (2026-10-05, 02:48 to 04:24, on an otherwise idle machine: learning 3610 s, cases 1849 s on
  12 workers, studies 151 s, real samples 108 s) passed its validation. Compared leaf by leaf with 0.08.001's
  records: 223,388 values equal, 196,404 changed, 19,703 added and 5,128 removed, every change from the fixes.
  Re-measuring the pages on it found five process-water capacities off their declared rule, because the fixes moved
  the nominal need (oxide copper 3.3% above it instead of 5%); `test_case_rules` and `test_cases` caught it. The five
  were re-authored by the rule (eb8621f), and that bake was not committed.
- The second bake was started with a 3-hour bound sized from the idle bake and was killed by it at 12:49, still in its
  learning stage, while another session's job held part of the machine; the bound was the error. Restarted with a
  9-hour bound.
- The release bake (2026-10-05, 13:10 to 17:04) into a sandbox seeded with the committed measured-lane records and
  the particle lane's model: learning 7843 s on CUDA (RTX 4070 Laptop GPU), cases 5388 s on 12 workers, studies 409 s,
  real samples 352 s, the contract, benchmark and validation stages 2.3 to 2.5 s each, while the other job held part
  of the machine. `validation.json` records `passed: true`. Compared leaf by leaf with the first bake: 434,551 values
  equal and 4,282 changed, all where the capacity enters (the optimizer and uncertainty records of the five cases, two
  cases' seed-study probabilities, the plant definitions), in random-forest scores at their last bits (at most
  5.7e-14 relative) and in the timings; the exported networks, the scalers and the screen are byte-identical. Compared
  with 0.08.001's records: 223,556 equal, 196,562 changed, 19,579 added, 4,802 removed. It was adopted whole.
- `scripts/check_artifacts.py`, every guard (template residue over 527 tracked files, content standards, CI budget,
  units, interface formulas, the bilingual diagrams, the SDD with 103 live requirements) and the use-case page check
  (13 pages) pass on the adopted records; ruff and the typecheck pass. The worktree carries no environments, so the
  steps of `scripts/smoke.sh` were run one by one with the repository's `.venv-gpu`.
- The suites: Python 609 of 609 (1892 s), and the tests that read the documents changed after that run passed again
  on the final tree; frontend 501 of 501 on the final tree (446 s). `OF_PARITY=full`: 96 of 96 variants in six
  processes of two cases each (437 to 2921 s per process). `OF_CORNERS=full`: the cut-mode envelope's corners in all 12
  cases, 12 of 12 (164 s). The nine framework examples pass.
- The browser gate against the service (`uvicorn app.main:app`, as the VPS serves the site). The first full run on the
  release build passed 1,328 of 1,332: the workbench's Sobol table was 8 to 32 px wider than its panel at 1280x800 in
  both themes and languages, because the new "within error" label sat in a cell that could not wrap; it now wraps
  (3c4c131, 52ab94f). Reading the captures then found passages written before one ore group out existed or before
  the cut-mode refusals (the Benchmark's learned captions, the Experiments Splits topic, the precompute's stage table,
  the Introduction's contract sentence), and a sweep for statements the fixes made untrue found the same in the
  design document, PE-30b and three framework pages; each was restated with a test (9f62e02, 13bb53c). On the final
  build (`index-DH8Uoys2.js`): 1,332 of 1,332 checks, the full matrix in 16 combinations, the review pass and the phone and tablet
  pass, captures read.
- The convergence verdicts: every feature's `tasks.md` gives each live requirement's gate and its result in this
  release's runs: 103 of 103 live requirements met, across the seven live features (the GeoMet lane's seven with the process engine's).

### Remote gate

- Release PR #83 merged into develop at `79327a3`, where CI `37380742954` passed. Promotion PR #84 merged into main at
  `915db64`, where CI `37381976916` passed; tag `v0.09.000` and its GitHub release.
- The VPS updated through `deploy/setup-vps.sh` (unchanged since 0.08.000), the release's copy run from `/root/` and
  removed after: it fast-forwarded `483fe69` to `915db64`, rebuilt with the local release build's bundle hash
  (`index-DH8Uoys2.js`), passed the nginx config test, restarted the service and passed its local checks (the service
  answered after its restart's brief connection-refused retries). The checkout and its build are owned by the service
  user.
- External checks on the public name, 24 of 24: `/healthz` reported 0.09.000; 12 cases and 96 variants with contract
  digest `1cfa2df0d46d`, and the benchmark equal to the release's; `POST /api/simulate` for the soft porphyry's nominal
  and cut-mode states, the magnetite and the free-milling gold nominal states matched the records within 4.9e-15
  relative on every physical metric, with unit balances within 1.5e-13. The first run compared the round-off
  diagnostics (`balance_max_relative_error`, `species_consistency_error`) relatively as well and reported them as
  differences of up to 2.3e-4 relative: values near 1e-13 whose last digits differ between Linux and Windows; they are
  held absolutely, below 1e-9, as the trace's own checks do. A throughput of 50,000 t/h answered 422 `out_of_range`; the
  root, every content page with and without its trailing slash and a focus route answered the app with 200; the ONNX
  runtime module is served as JavaScript and its wasm as `application/wasm`; the certificate is Let's Encrypt YE1 for
  the host, valid to 2026-12-12. The removed GitHub Pages copy answers 404.
- The browser gate against the public host (`OF_BASE=https://oreflow.ml.fasl-work.com`): 248 of 248 checks (the smoke
  pair with the architecture modal, the five content pages and every tab, and the phone and tablet pass), its
  captures read.

## 0.08.001, 2026-10-04

A patch of 0.08.000: the service answers a direct request for a page again.

### Local gate

- The release bake of 2026-10-04 into a sandbox seeded with the committed measured-lane records and models, on an
  otherwise idle machine: learning 2646 s on CUDA (RTX 4070 Laptop GPU), cases 905 s on 12 workers, studies 68 s,
  real samples 64 s, every other stage under 1 s. `validation.json` records `passed: true`. Compared leaf by leaf with
  0.08.000's records: 397,879 values equal; the differences are the version stamps and the manifest hashes that
  follow, the timings, and 183 random-forest scores in their last bits (at most 4.4e-14 relative). The exported
  networks, the scalers and the screen are byte-identical. It was adopted whole.
- `scripts/check_artifacts.py` and the guards pass on the adopted records.
- The first develop CI run of the patch failed: ruff flagged an import placed mid-file in the new route test, and
  the use-case pages still named engine 0.08.000 after the bake's restamp. The local run had taken the suites and
  the guards but skipped those two steps of `scripts/smoke.sh`; both are fixed, and the whole smoke script then
  passed (the eight guards, the use-case pages, ruff, the Python suite, the framework examples, the typecheck, the
  frontend suite and the build).
- The suites on the final tree: Python 541 of 541 (307 s); frontend 439 of 439 (218 s). The route test runs the service's fallback with and without
  a `404.html`; its first case fails on 0.08.000.
- The browser gate ran against the service itself (`uvicorn app.main:app`, as the VPS serves the site), not the Vite
  preview, whose own fallback had hidden the defect. Its first run there stopped at the learned lane: Starlette took
  the ONNX runtime module's type from Windows' table, `text/plain`, and the browser refused it (the VPS, on Linux,
  serves it as JavaScript). The service now declares `.mjs`, `.js` and `.wasm` itself, with a test. The rerun:
  1,332 of 1,332 checks on the release build (`index-CzFFuYb_.js`): the full matrix in 16 combinations, the review
  pass and the phone and tablet pass, with every content page reached by its direct route.

### Remote gate

- Release PRs #77 and #78 merged into develop; the first develop CI run (37229516957) failed on the two steps the
  local run had skipped, and the second (37230505715) passed. Promotion PR #79 merged into main at `483fe69`, where CI
  `37230807034` passed and no Pages run started; tag `v0.08.001` and its GitHub release.
- The VPS updated through `deploy/setup-vps.sh` (unchanged since 0.08.000), the release's copy run from outside the
  checkout: it fast-forwarded `09efdc4` to `483fe69`, rebuilt with the local release build's bundle hash
  (`index-CzFFuYb_.js`), passed the nginx config test, restarted the service and passed its local checks. The
  checkout and its build are owned by the service user.
- External checks, on the public name: `/healthz` reported 0.08.001; 12 cases and 96 variants with contract digest
  `2b35e7d0fd6b`, and the benchmark byte-equal to the tag's; `POST /api/simulate` for the soft porphyry's nominal and
  cut-mode states, the magnetite and the free-milling gold nominal states matched the records within 3e-15 relative,
  with unit balances within 1e-13; a throughput of 50,000 t/h answered 422 `out_of_range`; the root, every content
  page with and without its trailing slash, and a focus route answered the app with 200; the ONNX runtime module is
  served as JavaScript; the certificate is Let's Encrypt YE1 for the host, valid to 2026-12-12. The removed GitHub
  Pages copy answers 404.
- The browser gate against the public host (`OF_BASE=https://oreflow.ml.fasl-work.com`): 248 of 248 checks (the smoke
  pair with the architecture modal, the five content pages and every tab, and the phone and tablet pass), its
  captures read.

## 0.08.000, 2026-10-04

### Local gate

- The release bake of 2026-10-03 into a sandbox seeded with the committed measured-lane records:
  - contract, 2.1 s;
  - learning, 15303 s on CUDA (RTX 4070 Laptop GPU);
  - cases, 4445 s on 12 workers;
  - benchmark, 3.9 s;
  - studies, 378 s;
  - real samples, 394 s;
  - manifests and validation, 3.7 s.

  `validation.json` records `passed: true`. Another session's job held every core for the whole bake (CPU load at
  100%), so the stages ran four to six times longer than the development bake's; the bake's four-hour stack dump
  fired once in the learning stage (the five-seed network study, progressing) and did not stop it. Its wrapper's
  2.5-hour deadline was removed while it ran, so the deadline would not kill a bake that cannot reuse its learning
  record. Compared leaf by leaf with the development bake adopted earlier in the release:
  - 397,647 values equal;
  - the differences are the engine version, the contract digest (E-15 changed the classifier cut's help text), the
    refractory gold grade ceiling (60 to 38.6 g/t, E-19), the source notes the W batch rewrote, the benchmark's
    range sources (88 new fields), the timings and the byte counts that follow, and 186 learning scores at their
    last bits (below 1e-12 relative);
  - the exported networks, the scalers and the optimizer's screen are byte-identical.

  It was adopted whole; `models/` is unchanged.
- `scripts/check_artifacts.py` passed on the adopted records. The content guard, which now flags private references,
  passes on them; it had flagged the development bake's source notes.
- The suites on the adopted records:
  - Python: 538 tests passed (1534 s, beside the frontend suite and the other job), and 538 of 538 again on the
    final tree (685 s);
  - frontend: the first run passed 435 of 436 (514 s); the one that failed was the optimizer parity's
    `copper_oxide/nominal`, which ran out of its 300 s on the loaded machine, and the limit is now raised for a
    release (`OF_PARITY_TIMEOUT`). On the final tree, after the capture fixes and the one-deployment change below, 439 of 439 passed (187 s);
  - `OF_CORNERS=full`: the cut-mode envelope's corners in all 12 cases, 12 of 12 passed (182 s);
  - `OF_PARITY=full`: 96 of 96 variants passed, in six processes of two cases each.
- The guards: content standards, template residue (519 tracked files), the SDD (103 live requirements with real
  gates), the CI budget, the bilingual architecture diagrams, units and interface formulas; the use-case page check
  (13 pages match the records); the production build.
- One deployment. The plan's deploy class is `vps-service` on the ML VPS, yet the template's GitHub Pages workflow
  had published a second copy of the site since 0.02.001, and the releases had checked it as a mirror. This release
  deletes the workflow and its build path (the `/CAOS_OreFlow/` base, the per-route copies of `index.html`; the
  service answers every page route itself), disables Pages on the repository, and rewrites the pages, diagrams and
  docs that described two hosts. The template-residue guard fails on the workflow or on any page or doc pointing to
  the copy: on the 0.07 tree it names the workflow and three files.
- The convergence verdicts (W-09): every feature's `tasks.md` gives each live requirement's gate and its result in
  this release's runs, the process engine's 43 rows included: 103 of 103 live requirements met, across the eight
  features (the GeoMet lane's seven with the process engine's, where its earlier verdicts are).
- The browser gate on the served build of the release (bundle `index-NqgWRgWC.js`):
  - the full matrix (1280x800, 1600x900, 1920x1080 and 2560x1440; dark and light; English and Spanish), the
    review pass and the phone and tablet pass: 1,332 of 1,332 checks (1,240 in the matrix's 16 combinations, 12 in
    the review pass, 80 at 390x844 and 768x1024), and every capture read;
  - the gate had not run since the 2026-10-02 integration merge. Its first run on the candidate failed 24 checks
    and the first full matrix 29 more: layout, locale and figure defects that the batches had introduced one at a
    time, each invisible to the unit suites. All were fixed before the matrix passed
    1,308 of 1,308;
  - that run's 1,130 captures were then read as contact sheets, and showed 15 defects no check measured. A GeoMet
    sample's Case view quoted the synthetic case's recovery (94.2%) as "Engine, this state" while the sample
    computed; the optimizer's weight and the uncertainty record's seed and samples kept the live run's values over
    the baked record; the dark architecture modal's full-size toggle could not be read (shell known defect 13);
    the real sources' Case views left blank bands at 1920 and 2560 px, an hour's forecast table cut to four of nine
    rows; wide figures drew 4 to 5 px labels on a phone; the Spanish Implementation tab row ended mid-word with no
    sign it scrolled; captions and tables carried raw symbols ("A_j(x)", "2^-10", "diag(S^E)", "Dc", "K1"); a fold
    table dropped trailing zeros and a windows table printed ungrouped counts. Each is fixed with a check in the gate
    or a test, except the heatmap's label chips, which are read from the captures; the phone pass now scrolls each
    view into place before its capture (several had captured only the rail);
  - two of the new checks were wrong on their first run and were corrected: the hour layout check measured the
    chart's legend table, and the toggle check ran before the diagram that renders the toggle had loaded;
  - the next full matrix passed 1,320 of 1,324: the four failures were the GeoMet sample's Case view at 2560 x 1440
    in every theme and language, whose side panel was 28% filled once it stayed beside the facts. The view now
    charts every sample against its locked-cycle test (the engine, the GeoMet lane, and the chosen sample at the
    current state): across the view under the facts and the comparison on large screens, and in a sub-tab of its
    own below them, where under the facts it had got a 60 px plot at 1280 x 800 in Spanish. The gate holds that
    sub-tab to the view rules. A full matrix on that build passed 1,332 of 1,332; its captures showed the facts'
    column half empty beside a crowded comparison panel at 1600 x 900, so the comparison's two notes moved under
    the facts, and the first run after it caught "150 / µm" broken over two lines in the gap sentence, whose
    numbers now keep their units on their line. That build passed 1,332 of 1,332 again; the one-deployment
    change then rewrote the Implementation page's deployment topic, its release figure and the modal's text, and
    the final build passed 1,332 of 1,332, its captures of those views read.
- The documentation (review of 0.07.000, W-01 to W-57): every methodology page from 02 to 18 that quotes a record,
  the data contracts, guide 03 and the manuscript are read by claims tests; methodology pages 03, 12 and 13 had kept
  0.07 numbers and are current. Claims were checked against their primary sources on 2026-10-03: the phosphate
  review gives neither the desliming size nor the concentrate target the 0.07 pages cited it for, and the case now
  labels both authored. The sixteen Methodology figures are exported to `docs/svg/` and held to the app by a test;
  rendering them showed figure 15's labels overflowing in the app as well (added during 0.08, after the last gate
  run), and it was redrawn.

### Remote gate

- Release PR #75 merged into develop, where CI `37214660465` passed. Promotion PR #76 merged into main at `09efdc4`,
  where CI `37217238017` passed and no Pages run started; tag `v0.08.000` and its GitHub release. Main had held the
  2026-10-02 integration merge (`9ae0446`), whose CI failed on the stale records while the Pages workflow still
  published it; Pages was disabled on the repository and its environment deleted before this promotion.
- The VPS updated through `deploy/setup-vps.sh`, the release's copy run from outside the checkout: `1a9fac9` to
  `09efdc4`, the local release build's bundle hash (`index-NqgWRgWC.js`), the nginx config test, the restart and the
  local checks passed.
- External checks: `/healthz` reported 0.08.000; the catalog, the benchmark (byte-equal to the tag's), four
  simulations against the records, the 422 rejection and the certificate passed. **A direct request for a content
  page or a focus route answered 404**: the service's fallback to the app relied on a `404.html` that only the
  removed Pages build path wrote, and the local gate had run against the Vite preview, whose own fallback answers
  every route. 0.08.001 fixes it and runs the gate against the service.

## 0.07.000, 2026-09-30

### Local gate

- The committed bake of 2026-09-30, in the new stage order (learning before the cases, which read its screen):
  - contract;
  - learning, 4082 s on CUDA (RTX 4070 Laptop GPU);
  - cases, 1293 s on 12 workers;
  - benchmark;
  - studies, 129 s;
  - real samples, 3 s;
  - manifests and validation.

  `validation.json` records `passed: true`. Other jobs shared the machine: an optimizer parity run, the Python
  suite and browser checks. The bake was made into a sandbox that held the measured lanes' records, then compared
  file by file with the development bake the page, document and manuscript numbers were drafted from:
  - the benchmark is equal in every optimization, kinetics, uncertainty, case, oracle and lane value, 3,935 in all;
  - the learning record is equal in every number but the timings and the random forest's last bits (1.5e-15
    relative); its MLP again stopped at epoch 1939, with the best at 1789;
  - the screen's export (`process_screen.json`, `process_gp_cholesky.bin`), the two networks and the scalers are
    byte-identical;
  - every record-driven claim and parity test passes on it: 15 files, 230 tests.

  It was adopted whole. The new records are `studies.json`, `real_samples.json` and the screen's export.
- `scripts/check_artifacts.py` gained a check that the benchmark's optimizer rows are the case records' own (status,
  evaluations, the screen's counts, the weight path). It passes on the committed records and names a tampered row.
- The full optimizer parity (`OF_PARITY=full`) passed on the committed records: 96 of 96 variants, in six processes
  of two cases each. A single process over all 96 had run out of its two hours at 90.
- The suites on the committed records: 490 Python tests passed, and 320 frontend tests passed without the optimizer
  parity (323 with its default subset). One test still pinned the 72-variant release's 288 distributions; it now
  takes the count from the index.
- `scripts/smoke.ps1` passed in 680 s: the eight guards (479 tracked files), the use-case page check
  (13 pages), ruff, 490 Python tests, the typecheck, 323 frontend tests and the production build.
- The SDD gate: the six 0.07 features left `Status: planned`. Before the change, the live rule was applied to them:
  two gates named a test that did not exist (CM-08) or had no path (PG-03), and both were fixed. Each feature's
  `tasks.md` now gives the convergence verdict, read from the runs' own outputs: 52 of 52 requirements met.
  `check_sdd.py` holds all 102 live requirements to gates that exist.
- The browser gate on the served build of the release candidate (bundle `index-Bu0WEtPq.js`):
  - the full matrix (1280x800, 1600x900 and 2560x1440; dark and light; English and Spanish) and the phone and
    tablet pass. The matrix includes, in every combination, the optimizer run, the uncertainty re-run, the grinding
    mode and both real sources, and the phone pass now opens every content tab;
  - 921 of 924 checks passed. The three that failed belong to the 1280x800 dark English combination: two
    Introduction figures whose text crossed its boxes, and a console error, `net::ERR_NO_BUFFER_SPACE`. They came
    while the frontend suite ran beside the gate. Re-checked alone, that combination passed 73 of 73, so the
    release's record is 924 of 924;
  - the earlier full runs on the release candidate found, and this release fixes:
    - the plant-hour Case view ran 61 px past its frame;
    - the source checks had never run (they waited for a closed select's options to be visible, and counted the
      chart's legend as a table);
    - the cut-mode equations were wider than their box at 1280 px;
    - a figure note and a Spanish label ran past their figures;
    - short versions read as decimals in Spanish prose.
  - At 390 px, 16 content tabs had scrolled the document sideways, and no gate looked: the phone pass visited the
    App route only. The tables now scroll inside their own boxes, and the pass opens every content tab.
- The static counts had drifted in this release: the architecture diagrams still said 72 variants, twelve inputs
  and COBYLA after the records had moved on. `frontend/src/test/static-counts.test.ts` now holds them to the contract
  and the index.
- The screenshots read:
  - the architecture modal's lanes tab at 1600x900 in light Spanish: the learning stage first, the screened
    optimizer, eight variants, the workers and the float64 screen;
  - the Methods view's optimizer at 1280x800 in dark Spanish: the six starts at one optimum, the weight control and
    the base against the optimum;
  - the grinding topic at 1280x800 in light English: the cut-mode equations on two lines inside their box;
  - the Benchmark optimization tab at 2560x1440 in light Spanish: the four tables, with the screen's cost by case
    and its totals equal to the text (23.535 against 21.692, +8,5%, 0,64 points, 63 of 72);
  - the plant-hour Case view at 1280x800 in dark English: the forecasts and their note whole, the sensors scrolling
    in their panel;
  - the content pages at 390x844: the tables scrolling in their boxes, with their captions above the rows.

### Remote gate

- PR #68 (the release) merged into `develop` at `a03c6c0`; CI `36805077515` passed. Promotion PR #69 merged into
  `main` at `23d88a482c9e7b049eb451ad946f5154a4105cb8`; CI `36805404016` and Pages `36805403981` passed for that commit,
  which carries the annotated tag `v0.07.000` and its GitHub release.
- **The ML VPS updated through `deploy/setup-vps.sh`.** The release's copy of the script ran from outside the
  checkout. It:
  - fast-forwarded the checkout from `ede51ff` to `23d88a4`, every requirement already present;
  - rebuilt the site with the bundle `index-Bu0WEtPq.js`, the local release build's hash;
  - restarted `oreflow.service` and passed its local checks (health 0.07.000, the catalog with the release's digest);
  - exited 0. Everything in the checkout is owned by `fasl`, except `.git/index`, which the verification's own
    `git status` had left to root, as in 0.06.000; it was returned to `fasl`.
- The external checks of architecture 05, from outside the build machine:
  1. `https://oreflow.ml.fasl-work.com/healthz` reported 0.07.000.
  2. `/api/cases` answered `oreflow.index/v2` with 12 cases and 96 variants of 0.07.000. `/api/benchmark` answered
     `oreflow.benchmark/v2` of the same version and contract digest (`bdb92360cd94`), with both measured-lane links.
  3. `POST /api/simulate` answered 200, `oreflow.live/v2`, lane `live-api`, for three states: the nominal states of
     the soft copper porphyry and the fine magnetite, and the soft porphyry's cut-mode variant, where `cut_mode` is
     1. Recovery matched the bake within 1.4e-14, and every balance closed (at most 1.0e-13 relative). A throughput
     of 50,000 t/h answered 422, `oreflow.rejection/v1`, code `out_of_range`.
  4. On both hosts the root, `/methodology/`, `/benchmark/`, `/implementation/`, `/introduction/` and
     `/experiments/` answered 200 with the app, and the routes without the slash and `/focus/copper_porphyry_soft`
     did so after one redirect. Pages serves the 0.07.000 records (12 cases, 96 variants, the same digest) and the
     screen's Cholesky factor (1,002,000 bytes).
  5. The browser gate with `OF_BASE` set to each public host passed 194 checks on the VPS and 194 on Pages. That is
     the smoke pair of combinations with the five content pages, and the phone and tablet pass in both themes and
     languages, which now opens every content tab. A phone capture of the live Benchmark in dark Spanish was read.
  6. The certificate for `oreflow.ml.fasl-work.com` names that host (CN and SAN), is issued by Let's Encrypt YE1,
     and is valid to 2026-12-12.
- Scientific boundary: the twelve cases are authored inside sourced ranges, not calibrated plants. The real-sample
  mode compares the engine with measured tests and does not calibrate it. The learned lane's held-out-case scores
  bound transfer between authored plants. The adversarial validation (#60) waits for Felipe's go-ahead, and his
  acceptance of the design (#62) is not recorded.

## 0.06.000, 2026-09-28

### Local gate

- The committed bake of 2026-09-28: contract, cases (517 s on 12 workers), learning (3180 s, CUDA, RTX 4070 Laptop GPU), benchmark, manifests and validation, while another job shared the machine; `validation.json` records `passed: true`. It was made into a sandbox that held the measured lanes' records, then compared file by file with the records it replaced:
  - the seven cases whose water limits moved differ only in that limit, their optimization records and their uncertainty probabilities;
  - the learning record is equal up to the random forest's last bits (at most 5e-15 relative) and two timings;
  - every model export is bit-identical;
  - the benchmark's links to the measured lanes, null in the intermediate record, are restored.

  It was adopted whole.
- `scripts/check_artifacts.py` gained the lane-link check, which fails the intermediate record on both lanes.
- `tests/test_case_rules.py` holds every case to its authoring rules:
  - every range names its source;
  - every nominal state lies inside its ranges and meets its grade spec;
  - every water capacity follows its rule.
- `tests/test_manuscript_claims.py` holds the manuscript to the records. Run against the 0.05.000 draft, it fails six of its seven tests.
- `scripts/smoke.ps1` passed in 103 s on the release candidate: the eight guards (408 tracked files), the use-case page check (13 pages), ruff, 364 Python tests, the typecheck, 174 frontend tests and the production build. Its first run on the candidate failed at the build: the run was launched with PowerShell's `*>` redirection inside the session, which turns vite's stderr notice into a terminating error. It passed when the output was redirected at the process level.
- Browser gate on the served build of the release candidate (bundle `index-Dxh7Rp0X.js`): 712 checks passed, none failed. That is the full matrix (1280x800, 1600x900 and 2560x1440; dark and light; English and Spanish) and the phone and tablet pass.
- The screenshots read:
  - the Case view's Context and Variants tabs at 2560x1440 in light Spanish: the sourced plausibility rows render under their KPIs, in Spanish, uncut;
  - the Benchmark uncertainty record at 1280x800 in dark Spanish: the text matches its table (82% for the soft porphyry and the free-milling gold, 53% for the magnetite, with its grade at 65% and its power at 79%).

### Remote gate

- PR #64 (the release) merged into `develop` at `a4f8b50`; CI `36490870532` passed. Promotion PR #65 merged into `main` at `2ba66cd4c2d04caf956ba327d9a59475d61c31d5`; CI `36490962086` and Pages `36490962087` passed for that commit, which carries the annotated tag `v0.06.000` and its GitHub release.
- **The ML VPS updated through `deploy/setup-vps.sh`, its first run as an update (#61).** The release's copy of the script ran from outside the checkout, so its own `git pull` could not rewrite the file bash was reading. It:
  - fast-forwarded the checkout from `fb00b90` to `2ba66cd`, installing no package;
  - rebuilt the site, with the bundle `index-Dxh7Rp0X.js`, the local release build's hash;
  - restarted `oreflow.service`, and its local health check retried through the refused connections of the restart;
  - exited 0. The checkout, the environment and the build are owned by `fasl`. The one root-owned file found afterwards, `.git/index`, came from the verification's own `git status` and was returned to `fasl`.
- The external checks of architecture 05, from outside the build machine:
  1. `https://oreflow.ml.fasl-work.com/healthz` reported 0.06.000.
  2. `/api/cases` answered `oreflow.index/v2` with 12 cases and 72 variants of 0.06.000, and `/api/benchmark` answered `oreflow.benchmark/v2` of the same version and contract digest, with both measured-lane links.
  3. `POST /api/simulate` for the nominal states of the soft copper porphyry and the fine magnetite answered 200, `oreflow.live/v2`, lane `live-api`. Recovery matched the bake within 1.4e-14, and every balance closed (at most 1.0e-13 relative). A throughput of 50,000 t/h answered 422, `oreflow.rejection/v1`, code `out_of_range`.
  4. On both hosts the root, `/methodology/`, `/benchmark/` and `/implementation/` answered 200 with the app, and `/methodology`, `/benchmark`, `/introduction`, `/experiments` and `/focus/copper_porphyry_soft` did so after one redirect. Pages serves 0.06.000 records under its base path.
  5. The browser gate with `OF_BASE` set to each public host (the smoke pair of combinations with the five content pages, and the phone and tablet pass in both themes and languages) passed 142 checks on the VPS and 142 on Pages. A phone capture of the live Case view was read.
  6. The certificate for `oreflow.ml.fasl-work.com` names that host (CN and SAN), is issued by Let's Encrypt YE1, and is valid to 2026-12-12.
- Scientific boundary: the twelve cases are authored inside sourced ranges, not calibrated plants. The engine is checked against published examples, not plant operation, and the learned lane's held-out-case scores bound transfer between authored plants. The audit's other gaps (#51 to #57) are 0.07.000. Felipe's acceptance of the design is not recorded.

## 0.05.001, 2026-09-26

### Local gate

- The committed bake of 0.05.001: contract, cases (686.7 s on 12 workers), learning (2106.0 s, CUDA, RTX 4070 Laptop GPU), benchmark, manifests and validation, run while browser checks shared the machine; `validation.json` records `passed: true`. It was made into a sandbox and compared file by file with the 0.05.000 records before it was adopted whole. Of the 38 tracked files under `data/derived` and `models`, 28 changed, and only in version, hash and byte fields (40), timings (8) and 94 random-forest scores (85 in `learning.json`, 9 in `benchmark.json`), at most 2.7e-15 relative. Every case number and ONNX export is identical, and the contract digest is unchanged.
- `scripts/smoke.ps1` passed in 161 s on the release commit: the eight guards (406 tracked files), the use-case page check (13 pages), ruff, 341 Python tests, the typecheck, 174 frontend tests and the production build.
- Browser gate on the served build of the release:
  - the full matrix, 684 checks (1280x800, 1600x900 and 2560x1440; dark and light; English and Spanish);
  - the phone and tablet pass, 28 checks;
  - the App and focus routes of the gold, magnetite and phosphate circuits at 1280x800 and 2560x1440, 40 checks each.
- The screenshots read:
  - on the release build, at 1280x800 in dark Spanish: every App view and sub-tab, and the focus route;
  - in dark English: the Grinding view and three Methods records;
  - at 1600x900 in light Spanish: the Circuit, Separation and Response views, both Case views, the learned lane and the focus route;
  - at 2560x1440 in dark English: the Grinding, Separation and Response views and every Methods record;
  - the Separation view of the gold, magnetite and phosphate circuits at 1280x800 in dark English and at 2560x1440 in light Spanish;
  - full view on a phone in Spanish: the Grinding view and the Optimizer record;
  - on the builds before it: every capture of every view and content page in dark Spanish at 1280x800, where the faults below were found.
- The first run of that set, on the release candidate (commit `8c17f93`), passed the matrix, the phone and tablet pass and the gold and phosphate circuits. It failed one check: the magnetite Separation facts at 1280x800, 0.29 full under the new text-panel floor. Reading that run's captures, and those of the builds after it, found faults the gate did not measure, most of them in Spanish at 1280x800. Three gate checks were added (`RAIL_PROBE`, `ELLIPSIS_PROBE`, `CANVAS_TEXT_PROBE`), and each failed the build before its fix. This release fixes:
  - text panels beside the charts from 1800 by 1000 px. At 2560x1440 the Methods panels measured 0.19 to 0.35 full, and the Grinding facts about a fifth (an estimate from the screenshot). They are now strips under the charts, 0.53 to 0.93 full. The gate fails a text panel its content fills less than 30%;
  - the magnetite Separation facts, 0.29 full beside the view's one chart at 1280x800. They are now a strip under it at every size, 0.71 full at 1280x800, and the chart grew from 0.31 to 0.41 of the viewport;
  - the rail, which cut every control's value at its edge ("720 t,", "8,0 r"). Its controls column took the width of the longest row. The column now stays within the rail, and a long control name wraps. `RAIL_PROBE` failed all ten App views on the build before this fix;
  - the readout's status, cut to "Dentro de todas las verif..." with no title. It is now "Sin avisos del motor", and a cut status or cursor reading carries its full text. `ELLIPSIS_PROBE` failed the status on all ten App views before this fix;
  - text on the charts' canvas that did not fit. The four Sobol factor names ran into each other, y titles longer than a short plot were cut at both ends ("Ganancia en metal recuperado (%)", "Error del guardia"), and level labels sat on data points ("nominal", "óptimo", "sin cambio"). Category labels now wrap to their category, the chart draws its y title wrapped to the plot's height, and a level's label takes the free place nearest the right end of its line. Each chart declares what it could not fit, and `CANVAS_TEXT_PROBE` fails any of it, and any visible chart that declared nothing. On the build before the declarations every chart was silent (15 views failed); squeezed to 220 px, the Sobol chart declares all four labels;
  - a phone chart's legend, which stood in a narrow column beside its title and left the size-distribution plot about 50 px tall. Below 860 px it runs under the title;
  - the Uncertainty histogram, which ranged its x axis on the bin centres and so cut its first and last bars in half. A bar chart on a numeric axis now reaches half a bin past them. Its bars keep their share of the bin at any width, where at 2560 px they had stopped at 64 px. The binning is tested over all 288 recorded distributions (the gate does not measure bar geometry);
  - the Optimizer headline, which gave the gain without its sign and read as the optimum's own recovered metal;
  - a failed build, which reported the Pages fallback's missing `index.html` instead of its own error.

### Remote gate

- PR #44 (the release) merged into `develop`; CI `36263362177` passed the scientific, contracts and frontend jobs. Promotion PR #45 merged into `main` at `8f6731ea4dd3d6540e92a137357c2947f59067a5`; CI `36263447054` and Pages `36263447073` passed for that commit, which carries the annotated tag `v0.05.001` and the GitHub release OreFlow v0.05.001.
- The ML VPS checkout fast-forwarded from `77e9d82` to `8f6731e`, installed the runtime requirements, built the site, returned the checkout to `fasl` and restarted the running `oreflow.service`. Its bundle, `index-nSDbod-P.js`, has the local release build's hash. The local `/healthz` reported 0.05.001, and the checkout read back clean.
- The external checks of architecture 05, from outside the build machine:
  1. `https://oreflow.ml.fasl-work.com/healthz` reported 0.05.001.
  2. `/api/cases` answered `oreflow.index/v2` with 12 cases and 72 variants of 0.05.001; `/api/benchmark` answered `oreflow.benchmark/v2` of 0.05.001 with the same contract digest.
  3. `POST /api/simulate` for the nominal states of the soft copper porphyry and the fine magnetite answered 200, `oreflow.live/v2`, lane `live-api`. Recovery equalled the bake within 1e-9 (5.7e-14 and 1.4e-14 apart), and every unit's balance closed (at most 1.0e-13 relative over 15 units, 4.2e-16 over 10). A throughput of 50,000 t/h answered 422, `oreflow.rejection/v1`, code `out_of_range`.
  4. On both hosts the root, `/methodology/`, `/benchmark/` and `/implementation/` answered 200 with the app. `/methodology`, `/benchmark`, `/introduction`, `/experiments` and `/focus/copper_porphyry_soft` did so after one redirect to their slash. The VPS serves the bundle `index-nSDbod-P.js`, and Pages its own build of the same commit.
  5. The browser gate with `OF_BASE` set to each public host (the smoke pair of combinations with the five content pages, and the phone and tablet pass in both themes and languages) passed 142 checks on the VPS and 142 on Pages.
  6. The certificate served for `oreflow.ml.fasl-work.com` names that host (CN and SAN), is issued by Let's Encrypt YE1, is valid to 2026-12-12 and verifies.
- Scientific boundary: unchanged from 0.05.000. The twelve cases are authored inside published ranges, not calibrated plants, and the learned lane's held-out-case scores bound transfer between authored plants. Felipe's acceptance of the design is not recorded.

## 0.05.000, 2026-09-26

### Local gate

- The committed bake of 2026-09-26: contract, cases (374.9 s on 12 workers), learning (1688.0 s, CUDA, RTX 4070 Laptop GPU), benchmark, manifests and validation; `validation.json` records `passed: true`. It is the re-run of the day's first bake after a catalog text correction (µm and P₂O₅), made into a sandbox and compared file by file before it was adopted whole: every case number is identical, the ONNX exports and the surrogate record are bit-identical, and the only numeric differences are 81 random-forest scores in `learning.json` and 9 in `benchmark.json`, at most 5.8e-15 relative. `scripts/check_artifacts.py` recomputes every unit balance of the 72 variants from the stored streams (within 1e-9), the contract digest, the byte counts and hashes of every artifact, and the method, learning, particle and GeoMet records.
- `scripts/smoke.ps1` passed in 89 s: the eight guards (template residue, content standards over 402 tracked files, CI budget, units, interface formulas, diagram languages and colours, SDD with 49 live requirements, artifacts), the use-case page check (13 pages), ruff, 341 Python tests, the typecheck, 165 frontend tests (the parity of all 72 variants within 1e-6 among them) and the production build.
- Browser gate on the served build of the release: the full matrix, 684 checks (1280x800, 1600x900 and 2560x1440; dark and light; English and Spanish), covering every view and sub-tab of the App route, the modal's five tabs, the focus route and its round trip, and every tab and sub-tab of the five content pages; the phone and tablet pass, 28 checks (both themes and both languages at 390x844 and 768x1024); and the App and focus routes of the gold, magnetite and phosphate circuits at 1280x800 and 2560x1440, 40 checks each. The screenshots were read: every Benchmark tab in all twelve combinations (as contact sheets); the Circuit view and the Case context in all four theme and language pairings at 1600x900, and the Circuit view at 390x844 and 768x1024 in light English and dark Spanish; every Methods record and the Response sweep in dark English and light Spanish at 1600x900; and further captures of every view at the other sizes while the defects above were found and fixed.
- The convergence verdict (`docs/design/features/process-engine-v2/tasks.md`, T23) runs the gate each of the 49 live requirements names: all 49 met.
- The full matrix and the checks added while it ran found, and this release fixes:
  - the case catalog, 1338 px wide at 1280x800 in Spanish;
  - the flowsheet, which stopped growing past a readable cell: at 2560x1440 it spanned 74.5% of its frame's width, and 73.4% on the focus route, while the gate's check of the svg's own box passed at 86.7%. It now scales as one piece, to 97.5%, and the gate measures the drawing against its frame;
  - with the drawing measured, the feed label under the readout column on the focus route at 1280x800, and the LIMS cleaner's concentrate and tail drawn along one line;
  - at phone width, the gate clause of PE-37 the desktop matrix did not cover: the rail's row shrunk to 61 px under its controls, flowsheet boxes overlapping (10 pairs in the copper circuit), a chart label over its axis; at 768 px in Spanish, the header's actions off the screen (shell known defect 10);
  - citation labels in English on Spanish pages (shell known defect 9), formulas without subscripts, "20 um" in the phosphate description, and the case provenance printed in English on the Spanish Case view (a scan of every view and page in Spanish for English words found nothing else);
  - the Benchmark uncertainty table, which needed 135 px of sideways scroll at 1280 px in Spanish, the Implementation gates table, widened past the page by its own new row, and the Response heatmap's ticks, which mixed precisions on one axis.

### Remote gate

- PR #36 (the release) and #37 (architecture 05's update steps) merged into `develop`; CI runs `36249347564` and `36249567624` passed the scientific, contracts and frontend jobs. Promotion PR #38 merged into `main` at `0d6245b3747f04097f25e6827924eab826e0971f`; CI `36249650821` and Pages `36249650834` passed for that commit, which carries the annotated tag `v0.05.000` and the GitHub release OreFlow v0.05.000.
- The ML VPS checkout fast-forwarded from `8897456` to `0d6245b`, installed the runtime requirements, built the site, returned the checkout to `fasl` and restarted the running `oreflow.service`; the local `/healthz` reported 0.05.000 and the checkout read back clean.
- The external checks of architecture 05, from outside the build machine:
  1. `https://oreflow.ml.fasl-work.com/healthz` reported 0.05.000.
  2. `/api/cases` answered `oreflow.index/v2` with 12 cases and 72 variants; `/api/benchmark` answered `oreflow.benchmark/v2` of 0.05.000 with the same contract digest.
  3. `POST /api/simulate` for the nominal states of the soft copper porphyry and the fine magnetite answered 200, `oreflow.live/v2`, lane `live-api`, with recovery equal to the bake within 1e-9 and every unit's balance closed (at most 1.0e-13 relative over 15 units, 4.2e-16 over 10); a throughput of 50,000 t/h answered 422, `oreflow.rejection/v1`, code `out_of_range`.
  4. On both hosts the root, `/methodology`, `/benchmark`, `/introduction` and `/experiments` (without the slash, after one redirect), `/methodology/`, `/benchmark/`, `/implementation/` and `/focus/copper_porphyry_soft` answered 200 with the app.
  5. The browser gate with `OF_BASE` set to each public host (the smoke pair of combinations with the five content pages, and the phone and tablet pass in both themes and languages) passed 142 checks on the VPS and 142 on Pages, and the captures were read. Its first VPS run failed only the architecture modal's tabs 2 to 5: the gate read the diagram before the next tab's diagram had arrived over the network (the capture shows it rendered), so the gate now waits for the tab's own diagram.
  6. The certificate served for `oreflow.ml.fasl-work.com` names that host (CN and SAN), is issued by Let's Encrypt YE1, is valid to 2026-12-12 and verifies.
- Scientific boundary: the twelve cases are authored inside published ranges, not calibrated plants; the learned lane's held-out-case scores bound transfer between authored plants. Felipe's acceptance of the design is not recorded.

## 0.04.000 and earlier

### Local scientific gate (0.04.000)

- Contract 1 validation: passed.
- Contract 2 artifact/index validation: passed.
- Coverage: 12 cases, 72 variants, 1,512 method records and 21 registered methods; check applicability separately.
- Python: Ruff passed and the full test suite passed.
- Data: HZDR RODARE workbook fetched, SHA256 recorded, and processed to an independent four-case particle benchmark; raw input remains ignored. The test sheet has constructed oracle probabilities but no realized test classes; case 4 has 663 rows excluded from the common finite comparison.
- Compute: PyTorch 2.12.0+cu126 executed a tensor operation and trained the circuit MLP, autoencoder and independent HZDR particle MLP on the local RTX 4070 Laptop GPU. The simulator artifact registry records its lane; the particle artifact independently records `device: cuda`. The particle ONNX export was tested against its local PyTorch checkpoint over 32 vectors (absolute/relative tolerance 0.000001) and exercised in a browser with changed feature inputs. This is local training evidence, not VPS GPU evidence.

### Local product gate (0.03.004 and 0.04.000)

#### 0.04.000 investigation and measured-data lane (2026-09-24)

- Local verification: all Python and frontend tests passed; Vite production build and Contract 2 artifact check passed. The GeoMet artifact is pinned to SHA256 `e7968c250c1ccc17b63da6d9624473dd92b32a7ba8d8772e70070a0115e42eda` and holds 52 eligible measured LCT rows, 29 holes, five whole-hole folds, three spatial-zone folds and four complete prediction matrices.
- Rendered interaction verification: EN/light and ES/dark at 390, 628, 1280 and 1600 px for the operating envelope, with no document overflow or JavaScript errors; constraint-empty state, reset, point selection, JSON download, apply-to-circuit, family switch and angular projection exercised. Measured Benchmark inspected at 390 and 1280 px with 52 rendered points, model/holdout switch and no document overflow/errors. Screenshots and JSON report are local ignored QA output.
- Local full-data GeoMet checkpoint and example five-assay CSV prediction smoke passed. Predictions are descriptive within this sparse source and are not plant set-points. The circuit simulator is still uncalibrated, and the four topology families remain a limitation.
- Remote CI, Pages, VPS HTTPS and live-browser verification are recorded below. Engineering verification does not establish user design acceptance or plant validity.

#### 0.03.004 focus and flowsheet correction (2026-09-24)

- Shared focus layout was added to `@fasl-work/caos-app-shell` and the OreFlow route uses it outside the document shell. The normal workbench retains its scientific routes and tabs; the flowsheet is again the primary circuit visual with explicit stream values.
- Click-through QA in the local browser: App focus entry opened the selected copper-molybdenum case; feed rate changed 640 to 800 t/h and updated readouts; Return restored the same case and 800 t/h. The focus case picker changed to free-milling gold and displayed a distinct gravity/rougher branch. Phone width 390 px, both themes and Spanish labels were inspected. This is local browser evidence, not production or user design acceptance.
- Full multi-route production QA and Felipe's visual acceptance remain release gates. The 12 authored cases are not 12 distinct topologies: they currently fall into rougher, gravity/rougher, magnetic and deslime/rougher families.
- Production phone inspection of 0.03.002 found an empty CSS grid row under the flowsheet after hiding the obsolete stage tabs. 0.03.003 removed that row; a 390 px live browser check confirmed the panel fills its available space.
- 0.03.004 changes the focus classifier description from "measured" to "calculated" streams, preserving the simulator-truth boundary.

The record of the 0.03.004 candidate continues with the checks below; it does not say whether they were repeated
for 0.03.002 and 0.03.003.

- TypeScript typecheck: passed.
- Frontend unit tests: passed.
- Vite production build: passed.
- Rendered checks before promotion: workbench circuit topology for rougher and magnetite, five-stage magnetic replay advancing and stopping, 390 px single-row shell header/footer, and browser ONNX inference with changed input vector inspected. Full six-route EN/ES/light/dark and production checks remain release gates, not inferred from these local checks.
- API smoke: health, catalog, benchmark and validated simulation returned successful responses.

### Remote gate (0.04.000)

The remote gate is complete only after the public GitHub repository, GitHub Pages project site and `oreflow.ml.fasl-work.com` VPS service have each been checked from outside the local workspace. The deploy script performs health and catalog checks, while the operator record must include the final commit, workflow run and live URLs.

#### 0.04.000, 2026-09-24

- Feature PR #28 and content-standard correction #29 merged into `develop`; CI run `36006829137` passed scientific, contracts and frontend jobs. Promotion PR #30 merged into `main` at `f30f40406dfcb9a96b82c44ab294d80a882c51a7`; CI `36006937653` and Pages `36006937745` passed.
- A live health readback exposed a stale hard-coded API version. Corrective PR #31 merged into `develop` with CI `36007403877` passing; promotion PR #32 merged into final `main` commit `4c35fbc231602a40c2fc494dd070305c0d0c9099`. CI `36007515696` and Pages `36007515772` passed for that exact SHA.
- The ML VPS checkout fast-forwarded to `4c35fbc231602a40c2fc494dd070305c0d0c9099`, built the frontend and restarted the active `oreflow.service`. Public HTTPS `/`, `/methodology`, `/benchmark` and the compact GeoMet artifact returned 200; `/healthz` reported `0.04.000`. A public `/api/simulate` request for the magnetic case returned `oreflow.live/v1`, positive magnetic recovery and zero flotation recovery.
- Rendered public-domain QA at 390, 628, 1280 and 1600 px repeated the constraint, selection, export, apply-to-circuit, topology switch, projection and bilingual/theme interactions with no document overflow or browser errors. The measured Benchmark showed 52 points at 390 and 1280 px. Pages passed the same rendered interaction script. At 390 px, each of Introduction, Methodology, Implementation, Experiments and Benchmark scrolled within its fixed shell, and mobile Focus mode opened on the selected scenario.
- Remaining scientific boundary: no external operating-control/plant-metallurgy campaign calibrates the four circuit families. Measured GeoMet LCT prediction and simulator operating-point analysis must remain separate; this release is not a validated plant decision system. User visual acceptance remains open.
