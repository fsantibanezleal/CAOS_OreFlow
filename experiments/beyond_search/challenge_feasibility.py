"""Post hoc feasibility challenge for workloads with no feasible solver endpoint.

This independent search is diagnostic. Failure to find a point does not prove
infeasibility. It does not change the original matched-budget comparison.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution
from scipy.stats import qmc

import adversarial_comparison as study


def inventory(path):
    rows = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()]
    if len(rows) != len(list(study.workloads())) or any(r["identity"] != study.identity() for r in rows):
        raise ValueError("complete matching comparison required")
    return sorted(r["id"] for r in rows if not any(a["endpoint"] for a in r["arms"].values()))


def run(key):
    _, case, base = next(w for w in study.workloads() if w[0] == key)
    contract = study.study.contract_for(case, base) if key.startswith("geomet/") else study.study.build_contract()
    problem = study.CappedProblem(case, base, contract)
    dimension = len(problem.names)
    seed = int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "little")

    def violation(x):
        e = problem.evaluate(x)
        if not e["valid"]:
            return 1e6
        return sum(max(0.0, -v - study.TOL) ** 2 for v in e["relative"].values())

    for x in qmc.Sobol(dimension, scramble=True, seed=seed).random_base2(7):
        violation(x)
    try:
        for offset in (0, 1):
            differential_evolution(violation, [(0, 1)]*dimension, seed=(seed+offset) % (2**32),
                                   popsize=16, maxiter=8, polish=False, tol=0, atol=0)
    except study.BudgetReached:
        pass
    values = []
    for x, e in problem.cache.items():
        if e["valid"]:
            v = sum(max(0.0, -s - study.TOL) ** 2 for s in e["relative"].values())
            values.append((v, x, e))
    best = min(values, key=lambda t: t[0], default=None)
    if best is None:
        return {"id": key, "calls": len(problem.cache), "feasible": False, "best_violation": None}
    v, x, e = best
    exact = problem.evaluate_point(problem.from_unit(x))
    return {"id": key, "calls": len(problem.cache), "feasible": study._feasible(exact, study.TOL),
            "best_violation": v, "relative_slacks": exact["relative"],
            "decisions": {n: getattr(exact["point"], n) for n in problem.names}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("comparison", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(study.study.ROOT) or args.workers < 1:
        raise SystemExit("use an external output path and positive worker count")
    keys = inventory(args.comparison)
    digest = hashlib.sha256(args.comparison.read_bytes()).hexdigest()
    identity = {"comparison_sha256": digest, "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    rows = [json.loads(s) for s in args.out.read_text(encoding="utf-8").splitlines()] if args.out.exists() else []
    if len({r["id"] for r in rows}) != len(rows) or any(r["id"] not in keys or r["identity"] != identity for r in rows):
        raise SystemExit("checkpoint mismatch")
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(run, k) for k in keys if k not in {r["id"] for r in rows}]
        for job in as_completed(jobs):
            row = job.result()
            row["identity"] = identity
            with args.out.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(row, allow_nan=False) + "\n")
            print(row["id"], flush=True)


if __name__ == "__main__":
    main()
