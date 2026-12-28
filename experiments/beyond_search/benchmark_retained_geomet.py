"""Paired retained COBYQA study on the exposed GeoMet sample inventory.

The process model and mineral allocation are assumed. This is a solver study,
not validation against measured recovery. Outputs must live outside the checkout.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import random
import time

import numpy as np
import benchmark_retained_variants as reference
from pipeline.cases import real_samples as rs
from pipeline.cases.catalog import CASE_BY_ID
from pipeline.engine.constants import constant
from pipeline.io.contract import build_contract
from pipeline.methods.optimization import Problem, _feasible

ROOT = reference.ROOT
QUALITY = 1e-4


def workloads():
    data = json.loads((ROOT / "data/derived/real_samples.json").read_text(encoding="utf-8"))
    case = CASE_BY_ID[rs.CASE_ID]
    for row in data["samples"]:
        head, wi = row["assays_pct"]["Cu"], row["work_index"]["value"]
        yield row["id"], replace(case, ore=rs.sample_ore(row["allocation"], head, wi)), rs.sample_point(head, wi)


def contract_for(case, base):
    contract = build_contract()
    # Observed samples may lie outside the authored case envelope. Both arms
    # receive the same explicitly expanded input bounds, as in the GeoMet study.
    for name in ("head_grade", "work_index_kwh_t"):
        spec = contract["cases"][case.id]["inputs"][name]
        value = getattr(base, name)
        spec["min"], spec["max"] = min(spec["min"], value), max(spec["max"], value)
    return contract


def identity():
    result = reference.identity()
    result["study_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return result


def run(key):
    _, case, base = next(w for w in workloads() if w[0] == key)
    contract = contract_for(case, base)
    order = ["full", "retained"]
    random.Random("20261216/geomet/" + key).shuffle(order)
    arms = {}
    for arm in order:
        start = time.perf_counter()
        result = reference.full(case, base, contract, False) if arm == "full" else reference.coarse(case, base, contract)
        result["seconds"] = time.perf_counter() - start
        arms[arm] = result
    return {"id": key, "arms": arms, "identity": identity()}


def analyze(rows):
    cases = {key: (case, base) for key, case, base in workloads()}
    if len(rows) != len(cases) or {r["id"] for r in rows} != set(cases):
        raise ValueError("complete unique sample inventory required")
    failures, invalid = [], []
    tol = float(constant("optimization.feasibility_tolerance"))
    for row in rows:
        if row["identity"] != identity():
            raise ValueError("source or environment mismatch")
        key = row["id"]
        case, base = cases[key]
        a, f = row["arms"]["retained"], row["arms"]["full"]
        endpoint = a.get("endpoint")
        if endpoint:
            problem = Problem(case, base, contract_for(case, base))
            evaluation = problem.evaluate_point(base.with_values(**endpoint["decisions"]))
            if (not _feasible(evaluation, tol) or
                    abs(problem.objective(evaluation, 1.0) - a["objective"]) > 1e-10 or
                    set(evaluation["relative"]) != set(endpoint["relative_slacks"]) or
                    any(abs(v - endpoint["relative_slacks"].get(k, float("inf"))) > 1e-10
                        for k, v in evaluation["relative"].items())):
                invalid.append(key)
        elif a["objective"] is not None:
            invalid.append(key)
        if f["objective"] is not None and (a["objective"] is None or
                a["objective"] < f["objective"] - QUALITY * max(abs(f["objective"]), 1e-12)):
            failures.append(key)
    calls = {arm: sum(r["arms"][arm]["evaluations"] for r in rows) for arm in ("full", "retained")}
    seconds = {arm: sum(r["arms"][arm]["seconds"] for r in rows) for arm in calls}
    saving = 1 - calls["retained"] / calls["full"]
    return {"schema": "oreflow.retained-geomet-analysis/v1", "samples": len(rows),
            "calls": calls, "summed_worker_seconds": seconds, "call_saving": saving,
            "quality_failures": sorted(failures), "invalid_endpoints": sorted(invalid),
            "passes_exploratory_gate": saving >= 0.1 and not failures and not invalid,
            "independence": "exposed GeoMet inputs in one assumed plant; no measured recovery objective"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--analyze", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(ROOT) or args.workers < 1:
        raise SystemExit("use external output and positive workers")
    rows = [json.loads(s) for s in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    keys = {key for key, _, _ in workloads()}
    if (len({r["id"] for r in rows}) != len(rows) or
            any(r["id"] not in keys or r["identity"] != identity() for r in rows)):
        raise SystemExit("checkpoint identity or inventory mismatch")
    if args.analyze:
        print(json.dumps(analyze(rows), indent=2))
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["id"] for r in rows}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run, key) for key in sorted(keys - done)]
        for future in as_completed(futures):
            row = future.result()
            with out.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(row, allow_nan=False) + "\n")
                stream.flush()
            print(row["id"], flush=True)


if __name__ == "__main__":
    main()
