import type { TopologyUnit } from '../engine/circuit';
import { layout } from './flowsheet';

export type V3 = [number, number, number];
export type Camera = { yaw: number; pitch: number; zoom: number };
export const INITIAL_CAMERA: Camera = { yaw: -0.48, pitch: 0.65, zoom: 1 };
export const clamp = (x: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, x));
export function basis(c: Camera): [V3, V3, V3] {
  const s = Math.sin(c.yaw), k = Math.cos(c.yaw), p = Math.sin(c.pitch), q = Math.cos(c.pitch);
  return [[k, 0, -s], [-s*p, q, -k*p], [s*q, p, k*q]];
}
export const dot = (a: V3, b: V3) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const sub = (a: V3, b: V3): V3 => [a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const cross = (a: V3, b: V3): V3 => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm = (v: V3): V3 => { const l = Math.hypot(...v) || 1; return v.map(x => x/l) as V3; };
type Mesh = { vertices: number[]; lines: Array<{ points: V3[]; flow: number }>; units: Array<{ id: string; at: V3 }>; center: V3; radius: number; bounds: V3[] };
type Color = [number, number, number];
const steel: Color = [.40,.54,.63], light: Color = [.65,.73,.78], dark: Color = [.19,.29,.36], water: Color = [.28,.60,.64], base: Color = [.26,.34,.40];
export function plantMesh(topology: TopologyUnit[], concentrates: string[], tails: string[], flows: Record<string, number>): Mesh {
  const plan = layout(topology, concentrates, tails);
  const vertices: number[] = [];
  const tri = (a: V3, b: V3, c: V3, color: Color) => {
    const n = norm(cross(sub(b,a),sub(c,a)));
    for (const v of [a,b,c]) vertices.push(...v,...n,...color);
  };
  const quad = (a: V3,b: V3,c: V3,d: V3,col: Color) => { tri(a,b,c,col); tri(a,c,d,col); };
  const box = (x: number,y: number,z: number,w: number,h: number,d: number,col: Color) => {
    const a: V3=[x,y,z], b: V3=[x+w,y,z], c: V3=[x+w,y,z+d], e: V3=[x,y,z+d];
    const up = (v: V3): V3 => [v[0],v[1]+h,v[2]];
    quad(a,e,up(e),up(a),col); quad(b,up(b),up(c),c,col);
    quad(a,up(a),up(b),b,col); quad(e,c,up(c),up(e),col);
    quad(up(a),up(e),up(c),up(b),col);
  };
  const cone = (x: number,y: number,z: number,r: number,top: number,h: number,col: Color) => {
    const count=28;
    for(let i=0;i<count;i++){
      const a=i*2*Math.PI/count,b=(i+1)*2*Math.PI/count;
      const p: V3=[x+r*Math.cos(a),y,z+r*Math.sin(a)], q: V3=[x+r*Math.cos(b),y,z+r*Math.sin(b)];
      const u: V3=[x+top*Math.cos(a),y+h,z+top*Math.sin(a)], v: V3=[x+top*Math.cos(b),y+h,z+top*Math.sin(b)];
      quad(p,q,v,u,col); tri([x,y+h,z],v,u,col);
    }
  };
  // Horizontal drums use a circular section in the YZ plane.
  const drum = (x: number,y: number,z: number,length: number,r: number,col: Color) => {
    for(let i=0;i<32;i++){
      const a=i*Math.PI/16,b=(i+1)*Math.PI/16;
      const p: V3=[x,y+r*Math.cos(a),z+r*Math.sin(a)], q: V3=[x,y+r*Math.cos(b),z+r*Math.sin(b)];
      const u: V3=[x+length,p[1],p[2]],v: V3=[x+length,q[1],q[2]];
      quad(p,u,v,q,col); tri([x,y,z],q,p,dark); tri([x+length,y,z],u,v,col);
    }
  };
  const tube = (a: V3,b: V3,r: number,col: Color) => {
    const axis=norm(sub(b,a)), side=norm(cross(axis,Math.abs(axis[1])>.9?[1,0,0]:[0,1,0])), other=cross(axis,side);
    const ring=(p: V3,t: number): V3 => p.map((v,j)=>v+r*(side[j]*Math.cos(t)+other[j]*Math.sin(t))) as V3;
    for(let i=0;i<10;i++){const t=i*2*Math.PI/10,u=(i+1)*2*Math.PI/10;quad(ring(a,t),ring(b,t),ring(b,u),ring(a,u),col);}
  };
  const pos=(col: number,row: number): V3 => [col*4,0,row*3.5];
  const units=plan.nodes.map(n=>({id:n.unit,at:pos(n.col,n.row)}));
  for(const {id,at:[x,,z]} of units){
    box(x-1.35,-.18,z-1.1,2.7,.18,2.2,base);
    if(id==='mill'||id==='regrind'){
      box(x-1.1,0,z-.7,2.2,.32,1.4,dark);
      drum(x-1,1,z,1.8,.72,steel); drum(x-.15,1,z,.12,.74,light);
      box(x+.8,.32,z-.38,.35,.62,.76,dark);
    } else if(id==='cyclone'||id==='deslime'){
      cone(x,.15,z,.18,.65,1.15,steel); cone(x,1.3,z,.65,.65,.42,light);
      cone(x,1.72,z,.18,.18,.42,dark); box(x+.48,1.4,z-.15,.65,.22,.3,steel);
    } else if(['rougher','cleaner','recleaner','lims_rougher','lims_cleaner'].includes(id)){
      for(const dx of [-.8,0,.8]){
        cone(x+dx,.15,z,.36,.36,.95,steel); cone(x+dx,1.1,z,.30,.30,.025,water);
        cone(x+dx,1.12,z,.06,.06,.42,dark); box(x+dx-.14,1.5,z-.14,.28,.18,.28,light);
      }
    } else if(id==='crusher'){
      box(x-.95,0,z-.7,1.9,.38,1.4,dark);
      box(x-.58,.38,z-.48,1.16,.55,.96,steel);
      // Four sloping hopper walls.
      const low: V3[]=[[x-.55,.9,z-.46],[x+.55,.9,z-.46],[x+.55,.9,z+.46],[x-.55,.9,z+.46]];
      const high: V3[]=[[x-1,1.65,z-.8],[x+1,1.65,z-.8],[x+1,1.65,z+.8],[x-1,1.65,z+.8]];
      for(let i=0;i<4;i++)quad(low[i],low[(i+1)%4],high[(i+1)%4],high[i],steel);
    } else if(id.includes('gravity')){
      cone(x,.1,z,.4,1,1.05,steel); cone(x,1.15,z,.85,.85,.03,water);
      cone(x,1.18,z,.24,.24,.2,light);
    } else if(id==='sump'||id==='conditioning'){
      cone(x,.1,z,.75,.75,1,steel); cone(x,1.1,z,.68,.68,.03,water);
    } else {
      box(x-.55,.05,z-.5,1.1,.45,1,steel); tube([x-.95,.65,z],[x+.95,.65,z],.22,light);
    }
  }
  const lines: Mesh['lines']=[];
  for(const edge of plan.edges){
    const points=edge.points.map(([c,r]): V3=>[c*4, .43, r*3.5]);
    for(let i=1;i<points.length;i++) tube(points[i-1],points[i],edge.recycle?.045:.065,edge.recycle?light:water);
    lines.push({points,flow:flows[edge.stream]??0});
  }
  const center: V3=[(plan.cols-1)*2,.5,(plan.rows-1)*1.75];
  const radius=Math.max(4,Math.hypot(plan.cols*4,plan.rows*3.5)/2+1.5);
  const lo: V3=[Infinity,Infinity,Infinity], hi: V3=[-Infinity,-Infinity,-Infinity];
  for(let i=0;i<vertices.length;i+=9) for(let j=0;j<3;j++){lo[j]=Math.min(lo[j],vertices[i+j]);hi[j]=Math.max(hi[j],vertices[i+j]);}
  const bounds: V3[]=[];
  for(const x of [lo[0],hi[0]]) for(const y of [lo[1],hi[1]]) for(const z of [lo[2],hi[2]]) bounds.push([x,y,z]);
  return {vertices,lines,units,center,radius,bounds};
}
export function flowPoints(lines: Mesh['lines'], time: number): V3[] {
  const points: V3[]=[];
  for(const line of lines){
    if(line.flow<=0)continue;
    const lengths=line.points.slice(1).map((p,i)=>Math.hypot(...sub(p,line.points[i])));
    const total=lengths.reduce((a,b)=>a+b,0);
    if(!total)continue;
    const count=Math.min(16,Math.max(2,Math.ceil(total*1.5)));
    for(let j=0;j<count;j++){
      let d=((j/count+time*clamp(line.flow/450,.15,2)/total)%1)*total;
      for(let i=0;i<lengths.length;i++){
        if(d<=lengths[i]&&lengths[i]>0){
          const a=line.points[i],b=line.points[i+1],t=d/lengths[i];
          points.push(a.map((v,k)=>v+(b[k]-v)*t) as V3);break;
        }
        d-=lengths[i];
      }
    }
  }
  return points;
}
