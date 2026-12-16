"""Append bilingual, executable COBYQA evidence to the optimization lessons."""
from pathlib import Path
import nbformat

ROOT = Path(__file__).resolve().parents[1]
TEXT = {
"en": [
r"""## Quadratic trust-region decisions

The pattern search in the preceding lesson evaluates mesh directions. The workbench also offers COBYQA, which interpolates local quadratic models of the objective and nonlinear constraints. Its trial step is bounded by a trust region. The exact circuit simulator evaluates the proposed point, and the solver adjusts its local model and radius using the observed values. The local model can be misleading near a change of circuit regime. A small final radius indicates a stopping condition and does not certify a global optimum.

For normalized controls $x$, recovered metal $q$, energy $e$, positive base values $q_0,e_0$ and metal weight $w$, the service minimizes

$$f(x)=-w q(x)/q_0+(1-w)e(x)/e_0.$$

Grade and power are checked using dimensionless slacks

$$c_g=(g-g_{min})/g_{min},\qquad c_P=(P_{max}-P)/P_{max}.$$

A water slack is included when the case has a water limit. Nonnegative slacks within the configured tolerance are required for acceptance. The solver uses the same case bounds and starts as the pattern search. Each start has an evaluation cap. The returned count measures distinct cached simulator points, which can differ from the sum of solver function calls.""",
"""### Read the comparison

The first plot compares the best recovered metal in the recorded measured-ore pilot. The vertical axis is deliberately close to the observed values so the target difference is visible. GPS and the local poll reached the same endpoint in this run. COBYQA reached a higher endpoint. The second plot compares total distinct evaluations. A smaller total alone cannot establish a benefit if the endpoint misses the target.

The GeoMet sample supplies a measured assay and work index. Its plant and control limits come from the authored soft-porphyry circuit. The experiment therefore tests an exact simulator response under assumed plant conditions. It does not measure the performance of an operating mine. The pilot has one repetition and cannot establish a reliable timing difference.""",
"""### Sensitivity and limits

The service validation includes an authored case at weight 0.75 and a fixed GeoMet sample at weight 1. These workloads differ in ore and objective, so their metal flows cannot be compared as a solver ranking. Inspect the recorded slacks and the number of starts for each. A result with no feasible endpoint is excluded from selection. A user can rerun with a different weight to examine the tradeoff, while the sample assay and work index remain fixed. The server allows one solve per process at a time. Stopping the browser wait leaves the calculation running. The response contract in docs/contracts/schemas/oreflow-cobyqa-v1.schema.json distinguishes a refused base from a completed solve and records the case, sample and operating-contract digest.""",
"""### Use the solver on another case

The public endpoint accepts a case identifier, an optional GeoMet sample identifier, a point and a weight between zero and one. Use the operating contract to validate controls before submitting. Check the response status, the selected decisions, the physical slacks and each start's termination message. A feasible endpoint can still be inferior to another start or a different solver. To reproduce the stored service checks, run `python scripts/record_cobyqa_validation.py` from the repository root with the project environment. This performs real solves and can take several minutes."""
],
"es": [
r"""## Decisiones con región de confianza cuadrática

La búsqueda por patrones de la lección anterior evalúa direcciones de una malla. El entorno también ofrece COBYQA, que interpola modelos cuadráticos locales del objetivo y de las restricciones no lineales. Una región de confianza limita el paso propuesto. El simulador exacto evalúa el punto y el método ajusta su modelo local y el radio a partir de los valores observados. El modelo local puede fallar cuando cambia el régimen del circuito. Un radio final pequeño indica una condición de parada y carece de certificado de óptimo global.

Para controles normalizados $x$, metal recuperado $q$, energía $e$, valores base positivos $q_0,e_0$ y peso del metal $w$, el servicio minimiza

$$f(x)=-w q(x)/q_0+(1-w)e(x)/e_0.$$

Las restricciones de ley y potencia usan holguras adimensionales

$$c_g=(g-g_{min})/g_{min},\qquad c_P=(P_{max}-P)/P_{max}.$$

Cuando el caso tiene un límite de agua se incluye su holgura. La aceptación exige holguras no negativas dentro de la tolerancia configurada. El método utiliza los límites y puntos iniciales del caso. Cada inicio tiene un máximo de evaluaciones. El conteo devuelto mide puntos distintos almacenados del simulador y puede diferir de la suma de llamadas del optimizador.""",
"""### Interpretación de la comparación

El primer gráfico compara el metal recuperado del piloto registrado con mineral medido. El eje vertical se aproxima a los valores observados para mostrar la diferencia respecto de la meta. GPS y la búsqueda local alcanzaron el mismo punto en esta ejecución. COBYQA obtuvo un valor superior. El segundo gráfico compara las evaluaciones distintas. Un conteo menor carece de ventaja si el punto final incumple la meta.

La muestra GeoMet aporta una ley y un índice de trabajo medidos. La planta y sus límites provienen del circuito de pórfido blando construido para el estudio. El experimento mide una respuesta del simulador bajo condiciones de planta supuestas. No mide el desempeño de una mina en operación. El piloto tiene una repetición y carece de base para comparar tiempos de manera fiable.""",
"""### Sensibilidad y límites

La validación incluye un caso construido con peso 0,75 y una muestra GeoMet fija con peso 1. Los trabajos difieren en mineral y objetivo, por lo que los flujos de metal carecen de comparabilidad como clasificación de métodos. Revise las holguras y el número de inicios de cada resultado. Un resultado sin punto factible queda excluido de la selección. Cambiar el peso permite explorar el compromiso entre metal y energía. La ley y el índice de trabajo de la muestra permanecen fijos. El servidor admite una ejecución simultánea por proceso. Dejar de esperar en el navegador mantiene el cálculo en ejecución. El contrato docs/contracts/schemas/oreflow-cobyqa-v1.schema.json distingue una base rechazada de una solución terminada y registra el caso, la muestra y el resumen del contrato operativo.""",
"""### Uso con otro caso

El punto de acceso público acepta un identificador de caso, un identificador opcional de muestra GeoMet, un punto y un peso entre cero y uno. Valide los controles con el contrato operativo antes de enviar la solicitud. Revise el estado, las decisiones, las holguras físicas y el mensaje de terminación de cada inicio. Un punto factible puede ser inferior al de otro inicio o método. Para reproducir las comprobaciones registradas ejecute `python scripts/record_cobyqa_validation.py` desde la raíz con el entorno del proyecto. Las soluciones reales pueden tardar varios minutos."""
]}
CODE = """from pathlib import Path
import json, sys
import matplotlib.pyplot as plt
import numpy as np
root = Path.cwd().parents[2]
sys.path[:0] = [str(root), str(root / 'data-pipeline')]
from app.services.cobyqa import prepare
def operating_contract():
    return json.loads((root / 'data/derived/contract/operating_contract.json').read_text(encoding='utf-8'))
from pipeline.methods.optimization import Problem
from pipeline.engine.constants import constant
folder = root / 'experiments/beyond_search/results'
pilot = json.loads((folder / 'local-poll-pilot-20261216.json').read_text())['rows'][0]['arms']
service = json.loads((folder / 'cobyqa-service-validation-20261216.json').read_text())['rows']
for row in service:
    case, base, contract = prepare(row['case'], row['sample'], {}, operating_contract())
    problem = Problem(case, base, contract)
    best = row['result']['best']
    actual = problem.evaluate_point(base.with_values(**best['decisions']))
    assert actual['valid'] and best['feasible']
    assert np.isclose(actual['recovered_tph'], best['recovered_tph'], rtol=1e-12)
    assert all(np.isclose(actual['slacks'][k], v, rtol=1e-12, atol=1e-10) for k, v in best['slacks'].items())
    assert all(v >= -constant('optimization.feasibility_tolerance') for v in actual['relative'].values())
    print(row['sample'] or row['case'], actual['slacks'])
arms = ['gps', 'local_poll', 'cobyqa']
metal = [pilot[a][0]['best_recovered_tph'] for a in arms]
calls = [pilot[a][0]['evaluations'] for a in arms]
fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
axes[0].plot(arms, metal, 'o-', color='#286789')
axes[0].set_title('Single pilot run: lct-2')
axes[0].set_ylabel('Recovered metal (t/h)')
axes[0].ticklabel_format(axis='y', useOffset=False)
axes[1].bar(arms, calls, color='#b87a3c')
axes[1].set_ylabel('Distinct evaluations')
for ax in axes:
    ax.grid(axis='y', alpha=.25)
fig.tight_layout()
plt.show()
"""

