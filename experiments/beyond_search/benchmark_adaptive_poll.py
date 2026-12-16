"""Compare local poll ordering with GPS and COBYQA on authored and GeoMet inputs.

Run serially with one BLAS thread. Each completed workload is checkpointed.
The plant and mineral allocation for GeoMet are assumptions documented in
real_samples.py; measured laboratory recovery is never used as an objective.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data-pipeline"))

import numpy as np  # noqa: E402
import scipy  # noqa: E402
from scipy.optimize import Bounds, NonlinearConstraint, minimize  # noqa: E402

from pipeline.cases.catalog import CASES, CASE_BY_ID  # noqa: E402
from pipeline.cases import real_samples as rs  # noqa: E402
from pipeline.engine.constants import constant  # noqa: E402
from pipeline.io.contract import build_contract  # noqa: E402
from pipeline.methods.optimization import Problem, _feasible, _starts  # noqa: E402
from pipeline.methods.pattern_search import pattern_search  # noqa: E402
from adaptive_poll import local_poll_order  # noqa: E402

ARMS = ("gps", "local_poll", "cobyqa")
TOL = float(constant("optimization.feasibility_tolerance"))
QUALITY = 1e-4


def workloads():
    for case in CASES:
        yield f"authored/{case.id}", case, case.nominal
    data = json.loads((ROOT / "data/derived/real_samples.json").read_text(encoding="utf-8"))
    case = CASE_BY_ID[rs.CASE_ID]
    for row in data["samples"]:
        head, wi = row["assays_pct"]["Cu"], row["work_index"]["value"]
        ore = rs.sample_ore(row["allocation"], head, wi)
        yield f"geomet/{row['id']}", replace(case, ore=ore), rs.sample_point(head, wi)


def run_arm(arm, case, base, contract):
    started = time.perf_counter()
    if base != case.nominal:
        # Match the browser's fixedContractInputs behavior. These two sample
        # attributes are never search decisions and remain fixed in every trial.
        contract = dict(contract)
        contract["cases"] = dict(contract["cases"])
        entry = dict(contract["cases"][case.id])
        entry["inputs"] = dict(entry["inputs"])
        for name in ("head_grade", "work_index_kwh_t"):
            value = getattr(base, name)
            spec = dict(entry["inputs"][name])
            spec["min"], spec["max"] = min(spec["min"], value), max(spec["max"], value)
            entry["inputs"][name] = spec
        contract["cases"][case.id] = entry
    p = Problem(case, base, contract)
    counts = {"ranked": 0, "fallback": 0}
    stops = []
    endpoints = []
    if not p.base_refused:
        starts = _starts(p)
        budget = int(constant("optimization.max_evaluations"))
        for start in starts:
            if arm == "cobyqa":
                ids = p.constraint_ids()

                def constraints(x):
                    e = p.evaluate(x)
                    return [-1e6] * len(ids) if not e["valid"] else [e["relative"][k] for k in ids]

                def objective(x):
                    e = p.evaluate(x)
                    return 1e6 if not e["valid"] else -p.objective(e, 1.0)

                result = minimize(objective, start, method="COBYQA", bounds=Bounds(0, 1),
                                  constraints=[NonlinearConstraint(constraints, -TOL, np.inf)],
                                  options={"maxfev": budget, "initial_tr_radius": 0.1,
                                           "final_tr_radius": 1e-5, "feasibility_tol": TOL})
                end = p.evaluate(result.x)
                if _feasible(end, TOL):
                    endpoints.append(end["recovered_tph"])
                stops.append(str(result.message))
            else:
                result = pattern_search(p.scored(1.0, TOL), tuple(np.clip(start, 0, 1)),
                                        mesh_initial=float(constant("optimization.mesh_initial")),
                                        mesh_minimum=float(constant("optimization.mesh_minimum")),
                                        max_evaluations=budget,
                                        decrease=float(constant("optimization.decrease_tolerance")),
                                        poll_order=local_poll_order(p, 1.0, counts) if arm == "local_poll" else None)
                stops.append(result.stop)
                if result.feasible is not None:
                    end = p.evaluate(result.feasible)
                    if _feasible(end, TOL):
                        endpoints.append(end["recovered_tph"])
    feasible = [(i + 1, e["recovered_tph"]) for i, e in enumerate(p.cache.values()) if _feasible(e, TOL)]
    return {"seconds": time.perf_counter() - started, "evaluations": len(p.cache),
            "base_refused": p.base_refused, "stops": stops, "ordering": counts,
            "best_recovered_tph": max(endpoints, default=None), "feasible_trace": feasible}


def identity():
    files = [Path(__file__), Path(__file__).with_name("adaptive_poll.py"),
             ROOT / "data/derived/real_samples.json", ROOT / "data/derived/contract/operating_contract.json"]
    files += sorted((ROOT / "data-pipeline/pipeline").rglob("*.py"))
    files += sorted((ROOT / "data-pipeline/pipeline/engine/data").glob("*.json"))
    digest = hashlib.sha256()
    for path in files:
        digest.update(str(path.relative_to(ROOT)).encode())
        digest.update(path.read_bytes())
    return {"source_sha256": digest.hexdigest(), "python": platform.python_version(),
            "numpy": np.__version__, "scipy": scipy.__version__, "platform": platform.platform(),
            "threads": {k: os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True, help="external JSONL checkpoint")
    parser.add_argument("--limit", type=int, default=0, help="pilot only, first N workloads")
    parser.add_argument("--only", default="", help="one workload ID for a pilot")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(ROOT):
        raise SystemExit("write checkpoints outside the checkout")
    if args.repeats < 1:
        raise SystemExit("repeats must be positive")
    ident = identity()
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    if any(row["identity"] != ident or row["repeats"] != args.repeats for row in rows):
        raise SystemExit("checkpoint identity differs; choose a new output path")
    done = {r["id"] for r in rows}
    contract = build_contract()
    selected = [(key, case, base) for key, case, base in workloads() if not args.only or key == args.only]
    if args.only and not selected:
        raise SystemExit("unknown workload")
    if args.limit:
        selected = selected[:args.limit]
    out.parent.mkdir(parents=True, exist_ok=True)
    for key, case, base in selected:
        if key in done:
            continue
        runs = {arm: [] for arm in ARMS}
        for repeat in range(args.repeats):
            order = list(ARMS)
            random.Random(f"20261216/{key}/{repeat}").shuffle(order)
            for arm in order:
                runs[arm].append(run_arm(arm, case, base, contract))
        best = max((r["best_recovered_tph"] for rs_ in runs.values() for r in rs_
                    if r["best_recovered_tph"] is not None), default=None)
        for rs_ in runs.values():
            for run in rs_:
                trace = run.pop("feasible_trace")
                run["calls_to_target"] = next((i for i, v in trace if best is not None and v >= best - QUALITY * abs(best)), None)
        row = {"id": key, "identity": ident, "repeats": args.repeats, "best_reference_tph": best, "arms": runs}
        with out.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(row, allow_nan=False) + "\n")
            stream.flush()
        print(key, {arm: [(r["evaluations"], r["calls_to_target"]) for r in rs_] for arm, rs_ in runs.items()}, flush=True)


if __name__ == "__main__":
    main()
