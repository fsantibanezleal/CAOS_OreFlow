# Retained COBYQA on GeoMet inputs

## Question and scope

Does retaining every feasible exact intermediate incumbent during coarse-to-fine
COBYQA preserve the full multistart endpoint while reducing distinct cached
engine evaluations? The paired experiment uses all 52 exposed GeoMet locked-cycle
sample inputs in `data/derived/real_samples.json`. The sample allocation and
work-index matching follow the assumptions in `pipeline.cases.real_samples`.
The plant, kinetics and mineral allocation remain model assumptions. Measured
laboratory recovery is not an optimization target or evidence of plant accuracy.

Both arms use the same sample, objective weight 1, input envelope expansion,
constraints, tolerance and configured per-start evaluation budget. Arm order
is deterministically shuffled per sample. The retained arm uses coarse starts
followed by two fine starts and re-evaluates its best feasible incumbent with
the exact engine. The full arm uses the standard multistart COBYQA procedure.
The quality threshold is a relative objective loss of at most 0.0001. The
exploratory criterion requires at least 10% fewer cached evaluations, no
quality failures and no invalid retained endpoints. This is not a sealed
independent test or a global optimality certificate.

## Results

The full arm used 12,564 distinct cached evaluations and the retained arm used
10,589, a reduction of 15.72%. No sample failed the quality threshold and the
endpoint audit found no invalid retained decisions. Summed worker elapsed times
were 827.17 and 707.99 seconds respectively. These times include solver work
inside each arm under four concurrent workers. They are not isolated latency
or end-to-end deployment measurements. Cached evaluations exclude final audit
calls and do not count every engine entry.

The earlier authored-variant study covers 84 workloads in 12 ore families and
reports 20.49% fewer cached evaluations. Both studies share the process engine.
Neither establishes superiority over every available solver, independent plant
performance, or transfer to a different circuit. Earlier rejected methods and
their results remain in `experiments/beyond_search/results`.

The totals above include workloads without a feasible endpoint. In the
[adversarial comparison](adversarial-solver-study.md), only 17 of the 52 GeoMet
inputs had a feasible baseline. Across those 17, retained search used 48.0% more
cached states than the cheapest quality-qualified baseline. The earlier
full-COBYQA comparison does not establish a general cost advantage.

## Reproduce

Run `benchmark_retained_geomet.py --out <external-checkpoint> --workers 4`
from `experiments/beyond_search` with the pinned notebook environment. Set
`OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1`. The benchmark resumes only
when its source and environment identities match. The saved checkpoint is
`results/retained-geomet-20261216.jsonl`. Run
`verify_retained_geomet.py results/retained-geomet-20261216.jsonl` to audit
the saved endpoints and reproduce the summary. The verifier accepts two
source identities because the unrelated teaching-figure helper was added
during collection. It recomputes both identities from the current source.
The recorded summary is `results/retained-geomet-20261216.analysis.json`.
