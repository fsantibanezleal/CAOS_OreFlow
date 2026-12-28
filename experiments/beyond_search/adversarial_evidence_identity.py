"""Recognize the original study after a metadata-only artifact reissue."""
import hashlib

import adversarial_comparison as study


def accepted_identities():
    current = study.identity()
    root = study.study.ROOT
    if (root / "VERSION").read_text(encoding="utf-8").strip() != "0.11.006":
        return [current]
    directory = root / "experiments/beyond_search"
    paths = [directory / "benchmark_retained_variants.py",
             *(directory / n for n in ("adaptive_cobyqa.py", "retained_cobyqa.py", "benchmark_adaptive_poll.py")),
             root / "data/derived/real_samples.json", root / "data/derived/contract/operating_contract.json"]
    paths += sorted((root / "data-pipeline/pipeline").rglob("*.py"))
    paths += sorted((root / "data-pipeline/pipeline/engine/data").glob("*.json"))
    digest = hashlib.sha256()
    for path in paths:
        data = path.read_bytes()
        if path.is_relative_to(root / "data/derived"):
            data = data.replace(b'"0.11.006"', b'"0.11.005"')
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(data)
    historical = {**current, "source": {**current["source"], "sha256": digest.hexdigest()}}
    return [current, historical]
