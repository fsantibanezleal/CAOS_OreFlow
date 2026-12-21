"""Run paired allocation experiments; checkpoint only complete workload pairs.

The primary endpoint is total distinct exact evaluations, conditional on
feasibility and non-inferior objective versus full multistart. Parallel runs
are unsuitable for wall-time superiority claims.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data-pipeline"))

from benchmark_adaptive_poll import workloads
from adaptive_cobyqa import solve
from pipeline.io.contract import build_contract
import numpy
import scipy


def identity():
    paths = [Path(__file__), Path(__file__).with_name("adaptive_cobyqa.py"),
             Path(__file__).with_name("benchmark_adaptive_poll.py"),
             ROOT / "data/derived/real_samples.json",
             ROOT / "data/derived/contract/operating_contract.json"]
    paths += sorted((ROOT / "data-pipeline/pipeline").rglob("*.py"))
    paths += sorted((ROOT / "data-pipeline/pipeline/engine/data").glob("*.json"))
    h = hashlib.sha256()
    for path in paths:
        h.update(path.relative_to(ROOT).as_posix().encode())
        h.update(path.read_bytes())
    return {"sha256": h.hexdigest(), "numpy": numpy.__version__, "scipy": scipy.__version__,
            "python": platform.python_version(), "platform": platform.platform()}


def run(key):
    matches = [(c, b) for k, c, b in workloads() if k == key]
    case, base = matches[0]
    contract = build_contract()
    if key.startswith("geomet/"):
        for name in ("head_grade", "work_index_kwh_t"):
            spec = contract["cases"][case.id]["inputs"][name]
            value = getattr(base, name)
            spec["min"], spec["max"] = min(spec["min"], value), max(spec["max"], value)
    order = [False, True]
    random.Random("20261216/" + key).shuffle(order)
    results = {}
    for adaptive in order:
        start = time.perf_counter()
        row = solve(case, base, contract, adaptive)
        row["seconds"] = time.perf_counter() - start
        results["adaptive" if adaptive else "full"] = row
    return {"id": key, "arms": results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(ROOT) or args.workers < 1:
        raise SystemExit("use external output and positive worker count")
    ident = identity()
    rows = [json.loads(s) for s in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    keys = [key for key, _, _ in workloads()]
    if any(r["identity"] != ident or r["id"] not in keys for r in rows):
        raise SystemExit("checkpoint identity mismatch")
    done = {r["id"] for r in rows}
    if len(done) != len(rows):
        raise SystemExit("duplicate checkpoint")
    out.parent.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run, k) for k in keys if k not in done]
        for future in as_completed(futures):
            row = future.result()
            row["identity"] = ident
            with out.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(row, allow_nan=False) + "\n")
                stream.flush()
            print(row["id"], {k: v["evaluations"] for k, v in row["arms"].items()}, flush=True)


if __name__ == "__main__":
    main()
