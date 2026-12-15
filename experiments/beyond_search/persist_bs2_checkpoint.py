#!/usr/bin/env python3
"""Merge a completed local BS-2 cohort checkpoint into the tracked research ledger."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "experiments" / "beyond_search" / "results"
JSONL = RESULTS / "bs2-cohort-checkpoint-20261213.jsonl"
STATUS = RESULTS / "bs2-cohort-checkpoint-20261213.status.json"


def expected_rows(variant_ids: set[str]) -> set[tuple[str, str]]:
    expected = set()
    for path in sorted((ROOT / "data" / "derived" / "cases").glob("*.json")):
        artifact = json.loads(path.read_text(encoding="utf-8"))
        case_id = artifact["case_id"]
        expected.update((case_id, variant["id"]) for variant in artifact["variants"] if variant["id"] in variant_ids)
    return expected


def read_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def artifact_hash(case_id: str) -> str:
    path = ROOT / "data" / "derived" / "cases" / f"{case_id}.json"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    row = dict(row)
    row.pop("candidate_minus_best_baseline_calls", None)
    row.pop("candidate_minus_best_baseline_call_fraction", None)
    if "evaluation_difference_fraction_vs_gps" in row:
        row["candidate_minus_gps_evaluation_fraction"] = row.pop("evaluation_difference_fraction_vs_gps")
    if "evaluation_difference_fraction_vs_cobyqa" in row:
        row["cobyqa_minus_gps_evaluation_fraction"] = row.pop("evaluation_difference_fraction_vs_cobyqa")
    if "evaluation_difference_fraction_vs_omads" in row:
        row["omads_median_minus_gps_evaluation_fraction"] = row.pop("evaluation_difference_fraction_vs_omads")
    if "relative_recovery_loss_vs_gps" in row:
        row["candidate_recovery_loss_vs_gps"] = row.pop("relative_recovery_loss_vs_gps")
    if "candidate_minus_cobyqa_evaluation_fraction" not in row:
        row["candidate_minus_cobyqa_evaluation_fraction"] = (
            row["candidate_evaluations"] - row["cobyqa"]["evaluations"]
        ) / max(row["cobyqa"]["evaluations"], 1)
    if "candidate_minus_omads_median_evaluation_fraction" not in row:
        row["candidate_minus_omads_median_evaluation_fraction"] = (
            row["candidate_evaluations"] - row["omads"]["evaluations_median"]
        ) / max(row["omads"]["evaluations_median"], 1)
    if "candidate_minus_lowest_call_baseline_calls" not in row:
        best_calls = min(row["gps_evaluations"], row["cobyqa"]["evaluations"], row["omads"]["evaluations_median"])
        row["candidate_minus_lowest_call_baseline_calls"] = row["candidate_evaluations"] - best_calls
        row["candidate_minus_lowest_call_baseline_fraction"] = row["candidate_minus_lowest_call_baseline_calls"] / max(best_calls, 1)
    return row


def summarize(rows: list[dict[str, Any]]) -> dict[str, dict[str, int | float]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["case_id"]].append(row)
    summaries: dict[str, dict[str, int | float]] = {}
    for case_id, cohort in sorted(grouped.items()):
        delta = [row["candidate_evaluations"] - row["gps_evaluations"] for row in cohort]
        delta_cobyqa = [row["candidate_evaluations"] - row["cobyqa"]["evaluations"] for row in cohort]
        delta_omads = [row["candidate_evaluations"] - row["omads"]["evaluations_median"] for row in cohort]
        delta_best = [
            row["candidate_evaluations"] - min(row["gps_evaluations"], row["cobyqa"]["evaluations"], row["omads"]["evaluations_median"])
            for row in cohort
        ]
        summaries[case_id] = {
            "variants": len(cohort),
            "candidate_fewer_call_variants": sum(value < 0 for value in delta),
            "candidate_more_call_variants": sum(value > 0 for value in delta),
            "candidate_equal_call_variants": sum(value == 0 for value in delta),
            "gps_evaluations_total": sum(row["gps_evaluations"] for row in cohort),
            "candidate_evaluations_total": sum(row["candidate_evaluations"] for row in cohort),
            "candidate_minus_gps_calls_total": sum(delta),
            "candidate_minus_cobyqa_calls_total": sum(delta_cobyqa),
            "candidate_minus_omads_median_calls_total": sum(delta_omads),
            "candidate_minus_lowest_call_baseline_calls_total": sum(delta_best),
            "recovery_comparable_variants": sum(
                row["candidate_recovered_tph"] is not None and row["gps_recovered_tph"] is not None
                for row in cohort
            ),
            "exact_recovery_matches": sum(
                abs(row["candidate_recovered_tph"] - row["gps_recovered_tph"]) <= 1e-12
                for row in cohort
                if row["candidate_recovered_tph"] is not None and row["gps_recovered_tph"] is not None
            ),
        }
    return summaries


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("partial", type=Path, help="JSONL output from benchmark_bs2.py")
    parser.add_argument("--source-revision", required=True, help="Source commit loaded by the benchmark process")
    args = parser.parse_args()

    status = json.loads(STATUS.read_text(encoding="utf-8"))
    expected = expected_rows(set(status["variant_ids"]))
    planned_variants = len(expected)
    merged = {(row["case_id"], row["variant_id"]): normalize_row(row) for row in read_rows(JSONL)}
    for row in read_rows(args.partial):
        row = normalize_row(row)
        key = (row["case_id"], row["variant_id"])
        if key in merged:
            previous = dict(merged[key])
            current = dict(row)
            previous.pop("case_artifact_sha256", None)
            current.pop("case_artifact_sha256", None)
            if previous != current:
                raise ValueError(f"a tracked benchmark row changed beyond its artifact hash: {key}")
        merged[key] = row

    rows = [normalize_row(row) for row in merged.values()]  # retain benchmark order; use explicit metric directions
    keys = [(row["case_id"], row["variant_id"]) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate case/variant rows")
    for row in rows:
        row["case_artifact_sha256"] = artifact_hash(row["case_id"])
    unknown = set(keys) - expected
    if unknown:
        raise ValueError(f"rows are not present in the committed artifact matrix: {sorted(unknown)}")
    case_counts: dict[str, int] = defaultdict(int)
    for row in rows:
        case_counts[row["case_id"]] += 1
    summaries = summarize(rows)
    status.update({
        "schema": "oreflow.bs2-cohort-checkpoint/v2",
        "status": "complete" if set(keys) == expected else "incomplete",
        "claim_status": "BS-2 not accepted; no beyond-method acceptance claim" if set(keys) == expected else "no acceptance decision",
        "completed_variants": len(rows),
        "planned_variants": planned_variants,
        "case_groups_with_rows": len(case_counts),
        "fully_completed_cases": sum(
            case_counts.get(case_id, 0) == sum(key[0] == case_id for key in expected)
            for case_id in {key[0] for key in expected}
        ),
        "cohort_scope": "all available artifact variants whose IDs are among the six requested nominal-case perturbations; case counts are intentionally unbalanced",
        "available_variants_by_case": {
            case_id: sum(key[0] == case_id for key in expected) for case_id in sorted({key[0] for key in expected})
        },
        "source_revision": args.source_revision,
        "checkpoint_rows": [{"case_id": row["case_id"], "variant_id": row["variant_id"]} for row in rows],
        "descriptive_case_summaries": summaries,
        "next_action": (
            "continue to the next evidence-based solver candidate and matched measured-data cohort; BS-2 is not accepted"
            if set(keys) == expected
            else f"continue the matched cohort; {planned_variants - len(rows)} artifact-backed variants remain; no grouped acceptance decision"
        ),
        "artifact_hash_note": "case_artifact_sha256 values are bound to current manifests; scenario definitions and numeric simulations are unchanged.",
        "analysis_note": "Evaluation deltas use candidate minus comparator; negative means fewer candidate calls. The earlier pilot aggregate names were incorrect and have been superseded by the corrected analysis.",
    })
    jsonl_tmp = JSONL.with_suffix(JSONL.suffix + ".tmp")
    status_tmp = STATUS.with_suffix(STATUS.suffix + ".tmp")
    jsonl_tmp.write_text(
        "".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )
    status_tmp.write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    jsonl_tmp.replace(JSONL)
    status_tmp.replace(STATUS)
    print(f"Persisted {len(rows)}/{planned_variants} rows across {len(case_counts)} cases; {status['fully_completed_cases']} cases complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
