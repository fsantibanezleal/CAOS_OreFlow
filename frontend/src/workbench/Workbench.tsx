/**
 * The App route (design §12.1): the workbench inside the shell's contained page (`.page-body.wide`,
 * ADR-0071 rules 1 and 2). It loads the case index, the operating contract and the benchmark once, the
 * case artifact per case, and holds the state in the URL (case, variant, view and the changed inputs),
 * so a state can be shared and the focus route opens on exactly this one. Every point is validated
 * against the contract before the engine sees it; the engine runs in the Web Worker, and a newer state
 * supersedes an evaluation still on its way. The source (RS-07) is a synthetic case, a GeoMet sample run in the
 * soft porphyry's circuit on its own ore, or an iron-plant hour, which is shown and never simulated.
 */
import { useFocusMode, WorkbenchLayout, useShellLang } from '@fasl-work/caos-app-shell';
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router';
import { evaluateInWorker, RefusedState } from '../engine/client';
import type { ContractError, OperatingContract } from '../engine/contract';
import type { OperatingPoint } from '../engine/model';
import type { Trace } from '../engine/trace';
import { loadBenchmark, loadCase, loadContract, loadIndex, loadIronPlant, loadRealSamples, type IronPlant, type RealSamples } from '../lib/artifacts';
import type { Benchmark, CaseArtifact, CaseIndex } from '../lib/artifacts.types';
import type { Lang } from '../lib/format';
import { t, UI } from '../lib/i18n';
import { contractMessage } from './Controls';
import { checkPoint, Rail } from './Rail';
import { FlagsLine, Readout } from './Readout';
import { changedInputs, parseGravityResponse, parseSet, SOURCES, sourceQuery, stateQuery, useWorkbench, VIEWS, type Source, type View } from './state';
import { ViewTabs } from './ViewTabs';
import { CircuitView } from './views/CircuitView';
import { CaseView } from './views/CaseView';
import { GrindingView } from './views/GrindingView';
import { MethodsView } from './views/MethodsView';
import { Optimizer } from './views/methods/Optimizer';
import { ResponseView } from './views/ResponseView';
import { SeparationView } from './views/SeparationView';
import { HourReadout, HourView, SampleView, SourceStatement } from './views/SourceViews';
import FocusWorkbench from './FocusWorkbench';
import { GravityResponseEditor } from './GravityResponseEditor';

/** The case whose plant and operating point run the GeoMet samples (RS-05). */
export const SAMPLE_CASE = 'copper_porphyry_soft';

export type Loaded = { index: CaseIndex; contract: OperatingContract; benchmark: Benchmark | null };

/** Index, contract and benchmark, loaded once per page (the benchmark only feeds the Compare view). */
export function useLoaded(): { loaded: Loaded | null; failure: string | null } {
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  useEffect(() => {
    Promise.all([loadIndex(), loadContract(), loadBenchmark().catch(() => null)])
      .then(([index, contract, benchmark]) => setLoaded({ index, contract, benchmark }), error => setFailure(String(error)));
  }, []);
  return { loaded, failure };
}

/** A record the current source needs, loaded the first time it is needed. */
function useRecord<T>(wanted: boolean, load: () => Promise<T>): T | null {
  const [value, setValue] = useState<T | null>(null);
  useEffect(() => {
    if (!wanted || value) return;
    let live = true;
    load().then(next => { if (live) setValue(next); }, () => undefined);
    return () => { live = false; };
    // the loader is a module-level function; it never changes between renders
  }, [wanted, value]); // eslint-disable-line react-hooks/exhaustive-deps
  return value;
}

/**
 * The case artifact and the engine trace of the current state, driven by the store; the URL's state is
 * applied once, when the page opens. With a GeoMet sample as the source, the case is the soft porphyry and the
 * engine runs the sample's ore; the sample's head grade and work index are validated apart from the synthetic
 * envelope, which the samples' assays lie outside (RS-08). An iron-plant hour is never simulated.
 */
