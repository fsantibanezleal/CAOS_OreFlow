# Coarse-to-fine constrained trust-region allocation

The sequential agreement policy failed its 10% authored saving criterion
(6.12% across twelve cases); its partial measured results are not acceptance
evidence. See sequential-cobyqa-partial-20261216.json.

## Mechanism and alternatives

Evaluate all six declared starts with COBYQA to a normalized radius of 0.01.
Rank by exact feasibility and objective, or by violation for infeasible points.
Refine the two best coarse endpoints to radius 1e-5. The exact circuit and
constraints remain authoritative. This is a product-specific allocation
hypothesis, not a new trust-region convergence theorem. A coarse ranking can
misorder basins or discard the only feasible fine solution.

Ragonneau describes constrained model-based optimization at
https://arxiv.org/abs/2210.12018. Compare with full six-start COBYQA using
identical bounds, exact engine, starts and fine tolerance. The staged procedure
can use more work than full solves and must be measured.

## Protocol before execution

Test all twelve authored nominal cases and all 52 GeoMet samples separately.
Require at least 10% aggregate reduction in distinct exact evaluations in each
population, no loss of feasible endpoints and no objective decrease beyond
1e-4 relative against full COBYQA on any workload. Use 10,000 paired bootstrap
draws by authored case or measured drillhole, requiring a positive lower 95%
bound on savings in both populations. Retain refusals and all failures.
GeoMet assays and assigned work indices do not establish plant calibration.
Parallel timing is diagnostic. A failed threshold rejects the method. Any
subsequent tuning requires fresh independent evidence for acceptance.

## Completed result

The complete cohort contains 12 authored cases and 52 measured samples from
29 drillholes. Exact evaluations fell 22.64% for authored cases and 15.72%
for measured samples. Four cases in each population failed the endpoint
non-inferiority bound. The candidate is rejected despite the cost saving.
The paired records and grouped intervals are preserved in
`experiments/beyond_search/results/coarse-cobyqa-20261216.*`.
These samples are now exposed development evidence for subsequent methods.
