import { afterEach, describe, expect, it } from 'vitest';
import type { OperatingPoint } from '../engine/model';
import { parseGravityResponse, stateQuery, useWorkbench } from '../workbench/state';
import { parseGravityCsv } from '../workbench/GravityResponseEditor';

describe('case selection', () => {
  afterEach(() => useWorkbench.setState({
    caseId: '', variantId: 'nominal', base: null, point: null, view: 'circuit', section: 'feed',
    selectedUnit: null, advanced: false, source: 'case', sampleId: null, hourKey: null,
    gravityResponse: null,
  }));

  it('preserves the active state when the selected case is selected again', () => {
    const point = { throughput_tph: 720 } as OperatingPoint;
    useWorkbench.setState({ caseId: 'copper_porphyry_soft', variantId: 'higher_throughput', base: point, point, selectedUnit: 'mill' });

    useWorkbench.getState().setCase('copper_porphyry_soft');

    expect(useWorkbench.getState()).toMatchObject({ caseId: 'copper_porphyry_soft', variantId: 'higher_throughput', base: point, point, selectedUnit: 'mill' });
  });

  it('clears the old point when a different case is selected', () => {
    const point = { throughput_tph: 720 } as OperatingPoint;
    useWorkbench.setState({ caseId: 'copper_porphyry_soft', variantId: 'higher_throughput', base: point, point, selectedUnit: 'mill' });

    useWorkbench.getState().setCase('refractory_gold');

    expect(useWorkbench.getState()).toMatchObject({ caseId: 'refractory_gold', variantId: 'nominal', base: null, point: null, selectedUnit: null });
  });

  it('clears a device curve when changing ore cases', () => {
    useWorkbench.setState({ caseId: 'gold_free_milling', gravityResponse: [[20, 0.2], [100, 0.8]] });
    useWorkbench.getState().setCase('iron_magnetite_fine');
    expect(useWorkbench.getState().gravityResponse).toBeNull();
  });
});

describe('measured gravity response records', () => {
  it('parses percentage and fractional test tables and rejects malformed curves', () => {
    expect(parseGravityCsv('size_um,capture_percent\n20,25\n100,80')).toEqual([[20, 0.25], [100, 0.8]]);
    expect(parseGravityCsv('size_um,capture_fraction\n20,0.25\n100,0.8')).toEqual([[20, 0.25], [100, 0.8]]);
    expect(parseGravityCsv('size_um,capture_fraction\n100,0.8\n20,0.25')).toBeNull();
    expect(parseGravityCsv('20,-0.2\n100,0.8')).toBeNull();
  });

  it('round-trips a measured curve through the shareable app state', () => {
    const encoded = stateQuery('gold_free_milling', 'nominal', null, null, 'separation', [[20, 0.25], [100, 0.8]]);
    expect(parseGravityResponse(new URLSearchParams(encoded).get('gravity'))).toEqual([[20, 0.25], [100, 0.8]]);
    expect(parseGravityResponse('20:0.2,20:0.8')).toBeNull();
  });
});