export function useCaseState(loaded: Loaded | null, params: URLSearchParams, enabled = true) {
  const { caseId, variantId, point, source, sampleId, gravityResponse, setCase, setVariant, setPoint, setView, setSource, setSample, setHour, setGravityResponse } = useWorkbench();
  const samples = useRecord<RealSamples>(source === 'sample', loadRealSamples);
  const lane = useRecord<IronPlant>(source === 'hour', loadIronPlant);
  const sample = source === 'sample' ? samples?.samples.find(s => s.id === sampleId) ?? null : null;
  const [artifact, setArtifact] = useState<CaseArtifact | null>(null);
  const [trace, setTrace] = useState<Trace | null>(null);
  // the case and sample a trace answers: while another subject computes, the last one's numbers are not its own
  // (the 0.08 gate caught a GeoMet sample's Case view reading the synthetic case's 94.2% as "Engine, this state")
  const [traceSubject, setTraceSubject] = useState<string | null>(null);
  const gravityKey = gravityResponse?.map(row => row.join(':')).join(',') ?? '';
  const subject = `${caseId}|${source === 'sample' ? sample?.id ?? '?' : ''}|${gravityKey}`;
  const [accepted, setAccepted] = useState<OperatingPoint | null>(null);
  const [errors, setErrors] = useState<ContractError[]>([]);
  const [computing, setComputing] = useState(false);
  // U-03: a state the contract rejects or the engine refuses has no current result; the last valid one is hidden
  const [rejected, setRejected] = useState(false);
  const pending = useRef<{ variant: string | null; set: Partial<Record<keyof OperatingPoint, number>> } | null>(null);
  // S-12: the changed controls of a sample link, applied once the sample is the base
  const sampleSet = useRef<Partial<Record<keyof OperatingPoint, number>> | null>(null);
  const opened = useRef(false);

  // the URL's state, once
  useEffect(() => {
    if (!loaded || opened.current) return;
    opened.current = true;
    const ids = loaded.index.cases.map(c => c.case_id);
    const wanted = params.get('case');
    const target = wanted && ids.includes(wanted) ? wanted : ids[0];
    const view = params.get('view') as View | null;
    if (view && VIEWS.includes(view)) setView(view);
    const wantedSource = params.get('source') as Source | null;
    if (wantedSource && SOURCES.includes(wantedSource) && wantedSource !== useWorkbench.getState().source) setSource(wantedSource);
    if (params.get('sample')) useWorkbench.setState({ sampleId: params.get('sample') });
    // S-12: a sample link carries its changed controls, applied after the sample's own point
    if (wantedSource === 'sample') sampleSet.current = parseSet(params.get('set'));
    if (params.get('hour')) setHour(params.get('hour') as string);
    // The URL is the shareable state contract, including after returning from Focus or a guided story.
    // A retained in-memory point can be stale when this route is reopened, so always hydrate the selected
    // variant and changed inputs from the URL; setCase is a no-op when the case itself is already active.
    pending.current = { variant: params.get('variant'), set: parseSet(params.get('set')) };
    setCase(target);
    setGravityResponse(parseGravityResponse(params.get('gravity')));
  }, [loaded, params, setCase, setView, setSource, setHour, setGravityResponse]);

  // the case artifact; a reply for a case the user has already left is dropped
  useEffect(() => {
    if (!caseId) return;
    let live = true;
    setArtifact(current => (current?.case_id === caseId ? current : null));
    loadCase(caseId).then(next => {
      if (!live) return;
      setArtifact(next);
      const want = pending.current;
      pending.current = null;
      const held = useWorkbench.getState();
      if (!want && held.point && next.variants.some(v => v.id === held.variantId)) return;
      const variant = next.variants.find(v => v.id === (want?.variant ?? 'nominal')) ?? next.variants[0];
      setVariant(variant.id, variant.point);
      if (want && Object.keys(want.set).length) setPoint({ ...variant.point, ...want.set });
    }, () => { if (live) setArtifact(null); });
    return () => { live = false; };
  }, [caseId, setVariant, setPoint]);

  // a sample runs in the soft porphyry's circuit: the case follows the source, and the sample's point is the base
  const appliedSample = useRef<string | null>(null);
  useEffect(() => {
    if (source !== 'sample') {
      // back to a synthetic case: the variant's own point is the base again
      if (appliedSample.current && artifact) {
        appliedSample.current = null;
        const variant = artifact.variants.find(v => v.id === useWorkbench.getState().variantId) ?? artifact.variants[0];
        setVariant(variant.id, variant.point);
      }
      return;
    }
    if (caseId !== SAMPLE_CASE) { setCase(SAMPLE_CASE); return; }
    if (!samples || !artifact || artifact.case_id !== SAMPLE_CASE) return;
    const wanted = samples.samples.find(s => s.id === sampleId) ?? samples.samples[0];
    if (appliedSample.current !== wanted.id) {
      appliedSample.current = wanted.id;
      setSample(wanted.id, wanted.point);
      // the sample's assays and work index stay its own; the link's other changes return
      const set = sampleSet.current;
      sampleSet.current = null;
      const free = Object.fromEntries(Object.entries(set ?? {}).filter(([k]) => k !== 'head_grade' && k !== 'work_index_kwh_t'));
      if (Object.keys(free).length) setPoint({ ...wanted.point, ...free } as OperatingPoint);
    }
  }, [source, caseId, samples, artifact, sampleId, setCase, setSample, setVariant, setPoint]);

  // validate, then evaluate in the worker; only the newest state's trace is kept
  useEffect(() => {
    if (!enabled) { setComputing(false); return; }
    if (!loaded || !artifact || !point || artifact.case_id !== caseId || source === 'hour') return;
    if (source === 'sample' && (!sample || appliedSample.current !== sample.id)) return;
    const nominal = loaded.contract.cases[caseId].nominal;
    // RS-08: the datum is the sample's; the contract judges the operating controls against the case's envelope
    const judged = sample ? { ...point, head_grade: nominal.head_grade, work_index_kwh_t: nominal.work_index_kwh_t } : point;
    const verdict = checkPoint(loaded.contract, caseId, judged);
    setErrors(verdict.errors);
    if (!verdict.accepted || !verdict.point) { setRejected(true); return; }
    setRejected(false);
    const valid = (sample ? { ...verdict.point, head_grade: sample.point.head_grade, work_index_kwh_t: sample.point.work_index_kwh_t }
      : verdict.point) as unknown as OperatingPoint;
    setComputing(true);
    const asked = `${caseId}|${sample?.id ?? ''}|${gravityKey}`;
    const measured = gravityResponse;
    const plant = measured && artifact.definition.plant.gravity
      ? { ...artifact.definition.plant, gravity: { ...artifact.definition.plant.gravity, size_recovery: measured } }
      : artifact.definition.plant;
    evaluateInWorker(sample ? sample.ore : artifact.definition.ore, plant, valid).then(
      next => { setTrace(next); setTraceSubject(asked); setAccepted(valid); setComputing(false); },
      error => {
        // a state the engine refuses (E-01) is a rejection like the contract's: its error shows, no result is current
        if (error instanceof RefusedState) { setErrors([error.error]); setRejected(true); setComputing(false); return; }
        if (String(error?.message ?? error) !== 'superseded') setComputing(false);
      },
    );
  }, [enabled, loaded, artifact, point, caseId, source, sample, gravityResponse]);

  const variant = artifact?.variants.find(v => v.id === variantId) ?? null;
  return { artifact, variant, trace: source === 'hour' || traceSubject !== subject ? null : trace, accepted, errors, computing, samples, lane, sample,
    rejected: source !== 'hour' && rejected };
}

