"""Recheck the eight failed endpoints after the incumbent-retention fix.

This is a regression on exposed data and supplies no independent validation.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data-pipeline"))
from benchmark_adaptive_poll import workloads
from retained_cobyqa import solve
from pipeline.io.contract import build_contract


def main():
    rows = [json.loads(s) for s in (ROOT / "experiments/beyond_search/results/coarse-cobyqa-20261216.jsonl")
            .read_text(encoding="utf-8").splitlines()]
    failed = {}
    for row in rows:
        a, f = row["arms"]["adaptive"]["objective"], row["arms"]["full"]["objective"]
        if f is not None and (a is None or a < f - 1e-4 * abs(f)):
            failed[row["id"]] = f
    for key, case, base in workloads():
        if key not in failed:
            continue
        contract = build_contract()
        if key.startswith("geomet/"):
            for name in ("head_grade", "work_index_kwh_t"):
                spec = contract["cases"][case.id]["inputs"][name]
                v = getattr(base, name)
                spec["min"], spec["max"] = min(spec["min"], v), max(spec["max"], v)
        result = solve(case, base, contract)
        ref = failed[key]
        passed = result["objective"] is not None and result["objective"] >= ref - 1e-4 * abs(ref)
        print(json.dumps({"id": key, "full_objective": ref, "passes": passed, **result}), flush=True)


if __name__ == "__main__":
    main()
