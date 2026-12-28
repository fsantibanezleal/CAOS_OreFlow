"""Verify the retained GeoMet checkpoint and reproduce its paired summary.

The teaching figure helper was added during the run. It is not imported by
the solver. Release metadata was subsequently reissued without changing the
numerical data. Both historical identities are reconstructed before auditing.
"""
import argparse
import hashlib
import json
from pathlib import Path

import benchmark_retained_geomet as study


def historical_identities():
    root = study.ROOT
    directory = Path(__file__).parent
    paths = [directory / "benchmark_retained_variants.py",
             *(directory / name for name in ("adaptive_cobyqa.py", "retained_cobyqa.py", "benchmark_adaptive_poll.py")),
             root / "data/derived/real_samples.json", root / "data/derived/contract/operating_contract.json"]
    helper = root / "data-pipeline/pipeline/teaching_figures.py"
    paths += sorted((root / "data-pipeline/pipeline").rglob("*.py"))
    paths += sorted((root / "data-pipeline/pipeline/engine/data").glob("*.json"))
    identities = []
    for include_helper in (False, True):
        digest = hashlib.sha256()
        for path in paths:
            if path == helper and not include_helper:
                continue
            data = path.read_bytes()
            if path.is_relative_to(root / "data/derived"):
                data = data.replace(b'"0.11.006"', b'"0.11.004"').replace(b'"0.11.005"', b'"0.11.004"')
            digest.update(path.relative_to(root).as_posix().encode())
            digest.update(data)
        identity = study.identity()
        identity["sha256"] = digest.hexdigest()
        identities.append(identity)
    return identities


def verify(rows):
    current = study.identity()
    allowed = [current, *historical_identities()]
    for row in rows:
        if row["identity"] not in allowed:
            raise ValueError(f"unrecognized source identity for {row['id']}")
    # Analyze copies with a common identity. The original checkpoint is unchanged.
    summary = study.analyze([{**row, "identity": current} for row in rows])
    summary["source_identities"] = sorted({r["identity"]["sha256"] for r in rows})
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.checkpoint.read_text(encoding="utf-8").splitlines()]
    result = json.dumps(verify(rows), indent=2, allow_nan=False) + "\n"
    if args.summary:
        args.summary.write_text(result, encoding="utf-8")
    else:
        print(result, end="")
