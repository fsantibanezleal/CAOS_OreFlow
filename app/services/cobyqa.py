"""Bounded exact-engine COBYQA comparison for authored cases and GeoMet samples."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from threading import BoundedSemaphore
import time

import numpy as np
from scipy.optimize import Bounds, NonlinearConstraint, minimize

from pipeline.cases.catalog import CASE_BY_ID
from pipeline.cases import real_samples as rs
from pipeline.engine.constants import constant
from pipeline.io.contract import validate
from pipeline.methods.optimization import Problem, _starts, _summary

ROOT = Path(__file__).resolve().parents[2]
SLOTS = BoundedSemaphore(1)


def prepare(case_id, sample_id, values, contract):
    case = CASE_BY_ID.get(case_id)
    if case is None:
        raise ValueError("unknown case")
    values = dict(values)
    if sample_id is not None:
        if case_id != rs.CASE_ID:
            raise ValueError("sample does not belong to this case")
        samples = json.loads((ROOT / "data/derived/real_samples.json").read_text(encoding="utf-8"))["samples"]
        sample = next((s for s in samples if s["id"] == sample_id), None)
        if sample is None:
            raise ValueError("unknown sample")
        head, wi = sample["assays_pct"]["Cu"], sample["work_index"]["value"]
        fixed = {"head_grade": head, "work_index_kwh_t": wi}
        if any(name in values and values[name] != value for name, value in fixed.items()):
            raise ValueError("sample assays and work index are fixed")
        values.update(fixed)
        case = replace(case, ore=rs.sample_ore(sample["allocation"], head, wi))
        # These values are fixed sample attributes. Only the controllable inputs
        # are constrained by the host case envelope, as in the browser worker.
        contract = dict(contract)
        contract["cases"] = dict(contract["cases"])
        entry = dict(contract["cases"][case_id])
        entry["inputs"] = dict(entry["inputs"])
        for name, value in fixed.items():
            spec = dict(entry["inputs"][name])
            spec["min"], spec["max"] = min(spec["min"], value), max(spec["max"], value)
            entry["inputs"][name] = spec
        contract["cases"][case_id] = entry
    verdict = validate(contract, case_id, values)
    if not verdict["accepted"]:
        raise ValueError("operating state is outside the contract")
    return case, case.nominal.with_values(**verdict["point"]), contract


def solve(case_id, sample_id, values, weight, contract, *, strategy="full"):
    started = time.perf_counter()
    identity = {"case_id": case_id, "sample_id": sample_id, "contract_digest": contract["digest"]}
    case, base, contract = prepare(case_id, sample_id, values, contract)
    p = Problem(case, base, contract)
    tolerance = float(constant("optimization.feasibility_tolerance"))
    if p.base_refused:
        return {"schema": "oreflow.cobyqa/v1", **identity, "status": "base_refused", "reasons": p.base_refused}
    ids = p.constraint_ids()

    def constraints(x):
        e = p.evaluate(x)
        return [-1e6] * len(ids) if not e["valid"] else [e["relative"][k] for k in ids]

    def objective(x):
        e = p.evaluate(x)
        return 1e6 if not e["valid"] else -p.objective(e, weight)

    if strategy == "retained":
        return retained(p, base, weight, tolerance, identity, started)
    if strategy != "full":
        raise ValueError("unknown solver strategy")
    starts = []
    for start in _starts(p):
        result = minimize(objective, np.clip(start, 0, 1), method="COBYQA", bounds=Bounds(0, 1),
                          constraints=[NonlinearConstraint(constraints, -tolerance, np.inf)],
                          options={"maxfev": int(constant("optimization.max_evaluations")), "initial_tr_radius": 0.1,
                                   "final_tr_radius": 1e-5, "feasibility_tol": tolerance})
        cached = p.evaluate(result.x)
        end = p.evaluate_point(p.from_unit(np.clip(result.x, 0, 1)))
        if cached["valid"] != end["valid"] or (cached["valid"] and
                not np.isclose(cached["recovered_tph"], end["recovered_tph"], rtol=1e-12, atol=1e-12)):
            raise RuntimeError("independent endpoint verification failed")
        starts.append({"end": _summary(p, end), "evaluations": int(result.nfev),
                       "converged": bool(result.success), "message": str(result.message)})
    feasible = [s for s in starts if s["end"]["feasible"]]
    best = max(feasible, key=lambda s: p.objective(s["end"], weight))["end"] if feasible else None
    return {"schema": "oreflow.cobyqa/v1", **identity, "status": "feasible" if best else "infeasible",
            "base": _summary(p, p.evaluate_point(base)), "best": best, "starts": starts,
            "evaluations": len(p.cache), "seconds": time.perf_counter() - started,
            "weight": weight, "constraints": {"grade": case.plant.grade_spec.minimum,
            "power_kw": case.plant.mill.installed_power_kw, "water_m3_t": p.water_limit or None}}

def retained(p, base, weight, tolerance, identity, started):
    """Experimental coarse-to-fine allocation retaining exact feasible probes."""
    ids = p.constraint_ids()

    def constraints(x):
        e = p.evaluate(x)
        return [-1e6] * len(ids) if not e["valid"] else [e["relative"][k] for k in ids]

    def objective(x):
        e = p.evaluate(x)
        return 1e6 if not e["valid"] else -p.objective(e, weight)

    def run(start, radius, final, stage):
        result = minimize(objective, np.clip(start, 0, 1), method="COBYQA", bounds=Bounds(0, 1),
                          constraints=[NonlinearConstraint(constraints, -tolerance, np.inf)],
                          options={"maxfev": int(constant("optimization.max_evaluations")), "initial_tr_radius": radius,
                                   "final_tr_radius": final, "feasibility_tol": tolerance})
        end = p.evaluate_point(p.from_unit(result.x))
        summary = _summary(p, end)
        violation = sum(max(0.0, -v - tolerance) ** 2 for v in end["relative"].values())
        rank = (not summary["feasible"], violation if not summary["feasible"] else -p.objective(end, weight))
        record = {"end": summary, "evaluations": int(result.nfev), "converged": bool(result.success),
                  "message": stage + ": " + str(result.message)}
        return rank, tuple(result.x), record

    coarse = [run(start, 0.1, 0.01, "coarse") for start in _starts(p)]
    fine = [run(row[1], 0.02, 1e-5, "fine") for row in sorted(coarse, key=lambda r: r[0])[:2]]
    from pipeline.methods.optimization import _feasible
    candidates = [(p.objective(e, weight), x) for x, e in p.cache.items() if _feasible(e, tolerance)]
    best = None
    if candidates:
        _, x = max(candidates, key=lambda row: row[0])
        exact = p.evaluate_point(p.from_unit(x))
        if _feasible(exact, tolerance):
            best = _summary(p, exact)
    return {"schema": "oreflow.cobyqa/v1", **identity, "strategy": "retained",
            "status": "feasible" if best else "infeasible", "base": _summary(p, p.evaluate_point(base)),
            "best": best, "starts": [row[2] for row in coarse + fine], "evaluations": len(p.cache),
            "seconds": time.perf_counter() - started, "weight": weight,
            "constraints": {"grade": p.spec.minimum, "power_kw": p.case.plant.mill.installed_power_kw,
                            "water_m3_t": p.water_limit or None}}
