"""Experimental sequential allocation of exact COBYQA starts.

Stop after two distinct feasible starts agree in objective to the declared
relative tolerance. This is a heuristic, not a global optimality certificate.
All values and feasibility checks come from the exact process engine.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import Bounds, NonlinearConstraint, minimize

from pipeline.methods.optimization import Problem, _feasible, _starts
from pipeline.engine.constants import constant

TOL = float(constant("optimization.feasibility_tolerance"))
AGREEMENT = 1e-5


def solve(case, base, contract, adaptive=False):
    p = Problem(case, base, contract)
    if p.base_refused:
        return {"evaluations": len(p.cache), "objective": None, "starts": [], "refused": True}
    starts = _starts(p)
    endpoints = []
    records = []
    for start in starts:
        ids = p.constraint_ids()

        def constraints(x):
            e = p.evaluate(x)
            return [-1e6] * len(ids) if not e["valid"] else [e["relative"][k] for k in ids]

        def objective(x):
            e = p.evaluate(x)
            return 1e6 if not e["valid"] else -p.objective(e, 1.0)

        result = minimize(objective, start, method="COBYQA", bounds=Bounds(0, 1),
                          constraints=[NonlinearConstraint(constraints, -TOL, np.inf)],
                          options={"maxfev": int(constant("optimization.max_evaluations")),
                                   "initial_tr_radius": 0.1, "final_tr_radius": 1e-5,
                                   "feasibility_tol": TOL})
        end = p.evaluate(result.x)
        value = p.objective(end, 1.0) if _feasible(end, TOL) else None
        records.append({"objective": value, "stop": str(result.message), "nfev": int(result.nfev)})
        if value is not None:
            endpoints.append(value)
        if adaptive and len(endpoints) >= 2 and value is not None:
            best = max(endpoints)
            agreeing = sum(abs(best - v) <= AGREEMENT * max(abs(best), 1e-12) for v in endpoints)
            if agreeing >= 2:
                break
    return {"evaluations": len(p.cache), "objective": max(endpoints, default=None),
            "starts": records, "refused": False}
