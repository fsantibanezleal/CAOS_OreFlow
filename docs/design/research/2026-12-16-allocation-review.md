# Independent review of the December 16 allocation studies

The independent read-only review reproduced the coarse analysis and verified
64 unique workloads and matching external/tracked checkpoint hashes. Both
candidates fail their registered gates. The sequential policy saves 6.12% on
authored cases. The coarse policy saves calls but returns no feasible endpoint
on eight workloads despite feasible full-solver results.

The implementation discards feasible coarse points when both refinements
finish infeasible. A post-hoc inspection of recorded stage objectives shows
that retaining all feasible stage endpoints would satisfy the quality bound
on all but GeoMet lct-14. This is a diagnostic observation on exposed data,
not independent evidence for a revised method. Endpoint coordinates and
slacks were not recorded, limiting independent reconstruction. Parallel
timings do not support a speed claim. A malformed trailing literal newline
in the sequential partial JSON was corrected without changing its values.
