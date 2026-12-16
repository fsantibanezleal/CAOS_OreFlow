#!/usr/bin/env python3
"""Paired exact-engine pilot for confidence-gated poll ordering.

Run from the repository root with an external output path, for example:
python experiments/beyond_search/benchmark_bs2.py --out <external-output-path>
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import scipy

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data-pipeline"))

from pipeline.cases.catalog import CASES  # noqa: E402
from pipeline.engine.constants import constant  # noqa: E402
from pipeline.io.contract import build_contract  # noqa: E402
from pipeline.methods.optimization import Problem, _feasible, _starts, _summary, optimize  # noqa: E402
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


def recovered_tph(record: dict[str, Any]) -> float | None:
    """Return a feasible optimizer endpoint when one exists."""
    optimum = record.get("optimum") or {}
    value = optimum.get("recovered_tph")
    return float(value) if value is not None else None


def cobyqa_arm(case, base, contract, budget: int) -> dict:
    """Run the installed SciPy COBYQA solver on the same exact Problem and GPS starts."""
    from scipy.optimize import Bounds, NonlinearConstraint, minimize

    problem = Problem(case, base, contract)
    tolerance = float(constant("optimization.feasibility_tolerance"))
    ids = problem.constraint_ids()

    def constraints(x):
        evaluation = problem.evaluate(x)
        return [-1.0e6] * len(ids) if not evaluation["valid"] else [evaluation["relative"][key] for key in ids]

    def objective(x):
        evaluation = problem.evaluate(x)
        return 1.0e6 if not evaluation["valid"] else -problem.objective(evaluation, 1.0)

    scipy_constraint = [NonlinearConstraint(constraints, -tolerance, np.inf)]
    starts = _starts(problem)
    calls_per_start = max(4, budget // len(starts))
    outcomes = []
    for start in starts:
        solved = minimize(objective, start, method="COBYQA", bounds=Bounds(0.0, 1.0), constraints=scipy_constraint,
                          options={"maxfev": calls_per_start, "initial_tr_radius": 0.1,
                                   "final_tr_radius": 1.0e-5, "feasibility_tol": tolerance})
        end = problem.evaluate(solved.x)
        outcomes.append({"summary": _summary(problem, end), "feasible": _feasible(end, tolerance),
                         "success": bool(solved.success), "message": str(solved.message),
                         "nfev": int(solved.nfev)})
    feasible = [row["summary"] for row in outcomes if row["feasible"]]
    best = max(feasible, key=lambda item: item["recovered_tph"]) if feasible else None
    return {"version": __import__("scipy").__version__, "budget": budget, "evaluations": len(problem.cache),
            "feasible": best is not None, "recovered_tph": best["recovered_tph"] if best else None,
            "runs": outcomes}


def omads_arm(case, base, contract, budget: int, omads, version: str, post_root: Path) -> dict:
    """Use isolated OMADS single-start MADS runs; never ship this GPL package.

    OMADS 2612.1 accepts a list of baselines in its configuration reference, but
    that path built a mesh with six dimensions for this three-variable problem.
    Its ACTIVE sampler also failed on this installed build. The comparator calls
    OMADS' direct poll API (the ``mads`` wrapper requires a search component),
    with separate starts and equal per-start budget shares.
    """
    tolerance = float(constant("optimization.feasibility_tolerance"))
    replicates = []
    starts = _starts(Problem(case, base, contract))
    budget_per_start = max(4, budget // len(starts))
    for seed in range(5):
        seed_started = time.perf_counter()
        start_runs = []
        for start_index, start in enumerate(starts):
            problem = Problem(case, base, contract)
            ids = problem.constraint_ids()

            def blackbox(x):
                evaluation = problem.evaluate(x)
                if not evaluation["valid"]:
                    return [1.0e6, [1.0] * len(ids)]
                return [-problem.objective(evaluation, 1.0),
                        [-evaluation["relative"][key] - tolerance for key in ids]]

            run_dir = post_root / str(seed) / str(start_index)
            run_dir.mkdir(parents=True, exist_ok=True)
            data = {
                "evaluator": {"blackbox": blackbox},
                "param": {"name": f"oreflow-{case.id}-{seed}-{start_index}", "baseline": list(start),
                          "lb": [0.0] * len(start), "ub": [1.0] * len(start),
                          "scaling": [1.0] * len(start), "constraints_type": ["PB"] * len(ids),
                          "post_dir": str(run_dir)},
                "options": {"seed": 20261212 + seed, "budget": budget_per_start, "tol": 1.0e-5,
                            "rich_direction": True, "opportunistic": True,
                            "store_cache": True, "check_cache": True},
            }
            with contextlib.redirect_stdout(io.StringIO()):
                output, *_ = omads.main(data)
            end = problem.evaluate(output["xmin"])
            start_runs.append({"start_index": start_index, "evaluations": len(problem.cache),
                               "feasible": _feasible(end, tolerance),
                               "recovered_tph": _summary(problem, end)["recovered_tph"],
                               "reported_evaluations": output.get("nbb_evals"),
                               "status": output.get("stop_reason")})
        feasible = [run for run in start_runs if run["feasible"]]
        best = max(feasible, key=lambda run: run["recovered_tph"]) if feasible else None
        replicates.append({"seed": 20261212 + seed,
                           "evaluations": sum(run["evaluations"] for run in start_runs),
                           "feasible": best is not None,
                           "recovered_tph": best["recovered_tph"] if best else None,
                           "starts": start_runs,
                           "wall_seconds": time.perf_counter() - seed_started})
    values = [row["recovered_tph"] for row in replicates if row["recovered_tph"] is not None]
    return {"version": version, "budget_per_seed": budget,
            "evaluations_median": float(np.median([row["evaluations"] for row in replicates])),
            "wall_seconds_median": float(np.median([row["wall_seconds"] for row in replicates])),
            "wall_seconds_total": sum(row["wall_seconds"] for row in replicates),
            "feasibility_rate": sum(row["feasible"] for row in replicates) / len(replicates),
            "recovered_tph_median": float(np.median(values)) if values else None,
            "replicates": replicates}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--variant", action="append", default=[],
                        help="optional variant ID filter for pilots; omit for every committed variant")
    parser.add_argument("--omads-path", type=Path, default=None,
                        help="isolated OMADS installation path (GPL-3.0-or-later; never a product dependency)")
    args = parser.parse_args()
    output = args.out.resolve()
    checkpoint = output.with_name(f"{output.stem}.partial.jsonl")
    if output.exists():
        raise SystemExit(f"refusing to overwrite existing experiment output: {output}")
    rows: list[dict] = []
    if checkpoint.exists():
        for line_number, line in enumerate(checkpoint.read_text(encoding="utf-8").splitlines(), start=1):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise SystemExit(f"invalid checkpoint line {line_number}: {error}") from error
        keys = [(row.get("case_id"), row.get("variant_id")) for row in rows]
        if len(keys) != len(set(keys)) or any(not all(key) for key in keys):
            raise SystemExit("checkpoint contains duplicate or incomplete case/variant keys")
        print(f"resuming from {len(rows)} completed variant checkpoint rows", flush=True)
    completed = {(row["case_id"], row["variant_id"]) for row in rows}
    contract = build_contract()
    contract_digest = json.loads((ROOT / "data/derived/contract/operating_contract.json").read_text(encoding="utf-8"))["digest"]
    source_revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    models = Path(os.environ.get("OF_MODELS", ROOT / "models")).resolve()
    screen = Screen(models)
    omads_path = args.omads_path or (Path(os.environ["OMADS_PATH"]) if os.environ.get("OMADS_PATH") else None)
    if omads_path:
        sys.path.insert(0, str(omads_path.resolve()))
        from OMADS import poll as omads
        omads_version = importlib.metadata.version("OMADS")
    else:
        omads, omads_version = None, None
    selected = [case for case in CASES if not args.case or case.id in set(args.case)]
    if args.case and {case.id for case in selected} != set(args.case):
        raise SystemExit("one or more requested case IDs are unknown")
    known_variants = {variant["id"] for case in selected for variant in case.variants}
    if args.variant and not set(args.variant) <= known_variants:
        raise SystemExit("one or more requested variant IDs are unknown for the selected cases")
    for case in selected:
        record_path = ROOT / "data" / "derived" / "cases" / f"{case.id}.json"
        artifact_bytes = record_path.read_bytes()
        artifact = json.loads(artifact_bytes.decode("utf-8"))
        variants = {item["id"]: item for item in artifact["variants"]}
        selected_variants = [variant for variant in case.variants if not args.variant or variant["id"] in set(args.variant)]
        for variant in selected_variants:
            if (case.id, variant["id"]) in completed:
                continue
            stored = variants[variant["id"]]
            base = case.nominal.with_values(**stored["point"])
            old = stored["methods"]["optimization"]
            baseline = old.get("without_screen", {})
            # Run both arms in this process with the same engine, starts, bounds,
            # constraints, objective, and tolerances. Stored artifacts are only
            # retained as a cross-check and for the historical BS-1 result.
            print(f"{case.id}/{variant['id']}: GPS", flush=True)
            gps_started = time.perf_counter()
            gps = optimize(case, base, contract, path=False)
            gps_elapsed = time.perf_counter() - gps_started
            print(f"{case.id}/{variant['id']}: BS-2 candidate", flush=True)
            started = time.perf_counter()
            # The paired GPS arm above is the unscreened comparator; skip optimize()'s optional internal rerun.
            result = optimize(case, base, contract, path=False, screen=screen,
                              candidate_method="bs2-ranked-poll", measure_unscreened=False)
            elapsed = time.perf_counter() - started
            print(f"{case.id}/{variant['id']}: COBYQA", flush=True)
            cobyqa_started = time.perf_counter()
            cobyqa = cobyqa_arm(case, base, contract, int(gps["evaluations"]))
            cobyqa["wall_seconds"] = time.perf_counter() - cobyqa_started
            omads_record = None
            if omads is not None:
                print(f"{case.id}/{variant['id']}: OMADS 5-seed arm", flush=True)
                omads_started = time.perf_counter()
                omads_record = omads_arm(case, base, contract, int(gps["evaluations"]), omads, omads_version,
                                         output.parent / "omads-post" / case.id / variant["id"])
                omads_record["wall_seconds"] = time.perf_counter() - omads_started
            candidate_recovery = recovered_tph(result)
            gps_recovery = recovered_tph(gps)
            candidate_gps_difference = (result["evaluations"] - gps["evaluations"]) / max(1, gps["evaluations"])
            cobyqa_gps_difference = (cobyqa["evaluations"] - gps["evaluations"]) / max(1, gps["evaluations"])
            candidate_cobyqa_difference = (result["evaluations"] - cobyqa["evaluations"]) / max(1, cobyqa["evaluations"])
            cobyqa_recovery = cobyqa["recovered_tph"]
            cobyqa_loss = ((cobyqa_recovery - candidate_recovery) / max(abs(cobyqa_recovery), 1.0e-12)
                            if candidate_recovery is not None and cobyqa_recovery is not None else None)
            omads_gps_difference = ((omads_record["evaluations_median"] - gps["evaluations"]) / max(1, gps["evaluations"])
                                    if omads_record else None)
            candidate_omads_difference = ((result["evaluations"] - omads_record["evaluations_median"])
                                          / max(1, omads_record["evaluations_median"]) if omads_record else None)
            best_baseline_calls = min(
                gps["evaluations"], cobyqa["evaluations"],
                omads_record["evaluations_median"] if omads_record else float("inf"),
            )
            omads_recovery = omads_record["recovered_tph_median"] if omads_record else None
            omads_loss = ((omads_recovery - candidate_recovery) / max(abs(omads_recovery), 1.0e-12)
                          if candidate_recovery is not None and omads_recovery is not None else None)
            relative_loss = None
            if candidate_recovery is not None and gps_recovery is not None:
                relative_loss = (gps_recovery - candidate_recovery) / max(abs(gps_recovery), 1e-12)
            row = {
                "case_id": case.id,
                "variant_id": variant["id"],
                "case_artifact_sha256": hashlib.sha256(artifact_bytes).hexdigest(),
                "contract_digest": contract_digest,
                "candidate_method": result["method"],
                "screen_applicable": result.get("poll_order_disabled") is None,
                "poll_order": [run.get("poll_order") for run in result.get("starts", [])],
                "candidate_status": result["status"],
                "candidate_evaluations": result["evaluations"],
                "gps_evaluations": gps["evaluations"],
                "bs1_evaluations": old["evaluations"] if old.get("screened") else None,
                "candidate_minus_gps_evaluation_fraction": candidate_gps_difference,
                "gps_status": gps["status"],
                "candidate_recovered_tph": candidate_recovery,
                "gps_recovered_tph": gps_recovery,
                "candidate_recovery_loss_vs_gps": relative_loss,
                "candidate_wall_seconds": elapsed,
                "gps_wall_seconds": gps_elapsed,
                "cobyqa_minus_gps_evaluation_fraction": cobyqa_gps_difference,
                "candidate_minus_cobyqa_evaluation_fraction": candidate_cobyqa_difference,
                "candidate_recovery_loss_vs_cobyqa": cobyqa_loss,
                "omads_median_minus_gps_evaluation_fraction": omads_gps_difference,
                "candidate_minus_omads_median_evaluation_fraction": candidate_omads_difference,
                "candidate_recovery_loss_vs_omads": omads_loss,
                "candidate_minus_lowest_call_baseline_calls": result["evaluations"] - best_baseline_calls,
                "candidate_minus_lowest_call_baseline_fraction": (result["evaluations"] - best_baseline_calls) / max(1, best_baseline_calls),
                "cobyqa": cobyqa,
                "omads": omads_record,
                "historical_gps_evaluations": baseline.get("evaluations", old["evaluations"]),
                "historical_gps_recovered_tph": baseline.get("recovered_tph"),
                "poll_order_disabled": result.get("poll_order_disabled"),
            }
            rows.append(row)
            checkpoint.parent.mkdir(parents=True, exist_ok=True)
            with checkpoint.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(row, sort_keys=True) + "\n")
                stream.flush()
            print(f"completed {case.id}/{variant['id']}: GPS {gps['evaluations']}, candidate {result['evaluations']}, "
                  f"COBYQA {cobyqa['evaluations']}, OMADS {omads_record['evaluations_median'] if omads_record else 'not run'}",
                  flush=True)
        print(f"completed {case.id}: {len(rows)} variants", flush=True)
    summary = {
        "schema": "oreflow.bs2-poll-pilot/v2",
        "claim_status": "pilot; no acceptance decision",
        "seed": 20261212,
        "source_revision": source_revision,
        "python": platform.python_version(),
        "contract_digest": contract_digest,
        "model_sha256": {name: hashlib.sha256((models / name).read_bytes()).hexdigest()
                         for name in ("process_screen.json", "process_gp_cholesky.bin", "process_surrogate.onnx", "process_guard.onnx")},
        "case_ids": [case.id for case in selected],
        "variant_count": len(rows),
        "available_variants_by_case": {
            case.id: sum(row["case_id"] == case.id for row in rows) for case in selected
        },
        "screen_applicable": sum(row["screen_applicable"] for row in rows),
        "comparator_versions": {"scipy": scipy.__version__, "omads": omads_version},
        "paired_candidate_minus_gps_call_fraction_by_case": grouped_interval(rows, "candidate_minus_gps_evaluation_fraction"),
        "paired_candidate_recovery_loss_vs_gps_by_case": grouped_interval(rows, "candidate_recovery_loss_vs_gps"),
        "paired_candidate_minus_cobyqa_call_fraction_by_case": grouped_interval(rows, "candidate_minus_cobyqa_evaluation_fraction"),
        "paired_candidate_recovery_loss_vs_cobyqa_by_case": grouped_interval(rows, "candidate_recovery_loss_vs_cobyqa"),
        "paired_candidate_minus_omads_median_call_fraction_by_case": grouped_interval(rows, "candidate_minus_omads_median_evaluation_fraction"),
        "paired_candidate_recovery_loss_vs_omads_by_case": grouped_interval(rows, "candidate_recovery_loss_vs_omads"),
        "paired_candidate_minus_lowest_call_baseline_fraction_by_case": grouped_interval(rows, "candidate_minus_lowest_call_baseline_fraction"),
        "rows": rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    checkpoint.unlink()
    print(json.dumps({key: value for key, value in summary.items() if key != "rows"}, indent=2))
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
