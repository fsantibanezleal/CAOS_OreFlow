"""Paired pilot for sequential versus complete COBYQA multi-start."""
import argparse
import json
import os
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "data-pipeline"))
from benchmark_adaptive_poll import workloads
from adaptive_cobyqa import solve
from pipeline.io.contract import build_contract

parser = argparse.ArgumentParser()
parser.add_argument("--only", required=True)
args = parser.parse_args()
selected = [(k, c, b) for k, c, b in workloads() if k == args.only]
if len(selected) != 1:
    raise SystemExit("unknown workload")
key, case, base = selected[0]
contract = build_contract()
if key.startswith("geomet/"):
    contract = json.loads(json.dumps(contract))
    for name in ("head_grade", "work_index_kwh_t"):
        spec = contract["cases"][case.id]["inputs"][name]
        value = getattr(base, name)
        spec["min"], spec["max"] = min(spec["min"], value), max(spec["max"], value)
arms = [False, True]
random.Random(20261216).shuffle(arms)
result = {}
for adaptive in arms:
    start = time.perf_counter()
    row = solve(case, base, contract, adaptive)
    row["seconds"] = time.perf_counter() - start
    result["adaptive" if adaptive else "full"] = row
    print(json.dumps({"workload": key, "adaptive": adaptive, **row}), flush=True)
