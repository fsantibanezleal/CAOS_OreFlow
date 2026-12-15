#!/usr/bin/env python3
"""Validate the shipped OreFlow artifacts (Contract 1 and Contract 2) without the scientific stack.

Standard library only, so CI runs it before any install (ADR-0074). It recomputes what can be
recomputed from the stored records instead of trusting them: the contract digest from the contract
file, every unit's mineral, species and water balance from the stored stream records along the
stored topology (PE-02), byte counts and SHA-256 of every artifact, and the internal consistency of
the kinetic, optimization, uncertainty, sensitivity and learning records.
Usage: python scripts/check_artifacts.py [--derived DIR] [--models DIR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONSTANTS = ROOT / "data-pipeline" / "pipeline" / "engine" / "data" / "constants.json"
# eight variants per case: six of the target mode and two of the cut mode (CM-06)
N_CASES, N_VARIANTS = 12, 96
BALANCE_TOLERANCE = 1e-9          # PE-02
KINETIC_MODELS = ["first_order", "kelsall", "klimpel", "gamma", "stretched_exponential"]
LEARNING_MODELS = ["ridge", "random_forest", "hist_gradient_boosting", "gaussian_process", "mlp"]
UNCERTAINTY_INPUT_ORDER = ("work_index", "head_grade", "liberation_size", "floatability")
BENCHMARK_METRICS = ("recovery_pct", "concentrate_grade", "head_grade", "recovered_primary_tph",
                     "specific_energy_total_kwh_t", "mill_power_kw", "p80_um", "water_intensity_m3_t")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sampling():
    """The bake's own generator and design (stdlib only), loaded from its file, not through the numpy package."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("oreflow_sampling", ROOT / "data-pipeline" / "pipeline" / "methods" / "sampling.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _constant(key: str):
    return _load(CONSTANTS)["constants"][key]["value"]


def _relative(a: float, b: float) -> float:
    scale = max(abs(a), abs(b))
    return abs(a - b) / scale if scale > 0.0 else 0.0


def check_uncertainty_design(unc: dict) -> list[str]:
    """Check LHS columns by their declared semantic order, independent of JSON object key order.

    Stage checkpoint envelopes use canonical sorted-key JSON for stable hashes. That serialization
    reorders ``inputs`` while the factor matrix columns retain ``inputs_for`` order. The input names
    are a contract, so sorting dictionary values silently compares different columns.
    """
    errors: list[str] = []
    if unc.get("samples") != _constant("uncertainty.samples"):
        return ["uncertainty sample count"]
    if (unc.get("design") != "Latin hypercube" or unc.get("generator") != "SplitMix64"
            or unc.get("seed") != _constant("uncertainty.seed")):
        return ["uncertainty design, generator or seed"]
    inputs = unc.get("inputs", {})
    names = [name for name in UNCERTAINTY_INPUT_ORDER if name in inputs]
    if set(names) != set(inputs):
        return ["uncertainty input names"]
    widths = [float(inputs[name]["half_width"]) for name in names]
    unit = _sampling().latin_hypercube(int(unc["samples"]), len(widths), int(unc["seed"]))
    expected = [[(1.0 - w) + (2.0 * w) * u for w, u in zip(widths, row)] for row in unit]
    if expected != unc.get("factors"):
        errors.append("uncertainty factors are not the declared design")
    return errors


