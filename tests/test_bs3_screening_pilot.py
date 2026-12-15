import json
import math
from pathlib import Path


PILOT = (Path(__file__).resolve().parents[1] / "experiments/beyond_search/results/bs3-local-quadratic-screening-20261215.json")


def test_bs3_screening_result_is_complete_paired_and_finite():
    result = json.loads(PILOT.read_text(encoding="utf-8"))
    assert result["schema"] == "oreflow.bs3-screening-pilot/v1"
    assert "exploratory" in result["claim_status"]
    assert result["repetitions_per_arm"] == 1
    assert result["runtime"]["gpu_used"] is False
    assert len(result["cases"]) == 6

    for case_id in {row["case_id"] for row in result["cases"]}:
        pair = {row["method_requested"]: row for row in result["cases"] if row["case_id"] == case_id}
        baseline, candidate = pair["gps"], pair["bs3-local-quadratic"]
        assert baseline["status"] == candidate["status"] == "optimal"
        assert baseline["recovered_tph"] == candidate["recovered_tph"]
        assert candidate["evaluations"] >= baseline["evaluations"]
        assert candidate["wall_seconds"] > baseline["wall_seconds"]

    def finite(value):
        if isinstance(value, bool) or value is None or isinstance(value, str):
            return True
        if isinstance(value, (float, int)):
            return math.isfinite(value)
        if isinstance(value, list):
            return all(finite(item) for item in value)
        if isinstance(value, dict):
            return all(finite(item) for item in value.values())
        return False

    assert finite(result)
