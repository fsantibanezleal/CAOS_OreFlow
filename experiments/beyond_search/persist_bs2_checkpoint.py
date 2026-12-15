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
PLANNED_VARIANTS = 72


def read_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def artifact_hash(case_id: str) -> str:
    path = ROOT / "data" / "derived" / "cases" / f"{case_id}.json"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["case_id"]].append(row)
    summaries: dict[str, dict[str, int]] = {}
    for case_id, cohort in sorted(grouped.items()):
        delta = [row["candidate_evaluations"] - row["gps_evaluations"] for row in cohort]
        summaries[case_id] = {
            "variants": len(cohort),
            "candidate_fewer_call_variants": sum(value < 0 for value in delta),
            "candidate_more_call_variants": sum(value > 0 for value in delta),
            "candidate_equal_call_variants": sum(value == 0 for value in delta),
            "gps_evaluations_total": sum(row["gps_evaluations"] for row in cohort),
            "candidate_evaluations_total": sum(row["candidate_evaluations"] for row in cohort),
            "candidate_minus_gps_calls_total": sum(delta),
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
    merged = {(row["case_id"], row["variant_id"]): row for row in read_rows(JSONL)}
    for row in read_rows(args.partial):
        key = (row["case_id"], row["variant_id"])
        if key in merged:
            previous = dict(merged[key])
            current = dict(row)
            previous.pop("case_artifact_sha256", None)
            current.pop("case_artifact_sha256", None)
            if previous != current:
                raise ValueError(f"a tracked benchmark row changed beyond its artifact hash: {key}")
        merged[key] = row

    rows = list(merged.values())  # retain the benchmark's preregistered case and variant order
    keys = [(row["case_id"], row["variant_id"]) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate case/variant rows")
    for row in rows:
        row["case_artifact_sha256"] = artifact_hash(row["case_id"])
    if len(rows) > PLANNED_VARIANTS:
        raise ValueError(f"received {len(rows)} rows, more than the planned {PLANNED_VARIANTS}")
    case_counts: dict[str, int] = defaultdict(int)
    for row in rows:
        case_counts[row["case_id"]] += 1
    summaries = summarize(rows)
    status.update({
        "status": "complete" if len(rows) == PLANNED_VARIANTS else "incomplete",
        "claim_status": "no acceptance decision",
        "completed_variants": len(rows),
        "planned_variants": PLANNED_VARIANTS,
        "case_groups_with_rows": len(case_counts),
        "fully_completed_cases": sum(count == 6 for count in case_counts.values()),
        "source_revision": args.source_revision,
        "checkpoint_rows": [{"case_id": row["case_id"], "variant_id": row["variant_id"]} for row in rows],
        "descriptive_case_summaries": summaries,
        "next_action": (
            "run the preregistered grouped acceptance analysis; no method acceptance is implied"
            if len(rows) == PLANNED_VARIANTS
            else f"continue the matched cohort; {PLANNED_VARIANTS - len(rows)} variants remain; no grouped acceptance decision"
        ),
        "artifact_hash_note": "case_artifact_sha256 values are bound to current manifests; scenario definitions and numeric simulations are unchanged.",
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
    print(f"Persisted {len(rows)}/{PLANNED_VARIANTS} rows across {len(case_counts)} cases; {status['fully_completed_cases']} cases complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