def _finite(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def contract_digest(document: dict) -> str:
    body = json.dumps({k: v for k, v in document.items() if k != "digest"}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def check_contract(derived: Path) -> tuple[list[str], str | None]:
    errors: list[str] = []
    path = derived / "contract" / "operating_contract.json"
    if not path.is_file():
        return [f"missing {path.name}"], None
    contract = _load(path)
    digest = contract.get("digest")
    if contract.get("schema") != "oreflow.contract/v1":
        errors.append("contract schema")
    if contract_digest(contract) != digest:
        errors.append("contract digest does not match its content")
    if len(contract.get("cases", {})) != N_CASES:
        errors.append("contract case coverage")
    probes_path = derived / "contract" / "contract_probes.json"
    if not probes_path.is_file() or _load(probes_path).get("digest") != digest:
        errors.append("contract probes missing or built from another contract")
    return errors, digest


def recheck_balance(trace: dict) -> float:
    """Worst relative closure over every unit and the whole circuit, from the stored records only."""
    streams = trace["streams"]
    units = trace["metric_units"]
    minerals = sorted({m for s in streams.values() for m in s["minerals_tph"]})
    species = sorted({sp for s in streams.values() for sp in s["grades"]})
    divisor = {sp: (100.0 if units.get(f"concentrate_{sp}") == "%" else 1.0e6) for sp in species}

    def closure(inputs: list[dict], outputs: list[dict], water_added: float) -> float:
        worst = _relative(sum(s["water_tph"] for s in inputs) + water_added, sum(s["water_tph"] for s in outputs))
        for m in minerals:
            worst = max(worst, _relative(sum(s["minerals_tph"].get(m, 0.0) for s in inputs),
                                         sum(s["minerals_tph"].get(m, 0.0) for s in outputs)))
        for sp in species:
            flow = lambda group: sum(s["solids_tph"] * s["grades"].get(sp, 0.0) / divisor[sp] for s in group)  # noqa: E731
            worst = max(worst, _relative(flow(inputs), flow(outputs)))
        return worst

    worst = 0.0
    for unit in trace["topology"]:
        worst = max(worst, closure([streams[n] for n in unit["inputs"]], [streams[n] for n in unit["outputs"]],
                                   unit["water_added_tph"]))
    products = [streams[n] for n in trace["concentrates"] + trace["tails"]]
    added = sum(unit["water_added_tph"] for unit in trace["topology"])
    return max(worst, closure([streams["crusher_feed"]], products, added))


def check_variant(case_id: str, family: str, variant: dict) -> list[str]:
    errors: list[str] = []
    where = f"{case_id}:{variant.get('id')}"
    trace = variant.get("trace", {})
    if trace.get("schema") != "oreflow.trace/v2":
        return [f"{where}: trace schema"]
    if not all(_finite(v) for v in trace["metrics"].values()):
        errors.append(f"{where}: non-finite metric")
    if any(f["code"] in ("negative_mass", "non_finite_output") for f in trace["flags"]):
        errors.append(f"{where}: engine flag {[f['code'] for f in trace['flags']]}")
    recomputed = recheck_balance(trace)
    if recomputed > BALANCE_TOLERANCE or trace["balance"]["max_relative_error"] > BALANCE_TOLERANCE:
        errors.append(f"{where}: balance {recomputed:.2e} recomputed, {trace['balance']['max_relative_error']:.2e} stored")
    kinetics = trace["methods"]["kinetics"]
    if family == "magnetic":
        if kinetics.get("status") != "not_applicable":
            errors.append(f"{where}: kinetics should be not applicable")
    else:
        if [m["id"] for m in kinetics.get("models", [])] != KINETIC_MODELS:
            errors.append(f"{where}: kinetic model set")
        exact = kinetics.get("bank", {}).get("exact_true_flotation_pct", float("nan"))
        for m in kinetics.get("models", []):
            if not m["converged"]:
                errors.append(f"{where}: kinetic fit {m['id']} did not converge")
            if abs(m["lumping_error_pct"] - (m["bank_projection_pct"] - exact)) > 1e-9:
                errors.append(f"{where}: kinetic lumping error {m['id']}")
    methods = variant.get("methods", {})
    opt = methods.get("optimization", {})
    if opt.get("status") == "optimal":
        optimum = opt.get("optimum") or {}
        limits = {"grade": opt["constraints"]["grade"]["minimum"], "power": opt["constraints"]["power"]["maximum_kw"],
                  "water": opt["constraints"].get("water", {}).get("maximum_m3_t")}
        if not optimum.get("feasible"):
            errors.append(f"{where}: optimum reported but not feasible")
        for name, slack in optimum.get("slacks", {}).items():
            if limits.get(name) and slack / limits[name] < -_constant("optimization.feasibility_tolerance"):
                errors.append(f"{where}: optimum violates {name}")
    elif opt.get("status") == "infeasible":
        if opt.get("optimum") is not None or "least_violating" not in opt:
            errors.append(f"{where}: infeasible record shape")
    else:
        errors.append(f"{where}: optimization status {opt.get('status')}")
    # OP-02, OP-07: the method and its weights are declared, every start says why it stopped, and the weight path
    # holds the declared weights in order
    expected_method = "bs1-surrogate-screened-gps" if opt.get("screened") else "gps-progressive-barrier"
    if opt.get("method") != expected_method:
        errors.append(f"{where}: optimization method {opt.get('method')}")
    weights = opt.get("weights", {})
    if weights.get("recovered_metal") != _constant("optimization.weight_default") or abs(weights.get("recovered_metal", 0.0) + weights.get("energy", 0.0) - 1.0) > 1e-12:
        errors.append(f"{where}: optimization weights")
    if any(s.get("stop") not in ("mesh", "budget") for s in opt.get("starts", [])):
        errors.append(f"{where}: a start without a declared stop")
    if [s.get("weight") for s in opt.get("path", [])] != _constant("optimization.weight_path"):
        errors.append(f"{where}: optimization weight path")
    # OP-05, OP-06: the bake's record is screened, every start carries its screen counts and proposals, and the same
    # starts without the screen are recorded, so the saving is a record
    cut_mode = float(variant.get("point", {}).get("d50c_um", 0.0)) > 0.0
    if cut_mode:
        if opt.get("screened") is not False or opt.get("unscreened_reason") != "cut_mode":
            errors.append(f"{where}: a cut-mode record must run without the screen and say why")
    elif opt.get("screened") is not True or opt.get("screen_bound_pct") != _constant("optimization.screen_half_width_pct"):
        errors.append(f"{where}: optimization record not screened")
    else:
        columns = opt.get("proposal_columns", [])
        for s in opt.get("starts", []):
            sc = s.get("screen", {})
            if (sc.get("iterations") != s.get("iterations") or sc.get("proposed") != len(sc.get("proposals", []))
                    or sc["rejected"]["guard"] + sc["rejected"]["interval"] > sc.get("screened", -1)
                    or any(len(row) != len(columns) for row in sc.get("proposals", []))):
                errors.append(f"{where}: a start's screen record")
                break
        plain = opt.get("without_screen") or {}
        # the starts share one cache, so their evaluations add up to the run's
        if (len(plain.get("starts", [])) != len(opt.get("starts", [])) or sum(plain.get("starts", [])) != plain.get("evaluations")
                or sum(s.get("evaluations", 0) for s in opt.get("starts", [])) != opt.get("evaluations")):
            errors.append(f"{where}: evaluation counts with and without the screen")
    unc = methods.get("uncertainty", {})
    # UQ-04: factor columns follow the declared semantic input order, not serialized JSON key order.
    errors.extend(f"{where}: {error}" for error in check_uncertainty_design(unc))
    # E-01: draws with no steady state are counted by code, and the outputs hold exactly the solved draws
    refused = unc.get("refused")
    solved = int(unc.get("samples", 0)) - sum((refused or {}).values())
    if not isinstance(refused, dict) or any(code not in ("power_unreachable_at_cut", "circulating_load_above_bound") for code in refused):
        errors.append(f"{where}: uncertainty refused draws not recorded by code")
    for name, out in unc.get("outputs", {}).items():
        if not out["p05"] <= out["p50"] <= out["p95"]:
            errors.append(f"{where}: quantile order {name}")
        if len(out.get("values", [])) != solved:
            errors.append(f"{where}: {name} holds {len(out.get('values', []))} values for {solved} solved draws")
    if any(not 0.0 <= p <= 1.0 for p in unc.get("probabilities", {}).values()):
        errors.append(f"{where}: probability outside [0, 1]")
    has_sobol = "sensitivity" in methods
    if has_sobol != (variant["id"] == "nominal"):
        errors.append(f"{where}: Sobol record belongs to the nominal variant only")
    return errors


def check_cases(derived: Path, version: str, digest: str | None) -> list[str]:
    errors: list[str] = []
    index_path = derived / "manifests" / "index.json"
    if not index_path.is_file():
        return ["missing manifests/index.json"]
    index = _load(index_path)
    if index.get("schema") != "oreflow.index/v2" or index.get("n_cases") != N_CASES or index.get("n_variants") != N_VARIANTS:
        errors.append(f"index coverage {index.get('n_cases')} cases, {index.get('n_variants')} variants")
    if index.get("engine_version") != version or index.get("contract_digest") != digest:
        errors.append("index engine version or contract digest")
    for entry in index.get("cases", []):
        manifest_path = derived / entry["manifest_path"]
        if not manifest_path.is_file():
            errors.append(f"missing manifest {entry['manifest_path']}")
            continue
        manifest = _load(manifest_path)
        artifact_path = derived / manifest["artifact"]["path"]
        if not artifact_path.is_file():
            errors.append(f"missing artifact {manifest['artifact']['path']}")
            continue
        data = artifact_path.read_bytes()
        if len(data) != manifest["artifact"]["bytes"] or hashlib.sha256(data).hexdigest() != manifest["artifact"]["sha256"]:
            errors.append(f"byte or hash drift {manifest['artifact']['path']}")
        artifact = json.loads(data.decode("utf-8"))
        if artifact.get("schema") != "oreflow.case/v2" or artifact.get("engine_version") != version \
                or artifact.get("contract_digest") != digest:
            errors.append(f"{entry['case_id']}: artifact schema, version or contract")
        variants = artifact.get("variants", [])
        per_case = N_VARIANTS // N_CASES
        if len(variants) != per_case or len({v["id"] for v in variants}) != per_case or variants[0]["id"] != "nominal"                 or [v["id"] for v in variants[-2:]] != ["cut_nominal", "cut_finer"]:
            errors.append(f"{entry['case_id']}: variant coverage")
        for variant in variants:
            errors += check_variant(entry["case_id"], artifact["family"], variant)
    # a file the index does not list would still be copied into the site: stale bakes fail here
    listed = {"cases": {entry["artifact_path"] for entry in index.get("cases", [])},
              "manifests": {entry["manifest_path"] for entry in index.get("cases", [])} | {"manifests/index.json"}}
    for folder, expected in listed.items():
        for path in sorted((derived / folder).glob("*.json")):
            if f"{folder}/{path.name}" not in expected:
                errors.append(f"stray artifact {folder}/{path.name}: not in the index")
    return errors


def check_learning_cohorts(record: dict) -> list[str]:
    """Recompute conditional denominators and fair comparisons from every persisted fold."""
    errors = []

    def safe_seed(value) -> bool:
        # Match JSON/JavaScript safe integers, excluding booleans and coercions.
        return (isinstance(value, (int, float)) and not isinstance(value, bool)
                and 0 <= value <= 2**53 - 1 and value == int(value))

    try:
        base = record["design"]["seed"]
        offsets = record["settings"]["mlp_seed_offsets"]
        declared = record["mlp_seeds"]["seeds"]
    except (KeyError, TypeError, IndexError):
        return ["learning planned seed inventory: require design.seed, settings.mlp_seed_offsets and mlp_seeds.seeds"]
    if (not safe_seed(base) or not isinstance(offsets, list) or not offsets or not all(safe_seed(v) for v in offsets)
            or len(set(offsets)) != len(offsets) or not isinstance(declared, list) or not declared
            or not all(safe_seed(v) for v in declared)):
        return ["learning planned seed inventory: require a nonnegative safe-integer base, unique offsets and seed IDs"]
    expected_seeds = [base + offset for offset in offsets]
    if not all(safe_seed(seed) for seed in expected_seeds):
        return ["learning planned seed inventory: design.seed plus every offset must remain a safe integer"]
    if declared != expected_seeds:
        errors.append(f"learning planned seed inventory: expected ordered IDs {expected_seeds}, found {declared}")
    groups = record.get("transfer_groups", {})
    loco = record.get("leave_one_case_out", [])
    transfer = record.get("leave_one_group_out", []) + [
        {**fold, "held_out_group": groups.get(fold.get("held_out"))} for fold in loco
        if list(groups.values()).count(groups.get(fold.get("held_out"))) == 1]

    def same(actual, expected) -> bool:
        return actual is None if expected is None else (
            _finite(actual) and math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-10))

    try:
        planned = record["design"]["cases"]
        if len(set(planned)) != len(planned) or set(groups) != set(planned) or (
                [fold["held_out"] for fold in loco] != planned):
            errors.append("learning planned case membership")
        memberships = {group: [case for case in planned if groups[case] == group] for group in dict.fromkeys(groups.values())}
        expected_groups = {group: members for group, members in memberships.items() if len(members) > 1 and len(memberships) > 1}
        actual_groups = record["leave_one_group_out"]
        if [fold["held_out_group"] for fold in actual_groups] != list(expected_groups):
            errors.append("learning planned group membership")
        per_case = record["design"]["per_case"]
        if record["design"]["rows"] != len(planned) * per_case:
            errors.append("learning design row coverage")
        for fold in loco + actual_groups:
            members = [fold["held_out"]] if "held_out" in fold else expected_groups.get(fold["held_out_group"], [])
            if "held_out_group" in fold and fold["cases"] != members:
                errors.append("learning planned group case membership")
            if fold["test_rows"] != len(members) * per_case or fold["train_rows"] + fold["test_rows"] != record["design"]["rows"]:
                errors.append("learning planned fold rows")
        for name, key, prefix, folds in (("leave_one_case_out", "held_out", "loco", loco),
                                          ("transfer", "held_out_group", "transfer", transfer)):
            if len({fold[key] for fold in folds}) != len(folds):
                errors.append(f"learning {name}: duplicate folds")
            for target in record["targets"]:
                common = [fold for fold in folds if all(fold["models"][model][target]["valid_for_scoring"] for model in LEARNING_MODELS)]
                cohort = record["common_cohorts"][name][target]
                if cohort["attempted"] != len(folds) or cohort["folds"] != [fold[key] for fold in common] or (
                        cohort["excluded"] != [fold[key] for fold in folds if fold not in common]):
                    errors.append(f"learning {name}/{target}: common cohort membership")
                for model in LEARNING_MODELS:
                    scores = [fold["models"][model][target] for fold in folds]
                    accepted = [score for score in scores if score["valid_for_scoring"]]
                    summary = record["summary"][model][target]
                    if summary[f"{prefix}_folds"] != {"attempted": len(scores), "scored": len(accepted), "rejected": len(scores) - len(accepted)}:
                        errors.append(f"learning {name}/{target}/{model}: conditional denominator")
                    for suffix, metric, aggregate in (("rmse_mean", "rmse", statistics.mean), ("rmse_max", "rmse", max),
                                                       ("r2_median", "r2", statistics.median)):
                        expected = aggregate([score[metric] for score in accepted]) if accepted else None
                        if not same(summary[f"{prefix}_{suffix}"], expected):
                            errors.append(f"learning {name}/{target}/{model}: conditional {suffix}")
                    for metric, aggregate in (("rmse", statistics.mean), ("r2", statistics.median)):
                        expected = aggregate([fold["models"][model][target][metric] for fold in common]) if common else None
                        suffix = "mean" if metric == "rmse" else "median"
                        if not same(cohort["models"][model][f"{metric}_{suffix}"], expected):
                            errors.append(f"learning {name}/{target}/{model}: matched {metric}")
                    for fold, score in zip(folds, scores):
                        evaluation = score["evaluation"]
                        expected_fold = fold.get("held_out", fold[key])
                        expected_protocol = "leave_one_case_out" if "held_out" in fold else "transfer"
                        if evaluation["method"] != model or evaluation["target"] != target or evaluation["fold"] != expected_fold or (
                                evaluation["seed"] != record["design"]["seed"]) or score["rows"] != fold["test_rows"] or (
                                evaluation["protocol"] != expected_protocol):
                            errors.append(f"learning {name}/{target}/{model}: score evaluation identity")
        seeds = record["mlp_seeds"]
        if len(set(seeds["seeds"])) != len(seeds["seeds"]) or not seeds["seeds"] or seeds["seeds"][0] != record["design"]["seed"]:
            errors.append("learning planned seed identity")
        seed_folds = list(seeds["scores"])
        if seed_folds != ["interpolation"] + [fold["held_out"] for fold in loco]:
            errors.append("learning seed fold coverage")
        for fold in seed_folds:
            for target in record["targets"]:
                scores = seeds["scores"][fold][target]
                if len(scores) != len(seeds["seeds"]):
                    errors.append("learning seed count")
                for seed, score in zip(seeds["seeds"], scores):
                    if score["evaluation"] != {"method": "mlp", "target": target, "protocol": (
                            "interpolation" if fold == "interpolation" else "leave_one_case_out"), "fold": fold, "seed": seed}:
                        errors.append(f"learning seed/{fold}/{target}: evaluation identity")
        for target in record["targets"]:
            summary = seeds["summary"][target]
            if summary["interpolation_rmse"] != [score["rmse"] for score in seeds["scores"]["interpolation"][target]] or (
                    set(summary["loco_rmse_by_case"]) != set(planned)):
                errors.append(f"learning seed/{target}: interpolation or case summary")
            expected_means, expected_medians, expected_counts = [], [], []
            for index in range(len(seeds["seeds"])):
                scores = [seeds["scores"][case][target][index] for case in planned]
                accepted = [score for score in scores if score["valid_for_scoring"]]
                expected_means.append(statistics.mean(score["rmse"] for score in accepted) if accepted else None)
                expected_medians.append(statistics.median(score["r2"] for score in accepted) if accepted else None)
                expected_counts.append({"attempted": len(scores), "scored": len(accepted), "rejected": len(scores) - len(accepted)})
            for metric, expected in (("loco_rmse_mean", expected_means), ("loco_r2_median", expected_medians)):
                actual = summary[metric]
                if len(actual) != len(expected) or any(not same(a, b) for a, b in zip(actual, expected)):
                    errors.append(f"learning seed/{target}: conditional {metric}")
            if summary["loco_folds"] != expected_counts:
                errors.append(f"learning seed/{target}: conditional denominator")
            for case in planned:
                if summary["loco_rmse_by_case"][case] != [score["rmse"] for score in seeds["scores"][case][target]]:
                    errors.append(f"learning seed/{target}/{case}: null or RMSE summary")
            if "seeds" in record["summary"]["mlp"][target] and record["summary"]["mlp"][target]["seeds"] != summary:
                errors.append(f"learning seed/{target}: copied model summary")
    except (KeyError, TypeError, ValueError, IndexError, AttributeError) as exc:
        errors.append(f"learning cohort structure: {exc}")
    return errors


def check_learning(derived: Path, models: Path, version: str, digest: str | None, allow_reused: bool = False) -> list[str]:
    path = derived / "learning.json"
    if not path.is_file():
        return ["missing learning.json"]
    record = _load(path)
    errors: list[str] = []
    # Load the same stdlib-only range validator that scoring uses, without importing the training stack.
    import importlib.util

    spec = importlib.util.spec_from_file_location("oreflow_observable", ROOT / "data-pipeline" / "pipeline" / "methods" / "observable.py")
    observable = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(observable)
    errors.extend(observable.record_findings(record))
    errors.extend(check_learning_cohorts(record))
    if record.get("schema") != "oreflow.learning/v2" or record.get("models") != LEARNING_MODELS:
        errors.append("learning schema or model set")
    if record.get("engine_version") != version or record.get("contract_digest") != digest:
        errors.append("learning record belongs to another engine version or contract")
    # a development bake reuses an earlier learned lane (pipeline --reuse-learning); only a full bake may ship
    if record.get("reused") and not allow_reused:
        errors.append("learning record was reused by a development bake; committed records come from a full bake")
    if not record.get("identity", {}).get("hist_gradient_boosting", "").endswith("HistGradientBoostingRegressor"):
        errors.append("gradient boosting is not HistGradientBoostingRegressor")
    folds = record.get("leave_one_case_out", [])
    if len(folds) != N_CASES or len({f["held_out"] for f in folds}) != N_CASES:
        errors.append("leave-one-case-out coverage")
    guard = record.get("guard", {})
    if not (_finite(guard.get("threshold")) and 0.0 <= guard.get("false_alarm_rate", -1) <= 1.0
            and 0.0 <= guard.get("false_accept_rate", -1) <= 1.0):
        errors.append("guard threshold or rates")
    for target in record.get("targets", []):
        gp = record.get("interpolation", {}).get("models", {}).get("gaussian_process", {}).get(target, {})
        if not 0.0 <= gp.get("coverage_95", -1) <= 1.0:
            errors.append(f"GP coverage {target}")
    tolerance = _constant("learning.onnx_tolerance")
    for export in record.get("final", {}).get("exports", {}).values():
        file = models / export["path"]
        if not file.is_file() or file.stat().st_size != export["bytes"] or export["max_abs_difference"] > tolerance:
            errors.append(f"ONNX export {export['path']}")
    # OP-05: the optimizer's screen, exported with the networks and checked against scikit-learn at export
    screen = record.get("final", {}).get("exports", {}).get("screen")
    if screen is None and not record.get("reused"):
        errors.append("the learning record has no screen export")
    screen_file = models / "process_screen.json"
    if not screen_file.is_file():
        errors.append("missing models/process_screen.json")
    else:
        gp = json.loads(screen_file.read_text(encoding="utf-8"))["gp"]
        cholesky = models / gp["cholesky"]["file"]
        if gp["cholesky"]["values"] != gp["rows"] * (gp["rows"] + 1) // 2 or not cholesky.is_file() or cholesky.stat().st_size != 8 * gp["cholesky"]["values"]:
            errors.append("screen Cholesky factor size")
        if screen is not None and (screen["gp_max_abs_difference"] > _constant("learning.gp_export_tolerance") or screen["cholesky"]["bytes"] != cholesky.stat().st_size):
            errors.append("screen export check")
    return errors


def check_benchmark(derived: Path, version: str, digest: str | None) -> list[str]:
    path = derived / "benchmark.json"
    if not path.is_file():
        return ["missing benchmark.json"]
    b = _load(path)
    errors: list[str] = []
    if b.get("schema") != "oreflow.benchmark/v2" or b.get("case_count") != N_CASES or b.get("variant_count") != N_VARIANTS:
        errors.append("benchmark schema or coverage")
    if b.get("engine_version") != version or b.get("contract_digest") != digest:
        errors.append("benchmark engine version or contract digest")
    o = b.get("oracles", {})
    checks = [o.get("molycop", {}).get("within_tolerance"), o.get("gmg", {}).get("within_tolerance"),
              o.get("laplante", {}).get("rising"), o.get("laplante", {}).get("diminishing"),
              o.get("laplante", {}).get("grg_above_ore_without_gravity"), o.get("zandrivierspoort", {}).get("finer_grind_raises_grade")]
    if not all(checks):
        errors.append("an oracle check failed")
    # the benchmark links the measured lanes it was built beside. A 0.06.000 candidate whose sandbox lacked the
    # lanes' records left both links null, and its validation, re-run after the records were added, passed
    for lane, (name, schema) in {"particles": ("hzdr_particle_benchmark.json", "oreflow.particle-benchmark/v1"),
                                 "geomet": ("geomet_lct_benchmark.json", "oreflow.geomet-lct/v1")}.items():
        link = (b.get("lanes") or {}).get(lane) or {}
        source = derived / "source" / name
        if link.get("path") != name or link.get("schema") != schema or not source.is_file() or _load(source).get("schema") != schema:
            errors.append(f"benchmark lane {lane} is not linked to source/{name}")
    # the per-variant summaries the Compare view plots must be the case artifacts' own metrics
    for case in b.get("cases", []):
        artifact_path = derived / "cases" / f"{case.get('case_id')}.json"
        if not artifact_path.is_file():
            errors.append(f"benchmark case without an artifact: {case.get('case_id')}")
            continue
        variants = _load(artifact_path).get("variants", [])
        if set(case.get("variants", {})) != {v["id"] for v in variants}:
            errors.append(f"benchmark variant coverage: {case.get('case_id')}")
            continue
        for v in variants:
            row = case["variants"][v["id"]]
            for key in BENCHMARK_METRICS:
                if row.get(key) != v["trace"]["metrics"].get(key):
                    errors.append(f"benchmark {case['case_id']}:{v['id']} {key} differs from the case artifact")
            errors.extend(_benchmark_optimization(b, case["case_id"], v))
    return errors


def _benchmark_optimization(b: dict, case_id: str, variant: dict) -> list[str]:
    """OP-11: the optimizer summary the pages quote is the case record's own: its status, evaluations, the screen's
    counts and the weight path."""
    row = (b.get("optimization") or {}).get(case_id, {}).get(variant["id"])
    record = variant["methods"]["optimization"]
    where = f"benchmark optimization {case_id}:{variant['id']}"
    if row is None:
        return [f"{where} is missing"]
    errors = []
    if (row.get("status"), row.get("evaluations"), row.get("screened")) != (record["status"], record["evaluations"], bool(record.get("screened"))):
        errors.append(f"{where}: status, evaluations or screened differ from the case record")
    if record.get("screened"):
        columns = record["proposal_columns"]
        engine = columns.index("engine_recovery_pct")
        proposed = sum(1 for start in record["starts"] for p in start["screen"]["proposals"] if p[engine] is not None)
        expected = (record["without_screen"]["evaluations"], sum(start["screen"]["screened"] for start in record["starts"]), proposed,
                    sum(start["screen"]["improved"] for start in record["starts"]))
        if (row.get("evaluations_without_screen"), row.get("screened_candidates"), row.get("proposed"), row.get("improved")) != expected:
            errors.append(f"{where}: the screen's counts differ from the case record")
    elif any(key in row for key in ("evaluations_without_screen", "screened_candidates", "proposed", "improved")):
        errors.append(f"{where}: an unscreened search carries screen counts")
    path = [(s["weight"], s["status"], s["recovered_tph"], s["energy_kwh_t"]) for s in record.get("path", [])]
    if [(s.get("weight"), s.get("status"), s.get("recovered_tph"), s.get("energy_kwh_t")) for s in row.get("path", [])] != path:
        errors.append(f"{where}: the weight path differs from the case record")
    return errors


def check_studies(derived: Path, version: str, digest: str | None) -> list[str]:
    """AB-01 to AB-03: the ablations and the uncertainty seed study of every nominal state."""
    path = derived / "studies.json"
    if not path.is_file():
        return ["missing studies.json"]
    st = _load(path)
    errors: list[str] = []
    if st.get("schema") != "oreflow.studies/v1" or st.get("engine_version") != version or st.get("contract_digest") != digest:
        errors.append("studies schema, engine version or contract digest")
    switches = {"entrainment", "composite_classes", "cleaner_recirculation", "regrind", "gravity_bleed"}
    if set(st.get("switches", {})) != switches:
        errors.append(f"studies switches {sorted(st.get('switches', {}))}")
    index = _load(derived / "manifests" / "index.json")
    seeds = _constant("studies.seed_study_seeds")
    for case in index.get("cases", []):
        cid = case["case_id"]
        entry = st.get("cases", {}).get(cid)
        if entry is None:
            errors.append(f"studies: no entry for {cid}")
            continue
        # every switch is on in the committed case record: the flag of the one engine switch is at its default
        flotation = _load(derived / "cases" / f"{cid}.json")["definition"]["plant"].get("flotation")
        if flotation is not None and flotation.get("cleaner_tail_to_rougher") is not True:
            errors.append(f"studies: {cid} case record has cleaner recirculation off")
        ablations = entry.get("ablations", {})
        if set(ablations) != switches:
            errors.append(f"studies: {cid} ablations {sorted(ablations)}")
        for name, rec in ablations.items():
            if rec.get("status") == "not_applicable":
                if set(rec) != {"status"}:
                    errors.append(f"studies: {cid}:{name} not applicable but carries values")
                continue
            if rec.get("status") != "computed" or not rec.get("balance", 1.0) <= BALANCE_TOLERANCE:
                errors.append(f"studies: {cid}:{name} status or balance")
                continue
            for key, delta in rec["delta"].items():
                if abs(delta - (rec["off"][key] - rec["on"][key])) > 1e-9 * max(1.0, abs(rec["on"][key])):
                    errors.append(f"studies: {cid}:{name} delta of {key}")
        seed_study = entry.get("seed_study", {})
        per_seed = seed_study.get("per_seed", [])
        if seed_study.get("seeds") != seeds or [r.get("seed") for r in per_seed] != seeds or len(set(seeds)) != len(seeds):
            errors.append(f"studies: {cid} seed study seeds")
        if seed_study.get("samples") != _constant("uncertainty.samples") or seed_study.get("generator") != "SplitMix64":
            errors.append(f"studies: {cid} seed study design")
        if per_seed:
            p = [r["all_constraints"] for r in per_seed]
            if abs(seed_study["spread"]["all_constraints"] - (max(p) - min(p))) > 1e-12:
                errors.append(f"studies: {cid} seed study spread")
    return errors


def check_particles(derived: Path, models: Path) -> list[str]:
    errors: list[str] = []
    path = derived / "source" / "hzdr_particle_benchmark.json"
    if not path.is_file() or not (models / "particle_mlp.onnx").is_file():
        return ["missing HZDR particle benchmark or its ONNX model"]
    particle = _load(path)
    protocol = particle.get("protocol", {})
    if particle.get("schema") != "oreflow.particle-benchmark/v1":
        errors.append("particle benchmark schema")
    if (protocol.get("train_rows"), protocol.get("test_rows")) != (68008, 29147):
        errors.append("particle train/test population")
    if len(protocol.get("features", [])) != 4 or len(particle.get("standardization", {}).get("mean", [])) != 4:
        errors.append("particle feature standardization")
    cases = particle.get("cases", [])
    if len(cases) != 4 or {case.get("case") for case in cases} != {"1", "2", "3", "4"}:
        errors.append("particle case coverage")
    for case in cases:
        if case.get("test_rows", 0) + case.get("excluded_test_rows", 0) != 29147:
            errors.append(f"particle comparable population: {case.get('case')}")
        for model_id in ("published_reference", "l1_logistic", "particle_mlp"):
            model = case.get("models", {}).get(model_id, {})
            if not all(_finite(model.get(metric, float("nan"))) for metric in ("rmse", "mae", "bias")):
                errors.append(f"particle metric: {case.get('case')}:{model_id}")
            thresholds = model.get("thresholds", [])
            if len(thresholds) != 101 or any(abs(row["threshold"] - i / 100) > 1e-9 for i, row in enumerate(thresholds)):
                errors.append(f"particle thresholds: {case.get('case')}:{model_id}")
            elif any(thresholds[i + 1][field] > thresholds[i][field] + 1e-5 for field in ("selected_fraction", "expected_recovery")
                     for i in range(100)):
                errors.append(f"nonmonotone particle threshold: {case.get('case')}:{model_id}")
            if sum(row.get("count", 0) for row in model.get("calibration", [])) != case.get("test_rows"):
                errors.append(f"particle calibration population: {case.get('case')}:{model_id}")
    return errors


def check_geomet(derived: Path) -> list[str]:
    errors: list[str] = []
    path = derived / "source" / "geomet_lct_benchmark.json"
    if not path.is_file():
        return ["missing measured GeoMet LCT benchmark"]
    geomet = _load(path)
    source = geomet.get("source", {})
    models = {"train_mean", "ridge", "random_forest", "gaussian_process"}
    if geomet.get("schema") != "oreflow.geomet-lct/v1" or (source.get("raw_rows"), source.get("usable_rows"), source.get("holes")) != (53, 52, 29):
        errors.append("GeoMet source population or schema")
    if source.get("sha256") != "e7968c250c1ccc17b63da6d9624473dd92b32a7ba8d8772e70070a0115e42eda":
        errors.append("GeoMet source SHA256")
    for name, n_folds in (("hole", 5), ("zone", 3)):
        protocol = geomet.get("protocols", {}).get(name, {})
        if len(protocol.get("folds", [])) != n_folds or len(protocol.get("rows", [])) != 52:
            errors.append(f"GeoMet {name} coverage")
        if set(protocol.get("scores", {})) != models:
            errors.append(f"GeoMet {name} model matrix")
        for model in protocol.get("scores", {}).values():
            if not all(_finite(model.get(key, float("nan"))) for key in ("mae_pp", "rmse_pp", "bias_pp", "r2")):
                errors.append(f"GeoMet {name} invalid score")
        for row in protocol.get("rows", []):
            if set(row.get("predictions_pct", {})) != models:
                errors.append(f"GeoMet {name} incomplete prediction")
        boot = protocol.get("paired_bootstrap", {})
        if boot.get("unit") != "complete hole" or len(boot.get("rmse_differences", {})) != 6:
            errors.append(f"GeoMet {name} paired bootstrap")
    return errors


def check_iron_plant(derived: Path) -> list[str]:
    """IS-01 to IS-04: the soft-sensor lane's committed artifact (the tests hold its rules on synthetic frames)."""
    path = derived / "source" / "iron_plant_soft_sensor.json"
    if not path.is_file():
        return ["missing iron-plant soft-sensor artifact"]
    a = _load(path)
    errors: list[str] = []
    q, s, protocol = a.get("quality", {}), a.get("source", {}), a.get("protocol", {})
    # M-04 (review of 2026-10-02): the AR(1) baseline on the previous laboratory hour, fitted in each window
    models = {"train_mean", "previous_lab", "ar1_previous_lab", "ridge", "random_forest", "hist_gradient_boosting",
              "ridge_with_previous_lab", "boosting_with_previous_lab", "ridge_lagged_sensors",
              "boosting_lagged_sensors", "ridge_lagged_with_previous_lab"}
    if a.get("schema") != "oreflow.iron-plant-soft-sensor/v1" or s.get("archive_sha256") != "fa1fb0c928d84366ec1bd315e0ed1380f5d5576525603458b49ea4cfe446d98e":
        errors.append("iron plant schema or archive pin")
    if (q.get("source_rows"), q.get("nominal_hours"), q.get("changing_lab_hours_excluded")) != (737453, 4097, 310):
        errors.append("iron plant population or exclusions")
    if len(protocol.get("features", [])) != 21 or {"date", "% Iron Concentrate", "% Silica Concentrate"} & set(protocol.get("features", [])):
        errors.append("iron plant features")
    folds = a.get("folds", [])
    if len(folds) != 3 or any(f.get("embargo_hours_min", 0) < 24.0 or set(f.get("scores", {})) != models for f in folds):
        errors.append("iron plant windows, embargo or model matrix")
    if set(a.get("pooled_scores", {})) != models:
        errors.append("iron plant pooled scores")
    # M-04: the paired day-block bootstrap comparisons and the share of hours whose assay repeats the previous one
    comparisons = a.get("comparisons", [])
    if not comparisons or any(set(c) < {"a", "b", "metric", "difference_pct_points", "interval_95"} or c["a"] not in models
                              or c["b"] not in models or len(c["interval_95"]) != 2
                              or not c["interval_95"][0] <= c["difference_pct_points"] <= c["interval_95"][1] for c in comparisons):
        errors.append("iron plant comparisons")
    share = a.get("repeated_assay_share")
    if not isinstance(share, (int, float)) or not 0.0 <= share <= 1.0:
        errors.append("iron plant repeated-assay share")
    # S-16: the held laboratory labels, the pairs that touch them, the same matrix without those pairs, and the mark
    # on every traced hour
    held = a.get("held_labels", {})
    pairs = protocol.get("pair_rows")
    if (not isinstance(held.get("run_hours_min"), int) or held.get("run_hours_min", 0) < 2
            or not 0 <= held.get("held_hours", -1) <= q.get("constant_lab_hours", 0)
            or held.get("repeated_both_assays_hours", 0) > held.get("repeated_label_hours", -1)
            or held.get("longest_run_hours", 0) < held.get("run_hours_min", 0)
            or held.get("pairs_touching", -1) + held.get("pairs_without", -1) != pairs
            or set(held.get("pooled_scores_without", {})) != models
            or len(held.get("comparisons_without", [])) != len(comparisons)):
        errors.append("iron plant held-label block")
    traced = [row for f in folds for row in f.get("trace", [])]
    if not traced or any(not isinstance(row.get("held"), bool) for row in traced):
        errors.append("iron plant traced hours carry no held mark")
    return errors


def check_real_samples(derived: Path, version: str, digest: str | None) -> list[str]:
    """RS-01 to RS-05: the GeoMet samples' record, with the Bond work index and the normative allocation recomputed
    here from what the record keeps."""
    path = derived / "real_samples.json"
    if not path.is_file():
        return ["missing real_samples.json"]
    r = _load(path)
    errors: list[str] = []
    if r.get("schema") != "oreflow.real_samples/v1" or r.get("engine_version") != version or r.get("contract_digest") != digest:
        errors.append("real samples schema, engine version or contract digest")
    tables = r.get("source", {}).get("tables", {})
    if tables.get("comminution", {}).get("sha256") != "972ebf9ebb2e3309280abb72ca142062bc0115281a0340eb1e8a5ceb97237527"             or tables.get("flotation", {}).get("sha256") != "e7968c250c1ccc17b63da6d9624473dd92b32a7ba8d8772e70070a0115e42eda":
        errors.append("real samples source pins")
    if (len(r.get("comminution", [])), len(r.get("samples", []))) != (60, 52) or len(r.get("excluded", [])) != 1:
        errors.append("real samples population")
    lab = _constant("bond.lab_constant")
    a, b = _constant("bond.lab_screen_exponent"), _constant("bond.lab_grindability_exponent")
    k, st = _constant("bond.coefficient"), _constant("units.short_ton_per_tonne")
    for c in r.get("comminution", []):
        wi = st * lab / (c["screen_um"] ** a * c["grindability_g_rev"] ** b * (k / math.sqrt(c["p80_um"]) - k / math.sqrt(c["f80_um"])))
        if abs(wi - c["work_index_kwh_t"]) > 1e-9 * wi:
            errors.append(f"real samples: Bond work index of comminution row {c['source_row']}")
            break
    for s in r.get("samples", []):
        where = f"real sample {s.get('id')}"
        shares = s.get("allocation", {}).get("copper_shares", {})
        if abs(sum(shares.values()) - 1.0) > 1e-12 or any(v < -1e-15 for v in s.get("allocation", {}).get("fractions", {}).values()):
            errors.append(f"{where}: allocation")
        if s.get("balance_error", 1.0) >= 1e-9:
            errors.append(f"{where}: balance")
        if s.get("point", {}).get("head_grade") != s.get("assays_pct", {}).get("Cu") or s.get("geomet_lane") is None:
            errors.append(f"{where}: point or lane join")
    return errors


def run(derived: Path, models: Path, allow_reused_learning: bool = False) -> list[str]:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    contract_errors, digest = check_contract(derived)
    return (contract_errors + check_cases(derived, version, digest)
            + check_learning(derived, models, version, digest, allow_reused_learning)
            + check_benchmark(derived, version, digest) + check_studies(derived, version, digest)
            + check_particles(derived, models) + check_geomet(derived) + check_iron_plant(derived)
            + check_real_samples(derived, version, digest))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--derived", type=Path, default=ROOT / "data" / "derived")
    parser.add_argument("--models", type=Path, default=ROOT / "models")
    args = parser.parse_args()
    errors = run(args.derived, args.models)
    if errors:
        print("ARTIFACT DRIFT:")
        print("\n".join(f"  - {error}" for error in errors[:200]))
        return 1
    print(f"ARTIFACTS OK: contract, {N_CASES} cases, {N_VARIANTS} variants with recomputed balances and method records; "
          "learning, benchmark, studies, HZDR particle and GeoMet lanes, real samples.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
