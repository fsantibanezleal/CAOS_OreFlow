# 02 The bake

`data-pipeline/run.py` (or `scripts/precompute.ps1`, which first refreshes the three measured lanes, so the bake reads
the fresh GeoMet record and its validation stage checks all three)
turns the engine, the case catalog and the methods into the committed artifacts of
`data/derived/` and `models/`. It never runs in CI (ADR-0074): the bake trains the learned lane, so
it is a local job, and CI only re-validates what it produced.

Export `CAOS_DATA_ROOT` and `CAOS_MODELS_ROOT` before an offline rebuild. Raw inputs are resolved at call
time under `<CAOS_DATA_ROOT>/oreflow/raw/`; measured-lane checkpoints are kept under
`<CAOS_MODELS_ROOT>/oreflow/`. The measured runners accept explicit roots and existing read-only source
files; the process bake's real-samples reader uses the same configured raw cache. Neither the wrappers nor
Python load `.env` automatically. Compact release JSON and declared browser assets remain in
`data/derived/` and `models/`. [Local setup](../guides/01_run-locally.md) documents the environment and
migration-free use of legacy source files.

## Stages

| Stage | What it does | Output |
|---|---|---|
| `contract` | resolves Contract 1 for every case (the classifier cut's bounds from the nominal state's solved cut) and records the probe verdicts | `contract/operating_contract.json`, `contract/contract_probes.json` |
| `learning` | the learned lane on a 3072-state design (CUDA when available), and the optimizer's screen: the networks' weights and a Gaussian process on recovery, checked against ONNX Runtime and scikit-learn | `learning.json`, `models/process_surrogate.onnx`, `models/process_guard.onnx`, `models/process_surrogate.json`, `models/process_screen.json`, `models/process_gp_cholesky.bin` |
| `cases` | per case, in parallel: each of the eight variants' trace, screened optimization and uncertainty records; the nominal variant's Sobol record | `cases/<case>.json` |
| `benchmark` | the cross-case summary from this run's records and the recomputed oracles | `benchmark.json` |
| `studies` | per case, in parallel: the mechanism ablations and the uncertainty seed study | `studies.json` |
| `real_samples` | the GeoMet samples in the soft porphyry's circuit, from the pinned tables in `<CAOS_DATA_ROOT>/oreflow/raw/` | `real_samples.json` |
| `manifests` | removes any case file the catalog no longer has; byte counts, SHA-256, headline metrics and KPI checks per case; the index | `manifests/<case>.json`, `manifests/index.json` |
| `validation` | `scripts/check_artifacts.py`, in process | `validation.json`; a failure fails the bake |

Since 0.07.000 the learning stage runs before the cases, because the cases' optimizer screens its search step
with the models this bake exports. The learned lane depends only on the contract and the catalog, so the order is
free. A development bake with `--reuse-learning` takes the learning record from an earlier bake and reads the
models directory it is given; its records are marked, and the artifact checks refuse to let them be committed.

## Determinism and parallelism

Every record is seeded: the Latin hypercube of the uncertainty record, the Saltelli design, the
optimizer starts, the learning design, its splits and every model; the optimizer's comparisons ask for more than
round-off, so the browser repeats them. The case and study stages therefore run in
parallel worker processes (spawned, half the logical cores and at most twelve, one BLAS thread each
because the engine's systems are small) without changing any result: the workers only decide the
order in which cases finish, and the artifacts are assembled in catalog order.

## What cannot ship

The index and the benchmark are built from the records of the same run, never by listing files on
disk, and every engine record carries the engine version and the contract digest (the exported networks are bound
to the learning record by their byte counts, and the measured lanes' records carry their own schemas). A bake that stops
halfway leaves an index that does not match, and the artifact checks reject a learning record, a
benchmark or a case from another version or contract. The last stage recomputes every unit balance
from the stored streams, so an artifact whose balance does not close cannot be committed as valid,
and it rejects any file in `cases/` or `manifests/` that the index does not list: the site copies
those folders whole, so a case left over from an older catalog would otherwise ship.

## Observability

Each stage and each finished case prints a timestamped line, and a bake still running after four
hours, well past a normal run, prints the stack of every thread once, so a stall shows where it is. On the development
machine (32 logical cores, RTX 4070 Laptop GPU), these measurements vary with the authored optimization
workload and machine contention. The current bake's stage times (cases, then learning) are:
- 5203 s and 13553 s for the committed 0.10.006 bake, with studies in 456 s and real samples in 266 s on 12 workers;
- 5787 s and 11397 s for the committed 0.10.004 bake, with studies in 536 s and real samples in 145 s on 12 workers;
- 3517 s and 3577 s for the committed 0.10.002 bake, with studies in 316 s and real samples in 124 s on 4 workers;
- 7611 s and 6901 s for the committed 0.10.001 bake (cases and learning respectively), with studies in 623 s and real samples in 320 s on 4 workers;
- 1849 s and 3610 s for the first 0.09.000 bake of 2026-10-05, on an otherwise idle machine, superseded the same
  day when five water capacities were re-authored;
- 905 s and 2646 s for the committed 0.08.001 bake of 2026-10-04, with the studies in 68 s and the real
  samples in 64 s, on an otherwise idle machine;
- 4445 s and 15303 s for the 0.08.000 bake of 2026-10-03, with the studies in 378 s and the real samples in
  394 s, while another job held every core of the machine;
- 1293 s and 4082 s for the 0.07.000 bake of 2026-09-30, while a parity run, the Python suite and browser checks
  shared the machine;
- 375 s and 1688 s for 0.05.000, unloaded, on 2026-09-26;
- 517 s and 3180 s for the committed 0.06.000 bake of 2026-09-28, which shared the machine with another job;
- 605 s and 4622 s for its predecessor that day, also loaded.

The current validation record is for 0.11.002:
- 1 s and 0 s for the committed 0.11.002 bake finalization (cases and learning respectively); verified case and learning outputs were reused, so these are not end-to-end generation or training durations. Studies took 5 s and the measured-data stage 163 s.
- The prior full-generation record is 6506 s and 697 s for the committed 0.11.001 bake (cases and learning respectively), with studies in 568 s and real samples in 355 s on 12 workers.

The previous validation record is for 0.11.000:
- 6005 s and 4002 s for the committed 0.11.000 bake (cases, then learning), with studies in 550 s and real samples in 292 s on 12 workers.

The previous validation record carries the timings of the 0.10.009 bake:
- 4606 s and 3350 s for the committed 0.10.010 bake (cases, then learning), with studies in 360 s and real samples in 149 s on 4 case workers and 4 learning workers. All 15 evaluation jobs and 65 neural-seed jobs ran fresh; no learning checkpoints were resumed.

The preceding validation record for 0.10.007 reported:
- 5633 s and 6592 s for the committed 0.10.007 bake (cases, then learning).
- contract took under 1 s, benchmark 1.9 s, studies 718.1 s, real samples 333.6 s, manifests 0.2 s and validation 1.3 s.
