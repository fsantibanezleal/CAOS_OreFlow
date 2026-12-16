"""Check complete paired allocation evidence against the frozen protocol."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data-pipeline"))
from benchmark_adaptive_poll import workloads
from benchmark_adaptive_cobyqa import identity


def analyze(rows):
    expected = {key for key, _, _ in workloads()}
    if len(rows) != len(expected) or {r["id"] for r in rows} != expected:
        raise ValueError("complete unique workload inventory required")
    if any(r["identity"] != identity() for r in rows):
        raise ValueError("source or environment differs from checkpoint")
    holes = {r["id"]: r["hole"] for r in json.loads(
        (ROOT / "data/derived/real_samples.json").read_text(encoding="utf-8"))["samples"]}
    output = {}
    rng = np.random.default_rng(20261216)
    for population in ("authored", "geomet"):
        group = {}
        failures = []
        for row in rows:
            if not row["id"].startswith(population + "/"):
                continue
            name = row["id"].split("/", 1)[1]
            key = holes[name] if population == "geomet" else name
            a, f = row["arms"]["adaptive"], row["arms"]["full"]
            if f["objective"] is not None and (a["objective"] is None or
                a["objective"] < f["objective"] - 1e-4 * max(abs(f["objective"]), 1e-12)):
                failures.append(row["id"])
            group.setdefault(key, [0, 0])
            group[key][0] += a["evaluations"]
            group[key][1] += f["evaluations"]
        pairs = np.asarray(list(group.values()), dtype=float)
        totals = pairs.sum(axis=0)
        if not len(pairs) or totals[1] <= 0:
            raise ValueError("empty population")
        draws = rng.integers(0, len(pairs), size=(10000, len(pairs)))
        sums = pairs[draws].sum(axis=1)
        savings = 1 - sums[:, 0] / sums[:, 1]
        interval = np.quantile(savings, [0.025, 0.975]).tolist()
        saving = float(1 - totals[0] / totals[1])
        output[population] = {"groups": len(group), "adaptive_calls": int(totals[0]),
            "full_calls": int(totals[1]), "saving": saving, "ci95": interval,
            "quality_failures": failures, "passes": saving >= 0.10 and interval[0] > 0 and not failures}
    return {"schema": "oreflow.sequential-cobyqa-analysis/v1", "populations": output,
            "accepted": all(v["passes"] for v in output.values()),
            "timing_claim": "none; parallel diagnostic timings only"}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("checkpoint", type=Path)
    args = p.parse_args()
    rows = [json.loads(s) for s in args.checkpoint.read_text(encoding="utf-8").splitlines()]
    print(json.dumps(analyze(rows), indent=2))
