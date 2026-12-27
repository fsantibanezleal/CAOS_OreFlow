import { useMemo, useState } from 'react';
import { PlantOrbit } from './PlantOrbit';
import type { Trace } from '../engine/trace';
import type { TopologyUnit } from '../engine/circuit';
import { formatWithUnit, type Lang } from '../lib/format';
import { streamName } from '../lib/i18n';
import { layout } from './flowsheet';
import { unitName } from './FlowsheetDiagram';

type Point = [number, number];
const poly = (points: Point[]) => points.map(p => p.join(',')).join(' ');

/** Oblique equipment illustrations, in local coordinates. Dimensions are illustrative. */
function Equipment({ unit, angle }: { unit: string; angle: number }) {
  const d = 19 * Math.sin(angle * Math.PI / 180);
  const box = (x: number, y: number, w: number, h: number, depth = d) => <g>
    <polygon points={poly([[x,y],[x+depth,y-depth],[x+w+depth,y-depth],[x+w,y]])} fill="#b8c7d1" />
    <polygon points={poly([[x+w,y],[x+w+depth,y-depth],[x+w+depth,y+h-depth],[x+w,y+h]])} fill="#405565" />
    <rect x={x} y={y} width={w} height={h} rx="2" fill="#71899a" />
  </g>;
  const tank = (x: number, y: number, w: number, h: number) => <g>
    <path d={`M ${x} ${y} v ${h} a ${w/2} 7 0 0 0 ${w} 0 v -${h}`} fill="url(#of-equip-metal)" stroke="#344b5a" />
    <ellipse cx={x+w/2} cy={y} rx={w/2} ry="7" fill="#a9bbc7" stroke="#405565" />
    <ellipse cx={x+w/2} cy={y} rx={w/2-4} ry="4.5" fill="#588e98" />
    <path d={`M ${x+w/2} ${y-12} v 12`} stroke="#d1d9df" strokeWidth="3" />
    <rect x={x+w/2-5} y={y-16} width="10" height="6" rx="2" fill="#607888" />
  </g>;
  if (unit === 'mill' || unit === 'regrind') return <g>
    {box(-37,23,72,5)}
    <path d="M -29 -19 H 24 A 12 23 0 0 1 24 27 H -29 Z" fill="url(#of-equip-metal)" stroke="#344b5a" />
    <ellipse cx="-29" cy="4" rx="12" ry="23" fill="#536d7e" stroke="#344b5a" />
    <ellipse cx="-29" cy="4" rx="6" ry="13" fill="#263e4f" />
    <path d="M -8 -19 Q 7 4 -8 27 M 13 -19 Q 28 4 13 27" fill="none" stroke="#c2cdd3" strokeWidth="3" />
    {box(29,9,12,13)}
  </g>;
  if (unit === 'cyclone' || unit === 'deslime') return <g>
    <path d="M -19 -16 L -5 24 Q 0 30 5 24 L 19 -16 Z" fill="url(#of-equip-metal)" stroke="#344b5a" />
    <ellipse cy="-16" rx="19" ry="7" fill="#adbec8" stroke="#405565" />
    <rect x="-5" y="-29" width="10" height="13" fill="#71899a" />
    <path d="M 17 -13 h 17 v -8 h -16" fill="#71899a" stroke="#405565" />
    <rect x="-5" y="23" width="10" height="7" fill="#405565" />
  </g>;
  if (['rougher','cleaner','recleaner','lims_rougher','lims_cleaner'].includes(unit)) return <g>
    {tank(-38,-10,23,28)}{tank(-12,-10,23,28)}{tank(14,-10,23,28)}
  </g>;
  if (unit.startsWith('lims_')) return <g>
    {box(-32,20,65,6)}
    <path d="M -30 6 L -24 19 H 27 L 34 3 Z" fill="#526d7e" stroke="#344b5a" />
    <path d="M -20 -19 H 22 A 12 19 0 0 1 22 19 H -20 Z" fill="url(#of-equip-metal)" stroke="#344b5a" />
    <ellipse cx="-20" cy="0" rx="10" ry="19" fill="#637e8e" stroke="#344b5a" />
    <ellipse cx="-20" cy="0" rx="4" ry="7" fill="#304959" />
    <path d="M 0 -18 Q 12 0 0 18" stroke="#b9cad2" fill="none" strokeWidth="2" />
  </g>;
  if (unit === 'gravity' || unit.includes('gravity')) return <g>
    {box(-25,20,51,5)}
    <path d="M -33 -14 L -15 17 Q 0 26 15 17 L 33 -14 Z" fill="url(#of-equip-metal)" stroke="#344b5a" />
    <ellipse cy="-14" rx="33" ry="10" fill="#9bafba" stroke="#405565" />
    <ellipse cy="-14" rx="27" ry="7" fill="#557c88" />
    <ellipse cy="-14" rx="12" ry="4" fill="#849ba4" />
    <path d="M 0 -26 V -12" stroke="#c1cbd2" strokeWidth="4" />
  </g>;
  if (unit.endsWith('junction') || unit.endsWith('_link') || unit === 'underflow_return') return <g>
    {box(-21,0,38,12)}
    <path d="M -31 -6 H 0 V -21 M 0 -6 L 27 -16" fill="none" stroke="#405565" strokeWidth="13" strokeLinejoin="round" />
    <path d="M -31 -8 H 0 V -23 M 0 -8 L 27 -18" fill="none" stroke="url(#of-equip-metal)" strokeWidth="9" strokeLinejoin="round" />
  </g>;  if (unit === 'crusher') return <g>
    {box(-29,12,53,14)}
    <polygon points={poly([[-35,-19],[20,-19],[35,-29],[-20,-29]])} fill="#b8c7d1" stroke="#405565" />
    <polygon points={poly([[-35,-19],[20,-19],[9,9],[-15,9]])} fill="url(#of-equip-metal)" />
    <polygon points={poly([[20,-19],[35,-29],[23,0],[9,9]])} fill="#405565" />
    <polygon points={poly([[-26,-20],[16,-20],[27,-26],[-15,-26]])} fill="#344b5a" />
  </g>;
  if (unit === 'sump' || unit === 'gravity_split' || unit === 'conditioning') return tank(-25,-14,50,34);
  return <g>{box(-23,-7,43,27)}<path d="M -17 3 H 12" stroke="#b8c7d1" strokeWidth="3" /></g>;
}

