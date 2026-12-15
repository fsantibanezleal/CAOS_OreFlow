#!/usr/bin/env python3
"""Validate and analyze the completed, artifact-backed BS-2 matched cohort."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ARMS = ("gps", "cobyqa", "omads")
BOOTSTRAPS = 20_000
SEED = 20261215
COHORT_VARIANTS = {"nominal", "harder_ore", "coarser_grind", "higher_throughput", "more_collector", "more_air"}


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def artifact_matrix() -> dict[tuple[str, str], str]:
    matrix = {}
    for path in sorted((ROOT / "data" / "derived" / "cases").glob("*.json")):
        artifact = load(path)
        case_id = artifact["case_id"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        for variant in artifact["variants"]:
            if variant["id"] not in COHORT_VARIANTS:
                continue
            key = (case_id, variant["id"])
            if key in matrix:
                raise ValueError(f"duplicate artifact case/variant key: {key}")
            matrix[key] = digest
    return matrix


def artifact_at_revision(case_id: str, revision: str) -> tuple[bytes, dict[str, Any]]:
    path = f"data/derived/cases/{case_id}.json"
    raw = subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT)
    return raw, json.loads(raw)


def without_method_labels(artifact: dict[str, Any]) -> dict[str, Any]:
    normalized = json.loads(json.dumps(artifact))
    for variant in normalized["variants"]:
        optimization = variant.get("methods", {}).get("optimization")
        if optimization:
            optimization.pop("method", None)
    return normalized


def median_cluster_interval(rows: list[dict[str, Any]], field: str) -> dict[str, Any]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        value = row[field]
        if value is not None:
            grouped[row["case_id"]].append(float(value))
    case_values = np.asarray([np.median(group) for group in grouped.values()], dtype=float)
    if case_values.size == 0:
        return {"cases": 0, "median": None, "p025": None, "p975": None}
    rng = np.random.default_rng(SEED)
    indices = rng.integers(0, len(case_values), size=(BOOTSTRAPS, len(case_values)))
    samples = np.median(case_values[indices], axis=1)
    return {
        "cases": int(len(case_values)),
        "median": float(np.median(case_values)),
        "p025": float(np.quantile(samples, 0.025)),
        "p975": float(np.quantile(samples, 0.975)),
    }


def feasible_recovery(row: dict[str, Any], arm: str) -> float | None:
    if arm == "gps":
        return row["gps_recovered_tph"] if row["gps_status"] == "optimal" else None
    if arm == "cobyqa":
        arm_row = row["cobyqa"]
        return arm_row["recovered_tph"] if arm_row["feasible"] else None
    arm_row = row["omads"]
    return arm_row["recovered_tph_median"] if arm_row["feasibility_rate"] > 0 else None


def analyze(source: dict[str, Any]) -> dict[str, Any]:
    expected = artifact_matrix()
    rows = source["rows"]
    keys = [(row["case_id"], row["variant_id"]) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate case/variant rows")
    if set(keys) != set(expected):
        missing, extra = sorted(set(expected) - set(keys)), sorted(set(keys) - set(expected))
        raise ValueError(f"cohort does not match current artifact matrix; missing={missing}, extra={extra}")
    digests = {row["contract_digest"] for row in rows}
    if digests != {source["contract_digest"]}:
        raise ValueError("the cohort rows do not share the recorded contract digest")
    source_artifacts: dict[str, tuple[bytes, dict[str, Any]]] = {}
    current_artifacts: dict[str, tuple[str, dict[str, Any]]] = {}
    for row in rows:
        key = (row["case_id"], row["variant_id"])
        case_id = row["case_id"]
        if case_id not in source_artifacts:
            source_artifacts[case_id] = artifact_at_revision(case_id, source["source_revision"])
            current_path = ROOT / "data" / "derived" / "cases" / f"{case_id}.json"
            current_raw = current_path.read_bytes()
            current_artifacts[case_id] = (hashlib.sha256(current_raw).hexdigest(), json.loads(current_raw))
            old_raw, old_artifact = source_artifacts[case_id]
            if without_method_labels(old_artifact) != without_method_labels(current_artifacts[case_id][1]):
                raise ValueError(f"case content changed beyond optimizer method labels for {case_id}")
        old_raw, _ = source_artifacts[case_id]
        current_hash, _ = current_artifacts[case_id]
        allowed_hashes = {hashlib.sha256(old_raw).hexdigest(), current_hash}
        if row["case_artifact_sha256"] not in allowed_hashes:
            raise ValueError(f"artifact digest is neither source nor current metadata-rebound digest for {key}")
        if row["candidate_method"] != "bs2-confidence-gated-ranked-poll":
            raise ValueError(f"unexpected candidate method for {key}: {row['candidate_method']}")
        if row["omads"] is None:
            raise ValueError(f"missing OMADS arm for {key}")

    for name, digest in source["model_sha256"].items():
        model_path = ROOT / "models" / name
        if hashlib.sha256(model_path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"model digest mismatch for {name}")

    records = []
    for row in rows:
        candidate_calls = row["candidate_evaluations"]
        baselines = {
            "gps": (row["gps_evaluations"], feasible_recovery(row, "gps")),
            "cobyqa": (row["cobyqa"]["evaluations"], feasible_recovery(row, "cobyqa")),
            "omads": (row["omads"]["evaluations_median"], feasible_recovery(row, "omads")),
        }
        record = {"case_id": row["case_id"], "variant_id": row["variant_id"]}
        for arm, (calls, recovery) in baselines.items():
            record[f"candidate_minus_{arm}_calls"] = candidate_calls - calls
            record[f"candidate_minus_{arm}_call_fraction"] = (candidate_calls - calls) / max(calls, 1)
            record[f"candidate_recovery_loss_vs_{arm}"] = (
                (recovery - row["candidate_recovered_tph"]) / max(abs(recovery), 1e-12)
                if recovery is not None and row["candidate_recovered_tph"] is not None else None
            )
            record[f"{arm}_feasible"] = recovery is not None
        valid_call_arms = [(arm, calls) for arm, (calls, _) in baselines.items()]
        lowest_call_arm, lowest_calls = min(valid_call_arms, key=lambda item: item[1])
        record["lowest_call_baseline"] = lowest_call_arm
        record["candidate_minus_lowest_call_baseline_calls"] = candidate_calls - lowest_calls
        record["candidate_minus_lowest_call_baseline_fraction"] = (candidate_calls - lowest_calls) / max(lowest_calls, 1)
        valid_recoveries = [(arm, recovery) for arm, (_, recovery) in baselines.items() if recovery is not None]
        best_quality = max((recovery for _, recovery in valid_recoveries), default=None)
        record["best_feasible_baseline_recovery"] = best_quality
        record["candidate_recovery_loss_vs_best_feasible_baseline"] = (
            (best_quality - row["candidate_recovered_tph"]) / max(abs(best_quality), 1e-12)
            if best_quality is not None and row["candidate_recovered_tph"] is not None else None
        )
        record["candidate_feasible"] = row["candidate_recovered_tph"] is not None
        records.append(record)

    fields = [
        "candidate_minus_gps_call_fraction",
        "candidate_minus_cobyqa_call_fraction",
        "candidate_minus_omads_call_fraction",
        "candidate_minus_lowest_call_baseline_fraction",
        "candidate_recovery_loss_vs_gps",
        "candidate_recovery_loss_vs_cobyqa",
        "candidate_recovery_loss_vs_omads",
        "candidate_recovery_loss_vs_best_feasible_baseline",
    ]
    per_case: dict[str, Any] = {}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        grouped[record["case_id"]].append(record)
    for case_id, group in sorted(grouped.items()):
        per_case[case_id] = {
            "available_variants": len(group),
            "candidate_feasible_variants": sum(record["candidate_feasible"] for record in group),
            "candidate_more_calls_than_lowest_call_baseline": sum(record["candidate_minus_lowest_call_baseline_calls"] > 0 for record in group),
            "median_candidate_minus_lowest_call_baseline_calls": float(np.median([record["candidate_minus_lowest_call_baseline_calls"] for record in group])),
            "median_candidate_recovery_loss_vs_best_feasible_baseline": float(np.nanmedian([
                np.nan if record["candidate_recovery_loss_vs_best_feasible_baseline"] is None else record["candidate_recovery_loss_vs_best_feasible_baseline"]
                for record in group
            ])),
        }
    all_summaries = {field: median_cluster_interval(records, field) for field in fields}
    return {
        "schema": "oreflow.bs2-matched-analysis/v1",
        "claim_status": "negative or inconclusive method comparison; no acceptance claim",
        "source_revision": source["source_revision"],
        "contract_digest": source["contract_digest"],
        "candidate_method": "bs2-confidence-gated-ranked-poll",
        "data_scope": "12 authored cases; no measured-data lane is included in this cohort",
        "design": {
            "available_case_variant_pairs": len(expected),
            "case_count": len(grouped),
            "variants_per_case": {case_id: len(group) for case_id, group in sorted(grouped.items())},
            "cluster_unit": "case; variant observations are kept together",
            "interval": f"case-cluster bootstrap of the median case-level paired difference, {BOOTSTRAPS} resamples, seed {SEED}",
            "sign_convention": "candidate minus comparator: negative means fewer candidate calls; positive recovery loss means lower candidate recovery",
            "lowest_call_comparator": "minimum exact-call baseline among GPS, COBYQA and OMADS median, regardless of its feasibility; feasibility and quality are reported separately",
            "timing_limit": "arms were run sequentially in fixed order; wall-time contrasts are exploratory and are not an acceptance result",
        },
        "paired_median_case_effects": all_summaries,
        "feasibility": {
            "candidate_feasible_variants": sum(record["candidate_feasible"] for record in records),
            "candidate_total_variants": len(records),
            "gps_feasible_variants": sum(record["gps_feasible"] for record in records),
            "cobyqa_feasible_variants": sum(record["cobyqa_feasible"] for record in records),
            "omads_feasible_variants": sum(record["omads_feasible"] for record in records),
        },
        "per_case": per_case,
        "rows": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="raw completed cohort JSON produced by benchmark_bs2.py")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(load(args.source))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key not in {"rows", "per_case"}}, indent=2))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
