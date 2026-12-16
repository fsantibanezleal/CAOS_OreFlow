"""Summarize the paired study without treating samples from one hole as independent."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def grouped_interval(values):
    groups = defaultdict(list)
    for group, value in values:
        groups[group].append(value)
    if not groups:
        return None
    x = np.asarray([median(v) for v in groups.values()])
    rng = np.random.default_rng(20261216)
    draws = rng.integers(0, len(x), size=(20000, len(x)))
    samples = np.median(x[draws], axis=1)
    return {"groups": len(x), "median": float(np.median(x)),
            "p025": float(np.quantile(samples, 0.025)), "p975": float(np.quantile(samples, 0.975))}


def summarize(rows, holes):
    result = {}
    for population in ("authored", "geomet"):
        selected = [r for r in rows if r["id"].startswith(population + "/")]
        differences, fractions, times = [], [], []
        missed, unavailable = [], []
        for row in selected:
            key = row["id"]
            arms = row["arms"]
            hits = {a: [r["calls_to_target"] for r in runs] for a, runs in arms.items()}
            baseline = [a for a in ("gps", "cobyqa") if all(v is not None for v in hits[a])]
            if not baseline:
                unavailable.append(key)
                continue
            if any(v is None for v in hits["local_poll"]):
                missed.append(key)
                continue
            best = min(baseline, key=lambda a: (median(hits[a]), median(r["seconds"] for r in arms[a])))
            candidate, reference = median(hits["local_poll"]), median(hits[best])
            group = holes[key.split("/", 1)[1]] if population == "geomet" else key
            differences.append((group, candidate - reference))
            fractions.append((group, (candidate - reference) / max(reference, 1)))
            times.append((group, median(r["seconds"] for r in arms["local_poll"]) /
                          max(median(r["seconds"] for r in arms[best]), 1e-12)))
        diff, fraction, wall = map(grouped_interval, (differences, fractions, times))
        passed = bool(selected and not missed and not unavailable and diff and diff["p975"] < 0
                      and fraction["median"] <= -0.10 and wall["median"] <= 1.0)
        result[population] = {"workloads": len(selected), "missed_targets": missed,
                              "no_baseline_target": unavailable, "call_difference": diff,
                              "call_fraction": fraction, "wall_ratio": wall, "passes": passed}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.source.read_text(encoding="utf-8").splitlines()]
    samples = json.loads((ROOT / "data/derived/real_samples.json").read_text(encoding="utf-8"))["samples"]
    holes = {s["id"]: s["hole"] for s in samples}
    sys.path.insert(0, str(ROOT / "data-pipeline"))
    from pipeline.cases.catalog import CASES
    expected = {"geomet/" + s for s in holes} | {"authored/" + c.id for c in CASES}
    keys = [r["id"] for r in rows]
    if len(set(keys)) != len(keys) or not set(keys) <= expected or not rows:
        raise SystemExit("duplicate, unknown or empty workload records")
    if not args.allow_partial and set(keys) != expected:
        raise SystemExit("incomplete cohort")
    if any((r["identity"], r["repeats"]) != (rows[0]["identity"], rows[0]["repeats"]) for r in rows):
        raise SystemExit("mixed experiment identities")
    summary = {"schema": "oreflow.local-poll-study/v1", "complete": set(keys) == expected,
               "identity": rows[0]["identity"], "repeats": rows[0]["repeats"],
               "populations": summarize(rows, holes), "rows": rows}
    args.out.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary["populations"], indent=2))


if __name__ == "__main__":
    main()
