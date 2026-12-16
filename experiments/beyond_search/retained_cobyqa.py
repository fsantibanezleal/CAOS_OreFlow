"""Experimental coarse-to-fine allocation for exact constrained COBYQA.

A two-stage search ranks coarse feasible endpoints before spending fine
trust-region evaluations. It does not certify global optimality.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import Bounds, NonlinearConstraint, minimize
from pipeline.methods.optimization import Problem, _feasible, _starts
from pipeline.engine.constants import constant

TOL = float(constant("optimization.feasibility_tolerance"))


def solve(case, base, contract):
    p = Problem(case, base, contract)
    if p.base_refused:
        return {"evaluations": len(p.cache), "objective": None, "stages": [], "refused": True}
    ids = p.constraint_ids()
    stages = []

    def constraints(x):
        e = p.evaluate(x)
        return [-1e6] * len(ids) if not e["valid"] else [e["relative"][k] for k in ids]

    def objective(x):
        e = p.evaluate(x)
        return 1e6 if not e["valid"] else -p.objective(e, 1.0)

    def run(start, radius, final, stage):
        result = minimize(objective, start, method="COBYQA", bounds=Bounds(0, 1),
                          constraints=[NonlinearConstraint(constraints, -TOL, np.inf)],
                          options={"maxfev": int(constant("optimization.max_evaluations")),
                                   "initial_tr_radius": radius, "final_tr_radius": final,
                                   "feasibility_tol": TOL})
        e = p.evaluate(result.x)
        feasible = _feasible(e, TOL)
        violation = sum(max(0.0, -v - TOL) ** 2 for v in e["relative"].values())
        value = p.objective(e, 1.0) if e["valid"] else -1e6
        stages.append({"stage": stage, "feasible": feasible, "objective": value if feasible else None,
                       "violation": violation, "nfev": int(result.nfev)})
        return (not feasible, violation if not feasible else -value, tuple(result.x))

    coarse = [run(start, 0.1, 0.01, "coarse") for start in _starts(p)]
    fine = [run(row[2], 0.02, 1e-5, "fine") for row in sorted(coarse)[:2]]
    # Retain every exact feasible incumbent, including intermediate probes.
    feasible = [(p.objective(e, 1.0), x, e) for x, e in p.cache.items() if _feasible(e, TOL)]
    best = max(feasible, key=lambda row: row[0], default=None)
    endpoint = None
    if best is not None:
        exact = p.evaluate_point(p.from_unit(best[1]))
        if _feasible(exact, TOL):
            endpoint = {"decisions": {n: getattr(exact["point"], n) for n in p.names},
                        "relative_slacks": exact["relative"], "objective": p.objective(exact, 1.0)}
    return {"evaluations": len(p.cache), "objective": endpoint["objective"] if endpoint else None, "endpoint": endpoint,
            "stages": stages, "refused": False}