for lang, prose in TEXT.items():
    path = ROOT / f"notebooks/{lang}/04-optimization/02-the-method.ipynb"
    nb = nbformat.read(path, as_version=4)
    marker = "## Quadratic trust-region decisions" if lang == "en" else "## Decisiones con región de confianza cuadrática"
    for i, cell in enumerate(nb.cells):
        if cell.cell_type == "markdown" and cell.source.startswith(marker):
            nb.cells = nb.cells[:i]
            break
    # Remove only the extension's previous cells and exact prose suffixes.
    note_text = {"Re-evaluate the recorded decisions with the exact engine to check the saved metal flows and constraints.",
                 "Plot the pilot endpoints and evaluation counts to compare quality with cost.",
                 "Reevalúe las decisiones registradas con el motor exacto para comprobar los flujos y restricciones.",
                 "Grafique los puntos finales y las evaluaciones del piloto para comparar calidad y coste."}
    nb.cells = [c for c in nb.cells if not (c.cell_type == "markdown" and c.source in note_text)
                and not (c.cell_type == "code" and c.source.startswith(
                    ("# Verify endpoints against the exact engine.", "# Plot the retained pilot evidence.")))]
    for cell in nb.cells:
        if cell.cell_type == "markdown":
            for text in prose:
                suffix = "\n\n" + text.split("\n", 1)[1].lstrip()
                if cell.source.endswith(suffix):
                    cell.source = cell.source[:-len(suffix)]
    headings = ["## Method", "## Results", "## Summary", "### Applying"] if lang == "en" else ["## Método", "## Resultados", "## Resumen", "### Úsalo"]
    for heading, text in zip(headings, prose):
        cell = next(c for c in nb.cells if c.cell_type == "markdown" and c.source.startswith(heading))
        cell.source += "\n\n" + text.split("\n", 1)[1].lstrip() if text.startswith("## ") else "\n\n" + text.split("\n", 1)[1].lstrip()
    index = next(i for i,c in enumerate(nb.cells) if c.cell_type == "markdown" and c.source.startswith(headings[1]))
    first, second = CODE.split("arms = ", 1)
    if lang == "es":
        second = second.replace("Single pilot run: lct-2", "Una ejecuci\u00f3n piloto: lct-2")
    notes = (["Re-evaluate the recorded decisions with the exact engine to check the saved metal flows and constraints.",
              "Plot the pilot endpoints and evaluation counts to compare quality with cost."] if lang == "en" else
             ["Reevalúe las decisiones registradas con el motor exacto para comprobar los flujos y restricciones.",
              "Grafique los puntos finales y las evaluaciones del piloto para comparar calidad y coste."])
    nb.cells[index:index] = [nbformat.v4.new_markdown_cell(notes[0]),
                            nbformat.v4.new_code_cell("# Verify endpoints against the exact engine.\n" + first),
                            nbformat.v4.new_markdown_cell(notes[1]),
                            nbformat.v4.new_code_cell("# Plot the retained pilot evidence.\narms = " + second)]
    nbformat.write(nb, path)
