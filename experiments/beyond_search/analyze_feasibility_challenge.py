"""Recheck the post hoc feasibility challenge against the exact engine."""
import argparse
import hashlib
import json
from pathlib import Path

import adversarial_comparison as study
from adversarial_evidence_identity import accepted_identities
from pipeline.methods.optimization import Problem


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("comparison", type=Path)
    parser.add_argument("challenge", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    read = lambda p: [json.loads(s) for s in p.read_text(encoding="utf-8").splitlines()]
    comparison, rows = read(args.comparison), read(args.challenge)
    if any(r["identity"] not in accepted_identities() for r in comparison):
        raise ValueError("comparison source identity mismatch")
    expected = {r["id"] for r in comparison if not any(a["endpoint"] for a in r["arms"].values())}
    identity = {"comparison_sha256": hashlib.sha256(args.comparison.read_bytes()).hexdigest(),
                "script_sha256": hashlib.sha256(Path(__file__).with_name("challenge_feasibility.py").read_bytes()).hexdigest()}
    if len(rows) != len(expected) or {r["id"] for r in rows} != expected:
        raise ValueError("incomplete challenge inventory")
    cases = {key: (case, base) for key, case, base in study.workloads()}
    for row in rows:
        if row["identity"] != identity or row["calls"] > study.CAP:
            raise ValueError("challenge identity or budget mismatch")
        if row["best_violation"] is None:
            continue
        case, base = cases[row["id"]]
        contract = study.study.contract_for(case, base) if row["id"].startswith("geomet/") else study.study.build_contract()
        p = Problem(case, base, contract)
        e = p.evaluate_point(base.with_values(**row["decisions"]))
        violation = sum(max(0.0, -v-study.TOL)**2 for v in e["relative"].values()) if e["valid"] else None
        if (violation is None or abs(violation-row["best_violation"]) > 1e-12 or
                study._feasible(e, study.TOL) != row["feasible"]):
            raise ValueError(f"invalid challenge endpoint {row['id']}")
    result = {"schema": "oreflow.feasibility-challenge/v1", "workloads": len(rows),
              "feasible_found": [r["id"] for r in rows if r["feasible"]],
              "unresolved": [r["id"] for r in rows if not r["feasible"]],
              "minimum_observed_violation": min((r["best_violation"] for r in rows if r["best_violation"] is not None), default=None),
              "calls": sum(r["calls"] for r in rows),
              "interpretation": "No feasible point found is not a proof of infeasibility."}
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "unresolved"}, indent=2))


if __name__ == "__main__":
    main()
