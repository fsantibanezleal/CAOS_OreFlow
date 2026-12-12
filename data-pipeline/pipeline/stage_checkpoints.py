"""Integrity-checked external checkpoints for expensive case and study work."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import tempfile
from importlib import metadata
from pathlib import Path
from typing import Any, Callable

from .io.storage import external_path

_SCHEMA = "oreflow.stage-checkpoint/v1"
_JOB_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,95}$")
_MODEL_FILES = (
    "process_surrogate.onnx", "process_guard.onnx", "process_surrogate.json",
    "process_screen.json", "process_gp_cholesky.bin",
)


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def bake_fingerprint(repo_root: Path, models_dir: Path, contract_digest: str) -> str:
    """Bind cached stage results to source, contract, exported models and runtime."""
    root = repo_root.resolve()
    model_root = models_dir.resolve()
    sources = sorted((root / "data-pipeline" / "pipeline").rglob("*.py"))
    sources += sorted((root / "data-pipeline" / "pipeline").rglob("*.json"))
    # The precompute lock is a repository-root input (see scripts/setup.ps1).
    # Keeping it in the bake fingerprint ensures cache invalidation tracks the
    # exact runtime used by the offline pipeline.
    sources += [root / "VERSION", root / "requirements-precompute.txt", root / "scripts" / "check_artifacts.py"]
    absent = [str(path) for path in sources if not path.is_file()]
    if absent:
        raise FileNotFoundError("Cannot fingerprint bake inputs; missing: " + ", ".join(absent))
    models = {name: _sha256(model_root / name) for name in _MODEL_FILES
              if (model_root / name).is_file()}
    missing_models = sorted(set(_MODEL_FILES) - set(models))
    if missing_models:
        raise FileNotFoundError("Cannot checkpoint cases before learning exports exist: " + ", ".join(missing_models))
    versions = {}
    for package in ("numpy", "scipy", "scikit-learn", "onnxruntime"):
        versions[package] = metadata.version(package)
    identity = {
        "schema": _SCHEMA, "engine_version": (root / "VERSION").read_text(encoding="utf-8").strip(),
        "contract_digest": contract_digest,
        "sources": {path.relative_to(root).as_posix(): _sha256(path) for path in sources},
        "models": models, "runtime": {"python": platform.python_version(), "platform": platform.platform(),
                                        "machine": platform.machine(), "versions": versions},
    }
    return hashlib.sha256(_canonical(identity)).hexdigest()


class StageCheckpoints:
    """Store complete JSON stage results atomically outside the product repository."""

    def __init__(self, root: Path, fingerprint: str):
        if not re.fullmatch(r"[0-9a-f]{64}", fingerprint):
            raise ValueError("stage checkpoint fingerprint must be a SHA-256 digest")
        self.root = external_path(root) / fingerprint
        self.fingerprint = fingerprint

    def _path(self, stage: str, job_id: str) -> Path:
        if stage not in {"cases", "studies"} or not _JOB_ID.fullmatch(job_id):
            raise ValueError("unsupported checkpoint stage or job id")
        return self.root / stage / f"{job_id}.json"

    def load(self, stage: str, job_id: str, validate: Callable[[dict[str, Any]], None]) -> dict[str, Any] | None:
        path = self._path(stage, job_id)
        if not path.is_file():
            return None
        envelope = json.loads(path.read_text(encoding="utf-8"))
        if (envelope.get("schema") != _SCHEMA or envelope.get("fingerprint") != self.fingerprint
                or envelope.get("stage") != stage or envelope.get("job_id") != job_id):
            raise ValueError(f"checkpoint identity mismatch: {stage}/{job_id}")
        result = envelope.get("result")
        encoded = _canonical(result)
        if hashlib.sha256(encoded).hexdigest() != envelope.get("result_sha256"):
            raise ValueError(f"checkpoint content hash mismatch: {stage}/{job_id}")
        validate(result)
        return result

    def save(self, stage: str, job_id: str, result: dict[str, Any],
             validate: Callable[[dict[str, Any]], None]) -> None:
        validate(result)
        encoded = _canonical(result)
        envelope = {"schema": _SCHEMA, "fingerprint": self.fingerprint, "stage": stage,
                    "job_id": job_id, "result_sha256": hashlib.sha256(encoded).hexdigest(),
                    "result": result}
        content = _canonical(envelope)
        destination = self._path(stage, job_id)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", dir=destination.parent, prefix=f".{job_id}.",
                                             suffix=".tmp", delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def migrate_stage_to(self, target: "StageCheckpoints", stage: str, job_ids: list[str],
                         validate: Callable[[dict[str, Any], str], None]) -> int:
        """Copy validated case or study results to a new bake identity after a non-compute fix."""
        if stage not in {"cases", "studies"}:
            raise ValueError("unsupported checkpoint stage")
        if self.root == target.root:
            raise ValueError("source and destination checkpoint identities must differ")
        for job_id in job_ids:
            def check(value: dict[str, Any], current_job_id: str = job_id) -> None:
                validate(value, current_job_id)
            result = self.load(stage, job_id, check)
            if result is None:
                raise ValueError(f"cannot migrate incomplete prior {stage} bake: {job_id}")
            target.save(stage, job_id, result, check)
        return len(job_ids)
