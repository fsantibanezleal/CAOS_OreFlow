"""Checkpoint matched coarse-to-fine and full COBYQA workload pairs."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import platform
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data-pipeline"))

from pipeline.cases.catalog import CASES, variant_point

def workloads():
    for case in CASES:
        for variant in case.variants:
            if variant["id"] != "nominal":
                yield f"authored/{case.id}/{variant[""id""]}", case, variant_point(case, variant)
from adaptive_cobyqa import solve as full
from retained_cobyqa import solve as coarse
from pipeline.io.contract import build_contract
import numpy
import scipy


def identity():
    paths = [Path(__file__), *(Path(__file__).with_name(n) for n in
             ("adaptive_cobyqa.py", "retained_cobyqa.py", "benchmark_adaptive_poll.py")),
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
    _, case, base = next(w for w in workloads() if w[0] == key)
    contract = build_contract()
    if key.startswith("geomet/"):
        for name in ("head_grade", "work_index_kwh_t"):
            spec = contract["cases"][case.id]["inputs"][name]
            v = getattr(base, name)
            spec["min"], spec["max"] = min(spec["min"], v), max(spec["max"], v)
    order = ["full", "adaptive"]
    random.Random("20261216/" + key).shuffle(order)
    arms = {}
    for arm in order:
        start = time.perf_counter()
        result = full(case, base, contract, False) if arm == "full" else coarse(case, base, contract)
        result["seconds"] = time.perf_counter() - start
        arms[arm] = result
    return {"id": key, "arms": arms}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(ROOT) or args.workers < 1:
        raise SystemExit("use external output and positive workers")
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

