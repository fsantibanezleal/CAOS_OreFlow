import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { SvgEquipmentSchematic } from '../workbench/EquipmentSchematic';
import type { Trace } from '../engine/trace';

describe('equipment schematic', () => {
  it('renders actual topology, stream values and accessible equipment controls', () => {
    const trace = {
      topology: [
        { unit: 'crusher', inputs: ['feed'], outputs: ['crushed'], water_added_tph: 0 },
        { unit: 'mill', inputs: ['crushed'], outputs: ['ground'], water_added_tph: 0 },
        { unit: 'cyclone', inputs: ['ground'], outputs: ['overflow'], water_added_tph: 0 },
      ],
      concentrates: ['overflow'], tails: [],
      streams: { feed: { solids_tph: 640 }, crushed: { solids_tph: 640 },
        ground: { solids_tph: 640 }, overflow: { solids_tph: 640 } },
      metrics: {}, metric_units: {}, flags: [],
    } as unknown as Trace;
    const html = renderToStaticMarkup(<SvgEquipmentSchematic trace={trace} lang="en" selected={null} onSelect={() => {}} />);
    expect(html).toContain('Equipment schematic');
    expect(html).toContain('aria-label="Crusher"');
    expect(html).toContain('aria-label="Ball mill"');
    expect(html).toContain('aria-pressed="false"');
    expect(html).toContain('of-equipment-flow');
    expect(html).toContain('640');
  });
});
