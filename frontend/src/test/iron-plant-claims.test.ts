import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { INDUSTRIAL, IRON_MODELS, IRON_NAME } from '../content/industrial';
import type { IronPlant } from '../lib/artifacts';

// IS-05, IS-06: every number and ordering the industrial-quality tab states is recomputed from the committed
// soft-sensor artifact, in both languages, and the tab gives no set-point advice.
const derived = process.env.OF_DERIVED ?? fileURLToPath(new URL('../../../data/derived/', import.meta.url));
const a = JSON.parse(readFileSync(join(derived, 'source', 'iron_plant_soft_sensor.json'), 'utf-8')) as IronPlant;
const text = (lang: 'en' | 'es') => [...INDUSTRIAL.IRON_PLANT.paragraphs, ...(INDUSTRIAL.IRON_PLANT.limits ?? [])].map(p => p[lang]).join(' ');
const mae = (id: string) => a.pooled_scores[id].mae_pct_points;

describe('the industrial-quality tab says what the soft-sensor artifact holds', () => {
  it('the data and the exclusions', () => {
    expect([a.quality.source_rows, a.quality.changing_lab_hours_excluded, a.protocol.pair_rows, a.protocol.features.length]).toEqual([737_453, 310, 3_701, 21]);
    expect([a.source.dataset_id, a.source.version, a.source.license]).toEqual([6294, 1, 'CC0: Public Domain']);
    expect(a.folds.every(f => f.embargo_hours_min >= 24)).toBe(true);
    expect(text('en')).toMatch(/737,453 rows/);
    expect(text('en')).toMatch(/In 310 hours the silica label changes/);
    expect(text('en')).toMatch(/3,701 of them/);
    expect(text('en')).toMatch(/the 21 feed, reagent, pulp and column sensors/);
    expect(text('en')).toMatch(/at least 24 hours of embargo/);
    expect(text('es')).toMatch(/737\.453 filas/);
    expect(text('es')).toMatch(/3\.701\./);
  });

  it('the expanded lag models use the pinned data and retain their negative results', () => {
    expect(IRON_MODELS).toHaveLength(11);
    expect(Object.keys(IRON_NAME)).toHaveLength(11);
    expect(Object.keys(a.pooled_scores)).toHaveLength(11);
    expect(a.protocol.lagged_sensor_features).toHaveLength(42);
    expect(mae('ridge_lagged_sensors')).toBe(0.7889);
    expect(mae('ridge')).toBe(0.7651);
    expect(mae('ridge_lagged_with_previous_lab')).toBe(0.5151);
    expect(mae('ridge_with_previous_lab')).toBe(0.5007);
    expect(text('en')).toMatch(/eleven-model comparison/);
    expect(text('en')).toMatch(/extended lag models did not improve the forward forecast/);
    expect(text('en')).toMatch(/0\.789 points MAE versus 0\.765/);
    expect(text('en')).toMatch(/0\.515 versus 0\.501 without those lags/);
    expect(text('es')).toMatch(/de once modelos/);
    expect(text('es')).toMatch(/no mejoró el pronóstico futuro/);
    const additions = [
      ['ridge_lagged_sensors', 'ridge'],
      ['boosting_lagged_sensors', 'hist_gradient_boosting'],
      ['ridge_lagged_with_previous_lab', 'ridge_with_previous_lab'],
    ];
    for (const [first, comparator] of additions) {
      for (const comparisons of [a.comparisons, a.held_labels.comparisons_without]) {
        for (const metric of ['mae', 'rmse'] as const) {
          const row = comparisons.find(c => c.a === first && c.b === comparator && c.metric === metric);
          expect(row, `${first} vs ${comparator}, ${metric}`).toBeDefined();
          expect(row!.interval_95[0]).toBeLessThanOrEqual(row!.interval_95[1]);
        }
      }
    }
  });

  it('the repeated laboratory values and the scores without them (S-16)', () => {
    const h = a.held_labels;
    const without = (id: string, metric: 'mae_pct_points' | 'rmse_pct_points' = 'mae_pct_points') => h.pooled_scores_without[id][metric];
    expect([h.run_hours_min, h.held_runs, h.longest_run_hours, h.pairs_touching, a.protocol.pair_rows]).toEqual([3, 46, 73, 461, 3_701]);
    expect(h.pairs_touching + h.pairs_without).toBe(a.protocol.pair_rows);
    // every error that uses the laboratory rises without those pairs, under both metrics
    for (const id of ['previous_lab', 'ar1_previous_lab', 'ridge_with_previous_lab', 'boosting_with_previous_lab']) {
      expect(without(id), id).toBeGreaterThan(mae(id));
      expect(without(id, 'rmse_pct_points'), id).toBeGreaterThan(a.pooled_scores[id].rmse_pct_points);
    }
    expect([Number(mae('previous_lab').toFixed(3)), Number(without('previous_lab').toFixed(3))]).toEqual([0.464, 0.510]);
    expect(Number((without('ridge') - without('train_mean')).toFixed(3))).toBe(0.014);
    // each metric keeps its winner
    const ids = Object.keys(h.pooled_scores_without);
    expect(ids.reduce((b, id) => (without(id) < without(b) ? id : b))).toBe('previous_lab');
    expect(ids.reduce((b, id) => (without(id, 'rmse_pct_points') < without(b, 'rmse_pct_points') ? id : b))).toBe('ar1_previous_lab');
    // the previous assay against the fitted last assay under MAE: beyond the interval with every pair, inside it without
    const pick = (list: typeof a.comparisons) => list.find(c => c.a === 'ar1_previous_lab' && c.b === 'previous_lab' && c.metric === 'mae')!;
    const all = pick(a.comparisons), clean = pick(h.comparisons_without);
    const three = (v: number) => Number(v.toFixed(3));
    expect([three(all.difference_pct_points), three(all.interval_95[0]), three(all.interval_95[1])]).toEqual([0.023, 0.004, 0.043]);
    expect([three(clean.difference_pct_points), three(clean.interval_95[0]), three(clean.interval_95[1])]).toEqual([0.008, -0.009, 0.025]);
    expect(text('en')).toMatch(/in 46 runs the silica label stays unchanged for three or more consecutive hours, the longest for 73 hours, and 461 of the 3,701 pairs touch such a run/);
    expect(text('en')).toMatch(/the previous assay's mean absolute error from 0\.464 to 0\.510 points\), ridge moves from 0\.001 points below the training mean to 0\.014 above it, and each metric keeps its winner/);
    expect(text('en')).toMatch(/\(0\.008 points, -0\.009 to 0\.025; with every pair, 0\.023 points, 0\.004 to 0\.043\)/);
    expect(text('es')).toMatch(/en 46 tramos la etiqueta de sílice no cambia durante tres o más horas consecutivas, el más largo por 73 horas, y 461 de los 3\.701 pares/);
    expect(text('es')).toMatch(/de 0,464 a 0,510 puntos\), ridge pasa de 0,001 puntos bajo la media de entrenamiento a 0,014 sobre ella/);
    expect(text('es')).toMatch(/\(0,008 puntos, -0,009 a 0,025; con todos los pares, 0,023 puntos, 0,004 a 0,043\)/);
    // every traced hour carries the mark the views draw
    expect(a.folds.every(f => f.trace.every(row => typeof row.held === 'boolean'))).toBe(true);
  });

  it('no set-point advice, and the separation from the copper circuit (IS-06)', () => {
    for (const lang of ['en', 'es'] as const) {
      expect(text(lang).toLowerCase()).not.toMatch(/\brecommend|\bset point to|\bshould (raise|lower|increase|decrease)/);
    }
    expect(text('en')).toMatch(/nothing on it is set-point advice/);
    expect(text('en')).toMatch(/stays apart from the copper circuit and from the optimizer/);
  });
});
