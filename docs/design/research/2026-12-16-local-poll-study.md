# Local poll ordering study

## Question and prior work

Can a local model fitted to exact evaluations reduce the number of circuit calls needed to reach a feasible endpoint? The proposed mechanism orders the existing GPS poll directions using a regularized linear fit of objective and constraint slacks. It adds no trial points. If the local data lack rank or the fit residual exceeds 25% of the weighted signal, it uses the original order. The model is rebuilt from the current problem's cache, so it does not assume a synthetic training distribution applies to measured ores.

This is a product specific hypothesis. Direction ordering has prior art, including [Sarrazin and McCann's study](https://publications.polymtl.ca/3099/1/2018_Lo%C3%AFcAnthonySarrazin-McCann.pdf). The [progressive barrier](https://doi.org/10.1137/070692662) provides the constraint handling context. The [SciPy COBYQA implementation](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-cobyqa.html) provides the model-based comparison. Neither ordering nor linear regression is claimed as novel on its own. The study can refute the proposed benefit.

## Workload and controls

The full study uses the 12 authored nominal circuits and all 52 usable GeoMet locked-cycle samples. The latter use the pinned [GeoMet source](https://zenodo.org/records/7051975), with normative mineral allocation, assigned work index and the authored soft-porphyry plant. These are measured ore inputs with assumed plant conditions. Laboratory recovery is not a measured plant objective. Report the two populations separately and group measured uncertainty by drill hole.

GPS and local ordering use identical starts, mesh, constraints, objective, tolerance and per-start evaluation caps. COBYQA uses the same starts and per-start cap. All arms use the same exact simulator and bounds. A refused base is retained. Each arm has a fresh cache. Three serial repetitions use a reproducibly shuffled arm order and one BLAS thread. End-to-end time includes problem construction and local fitting. The script records source and environment identities and resumes only matching checkpoints.

## Decision rule

For each workload, the target is within 0.01% of the best feasible recovered-metal endpoint found by any arm. Count unique exact evaluations to first reach the target. A candidate that misses a target reached by either comparator fails the feasibility and quality gate. Compare against the lower call count of GPS and COBYQA on each workload. Require at least a 10% median paired reduction, a negative upper 95% grouped bootstrap bound for the call difference, and no increase in median end-to-end time. Report unavailable targets and refusals separately. These conditions are screening criteria and do not establish a general convergence theorem or plant performance.

## Reproduction

Set `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS` and `MKL_NUM_THREADS` to `1`, then run `python experiments/beyond_search/benchmark_adaptive_poll.py --out <external-path>.jsonl --repeats 3`. Use `--only geomet/<sample-id>` for a pilot. Do not combine pilot and full results. The output contains per-arm calls, target hits, elapsed time, stop messages and ordering counts.

## Pilot result

The first measured workload, `geomet/lct-2`, refuted the strict target-hit condition. GPS used 255 exact evaluations and local ordering used 254, but neither reached the best endpoint tolerance. COBYQA reached it at evaluation 29 and used 235 evaluations in total. The [pilot record](../../../experiments/beyond_search/results/local-poll-pilot-20261216.json) contains the measured times and source identity. This single repetition is a pilot and cannot support a timing claim. The candidate is rejected for adoption under the decision rule. The full cohort was not run after this counterexample. The research question remains open.
