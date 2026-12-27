import { useEffect, useMemo, useRef, useState } from 'react';
import { usePausedViz } from '@fasl-work/caos-app-shell';
import type { Trace } from '../engine/trace';
import type { TopologyUnit } from '../engine/circuit';
import { type Lang, formatWithUnit } from '../lib/format';
import { streamName } from '../lib/i18n';
import { unitName } from './FlowsheetDiagram';
import { basis, clamp, dot, flowPoints, INITIAL_CAMERA, plantMesh, type Camera, type V3 } from './plantScene';

type Props = { trace: Trace; lang: Lang; selected: string | null; onSelect: (unit: string | null) => void };
const vertex = `
attribute vec3 position;
attribute vec3 normal;
attribute vec3 color;
uniform vec3 center, right, up, forward;
uniform vec2 scale;
uniform float depth;
uniform bool particles;
varying vec3 shade;
void main() {
  vec3 p = position - center;
  gl_Position = vec4(dot(p,right)*scale.x, dot(p,up)*scale.y, -dot(p,forward)*depth, 1.0);
  float light = 0.48 + 0.52 * abs(dot(normalize(normal + vec3(0.00001)), normalize(vec3(-0.4,0.9,0.5))));
  shade = particles ? vec3(0.82,0.96,0.94) : color * light;
  gl_PointSize = 5.0;
}`;
const fragment = `
precision mediump float;
varying vec3 shade;
uniform bool particles;
void main() {
  if (particles && distance(gl_PointCoord, vec2(0.5)) > 0.5) discard;
  gl_FragColor = vec4(shade,1.0);
}`;

function program(gl: WebGLRenderingContext) {
  const compile = (type: number, source: string) => {
    const s=gl.createShader(type);
    if(!s) throw new Error('Shader allocation failed');
    gl.shaderSource(s,source); gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)){ gl.deleteShader(s); throw new Error('Shader compilation failed'); }
    return s;
  };
  const v=compile(gl.VERTEX_SHADER,vertex), f=compile(gl.FRAGMENT_SHADER,fragment), p=gl.createProgram();
  if(!p) throw new Error('Program allocation failed');
  gl.attachShader(p,v); gl.attachShader(p,f); gl.linkProgram(p); gl.deleteShader(v); gl.deleteShader(f);
  if(!gl.getProgramParameter(p,gl.LINK_STATUS)){gl.deleteProgram(p);throw new Error('Program linking failed');}
  return p;
}