export default function Workbench() {
  const lang = useShellLang() as Lang;
  const focusMode = useFocusMode({});
  useEffect(() => {
    if (!focusMode.show) return;
    const background = Array.from(document.querySelectorAll<HTMLElement>('.skip-link, .site-header'));
    const previous = background.map(node => node.hasAttribute('inert'));
    background.forEach(node => node.setAttribute('inert', ''));
    queueMicrotask(() => document.querySelector<HTMLElement>('[data-focus-exit]')?.focus());
    const containTab = (event: KeyboardEvent) => {
      if (event.key !== 'Tab') return;
      const frame = document.querySelector<HTMLElement>('[data-focus-shell]');
      if (!frame) return;
      const candidates = Array.from(frame.querySelectorAll<HTMLElement>('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])'))
        .filter(node => !node.closest('[inert]') && node.getClientRects().length > 0);
      if (!candidates.length) return;
      const first = candidates[0];
      const last = candidates[candidates.length - 1];
      const active = document.activeElement;
      if (event.shiftKey && (active === first || !frame.contains(active))) {
        event.preventDefault(); last.focus();
      } else if (!event.shiftKey && (active === last || !frame.contains(active))) {
        event.preventDefault(); first.focus();
      }
    };
    document.addEventListener('keydown', containTab, true);
    return () => {
      document.removeEventListener('keydown', containTab, true);
      background.forEach((node, index) => { if (!previous[index]) node.removeAttribute('inert'); });
    };
  }, [focusMode.show]);
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { caseId, variantId, base, point, view, selectedUnit, source, sampleId, hourKey, gravityResponse, setView, selectUnit, setGravityResponse } = useWorkbench();
  const { loaded, failure } = useLoaded();
  const caseState = useCaseState(loaded, params);
  const { artifact, variant, trace, accepted, errors, computing, samples, lane, sample, rejected } = caseState;
  const [cursor, setCursor] = useState<string | null>(null);
  const [compactWorkbench, setCompactWorkbench] = useState(false);
  useEffect(() => {
    // At desktop widths above the normal workbench measure, keep the measured gravity response
    // available as an editor disclosure so its chart does not permanently displace the process view.
    const media = window.matchMedia('(min-width: 901px) and (max-width: 1400px) and (max-height: 850px), (min-width: 1401px)');
    const update = () => setCompactWorkbench(media.matches);
    update();
    media.addEventListener('change', update);
    return () => media.removeEventListener('change', update);
  }, []);

  // the state travels in the URL (replace, so the back button leaves the page instead of undoing a slider)
  useEffect(() => {
    if (!caseId || !base) return;
    const query = new URLSearchParams(`${stateQuery(caseId, variantId, base, point, view, gravityResponse)}${sourceQuery(source, sampleId, hourKey)}`);
    // Keep application-owned deep-link parameters when the simulator normalizes its own state. In particular,
    // the shell's legacy /?…#… App links must survive Landing -> /app -> state hydration unchanged.
    const owned = new Set(['case', 'variant', 'view', 'set', 'source', 'sample', 'hour', 'gravity']);
    for (const [key, value] of params) if (!owned.has(key)) query.append(key, value);
    const search = `?${query.toString()}`;
    if (search !== location.search) navigate({ pathname: location.pathname, search, hash: location.hash }, { replace: true });
  }, [caseId, variantId, base, point, view, source, sampleId, hourKey, gravityResponse, params, location.pathname, location.search, location.hash, navigate]);
  useEffect(() => setCursor(null), [view, caseId]);
  // U-15: an hour of the plant has only its Case view; the source opens it and the other views are disabled
  useEffect(() => { if (source === 'hour' && view !== 'case') setView('case'); }, [source, view, setView]);

  if (failure) return <div className="page-body wide of-bench"><p className="of-failure" role="alert">{failure}</p></div>;
  if (!loaded || !artifact || !variant || !point || artifact.case_id !== caseId) {
    return <div className="page-body wide of-bench" data-state="loading"><p className="of-hint" role="status">{t(UI.loading, lang)}</p></div>;
  }
  const { index, contract, benchmark } = loaded;
  const primary = contract.cases[caseId].primary;
  const modified = Object.keys(changedInputs(base, point)).length > 0;
  const openFocus = () => focusMode.setFocus(true);
  const names = Object.fromEntries(VIEWS.map(v => [v, t(UI.views[v], lang)])) as Record<View, string>;

  let body: React.ReactNode = <p className="of-hint" role="status">{t(UI.loading, lang)}</p>;
  const rejection = rejected ? errors.map(e => contractMessage(contract, e, '', lang)) : null;
  const storyQuery = new URLSearchParams(`${stateQuery(caseId, variantId, base, point, view, gravityResponse)}${sourceQuery(source, sampleId, hourKey)}`);
  storyQuery.set('from', `${location.pathname}${location.search}`);
  if (rejection) {
    // U-03: no view draws the last valid state's results as if they were this state's
    body = (
      <div className="of-rejection" role="alert">
        <p className="of-rejection-title">{t(UI.rejected, lang)}</p>
        {rejection.map(m => <p key={m}>{m}</p>)}
        <p className="of-rejection-note">{t(UI.rejectedHidden, lang)}</p>
      </div>
    );
  } else if (source === 'hour') {
    // RS-07: an hour of the iron plant is shown, never simulated
    body = view === 'case' ? (lane ? <HourView lane={lane} hourKey={hourKey} lang={lang} onCursor={setCursor} /> : body) : <SourceStatement kind="hour" lang={lang} />;
  } else if (source === 'case' && view === 'separation' && artifact.definition.plant.gravity && compactWorkbench) {
    body = trace && accepted ? <SeparationView trace={trace} primary={primary} lang={lang} onCursor={setCursor} />
      : <p className="of-hint" role="status">{t(UI.computing, lang)}</p>;
  } else if (source === 'case' && view === 'separation' && artifact.definition.plant.gravity) {
    // Keep the measurement instrument mounted while an edited response invalidates and recomputes the trace.
    // Otherwise the chart-deck tab would unmount during the solve and reset the selected calibration panel.
    body = <div className="of-separation-gravity">
      <GravityResponseEditor curve={gravityResponse} baselineTrace={variant.trace} activeTrace={trace} onChange={setGravityResponse} lang={lang} />
      {trace && accepted ? <SeparationView trace={trace} primary={primary} lang={lang} onCursor={setCursor} />
        : <p className="of-hint" role="status">{t(UI.computing, lang)}</p>}
    </div>;
  } else if (source === 'sample' && trace && accepted && sample && samples) {
    if (view === 'circuit') body = <CircuitView trace={trace} primary={primary} lang={lang} selected={selectedUnit} onSelect={selectUnit} />;
    else if (view === 'grinding') body = <GrindingView trace={trace} ore={sample.ore} lang={lang} onCursor={setCursor} />;
    else if (view === 'separation') body = <SeparationView trace={trace} primary={primary} lang={lang} onCursor={setCursor} />;
    else if (view === 'response') body = <SourceStatement kind="sample-response" lang={lang} />;
    else if (view === 'methods') body = <Optimizer key={`sample:${sample.id}`} record={null} contract={contract} caseId={artifact.case_id} ore={sample.ore}
      plant={artifact.definition.plant} point={accepted} modified={modified} lang={lang} onCursor={setCursor} screen={false} sampleId={sample.id}
      fixedContractInputs={['head_grade', 'work_index_kwh_t']} />;
    else body = <SampleView record={samples} sample={sample} recovery={trace.metrics.recovery_pct ?? null} p80={trace.metrics.p80_um ?? null}
      powerLimited={trace.metrics.power_limited === 1} lang={lang} onCursor={setCursor} />;
  } else if (source === 'case' && trace && accepted) {
    if (view === 'circuit') body = <CircuitView trace={trace} primary={primary} lang={lang} selected={selectedUnit} onSelect={selectUnit} />;
    else if (view === 'grinding') body = <GrindingView trace={trace} ore={artifact.definition.ore} lang={lang} onCursor={setCursor} />;
    else if (view === 'separation') body = <SeparationView trace={trace} primary={primary} lang={lang} onCursor={setCursor} />;
    else if (view === 'response') body = <ResponseView contract={contract} artifact={artifact} optimization={variant.methods.optimization} point={accepted} lang={lang} onCursor={setCursor} />;
    else if (view === 'methods') body = <MethodsView contract={contract} artifact={artifact} variant={variant} point={accepted} trace={trace} modified={modified} lang={lang} onCursor={setCursor} />;
    else body = <CaseView contract={contract} artifact={artifact} index={index} benchmark={benchmark} variantId={variantId} lang={lang} onCursor={setCursor} />;
  }

  return (
    <>
    {focusMode.show && <FocusWorkbench focusMode={focusMode} loaded={loaded} failure={failure} state={caseState} />}
    <div className="of-workbench-inert" inert={focusMode.show || undefined}>
    <WorkbenchLayout className="of-bench" rail={<Rail index={index} contract={contract} artifact={artifact} lang={lang} errors={errors} onFocus={openFocus} focusRef={focusMode.enterRef} samples={samples} lane={lane} />} railLabel={{ en: 'Process controls', es: 'Controles del proceso' }}>
      <section className="of-main" aria-label={artifact.title[lang]} data-case-workbench="" data-case={caseId}
        data-state-key={stateQuery(caseId, variantId, base, point, view, gravityResponse)} data-state={computing ? 'loading' : undefined}>
        {source === 'hour' && lane ? <HourReadout lane={lane} hourKey={hourKey} lang={lang} cursor={cursor} />
          : <Readout trace={trace} lang={lang} computing={computing} cursor={cursor} rejected={rejection} />}
        {/* the flags' sentences share the tabs' row where it has room: on their own line they took the instrument under
            half the screen in a flagged state at 1280 x 800 (0.08 gate, a GeoMet sample at installed power) */}
        <div className="of-viewrow">
          <ViewTabs views={VIEWS} active={view} onChange={setView} label={t(UI.viewsLabel, lang)} names={names}
            disabled={source === 'hour' ? VIEWS.filter(v => v !== 'case') : []} />
          {compactWorkbench && source === 'case' && artifact.definition.plant.gravity && view === 'separation' && !rejection && trace && variant &&
            <GravityResponseEditor compact curve={gravityResponse} baselineTrace={variant.trace} activeTrace={trace} onChange={setGravityResponse} lang={lang} />}
          {source !== 'hour' && !rejection && <Link className="of-story-entry" to={`/story/circuit?${storyQuery.toString()}`}>{lang === 'es' ? 'Recorrido guiado' : 'Guided story'}</Link>}
          {source !== 'hour' && !rejection && <FlagsLine trace={trace} lang={lang} />}
        </div>
        <div className="of-view-host" role="tabpanel" aria-label={names[view]}>{body}</div>
      </section>
    </WorkbenchLayout>
    </div>
    </>
  );
}
