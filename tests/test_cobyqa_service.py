import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from jsonschema import Draft202012Validator
from fastapi.testclient import TestClient

from app.main import app
from app.routers.content import operating_contract
from app.services import cobyqa

client = TestClient(app)


def test_sample_attributes_are_fixed_and_real_ore_is_used():
    case, base, contract = cobyqa.prepare("copper_porphyry_soft", "lct-2", {}, operating_contract())
    assert base.work_index_kwh_t > operating_contract()["cases"][case.id]["inputs"]["work_index_kwh_t"]["max"]
    assert case.ore.work_index_kwh_t == base.work_index_kwh_t
    assert contract is not operating_contract()
    with pytest.raises(ValueError, match="fixed"):
        cobyqa.prepare(case.id, "lct-2", {"head_grade": 3}, operating_contract())
    with pytest.raises(ValueError, match="unknown sample"):
        cobyqa.prepare(case.id, "missing", {}, operating_contract())


def test_endpoint_reports_exact_engine_results_and_rejects_bad_requests(monkeypatch):
    def fixed_minimize(_objective, start, **_kwargs):
        _objective(start)
        return SimpleNamespace(x=np.asarray(start), nfev=1, success=True, message="test start")

    monkeypatch.setattr(cobyqa, "minimize", fixed_minimize)
    response = client.post("/api/optimize/cobyqa", json={"case_id": "copper_porphyry_soft", "point": {}})
    assert response.status_code == 200
    data = response.json()
    assert data["schema"] == "oreflow.cobyqa/v1" and data["status"] == "feasible"
    schema = json.loads(Path("docs/contracts/schemas/oreflow-cobyqa-v1.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(data)
    assert data["case_id"] == "copper_porphyry_soft" and data["contract_digest"] == operating_contract()["digest"]
    assert data["best"]["feasible"] and data["evaluations"] > 0 and data["starts"]
    assert client.post("/api/optimize/cobyqa", json={"case_id": "missing"}).status_code == 422
    assert client.post("/api/optimize/cobyqa", json={"case_id": "copper_porphyry_soft", "weight": 2}).status_code == 422


def test_busy_server_releases_its_slot():
    assert cobyqa.SLOTS.acquire(blocking=False)
    try:
        assert client.post("/api/optimize/cobyqa", json={"case_id": "copper_porphyry_soft"}).status_code == 503
    finally:
        cobyqa.SLOTS.release()


def test_real_cobyqa_with_small_budget(monkeypatch):
    original = cobyqa.constant

    def limited(name):
        return 8 if name == "optimization.max_evaluations" else original(name)

    monkeypatch.setattr(cobyqa, "constant", limited)
    monkeypatch.setattr(cobyqa, "_starts", lambda problem: [problem.to_unit(problem.base)])
    result = cobyqa.solve("copper_porphyry_soft", None, {}, 0.75, operating_contract())
    assert result["evaluations"] > 1
    assert result["status"] in ("feasible", "infeasible")
    if result["best"]:
        assert result["best"]["feasible"]


def test_refusal_matches_response_contract(monkeypatch):
    class RefusedProblem:
        def __init__(self, *args):
            self.base_refused = ["test refusal"]

    monkeypatch.setattr(cobyqa, "Problem", RefusedProblem)
    result = cobyqa.solve("copper_porphyry_soft", None, {}, 1.0, operating_contract())
    schema = json.loads(Path("docs/contracts/schemas/oreflow-cobyqa-v1.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(result)
    assert result["status"] == "base_refused"

def test_retained_strategy_rechecks_feasible_incumbent(monkeypatch):
    def fixed_minimize(_objective, start, **_kwargs):
        _objective(start)
        return SimpleNamespace(x=np.asarray(start), nfev=1, success=True, message="test start")

    monkeypatch.setattr(cobyqa, "minimize", fixed_minimize)
    response = client.post("/api/optimize/cobyqa", json={
        "case_id": "copper_porphyry_soft", "point": {}, "strategy": "retained"})
    assert response.status_code == 200
    data = response.json()
    assert data["strategy"] == "retained"
    assert data["best"]["feasible"]
    assert len(data["starts"]) == 8
    assert all(s["message"].startswith(("coarse:", "fine:")) for s in data["starts"])
    assert client.post("/api/optimize/cobyqa", json={
        "case_id": "copper_porphyry_soft", "strategy": "invalid"}).status_code == 422
