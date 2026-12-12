"""IS-01 to IS-04 and IS-06: the iron-plant soft-sensor lane, checked on its committed artifact and on small
synthetic frames; the tests never refit the lane or read the 184 MB CSV."""
from __future__ import annotations

import json
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import run_iron_plant as lane

ARTIFACT = Path(__file__).resolve().parents[1] / "data" / "derived" / "source" / "iron_plant_soft_sensor.json"


def _artifact() -> dict:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_release_artifact_validator_accepts_all_persisted_models():
    checker_path = Path(__file__).resolve().parents[1] / "scripts" / "check_artifacts.py"
    spec = importlib.util.spec_from_file_location("oreflow_check_artifacts", checker_path)
    assert spec is not None and spec.loader is not None
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)

    errors = checker.check_iron_plant(ARTIFACT.parents[1])
    assert errors == []


def _frame(hours: int, varying: set[int] = frozenset(), rows: int = 3) -> pd.DataFrame:
    """A minimal plant frame: ``rows`` 20-second rows per hour, 21 sensors, the two concentrate assays."""
    sensors = [f"sensor {k}" for k in range(21)]
    records = []
    start = pd.Timestamp("2017-03-10 01:00:00")
    for h in range(hours):
        for r in range(rows):
            row = {"date": start + pd.Timedelta(hours=h), **{s: float(h + k) for k, s in enumerate(sensors)},
                   "% Iron Concentrate": 65.0, lane.TARGET: 2.0 + 0.1 * h + (0.01 * r if h in varying else 0.0)}
            records.append(row)
    return pd.DataFrame(records)


def test_source_pinned_and_population(tmp_path):
    source, quality = _artifact()["source"], _artifact()["quality"]
    assert source["archive_sha256"] == lane.SOURCE_SHA256 and source["license"] == "CC0: Public Domain"
    assert (source["dataset_id"], source["version"]) == (6294, 1)
    assert (quality["source_rows"], quality["nominal_hours"]) == (737_453, 4_097)
    tampered = tmp_path / "archive.zip"
    tampered.write_bytes(b"not the archive")
    with pytest.raises(ValueError, match="checksum drift"):
        lane.source_archive(tampered)


def test_interpolated_hours_excluded():
    hours, quality = lane.prepare_hours(_frame(4, varying={2}))
    assert list(hours["constant_lab_label"]) == [True, True, False, True]
    assert quality["changing_lab_hours_excluded"] == 1 and quality["changing_lab_rows_excluded"] == 3
    # the sensors are hourly medians, not 20-second rows
    assert len(hours) == 4 and hours["source_rows"].tolist() == [3, 3, 3, 3]
    q = _artifact()["quality"]
    assert (q["changing_lab_hours_excluded"], q["changing_lab_rows_excluded"]) == (310, 55_800)


def test_features_and_pairs():
    assert set(lane.EXCLUDED) == {"date", "% Iron Concentrate", lane.TARGET}
    protocol = _artifact()["protocol"]
    assert len(protocol["features"]) == 21 and not set(protocol["features"]) & set(lane.EXCLUDED)
    hours, _ = lane.prepare_hours(_frame(5, varying={2}))
    pairs = lane.make_pairs(hours)
    # hour 0 predicts hour 1; hours 1 and 2 touch the interpolated hour 2; hour 3 predicts hour 4
    assert [d.hour for d in pairs.index] == [1, 4]
    assert pairs["target_next_hour_pct"].tolist() == pytest.approx([2.1, 2.4])
    assert protocol["pair_rows"] == 3_701
    # The t+1 label may use t and prior sensor hours, never t+1 or future observations.
    assert pd.isna(pairs.iloc[0]["lag1__sensor 0"])
    assert pairs.iloc[0]["sensor 0"] == pytest.approx(0.0)  # current hour, not the next-hour target
    assert pairs.iloc[1]["lag1__sensor 0"] == pytest.approx(2.0)
    assert pairs.iloc[1]["lag2__sensor 0"] == pytest.approx(1.0)


