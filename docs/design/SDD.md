# OreFlow software design document

Version: 0.11.002, 2026-12-05. This release adds sample-specific exact-engine optimization, lag-aware industrial forecast comparisons, explicit external data-root handling for the complete measured-data bake, and the engine-backed measured gravity response workflow. Gravity results remain an authored, uncalibrated process model.

## Problem and non-goals

OreFlow answers, for twelve authored ore and plant scenarios, how a mineral-processing circuit
turns a crushed feed into concentrate, tailings, energy and water use, and why: how fine to grind
and what that costs, how classification and circulating load shape the product, how collector,
air and residence time trade grade against recovery, how dense gold circulates, how grind sets
magnetite grade, and how slimes are lost in desliming. Every stream is a steady-state mass balance
by particle size and mineral.

Non-goals, stated so they cannot be implied:

- It is not a calibrated plant simulator. Parameters are authored, each with its source or the label
  authored; no case is fitted to a plant.
- It is not an economic optimizer. The optimizer maximizes recovered metal subject to physical and
  quality constraints; there are no prices.
- It is not a dynamic simulator. There is no control-loop or start-up behaviour.
- It is not a substitute for metallurgical testwork, and no output is an operating recommendation.
- It does not model hydrometallurgy (leaching, pressure oxidation, smelting).

## Executive brief

The executive view frames the decision context and the evidence needed to interpret the research system. Its bilingual copy, cited figures and three illustrations are maintained as structured content for the shared shell.

Data file: content/executive.json


## Research basis

- Herbst and Fuerstenau (1980), energy-specific breakage for ball-mill scale-up, *International Journal of Mineral Processing* 7(1), 1-31. https://doi.org/10.1016/0301-7516(80)90034-4. The model informs the population-balance grinding implementation; OreFlow records its declared simplifications in `docs/methodologies/03_grinding-circuit.md`.
- Kelsall (1961), flotation kinetics and perfect mixing, *Journal of the South African Institute of Mining and Metallurgy*. https://doi.org/10.1016/0301-7516(81)90019-3. OreFlow compares first-order and distributed-rate models; its rates are not calibrated plant constants.
- Breiman (2001), random forests, *Machine Learning* 45, 5-32. https://doi.org/10.1023/A:1010933404324. The learned lane includes this estimator, alongside linear, boosting, Gaussian-process and neural models.
- Friedman (2001), greedy function approximation, *Annals of Statistics* 29(5), 1189-1232. https://doi.org/10.1214/aos/1013203451. The learned lane's histogram-gradient model is compared under interpolation, leave-one-case-out and grouped ore transfer.
- Polat and Chander (2000), rate distributions in flotation kinetics, *International Journal of Mineral Processing*. https://doi.org/10.1016/S0301-7516(99)00069-1. The kinetic comparison includes distributed-rate fits.
- Bu et al. (2017), flotation kinetic model comparison, *Physicochemical Problems of Mineral Processing*. https://doi.org/10.5277/ppmp170128. The kinetic comparison evaluates the published model families on one generated record.
- Vinnett and Waters (2025), flotation kinetics, *Minerals Engineering*. https://doi.org/10.1016/j.mineng.2025.109246. This recent work informs the documented limitations of rate-distributed fits.
- Kingma and Ba (2015), Adam optimization. https://doi.org/10.48550/arXiv.1412.6980. The learned-lane MLP uses Adam; the notebook compares established estimators and makes no algorithm novelty claim.
- Rasmussen and Williams (2006), *Gaussian Processes for Machine Learning*. https://doi.org/10.1017/CBO9780511790423. The learned lane reports empirical interval coverage for its Gaussian-process model.
- Rasmussen and Williams, official book and chapter archive: https://gaussianprocess.org/gpml/ and https://gaussianprocess.org/gpml/chapters/. The released-model notebook centres Gaussian intervals on the exported GP's own mean and reports empirical coverage before any guard filtering. Its small simulator challenge does not establish plant calibration.
- Hinton and Salakhutdinov (2006), reducing dimensionality with neural networks. https://doi.org/10.1126/science.1127647; author-hosted supplementary methods: https://www.cs.toronto.edu/~rsalakhu/papers/science_som.pdf. This is a reconstruction-learning foundation; OreFlow's small guard does not reproduce that study's deep architecture. Controlled feature probes retain accepted shifts as missed detections.
- Global Mining Guidelines Group (2021), *Determining the Bond Efficiency of Industrial Grinding Circuits*, GMG01-MP-2021. https://www.globalminingguidelines.org/guidelines/bond-efficiency/. OreFlow documents its Bond-method applicability and fineness caveats.
- Torczon (1997), pattern search methods for nonlinear optimization. https://doi.org/10.1137/S1052623493250780. OreFlow uses a generalized pattern search over the declared operating bounds.
- Audet and Dennis (2006), mesh adaptive direct search algorithms for constrained optimization. https://doi.org/10.1137/040603371; Audet and Dennis (2009), a progressive barrier for derivative-free nonlinear programming. https://doi.org/10.1137/070692662. OreFlow uses a declared progressive-barrier simplification and records its limits in `docs/methodologies/12_optimization.md`.
- SciPy's constrained derivative-free COBYQA interface and options: https://docs.scipy.org/doc/scipy/reference/optimize.minimize-cobyqa.html. The comparison fixes the exact process objective and constraints and records the SciPy version and per-start budget.
- Audet et al. (2022), “Algorithm 1027: NOMAD version 4,” ACM TOMS 48(3), 35, doi:10.1145/3544489; official project: https://github.com/bbopt/nomad. OMADS 2612.1, GPL-3.0-or-later: https://pypi.org/project/OMADS/; configuration reference: https://ahmed-bayoumy.github.io/OMADS/user_guide/configuration.html. The external OMADS comparator is installed outside the product environment and is not a dependency. Its documented list-of-baselines configuration produced a mesh/barrier dimension mismatch for this 3-variable/6-start case, and ACTIVE sampling failed on the installed release. The ``mads`` wrapper requires a search component, so the measured harness invokes OMADS' direct poll API for six separate single-start runs with equal shares of the common total evaluation budget. These observed failures and the resulting comparator limitation are retained in the research record.
- Booker et al. (1999), managing the evaluation of engineering design problems with surrogate models. https://doi.org/10.1007/BF01197708. OreFlow's optimizer uses a guarded surrogate to order search proposals while the process engine remains the objective evaluator.
- Saltelli et al. (2010), variance-based sensitivity analysis of model output. https://doi.org/10.1016/j.cpc.2009.09.018. OreFlow estimates first-order and total Sobol indices and documents sampling limitations in `docs/methodologies/13_uncertainty-sensitivity.md`.
- Herman and Usher (2017), SALib: an open-source Python library for sensitivity analysis. https://doi.org/10.21105/joss.00097. OreFlow uses SALib for its scrambled Sobol design and index estimation.
- McKay, Beckman and Conover (1979), comparison of three methods for selecting values of input variables in the analysis of output from a computer code. https://doi.org/10.1080/00401706.1979.10489755. OreFlow uses a seeded Latin-hypercube design for uncertainty propagation.

