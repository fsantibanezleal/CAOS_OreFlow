"""Make pipeline importable whether or not `pip install -e .` has run (belt-and-suspenders for CI/local)."""
import pathlib
import sys
import hashlib
import subprocess

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "data-pipeline"))


def _protected_snapshot(root: pathlib.Path) -> dict[str, str]:
    """Hash tracked product files plus the complete compact artifact tree (including an untracked planted file)."""
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=False)
    paths = {pathlib.Path(item.decode("utf-8")) for item in tracked.stdout.split(b"\0") if item}
    artifact_root = root / "data" / "derived"
    if artifact_root.is_dir():
        paths.update(path.relative_to(root) for path in artifact_root.rglob("*") if path.is_file())
    if tracked.returncode != 0:
        paths.update(path.relative_to(root) for path in (root / "data" / "derived").rglob("*") if path.is_file())
    result = {}
    for relative in paths:
        path = root / relative
        if path.is_file():
            try:
                result[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
            except OSError:
                result[relative.as_posix()] = "<unreadable>"
    return result


def pytest_configure(config):
    config._oreflow_artifact_snapshot = _protected_snapshot(pathlib.Path(config.rootpath))


def pytest_sessionfinish(session, exitstatus):
    root = pathlib.Path(session.config.rootpath)
    before = session.config._oreflow_artifact_snapshot
    after = _protected_snapshot(root)
    changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
    if changed:
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        message = "pytest session changed committed artifacts: " + ", ".join(changed)
        if reporter:
            reporter.write_line(message, red=True)
        else:
            print(message)
        session.exitstatus = 1
