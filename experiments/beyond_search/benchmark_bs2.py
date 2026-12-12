#!/usr/bin/env python3
"""Paired exact-engine pilot for confidence-gated poll ordering.

Run from the repository root with an external output path, for example:
python experiments/beyond_search/benchmark_bs2.py --out D:/_Temp/oreflow-bs2-pilot.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data-pipeline"))

from pipeline.cases.catalog import CASES  # noqa: E402
from pipeline.io.contract import build_contract  # noqa: E402
from pipeline.methods.optimization import optimize  # noqa: E402
from pipeline.methods.screen import Screen  # noqa: E402


def grouped_interval(rows: list[dict], field: str, seed: int = 20261212) -> dict:
    """Case-cluster bootstrap of the paired median difference; variants never leak across groups."""
    groups: dict[str, list[float]] = {}
    for row in rows:
        if row[field] is not None:
            groups.setdefault(row["case_id"], []).append(float(row[field]))
    case_values = np.asarray([np.median(values) for values in groups.values()], dtype=float)
    if not len(case_values):
        return {"cases": 0, "median": None, "p025": None, "p975": None}
    rng = np.random.default_rng(seed)
    samples = rng.integers(0, len(case_values), size=(20000, len(case_values)))
    boots = np.median(case_values[samples], axis=1)
    return {"cases": int(len(case_values)), "median": float(np.median(case_values)),
            "p025": float(np.quantile(boots, 0.025)), "p975": float(np.quantile(boots, 0.975))}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--case", action="append", default=[])
    args = parser.parse_args()
    output = args.out.resolve()
    if output.exists():
        raise SystemExit(f"refusing to overwrite existing experiment output: {output}")
    contract = build_contract()
    models = Path(__import__("os").environ.get("OF_MODELS", ROOT / "models")).resolve()
    screen = Screen(models)
    selected = [case for case in CASES if not args.case or case.id in set(args.case)]
    if args.case and {case.id for case in selected} != set(args.case):
        raise SystemExit("one or more requested case IDs are unknown")
    rows: list[dict] = []
    for case in selected:
        record_path = ROOT / "data" / "derived" / "cases" / f"{case.id}.json"
        artifact = json.loads(record_path.read_text(encoding="utf-8"))
        variants = {item["id"]: item for item in artifact["variants"]}
        for variant in case.variants:
            stored = variants[variant["id"]]
            base = case.nominal.with_values(**stored["point"])
            old = stored["methods"]["optimization"]
            baseline = old.get("without_screen", {})
            # Run both arms in this process with the same engine, starts, bounds,
            # constraints, objective, and tolerances. Stored artifacts are only
            # retained as a cross-check and for the historical BS-1 result.
            gps_started = time.perf_counter()
            gps = optimize(case, base, contract, path=False)
            gps_elapsed = time.perf_counter() - gps_started
            started = time.perf_counter()
            result = optimize(case, base, contract, path=False, screen=screen, candidate_method="bs2-ranked-poll")
            elapsed = time.perf_counter() - started
            candidate_recovery = result.get("optimum", {}).get("recovered_tph")
            gps_recovery = gps.get("optimum", {}).get("recovered_tph")
            difference = (result["evaluations"] - gps["evaluations"]) / max(1, gps["evaluations"])
            relative_loss = None
            if candidate_recovery is not None and gps_recovery is not None:
                relative_loss = (gps_recovery - candidate_recovery) / max(abs(gps_recovery), 1e-12)
            rows.append({
                "case_id": case.id,
                "variant_id": variant["id"],
                "candidate_method": result["method"],
                "screen_applicable": result.get("poll_order_disabled") is None,
                "poll_order": [run.get("poll_order") for run in result.get("starts", [])],
                "candidate_status": result["status"],
                "candidate_evaluations": result["evaluations"],
                "gps_evaluations": gps["evaluations"],
                "bs1_evaluations": old["evaluations"] if old.get("screened") else None,
                "evaluation_difference_fraction_vs_gps": difference,
                "gps_status": gps["status"],
                "candidate_recovered_tph": candidate_recovery,
                "gps_recovered_tph": gps_recovery,
                "relative_recovery_loss_vs_gps": relative_loss,
                "candidate_wall_seconds": elapsed,
                "gps_wall_seconds": gps_elapsed,
                "historical_gps_evaluations": baseline.get("evaluations", old["evaluations"]),
                "historical_gps_recovered_tph": baseline.get("recovered_tph"),
                "poll_order_disabled": result.get("poll_order_disabled"),
            })
        print(f"completed {case.id}: {len(rows)}/{len(selected) * len(case.variants)} variants", flush=True)
    summary = {
        "schema": "oreflow.bs2-poll-pilot/v1",
        "claim_status": "pilot; no acceptance decision",
        "seed": 20261212,
        "case_ids": [case.id for case in selected],
        "variant_count": len(rows),
        "screen_applicable": sum(row["screen_applicable"] for row in rows),
        "paired_evaluation_difference_fraction_by_case": grouped_interval(rows, "evaluation_difference_fraction_vs_gps"),
        "paired_relative_recovery_loss_by_case": grouped_interval(rows, "relative_recovery_loss_vs_gps"),
        "rows": rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in summary.items() if key != "rows"}, indent=2))
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