def test_held_labels_are_named_and_scored_apart():
    """S-16: a laboratory value repeated unchanged over three or more consecutive valid hours is a held run; the rule on
    a synthetic frame, then the record's counts and the scores with and without the pairs that touch a run."""
    frame = _frame(9)
    # hours 2, 3 and 4 share one label (a held run of three); hours 6 and 7 share one (a repeat, too short to be held)
    for h, value in ((3, None), (4, None), (7, None)):
        frame.loc[frame["date"] == frame["date"].min() + pd.Timedelta(hours=h), lane.TARGET] = None
    frame[lane.TARGET] = frame[lane.TARGET].ffill()
    hours, _ = lane.prepare_hours(frame)
    held, counts = lane.held_runs(hours)
    assert [d.hour for d in held.index[held.to_numpy()]] == [3, 4, 5]
    assert (counts["repeated_label_hours"], counts["held_runs"], counts["held_hours"], counts["longest_run_hours"]) == (3, 1, 3, 3)
    assert counts["longest_run_first_hour"] == "2017-03-10 03:00:00" and counts["longest_run_silica_pct"] == pytest.approx(2.2)
    # a gap breaks a run: the same label an hour apart in the data but two hours apart in time is not a repeat
    gapped = frame[frame["date"] != frame["date"].min() + pd.Timedelta(hours=3)]
    held_gapped, counts_gapped = lane.held_runs(lane.prepare_hours(gapped)[0])
    assert not held_gapped.any() and counts_gapped["held_runs"] == 0

    a = _artifact()
    h = a["held_labels"]
    assert (h["run_hours_min"], h["repeated_label_hours"], h["repeated_both_assays_hours"], h["held_runs"]) == (3, 446, 409, 46)
    assert (h["longest_run_hours"], h["longest_run_first_hour"], h["longest_run_silica_pct"]) == (73, "2017-07-31 20:00:00", 2.08)
    assert (h["pairs_touching"], h["pairs_without"]) == (461, 3_240) and h["pairs_touching"] + h["pairs_without"] == a["protocol"]["pair_rows"]
    # every traced hour says whether it touches a held run, and some do
    traced = [row for fold in a["folds"] for row in fold["trace"]]
    assert all(isinstance(row["held"], bool) for row in traced) and 0 < sum(row["held"] for row in traced) < len(traced)
    # raw persistence scores a held pair as zero error, so it loses the most without them; the ranking stays
    with_all, without = a["pooled_scores"], h["pooled_scores_without"]
    assert without["previous_lab"]["mae_pct_points"] > with_all["previous_lab"]["mae_pct_points"] + 0.04
    for scores in (with_all, without):
        assert min(scores, key=lambda m: scores[m]["mae_pct_points"]) == "previous_lab"
        assert min(scores, key=lambda m: scores[m]["rmse_pct_points"]) == "ar1_previous_lab"
    assert h["repeated_assay_share_without"] < 0.05 < a["repeated_assay_share"]


def test_forward_windows_and_embargo():
    folds = _artifact()["folds"]
    assert len(folds) == 3
    for a, b in zip(folds, folds[1:]):
        assert pd.Timestamp(a["test_last"]) < pd.Timestamp(b["test_first"])
    for fold in folds:
        assert pd.Timestamp(fold["train_last"]) < pd.Timestamp(fold["test_first"]) - pd.Timedelta(hours=24)
        assert fold["embargo_hours_min"] >= 24.0
        assert set(fold["scores"]) == set(lane.MODEL_NAMES)
    # preprocessing is part of each model, so it is fitted inside each training window
    for model in lane.make_models().values():
        assert model.steps[0][0] == "impute"
    pooled = _artifact()["pooled_scores"]
    assert set(pooled) == set(lane.MODEL_NAMES) and all(np.isfinite(v["mae_pct_points"]) for v in pooled.values())


def test_the_fitted_last_assay_is_the_comparator():
    """M-04: no model beats raw persistence under MAE, ridge with the previous assay beats it under RMSE, and the
    fitted last assay (AR(1)) beats ridge with the sensors and the assay under both: the RMSE gain over persistence is
    the last assay shrunk toward the mean, which needs no sensor."""
    diff = {(c["a"], c["b"], c["metric"]): c for c in _artifact()["comparisons"]}
    assert diff[("ridge_with_previous_lab", "previous_lab", "mae")]["interval_95"][0] > 0.0
    assert diff[("ridge_with_previous_lab", "previous_lab", "rmse")]["interval_95"][1] < 0.0
    for metric in ("mae", "rmse"):
        assert diff[("ridge_with_previous_lab", "ar1_previous_lab", metric)]["interval_95"][0] > 0.0, metric
    for fold in _artifact()["folds"]:
        assert 0.6 < fold["ar1"]["slope"] < 0.8
    assert 0.1 < _artifact()["repeated_assay_share"] < 0.2
    # S-16: the same holds without the pairs that touch a held label, except that raw persistence is then no longer
    # better than the fitted last assay under MAE beyond the interval: that advantage was the held labels
    clean = {(c["a"], c["b"], c["metric"]): c for c in _artifact()["held_labels"]["comparisons_without"]}
    assert clean[("ridge_with_previous_lab", "previous_lab", "mae")]["interval_95"][0] > 0.0
    assert clean[("ridge_with_previous_lab", "previous_lab", "rmse")]["interval_95"][1] < 0.0
    for metric in ("mae", "rmse"):
        assert clean[("ridge_with_previous_lab", "ar1_previous_lab", metric)]["interval_95"][0] > 0.0, metric
    assert diff[("ar1_previous_lab", "previous_lab", "mae")]["interval_95"][0] > 0.0
    low, high = clean[("ar1_previous_lab", "previous_lab", "mae")]["interval_95"]
    assert low < 0.0 < high


def test_lagged_model_differences_keep_day_block_intervals():
    artifact = _artifact()
    expected = {
        ("ridge_lagged_sensors", "ridge"),
        ("boosting_lagged_sensors", "hist_gradient_boosting"),
        ("ridge_lagged_with_previous_lab", "ridge_with_previous_lab"),
    }
    for comparisons in (artifact["comparisons"], artifact["held_labels"]["comparisons_without"]):
        rows = {(row["a"], row["b"], row["metric"]): row for row in comparisons}
        for a, b in expected:
            for metric in ("mae", "rmse"):
                row = rows[(a, b, metric)]
                assert np.isfinite(row["difference_pct_points"])
                low, high = row["interval_95"]
                assert np.isfinite(low) and np.isfinite(high) and low <= high


def test_no_set_point_advice():
    protocol = _artifact()["protocol"]
    assert "no causal control effect" in protocol["interpretation"]
    assert "reporting latency is not established" in protocol["previous_lab_caveat"]
    text = json.dumps(_artifact()).lower()
    assert "set point" not in text and "setpoint" not in text and "recommend" not in text
