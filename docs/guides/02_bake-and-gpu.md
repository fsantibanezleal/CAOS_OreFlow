# 02 Bake the artifacts (and the GPU lane)

The bake turns the engine, the case catalog and the methods into the committed records in
`data/derived/` and `models/`. The site, the service and every test read those records, so a change to
anything the records depend on is not finished until the bake has run and its output is committed with
the change.

## When a bake is needed

| You changed | Bake? |
|---|---|
| an engine module (`data-pipeline/pipeline/engine/`) or its constants, atomic weights or mineral table | yes, and the TypeScript port must change the same way ([architecture 03](../architecture/03_browser-engine.md)) |
| the case catalog (`pipeline/cases/catalog.py`) or the contract (`pipeline/io/contract.py`) | yes |
| a method (`pipeline/methods/`) or its settings | yes |
| the interface, the content pages, the docs | no |

## Run it

```powershell
./scripts/fetch-data.ps1          # once: the HZDR workbook and the GeoMet tables (the measured lanes need them)
./scripts/precompute.ps1          # the particle, GeoMet and iron-plant lanes, then the process bake
```

`precompute.ps1` uses `.venv-gpu` when it exists and `.venv` otherwise, and passes its arguments to
`data-pipeline/run.py`: `--workers N` sets the number of case processes (default half the logical cores,
at most twelve); `--output` and `--models` redirect the output (see the sandbox below). The measured lanes run
first, so the bake reads the fresh GeoMet record and its validation checks all three. The process bake runs eight
stages and stops with an error if the last one, the artifact checks, finds anything:

| Stage | Writes | Time in the committed bake |
|---|---|---|
| contract | `contract/operating_contract.json`, `contract/contract_probes.json` | 3.5 s |
| learning | `learning.json`, `models/process_surrogate.onnx`, `process_guard.onnx`, `process_surrogate.json`, the screen's `process_screen.json` and `process_gp_cholesky.bin` | 697.4 s in the committed 0.11.001 bake |
| cases | `cases/<case>.json`: every variant's trace, optimization (screened and unscreened, with the weight path) and uncertainty records, the nominal Sobol record | 6506.4 s on 12 workers in the committed 0.11.001 bake |
| benchmark | `benchmark.json` | 2.0 s |
| studies | `studies.json`: the ablations and the uncertainty seed study | 567.8 s |
| real_samples | `real_samples.json`: the GeoMet samples in the soft porphyry's circuit | 355.5 s |
| manifests | `manifests/<case>.json`, `manifests/index.json` | 0.3 s |
| validation | `validation.json` (the checks of `scripts/check_artifacts.py`, run in process) | 1.9 s |

The times are recorded in the 0.11.001 `validation.json` (development machine with an RTX 4070 Laptop GPU). The final MLP fit used CUDA. The learning record shows 15 evaluation jobs resumed from matching verified checkpoints and 10 of 65 neural-seed jobs executed fresh, using four learning workers. Case simulation used 12 CPU workers. Stage timings are run-specific; they are not hardware-independent performance targets.

## The GPU lane

`.venv-gpu` holds PyTorch built for CUDA 12.6 (`requirements-gpu.txt`). The learned lane picks
`cuda` when `torch.cuda.is_available()` is true and the CPU otherwise, and records the choice: the
learning record's model identity reads `torch.nn.Sequential (cuda)` for the committed bake, and the particle
record stores `device` and `torch_version`. A CPU bake is a valid bake that says so; it is slower in the
learning stage only. Check the device before a bake:

```powershell
./scripts/gpu_probe.ps1
```

The VPS runs no training and needs no GPU: it serves the committed records and runs the engine behind the
API.

## A sandbox bake

To see what a change would produce without touching the committed records:

```powershell
./scripts/smoke.ps1 -Bake         # the full local checks, then a bake under the configured external CAOS_TEMP_ROOT
```

The sandbox is seeded with the committed measured lanes, their records and the particle lane's model
(`models/particle_mlp.onnx`), since the process bake validates them but does not produce them; a sandbox
built by hand for `run.py --output --models` needs the same seed, or its last stage fails on the missing model.

## After the bake

1. `python scripts/check_artifacts.py` (the bake has already run it; run it again after any manual step).
2. The frontend tests, the parity test first: `cd frontend; npm run test`. After an engine change the port
   must reproduce every new trace within 1e-6.
3. Re-render the case pages: `node --experimental-strip-types scripts/render_use_cases.mjs`.
4. The claims tests (`case-claims`, `experiments-claims`, `benchmark-claims`, `test_learning_findings`)
   fail where the prose quotes a number the bake changed; correct the prose, never the test.
5. Commit the records, the models, the pages and the code that produced them together, so no commit
   pairs code with records of another version.
