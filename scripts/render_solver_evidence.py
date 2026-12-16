"""Generate the report table from retained solver and pilot measurements."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
results = root / "experiments/beyond_search/results"
pilot = json.loads((results / "local-poll-pilot-20261216.json").read_text(encoding="utf-8"))["rows"][0]
service = json.loads((results / "cobyqa-service-validation-20261216.json").read_text(encoding="utf-8"))
lines = [r"\begin{table}[htbp]", r"\centering",
         r"\caption{Exact-engine evaluation counts and recovered metal for the measured-ore pilot and two independent service validation workloads.}\label{tab:solver-evidence}",
         r"\begin{tabular}{lrrr}", r"\toprule",
         r"Workload and method & Calls & Metal (t/h) & Target call \\", r"\midrule"]
for arm in ("gps", "local_poll", "cobyqa"):
    row = pilot["arms"][arm][0]
    target = row["calls_to_target"]
    name = {"gps": "lct-2 GPS", "local_poll": "lct-2 local poll", "cobyqa": "lct-2 COBYQA"}[arm]
    lines.append(f"{name} & {row['evaluations']} & {row['best_recovered_tph']:.6f} & {target if target is not None else '--'} " + r"\\")
for row in service["rows"]:
    r = row["result"]
    assert r["status"] == "feasible" and r["best"]["feasible"]
    name = "Authored COBYQA" if row["sample"] is None else "lct-2 COBYQA service"
    lines.append(f"{name} & {r['evaluations']} & {r['best']['recovered_tph']:.6f} & -- " + r"\\")
lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
(root / "manuscripts/technical-report/solver-evidence.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
