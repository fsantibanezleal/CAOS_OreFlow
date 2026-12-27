import { describe, expect, it } from 'vitest';
import { basis, dot, flowPoints, INITIAL_CAMERA, plantMesh } from '../workbench/plantScene';

describe('plant geometry', () => {
  it('uses an orthonormal camera basis through a full orbit', () => {
    for (const yaw of [-Math.PI, 0, Math.PI, 2*Math.PI]) {
      const [r,u,f] = basis({...INITIAL_CAMERA,yaw});
      expect(dot(r,u)).toBeCloseTo(0);
      expect(dot(u,f)).toBeCloseTo(0);
      expect(dot(r,r)).toBeCloseTo(1);
      expect(dot(f,f)).toBeCloseTo(1);
    }
  });
  it('builds finite equipment meshes and moves only positive flows', () => {
    const mesh=plantMesh([
      {unit:'crusher',inputs:['feed'],outputs:['crushed'],water_added_tph:0},
      {unit:'mill',inputs:['crushed'],outputs:['ground'],water_added_tph:0},
      {unit:'cyclone',inputs:['ground'],outputs:['overflow'],water_added_tph:0},
    ],['overflow'],[],{feed:640,crushed:640,ground:640,overflow:640});
    expect(mesh.units).toHaveLength(3);
    expect(mesh.vertices.length).toBeGreaterThan(0);
    expect(mesh.vertices.every(Number.isFinite)).toBe(true);
    expect(mesh.bounds).toHaveLength(8);
    expect(flowPoints(mesh.lines,0).length).toBeGreaterThan(0);
    expect(flowPoints([{points:[[0,0,0],[1,0,0]],flow:0}],1)).toHaveLength(0);
  });
});