export function SvgEquipmentSchematic({ trace, lang, selected, onSelect }: {
  trace: Trace; lang: Lang; selected: string | null; onSelect: (unit: string | null) => void;
}) {
  const [angle, setAngle] = useState(45);
  const [motion, setMotion] = useState(true);
  const [detail, setDetail] = useState(false);
  const topology = trace.topology as TopologyUnit[];
  const plan = useMemo(() => layout(topology, trace.concentrates as string[], trace.tails as string[]), [topology, trace]);
  const sx = 145, sy = 130, pad = 75;
  const px = (x: number) => pad + x * sx;
  const py = (y: number) => 55 + y * sy;
  const width = pad * 2 + Math.max(0, plan.cols - 1) * sx;
  const height = 100 + Math.max(0, plan.rows - 1) * sy;
  const streams = trace.streams as Record<string, { solids_tph: number }>;
  const es = lang === 'es';
  const node = plan.nodes.find(n => n.unit === selected);
  const unit = topology.find(n => n.unit === selected);
  const viewport = detail && node ? `${px(node.col)-105} ${py(node.row)-65} 210 140` : `0 0 ${width} ${height}`;
  return <div className="of-equipment-view">
    <div className="of-equipment-controls">
      <label>{es ? 'Ángulo' : 'Angle'} {angle}° <input type="range" min="15" max="75" step="5" value={angle} onChange={e => setAngle(Number(e.target.value))} /></label>
      <label><input type="checkbox" checked={motion} onChange={e => setMotion(e.target.checked)} /> {es ? 'Movimiento de flujo' : 'Flow motion'}</label>
      <button type="button" disabled={!node} onClick={() => setDetail(!detail)}>{detail && node ? (es ? 'Vista general' : 'Overview') : (es ? 'Acercar equipo' : 'Inspect equipment')}</button>
    </div>
    <svg className="of-equipment-svg" viewBox={viewport} role="group" aria-label={es ? 'Esquema de equipos' : 'Equipment schematic'}>
      <defs>
        <linearGradient id="of-equip-metal" x1="0" x2="1" y1="0" y2="0">
          <stop stopColor="#526a7c" /><stop offset=".42" stopColor="#b2c2cc" /><stop offset="1" stopColor="#526a7c" />
        </linearGradient>
        <marker id="of-equip-arrow" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0 L5 2.5 L0 5Z" fill="#699ca9" /></marker>
      </defs>
      {plan.edges.map((edge, i) => {
        const points = edge.points.map(([x,y]) => `${px(x)},${py(y)}`).join(' ');
        return <g key={i}>
          <title>{streamName(edge.stream, lang) + ' · ' + formatWithUnit(streams[edge.stream]?.solids_tph, 't/h', lang)}</title>
          <polyline points={points} fill="none" stroke="#456777" strokeWidth="5" strokeLinejoin="round" />
          <polyline points={points} fill="none" stroke="#8eb8bf" strokeWidth="2" strokeDasharray={edge.recycle ? '5 5' : undefined} markerEnd="url(#of-equip-arrow)" />
          {motion && (streams[edge.stream]?.solids_tph ?? 0) > 0 && <polyline style={{ animationDuration: `${Math.max(.65, Math.min(4, 900 / (streams[edge.stream].solids_tph || 1)))}s` }} className="of-equipment-flow" points={points} fill="none" stroke="#d5e8e9" strokeWidth="2" strokeDasharray="3 15" />}
        </g>;
      })}
      {plan.nodes.map(n => <g key={n.unit} transform={`translate(${px(n.col)},${py(n.row)})`}
        role="button" tabIndex={0} aria-label={unitName(n.unit, lang)} aria-pressed={selected === n.unit}
        onClick={() => onSelect(selected === n.unit ? null : n.unit)}
        onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onSelect(selected === n.unit ? null : n.unit); } }}>
        <rect x="-49" y="-35" width="98" height="74" rx="8" fill={selected === n.unit ? '#609ca52b' : 'transparent'}
          stroke={selected === n.unit ? '#669eab' : 'transparent'} />
        <path d="M -42 28 L -30 21 H 36 L 43 28 L 31 35 H -42 Z" fill="#607988" opacity=".35" />
        <g transform={'skewX(' + ((angle - 45) / 5) + ')'}><Equipment unit={n.unit} angle={angle} /></g>
        <text y="52" textAnchor="middle" className="of-equipment-label">{unitName(n.unit, lang)}</text>
      </g>)}
    </svg>
    {unit && <div className="of-equipment-inspector">
      <strong>{unitName(unit.unit, lang)}</strong>
      {([['in', unit.inputs], ['out', unit.outputs]] as const).map(([direction, names]) => <div key={direction}>
        <span>{direction === 'in' ? (es ? 'Entrada' : 'Inlet') : (es ? 'Salida' : 'Outlet')}: </span>
        {names.map(name => `${streamName(name, lang)} · ${formatWithUnit(streams[name]?.solids_tph, 't/h', lang)}`).join(' / ')}
      </div>)}
    </div>}
    <small>{es ? 'Geometría ilustrativa. Seleccione un equipo para inspeccionar sus corrientes.' : 'Illustrative geometry. Select equipment to inspect its streams.'}</small>
  </div>;
}

export function EquipmentSchematic(props: {
  trace: Trace; lang: Lang; selected: string | null; onSelect: (unit: string | null) => void;
}) {
  return <PlantOrbit {...props} fallback={<SvgEquipmentSchematic {...props} />} />;
}