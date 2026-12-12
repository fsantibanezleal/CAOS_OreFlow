from __future__ import annotations

import json
from pathlib import Path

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


def test_migrate_case_and_study_checkpoints_to_new_bake_identity(tmp_path):
    source = StageCheckpoints(tmp_path / "cache", "a" * 64)
    target = StageCheckpoints(tmp_path / "cache", "b" * 64)
    expected = {"case_id": "case_a", "metrics": {"recovery": 81.25}}
    source.save("cases", "case_a", expected, validate_case)
    study = {"case_id": "case_a", "study": {"seed_count": 65}}
    source.save("studies", "case_a", study, validate_case)

    def check(value: dict, _: str) -> None:
        validate_case(value)
    assert source.migrate_stage_to(target, "cases", ["case_a"], check) == 1
    assert source.migrate_stage_to(target, "studies", ["case_a"], check) == 1
    assert target.load("cases", "case_a", validate_case) == expected
    assert target.load("studies", "case_a", validate_case) == study


def test_migrate_stage_to_requires_complete_source(tmp_path):
    source = StageCheckpoints(tmp_path / "cache", "a" * 64)
    target = StageCheckpoints(tmp_path / "cache", "b" * 64)
    source.save("cases", "case_a", {"case_id": "case_a"}, validate_case)

    with pytest.raises(ValueError, match="cannot migrate incomplete prior cases bake"):
        source.migrate_stage_to(target, "cases", ["case_a", "case_b"], lambda value, _: validate_case(value))


def test_bake_fingerprint_uses_repository_root_precompute_lock(tmp_path):
    repository = tmp_path / "repo"
    pipeline = repository / "data-pipeline" / "pipeline"
    pipeline.mkdir(parents=True)
    (pipeline / "engine.py").write_text("# pinned engine\n", encoding="utf-8")
    version = (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8")
    (repository / "VERSION").write_text(version, encoding="utf-8")
    (repository / "scripts").mkdir()
    (repository / "scripts" / "check_artifacts.py").write_text("# artifact checker\n", encoding="utf-8")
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
    lock.write_text("numpy==2.2.6\n", encoding="utf-8")
    checker = repository / "scripts" / "check_artifacts.py"
    checker.write_text("# stricter artifact checker\n", encoding="utf-8")
    assert bake_fingerprint(repository, models, "a" * 64) != first


def test_study_quantiles_are_ordered_within_each_seed_not_across_seeds():
    from pipeline.pipeline import _validate_seed_quantile_order

    rows = [
        {"recovery_pct": {"p05": 20.0, "p50": 40.0, "p95": 60.0},
         "concentrate_grade": {"p05": 2.0, "p50": 4.0, "p95": 6.0}},
        {"recovery_pct": {"p05": 10.0, "p50": 30.0, "p95": 50.0},
         "concentrate_grade": {"p05": 1.0, "p50": 3.0, "p95": 5.0}},
    ]
    _validate_seed_quantile_order(rows, "test_case")
    rows[1]["recovery_pct"]["p50"] = 5.0
    with pytest.raises(ValueError, match="quantiles are unordered"):
        _validate_seed_quantile_order(rows, "test_case")
