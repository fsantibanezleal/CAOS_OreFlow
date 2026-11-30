import { useEffect, useState } from 'react';
import { Chart } from '../components/charts/Chart';
import type { Trace } from '../engine/trace';
import { formatFixed, type Lang } from '../lib/format';

type Curve = Array<[number, number]>;
const COPY = {
  title: { en: 'Measured gravity-unit response', es: 'Respuesta medida de la unidad gravimétrica' },
  intro: { en: 'Load size-by-size capture from a device test or reconciled plant campaign. The engine applies it to liberated gravity-recoverable material; it does not infer a plant calibration from the ore size distribution.', es: 'Cargue la captura por tamaño de una prueba del equipo o una campaña reconciliada. El motor la aplica al material liberado recuperable por gravedad; no infiere una calibración de planta a partir de la distribución granulométrica del mineral.' },
  instruction: { en: 'Enter at least two rows in ascending particle-size order.', es: 'Ingrese al menos dos filas en orden ascendente de tamaño de partícula.' },
  csvLead: { en: 'CSV columns: ', es: 'Columnas CSV: ' },
  csvTail: { en: ' (capture may be 0–1 or 0–100).', es: ' (la captura puede expresarse entre 0–1 o 0–100).' },
  share: { en: 'The curve is encoded in the app URL so this exact analysis can be reopened. Do not import confidential measurements into a link you plan to share.', es: 'La curva queda codificada en la URL para reabrir este análisis exacto. No importe mediciones confidenciales en un enlace que vaya a compartir.' },
  label: { en: 'Size and measured capture', es: 'Tamaño y captura medida' },
  import: { en: 'Import CSV', es: 'Importar CSV' },
  apply: { en: 'Apply measured response', es: 'Aplicar respuesta medida' },
  reset: { en: 'Use case response', es: 'Usar respuesta del caso' },
  active: { en: 'The engine is using the imported measurement curve. Results recompute automatically.', es: 'El motor usa la curva de mediciones importada. Los resultados se recalculan automáticamente.' },
  authored: { en: 'The case response is authored and not device-calibrated.', es: 'La respuesta del caso es formulada y no está calibrada con un equipo.' },
  activeShort: { en: 'Imported measurements active', es: 'Mediciones importadas activas' },
  authoredShort: { en: 'Authored; not device-calibrated', es: 'Formulada; no calibrada con equipo' },
  chart: { en: 'Conditional capture of liberated material by particle size', es: 'Captura condicional de material liberado según tamaño de partícula' },
  measuredSeries: { en: 'Measured device response', es: 'Respuesta medida del equipo' },
  authoredSeries: { en: 'Authored case curve', es: 'Curva formulada del caso' },
  size: { en: 'Particle size (µm)', es: 'Tamaño de partícula (µm)' },
  capture: { en: 'Capture fraction', es: 'Fracción capturada' },
  invalid: { en: 'Invalid data. Provide at least two rows with positive, strictly ascending sizes and capture fractions in [0, 1].', es: 'Datos inválidos. Ingrese al menos dos filas con tamaños positivos estrictamente ascendentes y fracciones de captura en [0, 1].' },
  readError: { en: 'The selected file could not be read.', es: 'No se pudo leer el archivo seleccionado.' },
};

export function parseGravityCsv(text: string): Curve | null {
  const rows: Curve = [];
  let percent = /%|percent|pct/i.test(text.split(/\r?\n/, 1)[0] ?? '');
  for (const source of text.split(/\r?\n/)) {
    const line = source.trim();
    if (!line || line.startsWith('#')) continue;
    const columns = line.split(/[;,\t]/).map(value => value.trim().replace(/^"|"$/g, ''));
    const values = columns.map(Number);
    if (values.some(value => !Number.isFinite(value))) {
      if (rows.length) return null;
      continue; // one optional header row
    }
    if (columns.length < 2) return null;
    const [size, rawCapture] = values;
    const capture = percent || rawCapture > 1 ? rawCapture / 100 : rawCapture;
    if (size <= 0 || capture < 0 || capture > 1 || (rows.length && size <= rows[rows.length - 1][0])) return null;
    rows.push([size, capture]);
  }
  return rows.length >= 2 && rows.length <= 64 ? rows : null;
}

