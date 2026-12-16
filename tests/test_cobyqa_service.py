from types import SimpleNamespace

import numpy as np
import pytest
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
        return SimpleNamespace(x=np.asarray(start), nfev=1, success=True, message="test start")

    monkeypatch.setattr(cobyqa, "minimize", fixed_minimize)
    response = client.post("/api/optimize/cobyqa", json={"case_id": "copper_porphyry_soft", "point": {}})
    assert response.status_code == 200
    data = response.json()
    assert data["schema"] == "oreflow.cobyqa/v1" and data["status"] == "feasible"
    assert data["best"]["feasible"] and data["evaluations"] > 0 and data["starts"]
    assert client.post("/api/optimize/cobyqa", json={"case_id": "missing"}).status_code == 422
    assert client.post("/api/optimize/cobyqa", json={"case_id": "copper_porphyry_soft", "weight": 2}).status_code == 422


def test_busy_server_releases_its_slot():
    assert cobyqa.SLOTS.acquire(blocking=False)
    try:
        assert client.post("/api/optimize/cobyqa", json={"case_id": "copper_porphyry_soft"}).status_code == 503
    finally:
        cobyqa.SLOTS.release()
