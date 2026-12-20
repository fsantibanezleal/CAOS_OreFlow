# Sequential allocation of constrained trust-region starts

## Hypothesis and scope

The existing exact engine has expensive evaluations and three or fewer decision
variables. Full COBYQA multi-start solves each declared start even when two
feasible endpoints agree. The experimental policy stops after two distinct
starts agree within 1e-5 relative objective. Every constraint and objective
is evaluated by the exact circuit. Agreement is a heuristic and provides no
global-optimality guarantee. COBYQA remains the published solver, as described
by Ragonneau (https://arxiv.org/abs/2210.12018) and the
[SciPy interface](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-cobyqa.html).
Restart research motivates exploring allocation, including
[local derivative-free restarts](https://doi.org/10.1080/02331934.2021.1883015).
No novelty or superiority is established by these references.

## Protocol before cohort execution

Compare sequential allocation with the identical full six-start COBYQA
implementation, identical exact engine, bounds, constraints, initial points,
per-start budgets and tolerances. Evaluate all twelve authored nominal cases
and all 52 GeoMet samples separately. Measured assays and assigned work indices
are used under the documented mineral-allocation assumptions. Laboratory
recoveries are not objective targets. Preserve refused and infeasible cases.
The primary measure is the number of distinct exact evaluations for the full
allocation procedure. Require at least 10% aggregate saving in each population,
no lost feasible endpoints, and objective non-inferiority within 1e-4 relative
to the full solver on every feasible workload. Report grouped uncertainty by
drillhole for measured samples and by case for authored cases. Require the
95% bootstrap interval for aggregate relative savings to exclude zero in both
populations. Parallel timings are diagnostic only. A failure rejects the
candidate; do not tune on these workloads and call them independent holdouts.
