import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import type { OperatingPoint, Ore, Plant } from '../engine';
import type { OperatingContract } from '../engine/contract';
import { optimize, type OptimizationRecord, type Summary } from '../engine/optimize';
import { close, compareScreen } from './optimizer-parity-comparison';
import { selectInventory } from '../../scripts/optimizer-parity-lib.product.mjs';
import { choleskyFrom, Screen, type ScreenDoc } from '../learning/screen';
import type { Scalers } from '../learning/surrogate';

// OP-08: the browser re-runs the bake's optimizer on every variant of every case, with the bake's screen, and takes
// the same steps. Each start stops for the same reason after the same number of iterations and evaluations, the
// screen screens, rejects and proposes the same candidates, the run without the screen spends the same
// evaluations, and the optimum, every start's end, every proposal's values and every step of the weight path agree
// within 1e-6 relative, because each evaluation is an engine run and the engines agree to that tolerance.
// OF_DERIVED and OF_MODELS point a development run at a sandbox bake.
// Every variant is a full optimization (six starts with the screen, six without, three path steps), about a minute
// each, so CI runs a declared subset (the nominal variants of the magnetite circuit, one decision; the oxide copper,
// where water binds; the free-milling gold, where the screen rarely passes) and OF_PARITY=full runs all 96 at release
// (docs/release-verification.md).
const FULL = process.env.OF_PARITY === 'full';
// about a minute per variant on an idle machine; a release run on a loaded one may raise it (OF_PARITY_TIMEOUT, in ms)
const TIMEOUT = Number(process.env.OF_PARITY_TIMEOUT ?? 300_000);
const derived = process.env.OF_DERIVED ?? fileURLToPath(new URL('../../../data/derived/', import.meta.url));
const models = process.env.OF_MODELS ?? fileURLToPath(new URL('../../../models/', import.meta.url));
const contract = JSON.parse(readFileSync(join(derived, 'contract', 'operating_contract.json'), 'utf-8')) as OperatingContract;
const files = readdirSync(join(derived, 'cases')).filter(f => f.endsWith('.json')).sort();
const artifacts = files.map(file => JSON.parse(readFileSync(join(derived, 'cases', file), 'utf-8')) as Baked);
const selected = new Set(selectInventory(artifacts.flatMap(a => a.variants.map(v => `${a.case_id}/${v.id}`)), {full:FULL, shard:process.env.OF_PARITY_SHARD}));
const doc = JSON.parse(readFileSync(join(models, 'process_screen.json'), 'utf-8')) as ScreenDoc;
const scalers = JSON.parse(readFileSync(join(models, 'process_surrogate.json'), 'utf-8')) as Scalers;
const bin = readFileSync(join(models, doc.gp.cholesky.file));
const screen = new Screen(doc, scalers, choleskyFrom(bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength)));

type Baked = {
  case_id: string; definition: { ore: Ore; plant: Plant };
  variants: Array<{ id: string; point: OperatingPoint; methods: { optimization: OptimizationRecord } }>;
};

function compareSummary(where: string, mine: Summary, baked: Summary, problems: string[]): void {
  if (mine.feasible !== baked.feasible) problems.push(`${where}.feasible: ${mine.feasible} vs ${baked.feasible}`);
  if (JSON.stringify(mine.active) !== JSON.stringify(baked.active)) problems.push(`${where}.active: ${mine.active} vs ${baked.active}`);
  for (const [k, v] of Object.entries(baked.decisions)) if (!close(mine.decisions[k], v)) problems.push(`${where}.${k}: ${mine.decisions[k]} vs ${v}`);
  if (!close(mine.recovered_tph, baked.recovered_tph)) problems.push(`${where}.recovered_tph: ${mine.recovered_tph} vs ${baked.recovered_tph}`);
  for (const [k, v] of Object.entries(baked.values)) if (!close(mine.values[k], v)) problems.push(`${where}.values.${k}: ${mine.values[k]} vs ${v}`);
}

describe('the browser reproduces the baked optimization records', () => {
  for (const artifact of artifacts) {
    for (const variant of artifact.variants) {
      if (!selected.has(`${artifact.case_id}/${variant.id}`)) continue;
      it(`${artifact.case_id}/${variant.id}`, () => {
        const baked = variant.methods.optimization;
        const { ore, plant } = artifact.definition;
        const mine = optimize(artifact.case_id, ore, plant, variant.point, contract, {
          screen: baked.screened ? screen.forCase(ore, plant) : null,
          candidateMethod: baked.screened ? 'bs1-screened' : 'gps',
        });
        expect(mine.method).toBe(baked.method);
        expect(mine.weights).toEqual(baked.weights);
        expect(mine.status).toBe(baked.status);
        expect(mine.evaluations).toBe(baked.evaluations);
        expect(mine.without_screen?.evaluations).toBe(baked.without_screen?.evaluations);
        expect(mine.without_screen?.starts).toEqual(baked.without_screen?.starts);
        expect(mine.trace?.length).toBe(baked.trace?.length);
        expect(mine.starts.length).toBe(baked.starts.length);
        expect(mine.path?.length).toBe(baked.path?.length);
        expect(mine.proposal_columns).toEqual(baked.proposal_columns);
        const problems: string[] = [];
        compareSummary('base', mine.base, baked.base, problems);
        mine.starts.forEach((s, i) => {
          const b = baked.starts[i];
          if (s.stop !== b.stop || s.iterations !== b.iterations || s.evaluations !== b.evaluations) {
            problems.push(`start ${i}: ${s.stop}/${s.iterations}/${s.evaluations} vs ${b.stop}/${b.iterations}/${b.evaluations}`);
          }
          compareSummary(`start ${i}`, s.end, b.end, problems);
          if (b.screen) compareScreen(`start ${i}`, s.screen!, b.screen, problems);
        });
        if (baked.optimum) compareSummary('optimum', mine.optimum!, baked.optimum, problems);
        if (!close(mine.gain_pct, baked.gain_pct)) problems.push(`gain_pct: ${mine.gain_pct} vs ${baked.gain_pct}`);
        for (const [k, v] of Object.entries(baked.without_screen?.decisions ?? {})) {
          if (!close(mine.without_screen?.decisions?.[k], v)) problems.push(`without_screen.${k}: ${mine.without_screen?.decisions?.[k]} vs ${v}`);
        }
        (baked.path ?? []).forEach((b, i) => {
          const s = mine.path![i];
          if (s.weight !== b.weight || s.status !== b.status || s.evaluations !== b.evaluations || s.stop !== b.stop) {
            problems.push(`path ${i}: ${s.status}/${s.evaluations}/${s.stop} vs ${b.status}/${b.evaluations}/${b.stop}`);
          }
          for (const [k, v] of Object.entries(b.decisions)) if (!close(s.decisions[k], v)) problems.push(`path ${i}.${k}: ${s.decisions[k]} vs ${v}`);
          if (!close(s.recovered_tph, b.recovered_tph)) problems.push(`path ${i}.recovered_tph: ${s.recovered_tph} vs ${b.recovered_tph}`);
          if (b.screen) compareScreen(`path ${i}`, s.screen!, b.screen, problems);
        });
        expect(problems).toEqual([]);
      }, TIMEOUT);
    }
  }
});