export function PlantOrbit({ trace, lang, selected, onSelect, fallback }: Props & { fallback: React.ReactNode }) {
  const canvas=useRef<HTMLCanvasElement>(null), host=useRef<HTMLDivElement>(null);
  const camera=useRef<Camera>({...INITIAL_CAMERA}), pan=useRef<V3>([0,0,0]);
  const moving=useRef(false), drag=useRef<{x:number;y:number;pan:boolean;moved:boolean}|null>(null);
  const projected=useRef<Array<{id:string;x:number;y:number}>>([]);
  const [motion,setMotion]=useState(false), [failed,setFailed]=useState(false);
  const drawRef=useRef<((dt:number)=>void)|null>(null);
  const viz=usePausedViz(dt=>{drawRef.current?.(dt);return moving.current;},{loop:true});
  const [angle,setAngle]=useState(0);
  const topology=trace.topology as TopologyUnit[];
  const streams=trace.streams as Record<string,{solids_tph:number}>;
  const mesh=useMemo(()=>plantMesh(topology,trace.concentrates as string[],trace.tails as string[],
    Object.fromEntries(Object.entries(streams).map(([k,v])=>[k,v.solids_tph]))),[topology,trace,streams]);
  const es=lang==='es';
  useEffect(()=>{ moving.current=motion;viz.play(); },[motion,viz.play]);
  useEffect(()=>{
    const c=canvas.current, container=host.current;
    if(!c || !container) return;
    const gl=c.getContext('webgl',{antialias:true,alpha:true});
    if(!gl){setFailed(true);return;}
    let p: WebGLProgram;
    try { p=program(gl); } catch {setFailed(true);return;}
    const buffer=gl.createBuffer(), particles=gl.createBuffer();
    if(!buffer||!particles){gl.deleteProgram(p);setFailed(true);return;}
    gl.useProgram(p);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(mesh.vertices),gl.STATIC_DRAW);
    const attrs=['position','normal','color'].map(n=>gl.getAttribLocation(p,n));
    const uniforms=Object.fromEntries(['center','right','up','forward','scale','depth','particles'].map(n=>[n,gl.getUniformLocation(p,n)]));
    const bind=(b: WebGLBuffer)=>{
      gl.bindBuffer(gl.ARRAY_BUFFER,b);
      attrs.forEach((a,i)=>{gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,3,gl.FLOAT,false,36,i*12);});
    };
    let elapsed=0, stopped=false;
    const draw=(dt:number)=>{
      if(stopped) return;
      if(moving.current) elapsed+=Math.min(.05,dt/1000);
      const rect=c.getBoundingClientRect(), ratio=Math.min(2,window.devicePixelRatio||1);
      const w=Math.max(1,Math.round(rect.width*ratio)), h=Math.max(1,Math.round(rect.height*ratio));
      if(c.width!==w||c.height!==h){c.width=w;c.height=h;}
      gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);gl.useProgram(p);
      const [r,u,f]=basis(camera.current);
      const center=mesh.center.map((v,i)=>v+pan.current[i]) as V3;
      const span=(axis:V3)=>{
        const values=mesh.bounds.map(v=>dot(v,axis));
        return Math.max(1,Math.max(...values)-Math.min(...values));
      };
      const scale=Math.min(w/span(r),h/span(u))*.82*camera.current.zoom;
      gl.uniform3fv(uniforms.center,center);gl.uniform3fv(uniforms.right,r);
      gl.uniform3fv(uniforms.up,u);gl.uniform3fv(uniforms.forward,f);
      gl.uniform2f(uniforms.scale,scale*2/w,scale*2/h);gl.uniform1f(uniforms.depth,1/(mesh.radius*5+20));
      gl.uniform1i(uniforms.particles,0);bind(buffer);gl.drawArrays(gl.TRIANGLES,0,mesh.vertices.length/9);
      if(moving.current){
        const dots=flowPoints(mesh.lines,elapsed);
        const data=new Float32Array(dots.flatMap(v=>[...v,0,1,0,1,1,1]));
        gl.bindBuffer(gl.ARRAY_BUFFER,particles);gl.bufferData(gl.ARRAY_BUFFER,data,gl.DYNAMIC_DRAW);
        gl.uniform1i(uniforms.particles,1);bind(particles);gl.drawArrays(gl.POINTS,0,dots.length);
      }
      projected.current=mesh.units.map(({id,at})=>{
        const v=at.map((x,i)=>x-center[i]) as V3;
        return {id,x:rect.width/2+dot(v,r)*scale/ratio,y:rect.height/2-dot(v,u)*scale/ratio};
      });
      const labels=container.querySelectorAll<HTMLElement>('[data-plant-label]');
      labels.forEach(el=>{
        const pos=projected.current.find(n=>n.id===el.dataset.plantLabel);
        if(pos){el.style.left=pos.x+'px';el.style.top=(pos.y+12)+'px';}
      });
    };
    drawRef.current=draw;
    draw(0);
    const resize=new ResizeObserver(()=>draw(0));resize.observe(container);
    const wheel=(e:WheelEvent)=>{e.preventDefault();camera.current.zoom=clamp(camera.current.zoom*Math.exp(-e.deltaY*.001),.45,5);viz.play();}; // not-engine: camera zoom scaling
    const lost=(e:Event)=>{e.preventDefault();stopped=true;setFailed(true);};
    c.addEventListener('wheel',wheel,{passive:false});c.addEventListener('webglcontextlost',lost);
    return ()=>{stopped=true;drawRef.current=null;resize.disconnect();c.removeEventListener('wheel',wheel);
      c.removeEventListener('webglcontextlost',lost);gl.deleteBuffer(buffer);gl.deleteBuffer(particles);gl.deleteProgram(p);};
  },[mesh,failed,viz.play]);
  const reset=()=>{camera.current={...INITIAL_CAMERA};pan.current=[0,0,0];setAngle(0);viz.play();};
  if(failed) return <>{fallback}</>;
  return <div className="of-plant-orbit">
    <div className="of-equipment-controls">
      <button type="button" onClick={reset}>{es?'Restablecer cámara':'Reset camera'}</button>
      <button type="button" onClick={()=>{camera.current.zoom=clamp(camera.current.zoom*1.3,.45,5);viz.play();}}>+</button>
      <button type="button" onClick={()=>{camera.current.zoom=clamp(camera.current.zoom/1.3,.45,5);viz.play();}}>−</button>
      <label>{es?'Giro':'Orbit'} <input type="range" min="-180" max="180" value={angle}
        onChange={e=>{const a=Number(e.target.value);setAngle(a);camera.current.yaw=INITIAL_CAMERA.yaw+a*Math.PI/180;viz.play();}} /></label>
      <label><input type="checkbox" checked={motion} onChange={e=>setMotion(e.target.checked)} /> {es?'Flujo':'Flow'}</label>
    </div>
    <div className="of-plant-canvas" ref={host}>
      <canvas ref={canvas} aria-label={es?'Planta 3D interactiva':'Interactive 3D plant'} tabIndex={0}
        onPointerDown={e=>{drag.current={x:e.clientX,y:e.clientY,pan:e.button===2||e.shiftKey,moved:false};e.currentTarget.setPointerCapture(e.pointerId);}}
        onContextMenu={e=>e.preventDefault()}
        onPointerMove={e=>{
          const d=drag.current;if(!d)return;
          const dx=e.clientX-d.x,dy=e.clientY-d.y;
          if(Math.abs(dx)+Math.abs(dy)>1)d.moved=true;
          if(d.pan){
            const [r,u]=basis(camera.current),k=mesh.radius/(Math.min(e.currentTarget.clientWidth,e.currentTarget.clientHeight)*.435*camera.current.zoom);
            pan.current=pan.current.map((v,i)=>v+(-dx*r[i]+dy*u[i])*k) as V3;
          } else {
            camera.current.yaw-=dx*.008;camera.current.pitch=clamp(camera.current.pitch+dy*.008,.08,1.48);
            setAngle(Math.round((((camera.current.yaw-INITIAL_CAMERA.yaw)*180/Math.PI+540)%360)-180));
          }
          drag.current={...d,x:e.clientX,y:e.clientY};
          viz.play();
        }}
        onPointerUp={e=>{
          const d=drag.current;drag.current=null;if(!d||d.moved)return;
          const rect=e.currentTarget.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
          const nearest=projected.current.map(p=>({...p,dist:Math.hypot(p.x-x,p.y-y)})).sort((a,b)=>a.dist-b.dist)[0];
          if(nearest&&nearest.dist<38)onSelect(nearest.id);
        }}
        onPointerCancel={()=>{drag.current=null;}}
        onKeyDown={e=>{
          if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
          e.preventDefault();
          if(e.key==='ArrowLeft'||e.key==='ArrowRight')camera.current.yaw+=e.key==='ArrowLeft'?-.1:.1;
          else camera.current.pitch=clamp(camera.current.pitch+(e.key==='ArrowUp'?.1:-.1),.08,1.48);
          viz.play();
        }} />
      {mesh.units.map(n=><button key={n.id} data-plant-label={n.id} className="of-plant-label"
        type="button" aria-pressed={selected===n.id} onClick={()=>onSelect(selected===n.id?null:n.id)}>{unitName(n.id,lang)}</button>)}
    </div>
    {selected && <div className="of-equipment-inspector">
      <strong>{unitName(selected,lang)}</strong>
      {topology.filter(t=>t.unit===selected).map(t=><div key={t.unit}>
        {([['in',t.inputs],['out',t.outputs]] as const).map(([dir,names])=><div key={dir}>
          {dir==='in'?(es?'Entrada':'Inlet'):(es?'Salida':'Outlet')}{' · '}
          {names.map(n=>streamName(n,lang)+' '+formatWithUnit(streams[n]?.solids_tph,'t/h',lang)).join(' / ')}
        </div>)}
      </div>)}
    </div>}
    <small>{es?'Arrastre para girar, use la rueda para acercar y Mayús para desplazar. Geometría ilustrativa.':
      'Drag to orbit, scroll to zoom, shift-drag to pan. Illustrative equipment geometry.'}</small>
  </div>;
}
