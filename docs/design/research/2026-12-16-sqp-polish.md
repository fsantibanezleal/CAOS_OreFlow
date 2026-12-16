# Finite-difference SQP followed by exact trust-region polishing

The coarse-to-fine experiment reduced calls but lost endpoint quality on
eight workloads. Its full cohort is development evidence. The next hypothesis
is that finite-difference constrained SQP can efficiently identify promising
feasible basins, followed by an exact COBYQA polish of the best endpoint.
Both stages use the same exact simulator cache. The objective is recovered
metal normalized by the base value, with grade, power and water constraints.

SLSQP is the established sequential quadratic programming implementation
[documented by SciPy](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-slsqp.html).
COBYQA is documented by [Ragonneau](https://arxiv.org/abs/2210.12018).
The hybrid is an engineering hypothesis. Finite differences may be unreliable
near discontinuities or refused states. No global guarantee or novelty is
claimed.

Before evaluation, compare against full six-start COBYQA on identical
starts, bounds and exact constraints. Require at least 10% aggregate savings
in exact calls, no lost feasible endpoints and relative objective loss at
most 1e-4 on every workload. Group by case and drillhole for uncertainty.
The authored and GeoMet cohorts already examined are development data;
any favorable result requires fresh independent evidence before acceptance.

The four-workload pilot found the SQP-polish candidate used more exact calls
than full COBYQA on three workloads. Its results are retained in
`experiments/beyond_search/results/sqp-polish-pilot-20261216.json`. The pilot
does not meet the proposed cost criterion and was not promoted.
