#!/usr/bin/env python3
"""Finish an interrupted release bake from a verified, completed learning artifact.

This recovery path is intentionally narrow: the model fit and its 81 ordered
learning-job checkpoints must already be complete. It verifies their recorded
identities and exported file sizes, then invokes the normal full release bake
with only the learning call substituted by that verified record. No development
``--reuse-learning`` flag is used and the normal artifact validator still runs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data-pipeline"))

from pipeline import pipeline  # noqa: E402
from pipeline.io.storage import checkpoint_directory, resolve_root  # noqa: E402
from pipeline.methods import learning  # noqa: E402
from pipeline.stage_checkpoints import StageCheckpoints, bake_fingerprint  # noqa: E402


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _verified_learning(record_path: Path, models_dir: Path, models_root: Path) -> dict[str, Any]:
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if record.get("schema") != "oreflow.learning/v2":
        raise ValueError("completed learning record has an unexpected schema")
    if record.get("engine_version") != pipeline.__version__:
        raise ValueError("completed learning record is for a different engine version")
    if not isinstance(record.get("contract_digest"), str) or len(record["contract_digest"]) != 64:
        raise ValueError("completed learning record has no valid contract digest")

    execution = record.get("execution", {})
    fingerprint = execution.get("fingerprint", "")
    if len(fingerprint) != 64 or any(ch not in "0123456789abcdef" for ch in fingerprint):
        raise ValueError("completed learning record has no valid execution fingerprint")
    counts = {phase: int(execution.get(phase, {}).get("attempted", 0))
              for phase in ("design", "evaluation", "seeds")}
    expected_count = sum(counts.values())
    cache = models_root / "oreflow" / "learning-jobs" / fingerprint
    files = sorted(cache.glob("*.json"))
    if expected_count != 81 or len(files) != expected_count:
        raise ValueError(f"learning checkpoint completeness mismatch: expected {expected_count}, found {len(files)}")
    for path in files:
        envelope = json.loads(path.read_text(encoding="utf-8"))
        result = envelope.get("result")
        if (envelope.get("schema") != "oreflow.learning-job/v1"
                or envelope.get("fingerprint") != fingerprint
                or not isinstance(envelope.get("job_id"), str)
                or hashlib.sha256(_canonical(result)).hexdigest() != envelope.get("result_sha256")):
            raise ValueError(f"invalid or corrupt learning checkpoint: {path.name}")

    exports = record.get("final", {}).get("exports", {})
    expected_files = {
        "process_surrogate.onnx": exports.get("surrogate", {}).get("bytes"),
        "process_guard.onnx": exports.get("guard", {}).get("bytes"),
        "process_screen.json": exports.get("screen", {}).get("bytes"),
        "process_gp_cholesky.bin": exports.get("screen", {}).get("cholesky", {}).get("bytes"),
    }
    for filename, expected_size in expected_files.items():
        artifact = models_dir / filename
        if not isinstance(expected_size, int) or not artifact.is_file() or artifact.stat().st_size != expected_size:
            raise ValueError(f"learning export missing or size-mismatched: {artifact}")

    record.setdefault("execution", {})["recovery"] = {
        "mode": "verified_completed_learning_then_full_release_bake",
        "checkpoint_fingerprint": fingerprint,
        "checkpoint_jobs_verified": len(files),
        "learning_record_sha256": hashlib.sha256(record_path.read_bytes()).hexdigest(),
    }
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--models-root", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--reuse-stage-fingerprint", help="migrate validated case checkpoints from a prior bake fingerprint")
    parser.add_argument("--validate-only", action="store_true",
                        help="verify learning checkpoints and exports without running the remaining bake")
    args = parser.parse_args()
    os.environ["CAOS_DATA_ROOT"] = str(resolve_root("CAOS_DATA_ROOT", args.data_root))
    models_root = resolve_root("CAOS_MODELS_ROOT", args.models_root)
    os.environ["CAOS_MODELS_ROOT"] = str(models_root)
    models_dir = ROOT / "models"
    record_path = ROOT / "data" / "derived" / "learning.json"
    record = _verified_learning(record_path, models_dir, models_root)
    print(f"verified {record['execution']['recovery']['checkpoint_jobs_verified']} learning checkpoints; "
          f"fingerprint {record['execution']['fingerprint']}")
    if args.validate_only:
        return

    stage_root = models_root / "oreflow" / "pipeline-stages"
    if args.reuse_stage_fingerprint:
        old_cache = StageCheckpoints(stage_root, args.reuse_stage_fingerprint)
        new_fingerprint = bake_fingerprint(ROOT, models_dir, record["contract_digest"])
        new_cache = StageCheckpoints(stage_root, new_fingerprint)
        migrated_cases = old_cache.migrate_stage_to(
            new_cache, "cases", [case.id for case in pipeline.CASES],
            lambda value, case_id: pipeline._validate_case_checkpoint(value, case_id, record["contract_digest"]))
        migrated_studies = old_cache.migrate_stage_to(
            new_cache, "studies", [case.id for case in pipeline.CASES], pipeline._validate_study_checkpoint)
        print(f"migrated {migrated_cases} case and {migrated_studies} study checkpoints to fingerprint {new_fingerprint}")

    original_run = learning.run

    def verified_completed_run(contract: dict[str, Any], destination: Path, **_: Any) -> dict[str, Any]:
        if contract.get("digest") != record.get("contract_digest"):
            raise ValueError("completed learning record contract does not match the current exported contract")
        if destination.resolve() != models_dir.resolve():
            raise ValueError("completed model exports are not in the release models directory")
        return record

    learning.run = verified_completed_run
    try:
        result = pipeline.run_all(workers=args.workers,
                                  checkpoint_dir=checkpoint_directory(models_root),
                                  stage_checkpoint_dir=stage_root)
    finally:
        learning.run = original_run
    print(f"full release bake validated: {result['passed']}; stages: {', '.join(result['stages'])}")


if __name__ == "__main__":
    main()
