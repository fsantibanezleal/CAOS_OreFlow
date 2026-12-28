"""Reissue artifact metadata after an application-only release.

The numerical engine must match the source release. This changes version labels
and manifest hashes only, and records the original validation provenance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-version", required=True)
    parser.add_argument("--to-version", required=True)
    args = parser.parse_args()
    tag = "v" + args.from_version
    subprocess.run(["git", "diff", "--quiet", tag, "--", "data-pipeline/pipeline", "data/derived",
                    ":(exclude)data-pipeline/pipeline/teaching_figures.py",
                    ":(exclude)data/derived/readiness.json"],
                   cwd=ROOT, check=True)
    if (ROOT / "VERSION").read_text().strip() != args.to_version:
        raise SystemExit("VERSION must already contain the destination version")
    derived = ROOT / "data/derived"
    files = [p for p in derived.rglob("*.json") if "source" not in p.relative_to(derived).parts]
    old = {p: p.read_bytes() for p in files}
    before = ('"' + args.from_version + '"').encode()
    after = ('"' + args.to_version + '"').encode()
    updated = {p: b.replace(before, after) for p, b in old.items()}
    for case in (derived / "cases").glob("*.json"):
        previous = hashlib.sha256(old[case]).hexdigest().encode()
        current = hashlib.sha256(updated[case]).hexdigest().encode()
        manifest = derived / "manifests" / case.name
        if previous not in updated[manifest]:
            raise SystemExit(f"missing original case digest in {manifest.name}")
        updated[manifest] = updated[manifest].replace(previous, current)
    validation = derived / "validation.json"
    doc = json.loads(updated[validation])
    doc["metadata_migration"] = {"source_version": args.from_version, "source_tag": tag,
                                 "numerical_results_recomputed": False}
    updated[validation] = (json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    for p, data in updated.items():
        if data != old[p]:
            p.write_bytes(data)
    print(f"Reissued {sum(updated[p] != old[p] for p in files)} JSON records from {tag}")


if __name__ == "__main__":
    main()
