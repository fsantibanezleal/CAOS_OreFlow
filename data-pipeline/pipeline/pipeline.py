"""OreFlow bake: contract, learning, cases, benchmark, studies, real samples, manifests and validation (design section 11a).

The index and the benchmark are built from this run's records only, never from files already on
disk, so a partial bake cannot ship as complete; the bake ends by running the artifact checks and
fails if any fails.
"""
from __future__ import annotations

import argparse
import faulthandler
import hashlib
import importlib.util
import json
import multiprocessing
import os
import shutil
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from . import __version__
from .cases.catalog import CASES
from .io.contract import export_contract
from .stage_checkpoints import StageCheckpoints, bake_fingerprint

REPO_ROOT = Path(__file__).resolve().parents[2]
DERIVED = REPO_ROOT / "data" / "derived"
MANIFESTS = DERIVED / "manifests"
MODELS = REPO_ROOT / "models"
# learning runs before the cases: the optimizer's screen reads the models this bake exports (OP-05)
STAGES = ("contract", "learning", "cases", "benchmark", "studies", "real_samples", "manifests", "validation")
HEADLINE = ("recovery_pct", "concentrate_grade", "specific_energy_total_kwh_t", "p80_um", "mill_power_kw")


def _log(message: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {message}", flush=True)


def write_json(path: Path, document: Any) -> tuple[int, str]:
    data = json.dumps(document, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return len(data), hashlib.sha256(data).hexdigest()


def _bake(args: tuple[str, dict[str, Any], str, str]) -> dict[str, Any]:
    from .stages.cases import bake_case

    return bake_case(*args)


def _study(case_id: str) -> dict[str, Any]:
    from .stages.studies import study_case

    return study_case(case_id)


def _validate_case_checkpoint(record: dict[str, Any], case_id: str, digest: str) -> None:
    case = next(case for case in CASES if case.id == case_id)
    expected = [variant["id"] for variant in case.variants]
    if (record.get("schema") != "oreflow.case/v2" or record.get("case_id") != case_id
            or record.get("engine_version") != __version__ or record.get("contract_digest") != digest
            or [variant.get("id") for variant in record.get("variants", [])] != expected):
        raise ValueError(f"case checkpoint does not satisfy the current case contract: {case_id}")
    checker = _checker()
    errors = [error for variant in record["variants"]
              for error in checker.check_variant(case_id, record["family"], variant)]
    if errors:
        raise ValueError(f"case checkpoint failed scientific artifact checks: {case_id}: {errors[:5]}")


def _validate_seed_quantile_order(rows: list[dict[str, Any]], case_id: str) -> None:
    for output in ("recovery_pct", "concentrate_grade"):
        for row in rows:
            quantiles = row.get(output, {})
            if not quantiles.get("p05", float("nan")) <= quantiles.get("p50", float("nan")) <= quantiles.get("p95", float("nan")):
                raise ValueError(f"uncertainty quantiles are unordered in checkpoint: {case_id}:{output}")


def _validate_study_checkpoint(record: dict[str, Any], case_id: str) -> None:
    from .engine.constants import constant
    study = record.get("seed_study", {})
    expected_seeds = [int(seed) for seed in constant("studies.seed_study_seeds")]
    if (record.get("case_id") != case_id or set(record.get("ablations", {})) !=
            {"entrainment", "composite_classes", "cleaner_recirculation", "regrind", "gravity_bleed"}
            or study.get("seeds") != expected_seeds or len(study.get("per_seed", [])) != len(expected_seeds)):
        raise ValueError(f"study checkpoint does not satisfy the current study contract: {case_id}")
    switches = ("entrainment", "composite_classes", "cleaner_recirculation", "regrind", "gravity_bleed")
    for name in switches:
        result = record["ablations"][name]
        if result.get("status") == "not_applicable":
            if set(result) != {"status"}:
                raise ValueError(f"invalid not-applicable ablation checkpoint: {case_id}:{name}")
            continue
        if result.get("status") != "computed" or result.get("balance", 1.0) > 1e-9:
            raise ValueError(f"invalid ablation checkpoint: {case_id}:{name}")
        metrics = {"recovery_pct", "concentrate_grade", "specific_energy_total_kwh_t", "recovered_primary_tph"}
        if any(set(result.get(section, {})) != metrics for section in ("on", "off", "delta")):
            raise ValueError(f"ablation checkpoint metric set mismatch: {case_id}:{name}")
        for metric, delta in result.get("delta", {}).items():
            if metric not in result.get("on", {}) or metric not in result.get("off", {}) or abs(
                    delta - (result["off"][metric] - result["on"][metric])) > 1e-9 * max(
                        1.0, abs(result["on"][metric])):
                raise ValueError(f"invalid ablation delta checkpoint: {case_id}:{name}:{metric}")
    rows = study["per_seed"]
    if [row.get("seed") for row in rows] != expected_seeds or study.get("samples") != int(constant("uncertainty.samples")):
        raise ValueError(f"invalid uncertainty seed checkpoint design: {case_id}")
    for output in ("recovery_pct", "concentrate_grade"):
        for quantile in ("p05", "p50", "p95"):
            values = [row.get(output, {}).get(quantile) for row in rows]
            if not all(isinstance(value, (int, float)) and value == value for value in values):
                raise ValueError(f"non-finite uncertainty seed checkpoint: {case_id}:{output}:{quantile}")
            if abs(study["spread"][output][quantile] - (max(values) - min(values))) > 1e-12:
                raise ValueError(f"uncertainty spread mismatch in checkpoint: {case_id}:{output}:{quantile}")
    _validate_seed_quantile_order(rows, case_id)
    probabilities = [row.get("all_constraints") for row in rows]
    if (study.get("design") != "Latin hypercube" or study.get("generator") != "SplitMix64"
            or not all(isinstance(value, (int, float)) and 0.0 <= value <= 1.0 for value in probabilities)
            or abs(study.get("spread", {}).get("all_constraints", float("nan"))
                   - (max(probabilities) - min(probabilities))) > 1e-12):
        raise ValueError(f"invalid uncertainty seed study checkpoint: {case_id}")


def _checker():
    spec = importlib.util.spec_from_file_location("check_artifacts", REPO_ROOT / "scripts" / "check_artifacts.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _stage_release_inputs(derived: Path, models_dir: Path) -> None:
    """Stage committed measured records and baseline model without replacing run inputs."""
    source_dir = derived / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    for name in ("hzdr_particle_benchmark.json", "hzdr_summary.json", "iron_plant_soft_sensor.json"):
        source = REPO_ROOT / "data" / "derived" / "source" / name
        destination = source_dir / name
        if source.is_file() and not destination.is_file():
            shutil.copy2(source, destination)
            _log(f"staged committed source input: {destination.name}")
    models_dir.mkdir(parents=True, exist_ok=True)
    baseline_model = MODELS / "particle_mlp.onnx"
    staged_model = models_dir / baseline_model.name
    if baseline_model.is_file() and not staged_model.is_file():
        shutil.copy2(baseline_model, staged_model)
        _log(f"staged committed model input: {staged_model.name}")


def run_all(output: Path | None = None, models: Path | None = None, workers: int | None = None,
            reuse_learning: Path | None = None, *, learning_workers: int = 1,
            checkpoint_dir: Path | None = None, stage_checkpoint_dir: Path | None = None) -> dict[str, Any]:
    from .methods import learning, oracles
    from .stages import benchmark

    derived = Path(output) if output else DERIVED
    models_dir = Path(models) if models else MODELS
    timings: dict[str, float] = {}

    # Direct and supervised runs must stage the same committed measured inputs
    # before expensive compute. Existing run-specific inputs are preserved.
    _stage_release_inputs(derived, models_dir)

    # The benchmark and real-sample stages also consume the pinned GeoMet lane.
    # Generate it when absent, while retaining any caller-provided copy.
    geomet_artifact = derived / "source" / "geomet_lct_benchmark.json"
    if not geomet_artifact.is_file():
        _log("GeoMet benchmark missing; generating the pinned source lane before the bake")
        from run_geomet import build as build_geomet
        build_geomet(output_path=geomet_artifact)
    else:
        _log(f"GeoMet benchmark ready: {geomet_artifact}")

    t = time.perf_counter()
    contract = export_contract(derived / "contract" / "operating_contract.json", derived / "contract" / "contract_probes.json")
    digest = contract["digest"]
    timings["contract"] = time.perf_counter() - t

    t = time.perf_counter()
    if reuse_learning is not None:
        # a development bake of the case stage: the learned lane depends on the engine and the case envelopes,
        # not on the method records, so it is taken from an earlier bake (with the models directory it exported)
        # and marked. check_artifacts.py fails any committed record so marked: release records come from a full bake
        _log(f"learning: reused from {reuse_learning} (development bake)")
        learning_record = json.loads(Path(reuse_learning).read_text(encoding="utf-8"))
        learning_record["reused"] = {"from_contract_digest": learning_record.get("contract_digest"), "from_engine_version": learning_record.get("engine_version")}
    else:
        _log("learning: design, protocols and exports")
        learning_record = learning.run(contract, models_dir, learning_workers=learning_workers, checkpoint_dir=checkpoint_dir)
    learning_record["engine_version"], learning_record["contract_digest"] = __version__, digest
    write_json(derived / "learning.json", learning_record)
    timings["learning"] = time.perf_counter() - t

    _log(f"learning done ({time.perf_counter() - t:.0f}s)")

    stage_cache = None
    if stage_checkpoint_dir is not None:
        fingerprint = bake_fingerprint(REPO_ROOT, models_dir, digest)
        stage_cache = StageCheckpoints(stage_checkpoint_dir, fingerprint)
        _log(f"stage checkpoints enabled: {fingerprint[:12]}")

    t = time.perf_counter()
    ids = [case.id for case in CASES]
    workers = workers or min(len(ids), max(1, (os.cpu_count() or 2) // 2))
    for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ.setdefault(variable, "1")   # small dense solves: one thread per worker process
    jobs = [(case_id, contract, __version__, str(models_dir)) for case_id in ids]
    _log(f"cases: {len(jobs)} cases on {workers} worker(s)")
    by_id: dict[str, dict[str, Any]] = {}
    pending_jobs = []
    for job in jobs:
        case_id = job[0]
        cached = stage_cache.load("cases", case_id,
                                  lambda record, case_id=case_id: _validate_case_checkpoint(record, case_id, digest)) if stage_cache else None
        if cached is None:
            pending_jobs.append(job)
        else:
            by_id[case_id] = cached
            _log(f"  case {case_id} resumed ({len(by_id)}/{len(jobs)})")
    if workers > 1 and pending_jobs:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(_bake, job): job[0] for job in pending_jobs}
            for future in as_completed(futures):
                case_id = futures[future]
                record = future.result()
                _validate_case_checkpoint(record, case_id, digest)
                if stage_cache:
                    stage_cache.save("cases", case_id, record,
                                     lambda value, case_id=case_id: _validate_case_checkpoint(value, case_id, digest))
                by_id[case_id] = record
                _log(f"  case {case_id} baked ({len(by_id)}/{len(jobs)}, {time.perf_counter() - t:.0f}s)")
    elif pending_jobs:
        for job in pending_jobs:
            case_id = job[0]
            record = _bake(job)
            _validate_case_checkpoint(record, case_id, digest)
            if stage_cache:
                stage_cache.save("cases", case_id, record,
                                 lambda value, case_id=case_id: _validate_case_checkpoint(value, case_id, digest))
            by_id[case_id] = record
            _log(f"  case {case_id} baked ({len(by_id)}/{len(jobs)}, {time.perf_counter() - t:.0f}s)")
    artifacts = [by_id[case_id] for case_id in ids]     # catalog order, whatever the completion order
    timings["cases"] = time.perf_counter() - t

    t = time.perf_counter()
    bench = benchmark.build(artifacts, oracles.all_oracles(), learning_record, derived, __version__, digest)
    write_json(derived / "benchmark.json", bench)
    timings["benchmark"] = time.perf_counter() - t

    t = time.perf_counter()
    from .stages import studies
    _log(f"studies: ablations and the uncertainty seed study on {workers} worker(s)")
    studied: dict[str, dict[str, Any]] = {}
    pending_studies = []
    for case_id in ids:
        cached = stage_cache.load("studies", case_id,
                                  lambda record, case_id=case_id: _validate_study_checkpoint(record, case_id)) if stage_cache else None
        if cached is None:
            pending_studies.append(case_id)
        else:
            studied[case_id] = cached
            _log(f"  study {case_id} resumed ({len(studied)}/{len(ids)})")
    if workers > 1 and pending_studies:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(_study, case_id): case_id for case_id in pending_studies}
            for future in as_completed(futures):
                case_id = futures[future]
                record = future.result()
                _validate_study_checkpoint(record, case_id)
                if stage_cache:
                    stage_cache.save("studies", case_id, record,
                                     lambda value, case_id=case_id: _validate_study_checkpoint(value, case_id))
                studied[case_id] = record
                _log(f"  study {case_id} computed ({len(studied)}/{len(ids)})")
    elif pending_studies:
        for case_id in pending_studies:
            record = _study(case_id)
            _validate_study_checkpoint(record, case_id)
            if stage_cache:
                stage_cache.save("studies", case_id, record,
                                 lambda value, case_id=case_id: _validate_study_checkpoint(value, case_id))
            studied[case_id] = record
            _log(f"  study {case_id} computed ({len(studied)}/{len(ids)})")
    write_json(derived / "studies.json", studies.build([studied[case_id] for case_id in ids], __version__, digest))
    timings["studies"] = time.perf_counter() - t
    _log(f"studies done ({timings['studies']:.0f}s)")

    t = time.perf_counter()
    from .stages import real_samples
    # RS-05: the GeoMet samples in the soft porphyry's circuit, from the pinned tables in data/raw
    write_json(derived / "real_samples.json", real_samples.build(derived, __version__, digest))
    timings["real_samples"] = time.perf_counter() - t
    _log(f"real samples done ({timings['real_samples']:.0f}s)")

    t = time.perf_counter()
    # every catalog case is rewritten below; a case the catalog no longer has must not ship from an older bake
    produced = {artifact["case_id"] for artifact in artifacts}
    for folder in ("cases", "manifests"):
        for stale in sorted((derived / folder).glob("*.json")):
            if stale.stem not in produced and stale.name != "index.json":
                _log(f"  removing stale {folder}/{stale.name}")
                stale.unlink()
    entries = []
    for artifact in artifacts:
        rel = f"cases/{artifact['case_id']}.json"
        size, sha = write_json(derived / rel, artifact)
        nominal = artifact["variants"][0]["trace"]["metrics"]
        manifest = {
            "schema": "oreflow.manifest/v2", "case_id": artifact["case_id"], "category": artifact["category"],
            "family": artifact["family"], "title": artifact["title"], "engine_version": __version__, "contract_digest": digest,
            "artifact": {"path": rel, "bytes": size, "sha256": sha, "schema": artifact["schema"]},
            "variants": [v["id"] for v in artifact["variants"]],
            "nominal": {key: nominal[key] for key in HEADLINE},
            "kpis": {key: {"value": nominal[key], "range": list(r), "within": bool(r[0] <= nominal[key] <= r[1])}
                     for key, r in artifact["kpi_ranges"].items()},
        }
        write_json(derived / "manifests" / f"{artifact['case_id']}.json", manifest)
        entries.append({"case_id": artifact["case_id"], "category": artifact["category"], "family": artifact["family"],
                        "title": artifact["title"], "manifest_path": f"manifests/{artifact['case_id']}.json",
                        "artifact_path": rel, "variants": len(artifact["variants"])})
    index = {"schema": "oreflow.index/v2", "engine_version": __version__, "contract_digest": digest,
             "n_cases": len(entries), "n_variants": sum(e["variants"] for e in entries), "cases": entries}
    write_json(derived / "manifests" / "index.json", index)
    timings["manifests"] = time.perf_counter() - t

    t = time.perf_counter()
    _log("validation: artifact checks")
    errors = _checker().run(derived, models_dir, allow_reused_learning=reuse_learning is not None)
    timings["validation"] = time.perf_counter() - t
    validation = {"schema": "oreflow.validation/v2", "engine_version": __version__, "contract_digest": digest,
                  "passed": not errors, "errors": errors, "stages": list(STAGES), "workers": workers,
                  "seconds": timings, **({"learning_reused": True} if reuse_learning is not None else {})}
    write_json(derived / "validation.json", validation)
    if errors:
        raise SystemExit("bake failed validation:\n" + "\n".join(f"  - {e}" for e in errors[:50]))
    return validation


def main() -> None:
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "readiness":
        from .core import readiness
        document = readiness.compute(repo_root=REPO_ROOT, derived_root=DERIVED, models_dir=MODELS)
        readiness.write(DERIVED, document)
        print(f"oreflow readiness {document['product_version']}: {len(document['contracts'])} contracts")
        return
    parser = argparse.ArgumentParser(prog="oreflow.pipeline", description="Bake every OreFlow artifact.")
    parser.add_argument("--output", type=Path, help="sandbox derived directory (default data/derived)")
    parser.add_argument("--models", type=Path, help="sandbox models directory (default models)")
    parser.add_argument("--data-root", type=Path, help="external pinned raw-data cache root (or CAOS_DATA_ROOT)")
    parser.add_argument("--models-root", type=Path, help="external training/checkpoint root (or CAOS_MODELS_ROOT)")
    parser.add_argument("--workers", type=int, help="case worker processes (default half the cores, at most 12)")
    parser.add_argument("--learning-workers", type=int, choices=range(1, 5), default=1,
                        help="independent learning worker processes (1 to 4)")
    parser.add_argument("--checkpoint-dir", type=Path,
                        help="external checkpoints, accepted only for the identical source, contract and runtime")
    parser.add_argument("--stage-checkpoint-dir", type=Path,
                        help="external per-case/per-study checkpoints; identity- and hash-validated on resume")
    parser.add_argument("--reuse-learning", type=Path, help="development bakes only: take learning.json from this file; "
                        "the record is marked reused and cannot be committed")
    args = parser.parse_args()
    from .io.storage import resolve_root
    if args.data_root is not None:
        os.environ["CAOS_DATA_ROOT"] = str(resolve_root("CAOS_DATA_ROOT", args.data_root))
    if args.models_root is not None:
        os.environ["CAOS_MODELS_ROOT"] = str(resolve_root("CAOS_MODELS_ROOT", args.models_root))
    if args.reuse_learning is not None and args.output is None:
        parser.error("--reuse-learning writes a development bake and needs a sandbox --output")
    # joblib probes physical cores with a Windows tool that may be absent and falls back to logical cores
    warnings.filterwarnings("ignore", message="Could not find the number of physical cores", category=UserWarning)
    # a bake still running after four hours, well past a normal run (about one and a half), prints every thread's stack
    # once, so a stall shows its place; at 45 minutes it fired in every normal bake
    faulthandler.dump_traceback_later(4 * 60 * 60, exit=False)
    result = run_all(args.output, args.models, args.workers, args.reuse_learning,
                     learning_workers=args.learning_workers, checkpoint_dir=args.checkpoint_dir,
                     stage_checkpoint_dir=args.stage_checkpoint_dir)
    faulthandler.cancel_dump_traceback_later()
    print(f"oreflow bake {__version__}: stages {' -> '.join(STAGES)}; "
          + ", ".join(f"{k} {v:.0f}s" for k, v in result["seconds"].items()) + "; validation passed")