UNVERIFIED: authored circuit parameter ranges are scenario assumptions, not plant measurements or calibration. The iron-plant dataset's measurements are kept in a separate predictive lane and do not validate the simulator.
- OreFlow source and derived records: https://github.com/fsantibanezleal/CAOS_OreFlow/tree/develop/data/derived. Authored scenarios and measured-data lanes are distinguished in every artifact.


- OreFlow derived record index: https://github.com/fsantibanezleal/CAOS_OreFlow/tree/develop/data/derived.

## Sizing and contracts

OreFlow currently contains six public routes, twelve authored cases and eight controlled variants per case. These figures describe the authored simulation suite; they do not represent plant coverage. The Python operating contract is the canonical declaration for units, bounds and case applicability. Each committed JSON document is catalogued with a schema, producer and consumer check.

### Operating contract

- **Contract 1, the operating point.** `data-pipeline/pipeline/io/contract.py` declares every
  input once (thirteen: name, unit, bounds per case, step, the families it applies to, and the cross-field
  rule for the desliming cut) and the three method controls (the uncertainty seed and sample count, the
  optimizer's weight on metal). It is exported to `data/derived/contract/operating_contract.json`; the API
  validator, the browser controls and the browser engine all read that file. A state is either valid
  everywhere or rejected everywhere with the same error code, and every state it accepts is solved by the
  engine with closed balances. The GeoMet samples are validated apart from it: their assays lie outside
  the synthetic envelope, and their head grade and work index are fixed by the sample.
- **Contract 2, the artifacts.** Per case, `data/derived/cases/<id>.json` holds eight variants, each
  with its full operating point, named streams (solids, water, assays, size distribution for the
  key streams), unit curves (partition, recovery by size, bank profile, batch kinetics, energy
  laws), metrics with explicit units, method records and provenance. Manifests, the index, the
  learning record with the exported networks and the optimizer's screen, the benchmark, the studies, the
  real-sample record and the validation record follow. Every engine record carries the engine version, which
  is the release version, and the contract digest. The exported networks carry neither and are bound to the
  learning record by their byte counts. The three measured lanes' records (`data/derived/source/`) carry
  their own schemas and source pins. The schemas are in `docs/data-contract/`.

## Visualization catalog

OreFlow's physical model is a steady-state mineral-processing circuit. The system view therefore uses a
process schematic with named equipment and streams; the data do not contain survey geometry or as-built
equipment dimensions that would justify a fabricated 3D plant. Views read the selected case artifact and
current browser-engine trace. Story headlines and values are taken from those records at runtime.

| id | question | data contract | kind | interactions | linked views | placement |
|---|---|---|---|---|---|---|
| V1 | Where does each mineral, water stream and recycle travel through this case? | `data/derived/cases/<case>.json`, variant topology and stream records; live `Trace` | System: process schematic of feeder, crusher, mill, classifier, flotation and product routes, with state-coded streams and rates | Select an equipment unit or stream; inspect entering and leaving stream assays, size and balance; follow the steady-state route | V2 unit section, V3 size and classifier view, V4 response, V5 solver steps, V6 case comparison | App circuit stage; story context step; `/focus/circuit` |
| V2 | What does the active unit do to each size-by-mineral class? | Selected `Trace` unit curves, input/output stream arrays and `balance.units` audit | Key component: named 2D section of the selected crusher, mill or flotation cell; disclose selection, breakage, partition or recovery by size without inventing internal plant geometry | Select a unit in V1; scrub size class; compare incoming and outgoing class mass and unit closure | V1 equipment and streams, V3 domain plot, V5 calculation trace | App unit detail dock; story measurement step; `/focus/circuit` |
| V3 | Which size classes pass the grind target, classifier cut and liberation response? | Variant size-distribution curves, cyclone partition, liberation-by-size and operating point | Domain diagram: cumulative passing against particle diameter on log scale, with P80 and classifier cut; aligned partition and liberation detail | Toggle named streams; move size cursor; change grind target or classifier cut; retain units and threshold markers | V1 streams, V2 unit section, V4 response map, V6 case comparison | App grinding view and focus; story measurement step; methodology page |
| V4 | How do recovery, grade, energy and water change across the declared operating range? | Operating contract bounds, live engine sweeps, precomputed uncertainty quantiles and named variant records | State and dynamics: response curves or maps with current-state marker, admissible range and uncertainty interval; this is a steady-state input response, not plant time history | Change one or two contracted inputs; scrub operating point; reveal exact values, units and interval provenance | V1 selected case, V3 size response, V5 method execution, V6 before/after comparison | App response stage and focus; story operating-response step |
| V5 | How does the selected method reach and qualify its reported result? | Optimizer path, candidate records and exact engine evaluations; kinetic fit records; uncertainty samples with seed | Method at work: stepwise optimizer candidates and incumbent, kinetic fit residual, or sampled uncertainty envelope; each animation follows a real recorded computation | Step, play, pause, set the inspection interval, select a candidate or sample, and inspect exact-engine status and objective | V1 current circuit, V3 domain response, V4 output, V6 method comparison | App methods stage and focus; story method step |
| V6 | Which case or method changes the decision, and by how much? | `data/derived/benchmark.json`, the 12 case artifacts, paired screened/unscreened records and bootstrap uncertainty | Comparison and decision: matched axes for cases or methods, labeled deltas and case-cluster interval; identify the selected alternative and its evidence | Select cases and methods; align units/scales; inspect paired records, interval and admissibility status | V1 selected case, V3 size result, V4 response, V5 method trace | App case and benchmark views; story comparison and decision steps; benchmark page |

### Guided story and release state

The story uses four steps: **Trace the circuit** (12 authored cases and the selected case's stream topology),
**Inspect size response** (measured-by-model P80, partition and size-resolved liberation), **Evaluate the method**
(the exact candidate path and the 17.25% evaluation increase observed in the 72 paired screening variants), and
**Compare the decision** (the paired endpoint and the stated case-cluster interval). Counts and values are read from
the current release artifacts; any unavailable statistic is named as unavailable. These are scenario and simulator
results, not plant measurements. `/story/<step>` preserves case, variant and operating state when entered from or
returned to `/app`.

The 0.11.002 workbench implements this catalog through the current circuit, grinding, response, methods and comparison
views and the four-step guided story. Story controls link the selected circuit unit to its evidence panel, synchronize
the operation cursor, expose source-backed values and units, preserve the case and operating state on exit, and honor
reduced motion. The product gate verifies routes, artifact-backed callouts, linked selection and cursor, uncertainty
qualification, return state and phone geometry; the shell's G21 gate measures rendered stage composition, transitions
and performance on the release build.

## Technology and versions

Pinned versions are read from the committed requirement files and npm lock. Shell 0.26.4 is the published package release; it carries executive schema 2.1.0, which admits explicitly unquantified cause weights with bilingual evidence.

| component | package | version | use | alternative considered |
|---|---|---|---|---|
| web | @fasl-work/caos-app-shell | 0.26.4 | ADR-0082 story frame, measured callout geometry, linked views, reduced-motion transitions, shared 3D scene frame, long-list selection, story route containment and the disclosure-based Focus rail; executive schema 2.1.0 supports causes whose weights are explicitly unquantified; exact pin is checked against the lock. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | @types/node | 24.13.4 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | @types/react | 19.3.0 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | @types/react-dom | 19.3.0 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | @vitejs/plugin-react | 6.1.1 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | ajv | 8.20.0 | Validate fetched operating-contract and learning payloads against canonical JSON Schemas at the browser boundary. | Handwritten property probes cannot constrain nested model and rule shapes consistently. |
| web | json-schema-to-typescript | 16.0.0 | Generate consumer types from those same schemas; CI checks byte-for-byte freshness. | Independent handwritten interfaces can silently diverge from the producer schemas. |
| development | fastapi | 0.116.1 | Directly pinned in `requirements-api.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| development | httpx | 0.28.1 | Directly pinned in `requirements-dev.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| notebooks | ipykernel | 7.4.0 | Directly pinned in `notebooks/requirements.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | joblib | 1.4.2 | Directly pinned in `requirements-precompute.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| development | jsonschema | 4.26.0 | Directly pinned in `requirements-dev.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | katex | 0.19.1 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | lucide-react | 1.43.0 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| notebooks | matplotlib | 3.11.2 | Directly pinned in `notebooks/requirements.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| notebooks | nbclient | 0.11.0 | Directly pinned in `notebooks/requirements.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| notebooks | nbformat | 5.11.1 | Directly pinned in `notebooks/requirements.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | numpy | 2.2.6 | Directly pinned in `requirements.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | onnx | 1.20.0 | Directly pinned in `requirements-gpu.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | onnxruntime | 1.24.2 | Directly pinned in `requirements-gpu.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | onnxruntime-web | 1.29.0 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | openpyxl | 3.1.5 | Directly pinned in `requirements-precompute.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | pandas | 2.2.3 | Directly pinned in `requirements-precompute.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | playwright | 1.61.0 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| development | pydantic | 2.11.7 | Directly pinned in `requirements-api.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| development | pytest | 9.1.1 | Directly pinned in `requirements-dev.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | react | 19.3.0 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | react-dom | 19.3.0 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | react-router | 8.3.1 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| development | ruff | 0.15.18 | Directly pinned in `requirements-dev.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | salib | 1.6.0 | Directly pinned in `requirements-precompute.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | scikit-learn | 1.5.2 | Directly pinned in `requirements-precompute.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | scipy | 1.17.1 | Directly pinned in `requirements-precompute.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| research | torch | 2.12.0+cu126 | Directly pinned in `requirements-gpu.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | typescript | 7.0.2 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | uplot | 1.6.32 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| development | uvicorn | 0.35.0 | Directly pinned in `requirements-api.txt`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | vite | 8.3.5 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | vitest | 5.0.5 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |
| web | zustand | 5.0.15 | Directly pinned in `frontend/package-lock.json`; see the corresponding build or research lane. | The exact pin is retained for reproducibility and checked against its manifest. |

## Resources

| stage | memory | disk | time | where it runs |
|---|---|---|---|---|
| bake | measured at release from the pipeline process | committed outputs under `data/derived/`; exact size recorded by the release manifest | recorded by the bake manifest and release log | workstation; never CI |
| training | bounded by the selected CPU/GPU lane; device recorded in artifact | model artifacts under `models/` and `data/derived/` | recorded in `data/derived/learning.json` | workstation with declared device |
| tests | bounded process memory; recorded by the release gate | temporary test fixtures only | measured by `pytest` release log | workstation; cheap static tests in CI |
| build | bounded by Node/Vite; recorded by the build log | `frontend/dist/` | recorded by the build log | workstation and CI |
| deploy | bounded by release payload; recorded in deployment record | versioned VPS release payload | recorded by deployment workflow | ML VPS |


### Restartable offline bake decision (2026-12-05)

**Problem and workload.** A release bake computes 12 authored cases (96 operating variants), followed by 12
mechanism-ablation and uncertainty-seed studies. Case optimization and study simulations are expensive CPU work;
the learned lane uses the declared CUDA training lane. An interruption after these stages previously left derived
files at mixed timestamps and forced completed work to be repeated. That partial output is not a release artifact.

**Selected implementation.** Keep the numerical methods and CPU/GPU assignment unchanged. Preserve learning-job
checkpoints already supported by the learning runner and enable them under the external CAOS model root. Persist each
completed case and study as canonical JSON in the external CAOS model/checkpoint root, one record per case. The stage-cache identity
is SHA-256 over current pipeline sources and constants, engine version, operating-contract digest, learned model
exports used by the optimizer screen, and Python/platform plus numerical-runtime versions. Each envelope also stores
stage/case identity and a SHA-256 digest of the result. Writes use a same-directory temporary file, flush/fsync, and
replace; see Python's [`os.fsync` and `os.replace`](https://docs.python.org/3/library/os.html) and
[`hashlib.sha256`](https://docs.python.org/3/library/hashlib.html). Resume validates identity, content hash and the
stage contract before accepting a cache hit. Missing records are computed; malformed or mismatched records fail
closed. Final release JSON is assembled from this run's records and passes the independent artifact checker.

**Alternatives.** Recomputing everything after interruption discards hours of work. Reusing arbitrary JSON in
`data/derived/` is unsafe because source identity, model lineage and completeness are unproven. A database or
GPU-resident checkpoint adds operational and transfer complexity without benefit for twelve independent records.
External content-addressed JSON fits the workload, remains inspectable, and avoids shipping temporary state. GPU
remains for neural fitting; NumPy/SciPy process solves remain on CPU, where small sequential solves and control flow
do not justify GPU transfers.

**Acceptance requirements (declared before implementation; measurements follow).** (1) Fresh outputs satisfy the
existing case/study contracts, balances remain at or below `1e-9`, and the complete artifact validator passes. (2)
Resuming identical jobs reproduces canonical JSON byte-for-byte. (3) A changed source, model, contract, runtime,
stage, case ID or result digest cannot yield a cache hit; corrupt/truncated envelopes fail closed. (4) An injected
interruption after any completed case leaves that case recoverable and reruns incomplete jobs. (5) Measure fresh-run
wall time, checkpoint read/write time and bytes on the named workstation; make no speedup claim before the complete
measurement. Checkpoints add temporary external disk use and do not change final repository payload.

## Lanes

- **Offline (canonical).** The Python engine computes every variant, every method record, the
  uncertainty and sensitivity runs, the design matrix and every learned model. It is the only lane
  that writes artifacts. `scripts/precompute.ps1` runs the three measured lanes first, each from its own
  script, then the eight stages of `data-pipeline/run.py`: contract, learning, cases, benchmark, studies,
  real samples, manifests, validation. Learning runs before the cases because the cases' optimizer screens
  its search with the networks the learning stage exports.
- **Replay.** The website reads committed artifacts for first paint and for every value labelled
  precomputed.
- **Live.** A TypeScript port of the same engine recomputes the circuit when the user moves a
  control. It is admitted as a live lane only because a parity test reproduces every baked variant
  within 1e-6 relative. Sweeps (envelope, decision surface) run in a Web Worker on demand, never on
  every slider event. Since 0.07.000 the optimizer re-runs at any weight in its own worker and the
  uncertainty design at any seed and sample count, both on request; their measured basis is the browser
  parity of every recorded run (OP-08, UQ-05). The optimizer's screen runs the exported networks' weights
  in float64. A GeoMet sample runs live on its own ore and point (RS-06, within 1e-6 of its record); an
  iron-plant hour is shown, never simulated, because its circuit is not an engine family.
- **API.** A bounded FastAPI endpoint runs the Python engine for a validated operating point; it
  never trains or writes artifacts.

**The stages against ADR-0057.** ADR-0057 item 4 names a template's stages (ingest, preprocess, dataset and split,
feature extraction, train, infer, evaluate, export, validate). OreFlow is a simulator, not a model trained on an
ingested dataset: its engine reads no dataset, and its learned lane trains on the engine's own states. Its
orchestrator (`data-pipeline/pipeline/pipeline.py`) therefore runs the eight stages above, each with typed inputs and
outputs and none a no-op (ADR-0069). The measured lanes, which do ingest datasets, keep their own scripts with
their pinned sources, preprocessing, splits and evaluation (`docs/data-contract/04_particle-lane.md` to `06`). This deviation is
deliberate and recorded here.

### Response lane

The 0.04.000 Investigate view is superseded (`docs/design/features/operating-envelope/`). The Response
view sweeps one contract input, or two as a decision surface with the grade-specification and
installed-power boundaries drawn, with the engine in a Web Worker and only on an explicit request
(PE-38); every cell is validated first and a rejected cell is recorded with its code. The constrained
optimizer (PE-27) answers the question the envelope approximated: the best point within every
constraint, from six starts, simulated again before it is reported. Both are conditional on the
authored plant and are not confidence statements.

### Measured-data lanes

Three lanes on measured data, none of which calibrates the simulator: the GeoMet locked-cycle recovery lane
(`data-pipeline/run_geomet.py`, 52 tests from 29 holes, hole and spatial-zone holdouts), the HZDR particle lane
(`data-pipeline/run_particles.py`, `pipeline/stages/particle_experiment.py`) and, since 0.07.000, the iron-plant
soft sensor (`data-pipeline/run_iron_plant.py`, one plant's next-hour silica on forward windows). The GeoMet
samples also run through the engine as inputs (the real-samples stage), as a comparison. The GeoMet lane adds paired
bootstrap intervals over holes for the error difference of every pair of models, because on 52 tests
the point estimates do not rank the models: on the five fixed hole folds ridge beats the training mean by 0.42 points of RMSE (95% interval 0.02 to 0.82), but that partition sits at the 98.5th percentile of 200 random hole partitions; averaged over them the gain is 0.17 points (-0.39 to 0.71) and under leave one hole out 0.22 (-0.36 to 0.79), each interval widened for the six model pairs, and under spatial-zone folds no difference excludes zero either. No model separates from the training mean.

## Method ladder

Each method is accepted only when it has an engine, a configuration with units, a result in every
applicable variant, tests, documentation and an honest lane label.

| id | tier | method | acceptance criterion | gate |
|---|---|---|---|---|
| M-1 | classical | Bond work-index energy with the declared fineness and applicability limits | Reproduce the published worked example and report required energy, operating work index and efficiency from the solved size distributions. | `tests/test_real_samples.py::test_bond_work_index` |
| M-2 | sota | Random-forest surrogate evaluated against the case-aware learning protocol | Report held-out-case and held-out-ore-group errors beside interpolation results, with group identity kept out of the features. | `tests/test_learning.py::test_protocols_and_model_identity` |
| M-3 | sota | Bond standard-circuit energy compared with Rittinger and Kick on shared size ranges | Run the same feed and work index through the implemented energy relations and report the calibrated point and divergence away from it. | `tests/test_real_samples.py::test_bond_work_index` |
| M-4 | sota | Five fitted flotation kinetic forms projected through a tanks-in-series bank | Compare batch fit error and bank projection against the exact rate-distributed reference on the same virtual batch record. | `tests/test_kinetics.py::test_fits_and_bank_projection` |
| M-5 | sota | Generalized pattern search with a progressive feasibility barrier | Verify feasible optima, stopping behaviour and exact process-engine reevaluation for each accepted operating decision. | `tests/test_optimization.py::test_progressive_barrier` |
| M-6 | sota | Saltelli-Sobol variance decomposition over contract-bounded operating inputs | Report seeded first-order and total effects with bootstrap intervals, refused draws and the declared sample design. | `tests/test_uncertainty.py::test_seeded_quantiles_and_sobol` |
| BS-1 | beyond | Surrogate-screened generalized pattern search, with every accepted proposal evaluated by the process engine | Test whether screening lowers engine evaluations while preserving the unscreened optimum; publish the measured cost and any refutation. | `tests/test_optimization.py::test_record_fields` |
| BS-2 | beyond | Candidate, not yet accepted: confidence-gated surrogate-ranked opportunistic positive-spanning poll; every point remains exact-engine evaluated and a failed calibration gate uses canonical poll order | Compare paired held-out ore-group results to GPS, BS-1, COBYQA and reproducible MADS/NOMAD on a frozen evaluation budget; require grouped uncertainty evidence of lower exact-engine cost without worse feasibility or endpoint quality. | `tests/test_bs2_poll.py::test_poll_order_is_safe` |

The detailed method inventory and its acceptance evidence follow this ladder. The proposals are not treated as proven accelerators: BS-1 saves no evaluations on the authored suite, and BS-2's paired results do not establish superiority. The rejected BS-3 screening is retained separately below as a negative research result, not a live method claim.

| Class | OreFlow method | Acceptance evidence |
|---|---|---|
| Classical | Rittinger, Kick, Bond, Whiten, population balance, partition curves, first-order and distributed flotation kinetics | independent balances, limiting cases, direction tests and published example comparisons in the engine suite |
| Statistical | constrained finite-grid search, uncertainty propagation and Sobol sensitivity | contract-valid states, deterministic seed records and explicitly labelled scenario uncertainty |
| Learned | ridge, random forest, histogram gradient boosting, Gaussian process and multilayer perceptron | interpolation, leave-one-case-out, held-out ore groups, calibration/coverage and seed dispersion in `data/derived/learning.json` |
| Proposed search | surrogate-screened generalized pattern search | The paired 72-variant experiment measures 17.25% more exact-engine evaluations with screening. The evaluation-saving hypothesis is refuted on these authored cases; the method and its negative finding are documented in the separate screening manuscript. |

## Cases

Twelve authored cases in four categories. Each has eight variants; each variant changes exactly one
declared input, and the last two run the grinding circuit in the cut mode (since 0.07.000).

| Category | Cases | Why the category exists |
|---|---|---|
| Liberation | soft copper porphyry, hard copper porphyry, fine magnetite | How grind size buys liberation, recovery and grade at an energy cost; how hardness and installed power limit it. |
| Classification | free-milling gold (gravity in the grinding loop), phosphate with clay (desliming), nickel sulphide with serpentine slimes | How classification by size and density decides what reaches separation and what is lost as slimes. |
| Flotation | copper-molybdenum, oxide copper, zinc sulphide | How floatability, collector dose, aeration and residence trade grade against recovery for different minerals. |
| Integration | mixed ore with clay, low-grade copper, refractory gold | Plant-wide constraints: entrainment, throughput against power, low head grade, sulphide concentrates for downstream oxidation. |

The coverage matrix: which mechanism each case exercises, from its nominal circuit, its payables and its variants
(`docs/use-cases.md` renders the same matrix from the records; `tests/test_docs_counts.py` holds this one to them).
Every case runs the cut mode, and every harder-ore and higher-throughput variant is power-limited.

| Case | Gravity bleed | Desliming | LIMS drums | Flotation | Regrind | Recleaner | Second payable | Levers of its own |
|---|---|---|---|---|---|---|---|---|
| copper_porphyry_soft |  |  |  | yes | yes | yes |  |  |
| copper_porphyry_hard |  |  |  | yes | yes | yes |  |  |
| iron_magnetite_fine |  |  | yes |  |  |  |  | finer_grind, finer_crusher |
| gold_free_milling | yes |  |  | yes |  |  |  | larger_bleed |
| phosphate_clay |  | yes |  | yes |  | yes |  | coarser_deslime |
| nickel_sulphide |  | yes |  | yes | yes | yes |  | coarser_deslime |
| copper_molybdenum |  |  |  | yes | yes | yes | yes |  |
| copper_oxide |  |  |  | yes |  |  |  |  |
| zinc_sulfide |  |  |  | yes |  | yes |  |  |
| mixed_ore_high_clay |  | yes |  | yes | yes | yes |  | coarser_deslime |
| low_grade_copper |  |  |  | yes | yes | yes |  |  |
| refractory_gold |  |  |  | yes |  |  |  |  |

## Oracles

- Conservation: solids, element and water closure computed independently of the solver.
- Published examples, each labelled as such and never as plant data: the Moly-Cop BallSim_Direct
  base case re-solved with every input it publishes, net energy against net energy (grinding); the GMG
  Bond-efficiency worked examples (the formula on the published inputs, no circuit); the Laplante gravity
  example run with its published inputs on a GRG ore, whose miss is recorded; and the Zandrivierspoort
  magnetite grind-grade results, a trend oracle on another ore whose gap is shown. Since 0.08.000 each
  oracle records what it published, what the engine gives and the miss, and a tolerance set before the run.
- Limits: the flotation bank reduces to `1 - (N/(N + k tau))^N` without entrainment; the Savassi
  curve returns 0.2 at its entrainment parameter.
- Directions: every physical claim the product makes (collector, hardness, throughput, grind, cut,
  bleed, desliming cut, aeration) is a test.
- Parity: Python and TypeScript agree within 1e-6 on every variant.

These oracles establish that the engine implements its declared physics correctly. They do not
establish plant accuracy.

## Deploy driver

The plan's decision, re-measured at release: OreFlow is deployed in one place, the ML VPS
(`oreflow.ml.fasl-work.com`, CPU only, deploy class `vps-service`), because the repository carries Python
dependencies, model checkpoints and records, and the bounded Python API needs a Python runtime. The site
is built and served there with the API. A second publish path breaks the rule that a repository carries
only the deploy path it declares: the template's GitHub Pages workflow, which published a copy from
0.02.001 to 0.07.000, is removed in 0.08.000 and named by the template-residue guard.

## Risks and kill criteria

- A balance that closes by construction instead of by computation is a release blocker.
- A direction test that fails is a model defect, not a threshold to relax.
- A browser value that differs from the Python value beyond parity tolerance blocks release.
- A case value outside its cited range, or without a source, blocks release.
- A published-example oracle that fails beyond its declared tolerance is investigated before
  release; the tolerance is not widened to pass.
- Any wording that presents authored scenarios as plant results is a release blocker.

## ADR fit

| ADR | Decision in OreFlow | Evidence |
|---|---|---|
| ADR-0057 | named offline scientific stages with non-no-op transformations | `data-pipeline/pipeline/pipeline.py` and stage modules |
| ADR-0058 | shared shell, six direct routes and architecture view | `frontend/src/main.tsx`, `frontend/src/architecture/` |
| ADR-0069 | each method has an explicit acceptance criterion and validation lane | Method ladder and `tests/` |
| ADR-0070 | interactive workbench provides Focus mode for its process cases | `frontend/src/workbench/FocusWorkbench.tsx` |
| ADR-0074 | training and bake stay out of CI; static and browser gates run there | `.github/workflows/ci.yml` |
| ADR-0075 | feature requirements name implemented validation gates | `docs/design/features/*/requirements.md` and `validation.md` |
| ADR-0078 | exact published shared-shell pin | `frontend/package.json` and lockfile |

### Feature designs and status

Each feature has its requirements (EARS, each naming its gate), its design and its tasks with the convergence
verdict (ADR-0075). `scripts/check_sdd.py` checks that every live requirement names a gate that exists.

| Feature | Status | Requirements | Files |
|---|---|---|---|
| Process engine v2 | live since 0.05.000; requirements amended in 0.06.000 (PE-07b) and 0.08.000 (PE-08, PE-18) | PE-01 to PE-40 | [requirements](features/process-engine-v2/requirements.md), [design](features/process-engine-v2/design.md), [tasks and verdicts](features/process-engine-v2/tasks.md) |
| GeoMet locked-cycle lane | live since 0.04.000; its verdict is in the process engine's tasks | GM-01 to GM-07 | [requirements](features/geomet-lct/requirements.md), [design](features/geomet-lct/design.md), [tasks](features/geomet-lct/tasks.md) |
| Classifier-cut mode | live since 0.07.000; CM-09 added in 0.08.000 | CM-01 to CM-09 | [requirements](features/cut-mode/requirements.md), [design](features/cut-mode/design.md), [tasks and verdict](features/cut-mode/tasks.md) |
| Live optimizer | live since 0.07.000 | OP-01 to OP-11 | [requirements](features/live-optimizer/requirements.md), [design](features/live-optimizer/design.md), [tasks and verdict](features/live-optimizer/tasks.md) |
| Prediction observable | release validation in progress | LO-001 to LO-009 | [requirements](features/prediction-observable/requirements.md), [design](features/prediction-observable/design.md), [tasks](features/prediction-observable/tasks.md), [validation](features/prediction-observable/validation.md) |
| Learning jobs | release validation in progress | LJ-01 to LJ-08 | [requirements](features/learning-jobs/requirements.md), [design](features/learning-jobs/design.md), [validation](features/learning-jobs/validation.md) |
| Released-model notebook | release validation in progress | LN-01 to LN-04 | [requirements](features/released-model-notebook/requirements.md), [design](features/released-model-notebook/design.md), [validation](features/released-model-notebook/validation.md) |
| Release result collection | release validation in progress | RR-01 to RR-08 | [requirements](features/release-results/requirements.md), [design](features/release-results/design.md), [validation](features/release-results/validation.md) |
| Technical-report build | release validation in progress | RB-01 to RB-04 | [requirements](features/report-build/requirements.md), [design](features/report-build/design.md), [validation](features/report-build/validation.md) |
| Live uncertainty | live since 0.07.000 | UQ-01 to UQ-08 | [requirements](features/live-uncertainty/requirements.md), [design](features/live-uncertainty/design.md), [tasks and verdict](features/live-uncertainty/tasks.md) |
| Real samples | live since 0.07.000 | RS-01 to RS-10 | [requirements](features/real-samples/requirements.md), [design](features/real-samples/design.md), [tasks and verdict](features/real-samples/tasks.md) |
| Iron-plant soft sensor | live since 0.07.000 | IS-01 to IS-06 | [requirements](features/industrial-soft-sensor/requirements.md), [design](features/industrial-soft-sensor/design.md), [tasks and verdict](features/industrial-soft-sensor/tasks.md) |
| Ablations and page tabs | live since 0.07.000 | AB-01 to AB-04, PG-01 to PG-04 | [requirements](features/ablation-and-pages/requirements.md), [design](features/ablation-and-pages/design.md), [tasks and verdict](features/ablation-and-pages/tasks.md) |
| Workbench shell and focus route | live since 0.10.000; topology walkthrough in 0.10.003 | WB-014 to WB-016 | [requirements](features/web/requirements.md), [design](features/web/design.md), [validation](features/web/validation.md) |
| Operating envelope | superseded in 0.05.000 by the Response view and the optimizer | OE-01 to OE-07 | [requirements](features/operating-envelope/requirements.md), [design](features/operating-envelope/design.md), [tasks](features/operating-envelope/tasks.md) |
| Visual rebuild | superseded in 0.05.000 by process engine v2, section 12 | VR-01 to VR-11 | [requirements](features/visual-rebuild/requirements.md), [design](features/visual-rebuild/design.md), [tasks](features/visual-rebuild/tasks.md) |

## Beyond the state of the art

### BS-1: Surrogate-screened generalized pattern search

**Hypothesis.** A surrogate trained on the authored process records can order promising points in the constrained pattern search and reduce calls to the exact circuit engine without changing the resulting optimum materially.

**Method.** Keep the existing progressive-barrier pattern search and its bounds, starts, constraints and stopping rules fixed. At each iteration, use the guarded surrogate only to rank the candidate proposals; the circuit engine evaluates every proposal that can become an incumbent. Run a matched search without screening from the same starts and with the same objective weights. Compare engine evaluations, the final decisions and recovered metal. The surrogate never supplies a reported process result.

When the selected method is BS-1, each optional weight-path point also uses the screened search, warm-started from the preceding feasible point, and records its own screen counts. The paired evaluation below reports the primary fixed-weight multistart search; its call counts exclude the later weight path, endpoint audits, and model work.

**Evaluation and result.** Evaluate the paired procedures over all 72 committed screened variants, retaining the 12 authored ores and their six target-mode variants. The acceptance hypothesis is refuted for this suite: screening used 26,367 engine evaluations versus 22,487 without it (17.25% more), saving evaluations in zero variants and costing more in 68. Both searches had the same terminal outcome in 65 variants: 63 identical feasible decision vectors and two matching infeasible outcomes. Seven feasible pairs selected different decisions; the largest recovered-metal difference was 0.002653 t/h (0.017%). Across 5,811 screened proposals, absolute prediction error reached 38.16 percentage points. These cases are authored scenarios, not plant measurements. The result supports keeping the method as a measured research path, not presenting it as a faster optimizer. The executable comparison is in `data/derived/cases/<case_id>.json` (`variants[].methods.optimization`) and `tests/test_optimization.py::test_record_fields`.

### Constrained quadratic solver (M-5 comparison)

The workbench also runs SciPy 1.17.1 COBYQA against the exact engine. It uses the same normalized bounds, starts, relative grade, power and optional water constraints as the pattern search. Each start has the configured evaluation cap. The service exposes per-start termination and a separately checked feasible endpoint. A single service slot bounds concurrent CPU use. Fixed GeoMet assay and work-index values cannot be changed by the request. The browser can stop waiting while the server finishes.

The local regression poll-ordering pilot is an unadopted research candidate. Its predeclared endpoint target failed on GeoMet lct-2. The retained protocol and evidence are in `docs/design/research/2026-12-16-local-poll-study.md` and `experiments/beyond_search/results/`. The pilot does not establish timing superiority. COBYQA is a published comparator, documented at https://docs.scipy.org/doc/scipy/reference/optimize.minimize-cobyqa.html.

### BS-2: Confidence-gated surrogate-ranked opportunistic polling

**Status.** Candidate, not accepted. The mechanism is grounded in established MADS poll-ordering literature; the product-specific uncertainty gate is a hypothesis, not a novelty or superiority claim. BS-1 remains a retained negative result.

**Hypothesis.** On operating variants where the learned screen's reconstruction guard and recovery interval admit every in-bounds poll candidate, sorting the existing exact-engine poll by predicted objective can find a dominating feasible point earlier than the fixed coordinate/sign order. That can reduce exact evaluations without adding a separate search point. If any candidate fails the screen gate, the canonical order is used. Cut-mode variants remain unscreened because their feature regime is outside the learned training design.

**Method.** Build the same bounded positive-spanning poll as the GPS baseline. The screen only orders those existing points; it cannot omit, add or report a point. To bound model overhead, rank only while the normalized mesh is at least 0.125 (half the initial 0.25 mesh), batch the network/guard/GP computations, and cache point judgements across starts. On finer meshes, use canonical GPS order. The engine evaluates proposals in order and retains the existing progressive-barrier dominance rule. A poll that finds no dominating candidate evaluates the complete in-bounds direction set before the mesh shrinks. The full simulator re-evaluates the final reported point. Compare paired 12-case/72-variant runs with identical bounds, starts, objectives, constraints, tolerances and budgets against unscreened GPS, negative BS-1, SciPy COBYQA, and an external MADS implementation. OMADS uses its direct poll API for six separate single-start runs with equal shares of the GPS budget after the installed release's multi-start and ACTIVE-search paths failed; its ``mads`` wrapper requires a search method. NOMAD is the maintained independent implementation reference. Group uncertainty by case; report exact calls, feasibility, endpoint quality, screening coverage, and end-to-end CPU time. The candidate is accepted only if its frozen grouped criterion beats the strongest comparator without violating endpoint, feasibility, or cost limits. No claim is accepted before that experiment passes; a failure remains a negative result and requires another candidate.

The pre-implementation research and alternatives are recorded in `docs/design/research/2026-12-12-beyond-search-method-review.md`. The exact-engine benchmark is `experiments/beyond_search/benchmark_bs2.py`; its recorded inputs include the case artifact, contract, model export, solver versions and code revision. The rank permutation safety gate is `tests/test_bs2_poll.py::test_poll_order_is_safe`, and scalar/batched screen parity is `tests/test_optimization.py::test_screen_batch_matches_scalar_judgements`.

## Rejected candidate record

### BS-3: Cross-validated local quadratic search proposal

**Status.** Rejected at screening; no novelty, efficiency or quality claim. The implementation is retained in the history of draft PR #199 for reproducibility; it is not present in the product tree or release path. The screening used one sequential, fixed-order run per method on three authored nominal cases; it was not a matched acceptance cohort and contained no measured-data cases.

**Method.** At an incumbent, fit separate weighted full-quadratic least-squares models to the exact objective and aggregate progressive-barrier violation already in the cache. Use points within three current mesh widths in the normalized box, inverse-quadratic-distance weights, a full-rank geometry check and leave-one-out RMSE no greater than 25% of the response IQR. Enumerate the bounded diagonal points at one mesh width and offer at most one predicted improvement as the pattern-search `search` step. The normal exact evaluator applies the unchanged dominance rule; canonical GPS polling still runs and is never pruned or replaced. One-dimensional and insufficient, ill-conditioned or poorly predictive samples fail closed to GPS. Each start records model attempts, fallback causes and proposal counts.

**Evidence and decision.** `experiments/beyond_search/results/bs3-local-quadratic-screening-20261215.json` records the code revision, contract digest, execution order, exact calls, endpoints, per-start model diagnostics, runtime and hardware/software context. GPS and candidate return the same endpoint in all three cases. GPS/candidate exact-call counts and wall seconds were: copper porphyry soft, 266/269 and 47.71/57.97; mixed high-clay, 419/419 and 152.50/260.46; refractory gold, 266/269 and 48.70/65.51. Thus the candidate did not save calls and ran slower in each one-repetition pilot. This was enough to stop escalation to the expensive full matched experiment, but it is not an inferential result across OreFlow cases. The pilot data are authored scenarios only; they contain no measured-data acceptance. The CPU-only local fit is intentional: a 3-variable regression and candidate enumeration are too small to justify per-iteration host-to-GPU transfer; model inference/training does not run inside the exact optimizer.

The algorithm is a direct-search model-assisted proposal, an established pattern supported by the optional-search framework described by Booker et al. (1999), DOI `10.1007/BF01197708`; its local quadratic and leave-one-out gate do not themselves establish novelty. The DFO trust-region review in *Digital Chemical Engineering* (2024), DOI `10.1016/j.dche.2024.100197`, studies surrogate filtering for expensive equation-oriented process models. OreFlow's measured exact simulation is about 0.117 seconds per call in a three-call copper pilot, so that literature does not predict a benefit here. A 2026 DFO review emphasizes matching method choice to dimension, evaluation cost, constraints and noise (DOI `10.1016/j.ynexs.2026.100174`). The recorded screening failed to justify continuing this candidate. The executable implementation remains in PR #199's commit history and has no production adoption.
