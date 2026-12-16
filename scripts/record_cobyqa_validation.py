"""Record two end-to-end exact-engine COBYQA validation workloads."""
import json
import platform
from pathlib import Path
import numpy
import scipy
from app.routers.content import operating_contract
from app.services.cobyqa import solve

root = Path(__file__).resolve().parents[1]
rows = []
for case, sample, weight in [("copper_porphyry_soft", None, 0.75), ("copper_porphyry_soft", "lct-2", 1.0)]:
    result = solve(case, sample, {}, weight, operating_contract())
    rows.append({"case": case, "sample": sample, "result": result})
    print(case, sample, result["status"], result.get("evaluations"), flush=True)
payload = {"schema": "oreflow.cobyqa-validation/v1", "python": platform.python_version(),
           "numpy": numpy.__version__, "scipy": scipy.__version__, "platform": platform.platform(), "rows": rows}
out = root / "experiments/beyond_search/results/cobyqa-service-validation-20261216.json"
out.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")

example = root / 'docs/contracts/examples/oreflow-cobyqa-v1.json'
example.parent.mkdir(parents=True, exist_ok=True)
example.write_text(json.dumps(rows[0]['result'], indent=2, allow_nan=False) + '\n', encoding='utf-8')
