"""Audit exact endpoints and compare against the quality-qualified baseline oracle."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

import adversarial_comparison as study
from adversarial_evidence_identity import accepted_identities
from pipeline.methods.optimization import Problem, _feasible


def analyze(rows):
    cases = {key: (case, base) for key, case, base in study.workloads()}
    if len(rows) != len(cases) or {r["id"] for r in rows} != set(cases):
        raise ValueError("complete unique workload inventory required")
    groups = defaultdict(list)
    details = []
    for row in sorted(rows, key=lambda r: r["id"]):
        if row["identity"] not in accepted_identities():
            raise ValueError("source or environment mismatch")
        key = row["id"]
        case, base = cases[key]
        contract = study.study.contract_for(case, base) if key.startswith("geomet/") else study.study.build_contract()
        problem = Problem(case, base, contract)
        arms = row["arms"]
        expected = {"retained", "gps", "cobyqa", "cobyla", *(f"omads/{s}" for s in study.SEEDS)}
        if set(arms) != expected:
            raise ValueError("incomplete arm inventory")
        for name, arm in arms.items():
            if not 0 <= arm["calls"] <= study.CAP:
                raise ValueError("budget violation")
            ep = arm["endpoint"]
            if ep is None:
                continue
            e = problem.evaluate_point(base.with_values(**ep["decisions"]))
            if not _feasible(e, study.TOL) or abs(problem.objective(e, 1.0) - ep["objective"]) > 1e-10:
                raise ValueError(f"invalid exact endpoint {key}/{name}")
            if set(e["relative"]) != set(ep["relative_slacks"]) or any(
                    abs(v - ep["relative_slacks"].get(k, float("inf"))) > 1e-10 for k, v in e["relative"].items()):
                raise ValueError(f"invalid slack audit {key}/{name}")
        baselines = [(name, arm) for name, arm in arms.items() if name != "retained" and arm["endpoint"]]
        candidate = arms["retained"]
        if not baselines:
            details.append({"id": key, "quality_failure": False, "reason": "no feasible baseline",
                            "candidate_status": candidate["status"]})
            continue
        best = max(a["endpoint"]["objective"] for _, a in baselines)
        threshold = best - study.QUALITY * max(abs(best), 1e-12)
        eligible = [(name, arm) for name, arm in baselines if arm["endpoint"]["objective"] >= threshold]
        name, cheapest = min(eligible, key=lambda item: (item[1]["calls"], item[0]))
        quality_failure = (candidate["endpoint"] is None or candidate["endpoint"]["objective"] < threshold
                           or candidate["status"] == "capped")
        item = {"id": key, "quality_failure": quality_failure, "candidate_calls": candidate["calls"],
                "baseline_calls": cheapest["calls"], "baseline": name, "best_objective": best,
                "candidate_objective": candidate["endpoint"]["objective"] if candidate["endpoint"] else None}
        details.append(item)
        group = "geomet" if key.startswith("geomet/") else "authored/" + key.split("/")[1]
        groups[group].append(item)
    def totals(items):
        c = sum(x["candidate_calls"] for x in items)
        b = sum(x["baseline_calls"] for x in items)
        return {"workloads": len(items), "candidate_calls": c, "oracle_calls": b,
                "saving": 1-c/b if b else None, "quality_failures": [x["id"] for x in items if x["quality_failure"]]}
    authored = [v for k, v in groups.items() if k.startswith("authored/")]
    rng = np.random.default_rng(20261228)
    pairs = np.asarray([[sum(x["candidate_calls"] for x in g), sum(x["baseline_calls"] for x in g)] for g in authored])
    draws = pairs[rng.integers(0, len(pairs), (10000, len(pairs)))].sum(axis=1)
    ci = np.quantile(1-draws[:, 0]/draws[:, 1], [0.025, 0.975]).tolist()
    arm_stats = {}
    for name in sorted(rows[0]["arms"]):
        runs = [r["arms"][name] for r in rows]
        arm_stats[name] = {
            "calls": sum(a["calls"] for a in runs),
            "summed_worker_seconds": sum(a["seconds"] for a in runs),
            "median_seconds": float(np.median([a["seconds"] for a in runs])),
            "p95_seconds": float(np.quantile([a["seconds"] for a in runs], 0.95)),
            "no_feasible_endpoint": sum(a["endpoint"] is None for a in runs),
            "capped": sum(a["status"] == "capped" for a in runs),
        }
    all_totals = totals([x for g in groups.values() for x in g])
    unresolved = [x["id"] for x in details if x.get("reason") == "no feasible baseline"]
    passed = (not unresolved and not any(x["quality_failure"] for x in details) and
              all_totals["saving"] is not None and all_totals["saving"] >= 0.10)
    return {"schema": "oreflow.adversarial-comparison/v1", "authored": totals([x for g in authored for x in g]),
            "geomet": totals(groups["geomet"]), "authored_case_cluster_ci95": ci,
            "all": all_totals, "exploratory_gate_passed": passed, "arm_statistics": arm_stats,
            "inventory": len(rows), "no_feasible_baseline": unresolved,
            "all_quality_failures": [x["id"] for x in details if x["quality_failure"]],
            "baseline_policy": "cheapest quality-qualified arm or OMADS seed per workload, against best feasible baseline objective",
            "details": details}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rows = [json.loads(s) for s in args.checkpoint.read_text(encoding="utf-8").splitlines()]
    result = analyze(rows)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "details"}, indent=2))