export function GravityResponseEditor({ curve, baselineTrace, activeTrace, onChange, lang, compact = false }: {
  curve: Curve | null; baselineTrace: Trace; activeTrace: Trace | null;
  onChange: (value: Curve | null) => void; lang: Lang; compact?: boolean;
}) {
  const [draft, setDraft] = useState(curve?.map(([size, capture]) => `${size},${capture}`).join('\n') ?? '');
  const [error, setError] = useState('');
  const [fileKey, setFileKey] = useState(0);
  const readResponse = (trace: Trace) => {
    const curves = trace.curves as { size_um?: unknown; gravity_response?: { capture?: unknown } | null } | undefined;
    const sizes = curves?.size_um;
    const capture = curves?.gravity_response?.capture;
    return Array.isArray(sizes) && Array.isArray(capture) && sizes.length === capture.length
      ? { sizes: sizes as number[], capture: capture as number[] } : null;
  };
  const authored = readResponse(baselineTrace);
  const active = activeTrace ? readResponse(activeTrace) : null;
  const chartData = authored && (!curve || (active && active.sizes.length === authored.sizes.length))
    ? [authored.sizes, ...(curve ? [active!.capture, authored.capture] : [authored.capture])] as [number[], ...number[][]] : null;
  const chart = chartData && <Chart title={COPY.chart[lang]} summary={COPY.chart[lang]} data={chartData} logX xLabel={COPY.size[lang]} yLabel={COPY.capture[lang]} yRange={[0, 1]}
    series={curve ? [{ label: COPY.measuredSeries[lang], colour: 'accent', points: true, width: 2 }, { label: COPY.authoredSeries[lang], colour: 'subtle', dash: [5, 4], width: 1.5 }]
      : [{ label: COPY.authoredSeries[lang], colour: 'accent', width: 2 }]}
    format={(value, axis) => value === null ? '' : axis === 'x' ? `${formatFixed(value, lang, 0)} µm` : `${formatFixed(value * 100, lang, 1)}%`} />;
  useEffect(() => setDraft(curve?.map(([size, capture]) => `${size},${capture}`).join('\n') ?? ''), [curve]);
  const apply = (text = draft) => {
    const parsed = parseGravityCsv(text);
    if (!parsed) { setError(COPY.invalid[lang]); return; }
    setDraft(parsed.map(([size, capture]) => `${size},${capture}`).join('\n'));
    setError('');
    onChange(parsed);
  };
  const reset = () => { setDraft(''); setError(''); onChange(null); setFileKey(value => value + 1); };
  const state = <span title={curve ? COPY.active[lang] : COPY.authored[lang]} className={`of-gravity-response-state${curve ? ' measured' : ''}`}>{compact ? curve ? COPY.activeShort[lang] : COPY.authoredShort[lang] : curve ? COPY.active[lang] : COPY.authored[lang]}</span>;
  const editor = <>
    <div className="of-gravity-response-heading"><div><h3 id="of-gravity-response-title">{COPY.title[lang]}</h3><p>{COPY.intro[lang]}</p></div>
      {state}</div>
    {chart}
    <details><summary>{curve ? COPY.label[lang] : COPY.instruction[lang]}</summary>
      <p>{COPY.instruction[lang]}</p>
      <p>{COPY.csvLead[lang]}<code>size_um,capture_fraction</code>{COPY.csvTail[lang]}</p>
      <p>{COPY.share[lang]}</p>
      <label className="of-gravity-response-input"><span>{COPY.label[lang]}</span><textarea value={draft} rows={Math.min(8, Math.max(3, (draft.match(/\n/g)?.length ?? 0) + 2))}
        onChange={event => { setDraft(event.target.value); setError(''); }} spellCheck={false} /></label>
      <div className="of-gravity-response-actions"><label className="of-gravity-file"><span>{COPY.import[lang]}</span><input key={fileKey} type="file" accept=".csv,.tsv,.txt,text/csv,text/plain" onChange={event => {
        const file = event.target.files?.[0]; if (!file) return;
        file.text().then(text => { setDraft(text); apply(text); }, () => setError(COPY.readError[lang]));
      }} /></label><button type="button" onClick={() => apply()}>{COPY.apply[lang]}</button>{curve && <button type="button" className="of-gravity-reset" onClick={reset}>{COPY.reset[lang]}</button>}</div>
      {error && <p role="alert" className="of-gravity-error">{error}</p>}
    </details>
  </>;
  return compact
    ? <details className="of-gravity-response-compact"><summary><strong>{COPY.title[lang]}</strong>{state}</summary><section className="of-gravity-response" aria-labelledby="of-gravity-response-title">{editor}</section></details>
    : <section className="of-gravity-response" aria-labelledby="of-gravity-response-title">{editor}</section>;
}
