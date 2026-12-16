"""Independently re-evaluate retained endpoints and summarize variant pairs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from benchmark_retained_variants import ROOT, identity, workloads
from pipeline.io.contract import build_contract
from pipeline.methods.optimization import Problem, _feasible
from pipeline.engine.constants import constant


def analyze(rows):
    cases = {key: (case, base) for key, case, base in workloads()}
    if len(rows) != len(cases) or {r["id"] for r in rows} != set(cases):
        raise ValueError("complete unique variant inventory required")
    if any(r["identity"] != identity() for r in rows):
        raise ValueError("source or environment mismatch")
    tol = float(constant("optimization.feasibility_tolerance"))
    failures, invalid, groups = [], [], {}
    for row in sorted(rows, key=lambda r: r["id"]):
        a, f = row["arms"]["adaptive"], row["arms"]["full"]
        key = row["id"]
        case, base = cases[key]
        endpoint = a.get("endpoint")
        if endpoint:
            p = Problem(case, base, build_contract())
            e = p.evaluate_point(base.with_values(**endpoint["decisions"]))
            actual = p.objective(e, 1.0) if e["valid"] else None
            if not _feasible(e, tol) or actual is None or abs(actual - a["objective"]) > 1e-10:
                invalid.append(key)
            if set(e["relative"]) != set(endpoint["relative_slacks"]) or any(
                abs(v - endpoint["relative_slacks"].get(k, float("inf"))) > 1e-10
                for k, v in e["relative"].items()
            ):
                invalid.append(key)
        elif a["objective"] is not None:
            invalid.append(key)
        if f["objective"] is not None and (a["objective"] is None or
            a["objective"] < f["objective"] - 1e-4 * max(abs(f["objective"]), 1e-12)):
            failures.append(key)
        group = key.split("/")[1]
        groups.setdefault(group, [0, 0])
        groups[group][0] += a["evaluations"]
        groups[group][1] += f["evaluations"]
    pairs = np.asarray(list(groups.values()), dtype=float)
    sums = pairs.sum(axis=0)
    rng = np.random.default_rng(20261216)
    samples = rng.integers(0, len(pairs), size=(10000, len(pairs)))
    boot = pairs[samples].sum(axis=1)
    ci = np.quantile(1 - boot[:, 0] / boot[:, 1], [0.025, 0.975]).tolist()
    saving = float(1 - sums[0] / sums[1])
    return {"schema": "oreflow.retained-variants-analysis/v1", "workloads": len(rows),
            "groups": len(groups), "adaptive_calls": int(sums[0]), "full_calls": int(sums[1]),
            "saving": saving, "ci95": ci, "quality_failures": failures,
            "invalid_endpoints": sorted(set(invalid)),
            "passes_exploratory_gate": saving >= 0.1 and ci[0] > 0 and not failures and not invalid,
            "independence": "same authored ore families; variant transfer only"}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("checkpoint", type=Path)
    args = p.parse_args()
    rows = [json.loads(s) for s in args.checkpoint.read_text(encoding="utf-8").splitlines()]
    print(json.dumps(analyze(rows), indent=2))
