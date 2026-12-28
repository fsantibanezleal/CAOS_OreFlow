import { useEffect, useRef, useState } from 'react';
import type { OperatingPoint } from '../../../engine/model';
import type { OperatingContract } from '../../../engine/contract';
import { formatSignificant, type Lang } from '../../../lib/format';

type Endpoint = { decisions: Record<string, number>; recovered_tph: number; recovery_pct: number;
  values: Record<string, number>; slacks: Record<string, number>; feasible: boolean };
type Result = { schema: string; status: 'feasible' | 'infeasible' | 'base_refused'; reasons?: string[];
  base?: Endpoint; best?: Endpoint | null; evaluations?: number; seconds?: number;
  starts?: Array<{ end: Endpoint; evaluations: number; converged: boolean; message: string }> };

export function CobyqaPanel({ caseId, sampleId, point, weight, lang, contract }: {
  caseId: string; sampleId?: string; point: OperatingPoint; weight: number; lang: Lang; contract: OperatingContract;
}) {
  const [strategy, setStrategy] = useState<'full' | 'retained'>('full');
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const request = useRef<AbortController | null>(null);
  const es = lang === 'es';
  const pointKey = JSON.stringify(point);
  useEffect(() => {
    request.current?.abort();
    setResult(null); setError(''); setBusy(false);
    return () => request.current?.abort();
  }, [caseId, sampleId, pointKey, weight, strategy]);
  const run = async () => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setBusy(true); setError(''); setResult(null);
    try {
      const response = await fetch('/api/optimize/cobyqa', { method: 'POST', signal: controller.signal,
        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ case_id: caseId, sample_id: sampleId, point, weight, strategy }) });
      if (!response.ok) throw new Error(response.status === 503
        ? (es ? 'El servidor está ocupado. Intente de nuevo.' : 'The server is busy. Try again shortly.')
        : (es ? `Error del servidor (${response.status}).` : `Server request failed (${response.status}).`));
      const data = await response.json() as Result;
      if (!controller.signal.aborted) setResult(data);
    } catch (e) {
      if (!controller.signal.aborted) setError(e instanceof Error ? e.message : String(e));
    } finally {
      if (request.current === controller && !controller.signal.aborted) setBusy(false);
    }
  };
  const cancel = () => { request.current?.abort(); setBusy(false); };
  const fmt = (v: number) => formatSignificant(v, lang, 5);
  const massFactor = contract.cases[caseId]?.primary.unit === 'g/t' ? 1000 : 1;
  const massUnit = massFactor === 1000 ? 'kg/h' : 't/h';
  const label = (name: string) => contract.inputs.find(spec => spec.name === name)?.label[lang] ?? name;
  const slackLabels: Record<string, string> = { grade: es ? 'Ley' : 'Grade', power: es ? 'Potencia' : 'Power', water: es ? 'Agua' : 'Water' };
  const slackLabel = (name: string) => slackLabels[name] ?? name;
  return <section className="of-rerun" aria-label="COBYQA">
    <p className="of-facts-title">COBYQA</p>
    <p className="of-note">{es ? 'Optimización cuadrática con restricciones en el servidor. Cada resultado se evalúa con el motor exacto.'
      : 'Constrained quadratic optimization on the server. Each endpoint is evaluated with the exact engine.'}</p>
    <p className="of-note">{es ? 'Dejar de esperar no interrumpe el cálculo del servidor.' : 'Stopping the wait does not interrupt the server calculation.'}</p>
    <label className="of-note">{es ? 'Estrategia' : 'Strategy'} <select value={strategy} disabled={busy} onChange={e => setStrategy(e.target.value as 'full' | 'retained')}>
      <option value="full">{es ? 'Multinicio completo' : 'Full multistart'}</option>
      <option value="retained">{es ? 'Incumbentes retenidos (experimental)' : 'Retained incumbents (experimental)'}</option>
    </select></label>
    {strategy === 'retained' && <p className="of-note">{es ? 'En la comparación adversarial, usó 31,7 % más evaluaciones que el mejor costo de referencia entre soluciones de calidad equivalente en 40 casos factibles. Otros 36 quedaron sin solución factible. No garantiza optimalidad global.' : 'In the adversarial comparison, this strategy used 31.7% more evaluations than the cheapest quality-qualified baseline on 40 feasible workloads. Another 36 had no feasible endpoint. Global optimality is not guaranteed.'}{' '}
      <a href="https://github.com/fsantibanezleal/CAOS_OreFlow/blob/main/docs/design/features/live-optimizer/adversarial-solver-study.md" target="_blank" rel="noreferrer">{es ? 'Ver el estudio' : 'Read the study'}</a></p>}
    {busy ? <div className="of-actions"><span role="status">{es ? 'Calculando en el servidor' : 'Computing on the server'}</span>
      <button className="of-revert" type="button" onClick={cancel}>{es ? 'Dejar de esperar' : 'Stop waiting'}</button></div>
      : <button className="of-run" type="button" onClick={run}>{es ? 'Ejecutar COBYQA' : 'Run COBYQA'}</button>}
    {error && <p role="alert" className="of-note">{error}</p>}
    {result && <div role="status" className="of-note">
      {result.status !== 'feasible' ? <p>{result.status === 'base_refused'
        ? (es ? 'El motor rechazó el estado base.' : 'The engine refused the base state.')
        : (es ? 'No se encontró un punto factible.' : 'No feasible point was found.')}</p> : <>
        <p>{es ? 'Metal recuperado' : 'Recovered metal'} {fmt(massFactor * result.base!.recovered_tph)} → {fmt(massFactor * result.best!.recovered_tph)} {massUnit}</p>
        <p>{es ? 'Energía específica' : 'Specific energy'} {fmt(result.base!.values.energy_kwh_t)} → {fmt(result.best!.values.energy_kwh_t)} kWh/t</p>
        <p>{es ? 'Evaluaciones únicas' : 'Unique evaluations'} {result.evaluations} · {fmt(result.seconds!)} s</p>
        <details><summary>{es ? 'Decisiones y restricciones' : 'Decisions and constraints'}</summary>
          <dl>{Object.entries(result.best!.decisions).map(([k, v]) => <div key={k}><dt>{label(k)}</dt><dd>{fmt(v)}</dd></div>)}</dl>
          <p>{es ? 'Holguras' : 'Constraint slacks'}</p>
          <dl>{Object.entries(result.best!.slacks).map(([k, v]) => <div key={k}><dt>{slackLabel(k)}</dt><dd>{fmt(v)}</dd></div>)}</dl>
        </details>
        <details><summary>{es ? 'Resultados por inicio' : 'Results by start'}</summary>
          {result.starts!.map((s, i) => <p key={i}>{i + 1} · {s.end.feasible ? `${fmt(massFactor * s.end.recovered_tph)} ${massUnit}` : (es ? 'No factible' : 'Infeasible')} · {s.evaluations} {es ? 'evaluaciones' : 'evaluations'}</p>)}
        </details>
      </>}
    </div>}
  </section>;
}
