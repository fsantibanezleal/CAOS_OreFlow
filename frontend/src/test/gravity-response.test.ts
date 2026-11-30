import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { simulate } from '../engine/circuit';
import type { OperatingPoint, Ore, Plant } from '../engine/model';

const root = process.env.OF_DERIVED ? join(process.env.OF_DERIVED, 'cases') : fileURLToPath(new URL('../../../data/derived/cases/', import.meta.url));
type Baked = { definition: { ore: Ore; plant: Plant }; variants: Array<{ point: OperatingPoint }> };
const load = () => JSON.parse(readFileSync(join(root, 'gold_free_milling.json'), 'utf-8')) as Baked;

describe('measured gravity size response', () => {
  it('uses the measured per-size capture curve and closes the circuit', () => {
    const a = load();
    const base = a.definition.plant.gravity!;
    const plant = { ...a.definition.plant, gravity: { ...base, size_recovery: [[10, 0.08], [25, 0.62], [75, 0.81], [150, 0.44], [500, 0.12]] } } as Plant;
    const measured = simulate(a.definition.ore, plant, a.variants[0].point);
    const fallback = simulate(a.definition.ore, a.definition.plant, a.variants[0].point);
    expect(measured.balance.max_relative_error).toBeLessThan(1e-9);
    expect(measured.metrics.grg_recovery_pct).not.toBeCloseTo(fallback.metrics.grg_recovery_pct, 1);
    expect(measured.grinding.gravity_response).toHaveLength(fallback.grinding.gravity_response!.length);
    expect(measured.grinding.gravity_response).not.toEqual(fallback.grinding.gravity_response);
  });

  it('rejects malformed capture curves', () => {
    const a = load();
    const base = a.definition.plant.gravity!;
    const plant = { ...a.definition.plant, gravity: { ...base, size_recovery: [[30, 0.5], [20, 0.7]] } } as Plant;
    expect(() => simulate(a.definition.ore, plant, a.variants[0].point)).toThrow(/size_recovery/);
  });
});
