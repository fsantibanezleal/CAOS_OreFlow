from __future__ import annotations

import json

import pytest

from pipeline.stage_checkpoints import StageCheckpoints, bake_fingerprint


def validate_case(record: dict) -> None:
    if record.get("case_id") != "case_a":
        raise ValueError("case identity")


def test_stage_checkpoint_roundtrip_and_identity(tmp_path):
    cache = StageCheckpoints(tmp_path / "cache", "a" * 64)
    expected = {"case_id": "case_a", "metrics": {"recovery": 81.25}}

    assert cache.load("cases", "case_a", validate_case) is None
    cache.save("cases", "case_a", expected, validate_case)

    assert cache.load("cases", "case_a", validate_case) == expected
    assert StageCheckpoints(tmp_path / "cache", "b" * 64).load("cases", "case_a", validate_case) is None


def test_stage_checkpoint_rejects_tampered_result(tmp_path):
    cache = StageCheckpoints(tmp_path / "cache", "a" * 64)
    cache.save("cases", "case_a", {"case_id": "case_a"}, validate_case)
    path = tmp_path / "cache" / ("a" * 64) / "cases" / "case_a.json"
    envelope = json.loads(path.read_text(encoding="utf-8"))
    envelope["result"]["metrics"] = {"recovery": 0.0}
    path.write_text(json.dumps(envelope), encoding="utf-8")

    with pytest.raises(ValueError, match="content hash"):
        cache.load("cases", "case_a", validate_case)


def test_stage_checkpoint_rejects_invalid_job_id(tmp_path):
    cache = StageCheckpoints(tmp_path / "cache", "a" * 64)
    with pytest.raises(ValueError, match="stage or job id"):
        cache.load("cases", "../case_a", validate_case)


def test_bake_fingerprint_uses_repository_root_precompute_lock(tmp_path):
    repository = tmp_path / "repo"
    pipeline = repository / "data-pipeline" / "pipeline"
    pipeline.mkdir(parents=True)
    (pipeline / "engine.py").write_text("# pinned engine\n", encoding="utf-8")
    (repository / "VERSION").write_text("0.11.002\n", encoding="utf-8")
    lock = repository / "requirements-precompute.txt"
    lock.write_text("numpy==2.2.6\n", encoding="utf-8")
    models = tmp_path / "models"
    models.mkdir()
    for name in ("process_surrogate.onnx", "process_guard.onnx", "process_surrogate.json",
                 "process_screen.json", "process_gp_cholesky.bin"):
        (models / name).write_bytes(name.encode("ascii"))

    first = bake_fingerprint(repository, models, "a" * 64)
    lock.write_text("numpy==2.2.7\n", encoding="utf-8")
    assert bake_fingerprint(repository, models, "a" * 64) != first
