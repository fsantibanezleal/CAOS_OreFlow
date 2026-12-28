# Adversarial comparison of retained search

## Protocol

The question is whether retained coarse-to-fine COBYQA reduces distinct exact
engine states while preserving the best feasible objective found by competing
methods. The candidate is a heuristic. This experiment cannot prove global
optimality or establish a novel optimization family.

The workload comprises the nominal and first non-nominal variant of each of
the twelve authored cases, plus every one of the 52 exposed GeoMet inputs.
The latter share an assumed soft-porphyry plant and inferred mineral allocation.
They are not independent plant trials. Measured laboratory recovery is not the
objective. The sample selection is fixed by the case catalog order.

The arms are retained COBYQA, the production generalized pattern search,
SciPy COBYQA, SciPy COBYLA, and OMADS 2612.1 direct poll with five fixed seeds.
The exact simulator, objective weight of one, contract bounds, feasibility
tolerance and initial starts are shared. All arms have a hard cap of 600
distinct cached states. Individual solver stopping rules can terminate earlier.
OMADS and SciPy also receive per-start budget shares. Arm order is shuffled
deterministically. The base evaluation and final independent endpoint audit
are outside the cached-state count for every arm.

The analyzer re-evaluates saved decisions with the exact engine. For each
workload it finds the best feasible baseline objective, then selects the
least expensive baseline or seed within a relative tolerance of 0.0001 of
that objective. This optimistic baseline selection makes the cost comparison
harder for the candidate. A capped candidate or a candidate below the quality
threshold fails the quality criterion. The exploratory aggregate target is at
least 10% fewer cached states with no quality failures. Authored uncertainty
is estimated by resampling whole ore cases. GeoMet results are descriptive
because the samples share the same modeled plant.

Elapsed worker time includes solver execution and endpoint auditing. Parallel
contention and OMADS file I/O affect it. These timings cannot establish isolated
latency or production end-to-end speed. The saved state count is not a count of
every simulator entry. The comparison is not a sealed independent plant test.

## Results

The comparison completed 76 workloads. Forty had a feasible baseline and a
quality-qualified retained endpoint. On those workloads, retained search used
8,072 cached states versus 6,130 for the cheapest quality-qualified baseline,
31.68% more. The authored subset had 23 comparable workloads and used 4,651
versus 3,818 states. The GeoMet subset had 17 and used 3,421 versus 2,312.
The authored case-cluster 95% interval for the proportional saving was
[-42.60%, -4.38%]. The proposed cost reduction did not pass the criterion.

No arm found a feasible endpoint on the other 36 workloads. A subsequent
diagnostic used scrambled Sobol points and two seeded differential-evolution
searches to minimize constraint violation, with a 600-state cap per workload.
It found no feasible point in 21,413 distinct cached states. This search cannot
prove infeasibility. Those workloads remain unresolved and are excluded from
the cost comparison. The diagnostic was designed after observing the original
results and does not alter the matched comparison.

The earlier comparison with full COBYQA alone included workloads without
feasible endpoints. Its lower call count cannot establish superiority over
quality-qualified competing solvers. The retained strategy remains an
experimental option. Its result is recorded in
`experiments/beyond_search/results/adversarial-20261228.analysis.json`.

## Reproduction

Use the pinned notebook environment and an isolated OMADS 2612.1 installation.
The latter is a research dependency and is not distributed with the product.
Set `PYTHONPATH` to its installation directory, and set `OMP_NUM_THREADS` and
`OPENBLAS_NUM_THREADS` to one. Run `adversarial_comparison.py` with `--out` and
`--temp-root` pointing outside the checkout on the temporary drive. The script
resumes from completed workload records with matching source identities.
Run `analyze_adversarial_comparison.py <checkpoint> --out <summary>` to
recheck the exact endpoints and regenerate the summary.

The implementations are described in the [SciPy COBYQA documentation](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-cobyqa.html),
[SciPy COBYLA documentation](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-cobyla.html)
and [OMADS distribution](https://pypi.org/project/OMADS/2612.1/).
