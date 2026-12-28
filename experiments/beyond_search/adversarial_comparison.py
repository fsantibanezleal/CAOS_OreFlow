"""Matched-budget adversarial solver comparison. Run with isolated OMADS 2612.1.

All arms use the same exact engine, starts, constraints and unique-state cap.
The checkpoint records refusals, caps, endpoints and elapsed worker time.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import redirect_stdout
from dataclasses import replace
import hashlib
import importlib.metadata
import io
import json
import logging
from pathlib import Path
import random
import tempfile
import time

import numpy as np
from scipy.optimize import Bounds, NonlinearConstraint, minimize
from OMADS import poll

import benchmark_retained_geomet as study
import retained_cobyqa
from pipeline.cases.catalog import CASES, variant_point
from pipeline.engine.constants import constant
from pipeline.methods.optimization import Problem, _feasible, _search, _starts

CAP = 600
SEEDS = tuple(range(20261212, 20261217))
TOL = float(constant("optimization.feasibility_tolerance"))
QUALITY = 1e-4


class BudgetReached(Exception):
    pass


class CappedProblem(Problem):
    def evaluate(self, x):
        key = tuple(float(v) for v in np.clip(np.asarray(x, dtype=float), 0.0, 1.0))
        if key not in self.cache and len(self.cache) >= CAP:
            raise BudgetReached
        return super().evaluate(x)


def workloads():
    for case in CASES:
        yield f"authored/{case.id}/nominal", case, case.nominal
        variant = next(v for v in case.variants if v["id"] != "nominal")
        yield f"authored/{case.id}/{variant['id']}", case, variant_point(case, variant)
    for key, case, base in study.workloads():
        yield f"geomet/{key}", case, base


def identity():
    return {"source": study.identity(), "script": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "omads": importlib.metadata.version("OMADS"), "scipy": importlib.metadata.version("scipy"),
            "cap": CAP, "seeds": list(SEEDS), "quality": QUALITY}


def endpoint(problem):
    feasible = [(problem.objective(e, 1.0), x) for x, e in problem.cache.items() if _feasible(e, TOL)]
    if not feasible:
        return None
    _, x = max(feasible, key=lambda pair: pair[0])
    e = problem.evaluate_point(problem.from_unit(x))
    if not _feasible(e, TOL):
        raise ValueError("cached incumbent failed exact re-evaluation")
    return {"objective": problem.objective(e, 1.0), "decisions": {n: getattr(e["point"], n) for n in problem.names},
            "relative_slacks": e["relative"]}


def solve(arm, case, base, contract, directory, seed=None):
    started = time.perf_counter()
    p = CappedProblem(case, base, contract)
    capped = False
    try:
        if p.base_refused:
            return {"status": "base_refused", "calls": 0, "endpoint": None, "seconds": time.perf_counter()-started}
        if arm == "retained":
            original = retained_cobyqa.Problem
            retained_cobyqa.Problem = lambda *_: p
            try:
                retained_cobyqa.solve(case, base, contract)
            finally:
                retained_cobyqa.Problem = original
        elif arm == "gps":
            for start in _starts(p):
                _search(p, start, 1.0, TOL)
        elif arm in ("cobyqa", "cobyla"):
            ids = p.constraint_ids()
            def constraints(x):
                e = p.evaluate(x)
                return [-1e6] * len(ids) if not e["valid"] else [e["relative"][k] for k in ids]
            def objective(x):
                e = p.evaluate(x)
                return 1e6 if not e["valid"] else -p.objective(e, 1.0)
            starts = _starts(p)
            for start in starts:
                opts = ({"maxfev": CAP // len(starts), "initial_tr_radius": 0.1, "final_tr_radius": 1e-5,
                         "feasibility_tol": TOL} if arm == "cobyqa" else
                        {"maxiter": CAP // len(starts), "rhobeg": 0.1, "tol": 1e-5, "catol": TOL})
                result = minimize(objective, start, method=arm.upper(), bounds=Bounds(0, 1),
                                  constraints=[NonlinearConstraint(constraints, -TOL, np.inf)], options=opts)
                p.evaluate(result.x)
        elif arm == "omads":
            ids = p.constraint_ids()
            def blackbox(x):
                e = p.evaluate(x)
                return ([1e6, [1.0] * len(ids)] if not e["valid"] else
                        [-p.objective(e, 1.0), [-e["relative"][k] - TOL for k in ids]])
            starts = _starts(p)
            for i, start in enumerate(starts):
                folder = directory / str(seed) / str(i)
                folder.mkdir(parents=True, exist_ok=True)
                data = {"evaluator": {"blackbox": blackbox},
                        "param": {"name": f"oreflow-{case.id}-{seed}-{i}", "baseline": list(start),
                                  "lb": [0.0]*len(start), "ub": [1.0]*len(start), "scaling": [1.0]*len(start),
                                  "constraints_type": ["PB"]*len(ids), "post_dir": str(folder)},
                        "options": {"seed": seed, "budget": CAP // len(starts), "tol": 1e-5,
                                    "rich_direction": True, "opportunistic": True, "store_cache": True,
                                    "check_cache": True}}
                with redirect_stdout(io.StringIO()):
                    output, *_ = poll.main(data)
                p.evaluate(output["xmin"])
        else:
            raise ValueError(arm)
    except BudgetReached:
        capped = True
    best = endpoint(p)
    return {"status": "capped" if capped else "feasible" if best else "no_feasible_endpoint",
            "calls": len(p.cache), "endpoint": best, "seconds": time.perf_counter()-started}


def run(key, temp_root):
    _, case, base = next(w for w in workloads() if w[0] == key)
    contract = study.contract_for(case, base) if key.startswith("geomet/") else study.build_contract()
    order = ["retained", "gps", "cobyqa", "cobyla", *[f"omads/{s}" for s in SEEDS]]
    random.Random(key).shuffle(order)
    arms = {}
    # OMADS 2612.1 leaves logging handlers open on Windows. Close them before
    # removing its private files, and retain any locked temporary files safely.
    with tempfile.TemporaryDirectory(prefix="oreflow-omads-", dir=temp_root, ignore_cleanup_errors=True) as folder:
        try:
            for label in order:
                arm, _, seed = label.partition("/")
                arms[label] = solve(arm, case, base, contract, Path(folder), int(seed) if seed else None)
        finally:
            logging.shutdown()
            for handler in logging.getLogger().handlers[:]:
                logging.getLogger().removeHandler(handler)
    return {"id": key, "arms": arms, "identity": identity()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--temp-root", required=True, type=Path)
    parser.add_argument("--workers", default=1, type=int)
    parser.add_argument("--only", help="single workload for a pilot")
    args = parser.parse_args()
    out, temp = args.out.resolve(), args.temp_root.resolve()
    if out.is_relative_to(study.ROOT) or temp.is_relative_to(study.ROOT) or args.workers < 1:
        raise SystemExit("use external output and temporary paths")
    keys = {key for key, _, _ in workloads()}
    if args.only:
        if args.only not in keys:
            raise SystemExit("unknown workload")
        keys = {args.only}
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    if len({r["id"] for r in rows}) != len(rows) or any(r["id"] not in keys or r["identity"] != identity() for r in rows):
        raise SystemExit("checkpoint identity mismatch")
    temp.mkdir(parents=True, exist_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(run, key, str(temp)) for key in sorted(keys - {r["id"] for r in rows})]
        for job in as_completed(jobs):
            row = job.result()
            with out.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(row, allow_nan=False) + "\n")
            print(row["id"], flush=True)


if __name__ == "__main__":
    main()
