"""Experimental finite-difference SQP with exact constrained polishing.

All finite-difference probes use the same exact process cache. A feasible
SQP endpoint is polished with COBYQA; if none exists, return no solution.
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

    def constraints(x):
        e = p.evaluate(x)
        return np.asarray([-1e6] * len(ids) if not e["valid"] else [e["relative"][k] for k in ids])

    def objective(x):
        e = p.evaluate(x)
        return 1e6 if not e["valid"] else -p.objective(e, 1.0)

    stages = []
    feasible = []
    for start in _starts(p):
        r = minimize(objective, start, method="SLSQP", bounds=Bounds(0, 1),
                     constraints=[{"type": "ineq", "fun": lambda x: constraints(x) + TOL}],
                     options={"maxiter": 60, "ftol": 1e-9, "eps": 1e-5})
        e = p.evaluate(r.x)
        value = p.objective(e, 1.0) if _feasible(e, TOL) else None
        stages.append({"stage": "slsqp", "objective": value, "message": str(r.message)})
        if value is not None:
            feasible.append((value, tuple(r.x)))
    if feasible:
        _, start = max(feasible, key=lambda row: row[0])
        r = minimize(objective, start, method="COBYQA", bounds=Bounds(0, 1),
                     constraints=[NonlinearConstraint(constraints, -TOL, np.inf)],
                     options={"maxfev": int(constant("optimization.max_evaluations")),
                              "initial_tr_radius": 0.02, "final_tr_radius": 1e-5,
                              "feasibility_tol": TOL})
        e = p.evaluate(r.x)
        value = p.objective(e, 1.0) if _feasible(e, TOL) else None
        stages.append({"stage": "polish", "objective": value, "message": str(r.message)})
        if value is not None:
            feasible.append((value, tuple(r.x)))
    return {"evaluations": len(p.cache), "objective": max((v for v, _ in feasible), default=None),
            "stages": stages, "refused": False}
