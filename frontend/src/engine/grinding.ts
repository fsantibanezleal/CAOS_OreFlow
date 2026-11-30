/**
 * Closed ball-mill circuit: energy-specific population balance, cyclone, gravity bleed, water (port of
 * engine/grinding.py; theory in docs/methodologies/03_grinding-circuit.md). For each mineral the steady
 * state satisfies (T^-1(e) - diag(r)) p = f + s; valuable minerals are solved first because their
 * composites define the host-gangue source; composites are host-limited as a fixed point. Two modes: the target
 * mode meets the grind target at the design circulating load; the cut mode (d50c_um > 0, CM-02) holds the given
 * host cut, draws the installed power, and the P80 and the circulating load follow, with the underflow water
 * following the achieved load (a fixed point per energy).
 */
import { bondEnergy, breakageMatrix, MillOperator, selectionEnergy } from './comminution';
import { constant } from './constants';
import { correctedCut, reducedPartition, sizeCluster, type PlittSizing } from './cyclone';
import { interp } from './grid';
import { grid, type SizeGrid, type Vec } from './grid';
import { minusDiagonal, solve } from './linalg';
import { InfeasibleState, type Flags, type OperatingPoint, type Plant } from './model';
import type { ResolvedOre } from './ore';
import { RootError, solveDecreasing } from './roots';
import { partitionSpecies, speciesDefs, toMinerals, toSpecies, type Species, type SpeciesDef } from './species';
import { Stream } from './streams';

type ByMineral = Record<string, Vec>;

export type PassResult = {
  product: ByMineral; underflow: ByMineral; overflow: ByMineral; gravity: ByMineral; circulatingLoad: number;
  /** New feed plus what returns to the mill: the tonnage the energy per pass acts on (C-03). */
  millFeedTph: number;
  /** The host-limited composites and the cut mode's load settled; flagged only for the reported pass (K-11). */
  compositeConverged: boolean; loadConverged: boolean;
};

export type GrindingResult = {
  energy_per_pass_kwh_t: number;
  specific_energy_kwh_t: number;
  power_kw: number;
  required_power_kw: number;
  power_limited: boolean;
  cut_um: number;
  bypass: number;
  circulating_load: number;
  target_p80_um: number;
  p80_um: number;
  feed_f80_um: number;
  streams: Record<string, Stream>;
  /** Applied underflow share of each class; null where the class is empty (P-02). */
  partition: Record<string, Array<number | null>>;
  /** Authored or imported per-size capture response evaluated on the engine size grid. */
  gravity_response: number[] | null;
  sizing: PlittSizing | null;
  water: Record<string, number>;
  gold_circulating_load: number | null;
  defs: SpeciesDef[];
  overflow_species: Species;
  species_consistency: number;
  composite_scale: Vec;
  /** The cut was given and the P80 and the load follow (CM-03). */
  cut_mode: boolean;
};

const vsum = (v: Vec) => { let s = 0.0; for (let i = 0; i < v.length; i += 1) s += v[i]; return s; };

/** How many times slower than the ore gravity-recoverable gold breaks at each size (engine/grinding.py grg_slowdown). */
export function grgSlowdown(size: Vec): Vec {
  const sizes = constant<number[]>('gravity.grg_selection_sizes_um').map(Math.log);
  const slower = constant<number[]>('gravity.grg_selection_slowdown').map(Math.log);
  const out = new Float64Array(size.length);
  for (let i = 0; i < size.length; i += 1) out[i] = Math.exp(interp(Math.log(size[i]), sizes, slower));
  return out;
}

export class GrindingCircuit {
  readonly g: SizeGrid;
  readonly operators: Record<string, MillOperator> = {};
  readonly newFeedTph: number;
  readonly waterOver: number;
  waterUnder: number;
  bypass: number;
  readonly bleed: number;
  readonly rhoHost: number;
  readonly atDischarge: boolean;
  readonly meanGrindability: number;
  private cutGuess: number;
  private loadGuess: number;
  compositeScale: Vec;

  constructor(readonly ore: ResolvedOre, readonly plant: Plant, readonly op: OperatingPoint, readonly feed: ByMineral, readonly flags: Flags) {
    this.g = grid();
    const mill = plant.mill;
    const b = breakageMatrix(mill.beta0, mill.beta1, mill.beta2);
    // The work index is the ore's hardness. A mineral's grindability says how fast it breaks relative
    // to the rest of the ore: the energy a mineral needs for a given reduction goes as 1/grindability,
    // and the ore's specific energy (what the work index measures) is the mass-weighted sum of those,
    // so the ore breaks like one mineral at the mass-weighted harmonic mean. The selection is divided by
    // that mean: the ore as a whole breaks at the rate its work index sets, and the grindabilities only
    // share the breakage among the minerals.
    let inverse = 0.0;
    for (const m of ore.ids) inverse += ore.fraction[m] / ore.spec[m].grindability;
    const meanGrindability = 1.0 / inverse;
    this.meanGrindability = meanGrindability;
    const base = selectionEnergy(mill, op.work_index_kwh_t);
    for (let i = 0; i < base.length; i += 1) base[i] /= meanGrindability;
    const slow = grgSlowdown(this.g.size);
    for (const m of ore.ids) {
      const spec = ore.spec[m];
      const selection = new Float64Array(this.g.n);
      if ((spec.grains ?? null) !== null) {
        // gravity-recoverable grains break slower than the ore, by Banisi's ratio (E-11)
        for (let i = 0; i < this.g.n; i += 1) selection[i] = base[i] * meanGrindability / slow[i];
      } else if (ore.valuable.includes(m)) {
        const lib = ore.liberation[m];
        // liberated grains break at their own rate, composites at the ore's rate
        for (let i = 0; i < this.g.n; i += 1) selection[i] = base[i] * (lib[i] * spec.grindability + (1.0 - lib[i]) * meanGrindability);
      } else {
        for (let i = 0; i < this.g.n; i += 1) selection[i] = base[i] * spec.grindability;
      }
      this.operators[m] = new MillOperator(selection, b);
    }
    let total = 0.0;
    for (const v of Object.values(feed)) total += vsum(v);
    this.newFeedTph = total;
    const waterDensity = constant('water.density_t_m3');
    const su = plant.cyclone.underflow_solids;
    this.waterOver = this.newFeedTph * op.water_m3_t * waterDensity;
    this.waterUnder = op.circulating_load * this.newFeedTph * (1.0 - su) / su;
    this.bypass = this.waterUnder / (this.waterUnder + this.waterOver);
    this.bleed = plant.gravity !== null ? op.gravity_bleed : 0.0;
    const position = plant.gravity?.position ?? 'underflow';
    if (plant.gravity !== null && position !== 'underflow' && position !== 'mill_discharge') throw new Error(`unknown gravity position '${position}'`);
    // Laplante's model and its published example treat a share of the mill discharge before the cyclone (E-11)
    this.atDischarge = plant.gravity !== null && position === 'mill_discharge';
    this.rhoHost = ore.density[ore.host];
    this.cutGuess = Math.log(Math.max(op.target_p80_um, 1.0));
    this.loadGuess = op.circulating_load;
    this.compositeScale = new Float64Array(this.g.n).fill(1.0);
    for (const m of ore.valuable) {
      const host = ore.spec[m].host;
      if (ore.spec[m].composite_content > 0.0 && host && host !== ore.host) {
        throw new Error(`composites of ${m} must be hosted by the balance gangue ${ore.host}`);
      }
    }
  }

  /** The density-correction exponent of a mineral's cut: fitted for gravity-recoverable grains, Stokes otherwise. */
  exponent(m: string): number {
    return (this.ore.spec[m].grains ?? null) !== null ? constant('cyclone.grg_density_exponent') : 0.5;
  }

  private gravityCurve(): Vec {
    const gp = this.plant.gravity as NonNullable<Plant['gravity']>;
    const out = new Float64Array(this.g.n);
    if (![gp.max_recovery, gp.composite_recovery, gp.gangue_yield].every(Number.isFinite) ||
      gp.max_recovery < 0 || gp.max_recovery > 1 || gp.composite_recovery < 0 || gp.composite_recovery > 1 ||
      gp.gangue_yield < 0 || gp.gangue_yield > 1 || !Number.isFinite(gp.size_scale_um) || gp.size_scale_um <= 0) {
      throw new Error('gravity recovery parameters must be finite fractions in [0, 1] and size_scale_um must be positive');
    }
    if (gp.size_recovery && gp.size_recovery.length > 0) {
      const curve = gp.size_recovery;
      if (curve.length < 2 || curve.some(([size, capture], i) => !Number.isFinite(size) || size <= 0 ||
        !Number.isFinite(capture) || capture < 0 || capture > 1 || (i > 0 && size <= curve[i - 1][0]))) {
        throw new Error('gravity size_recovery requires ascending positive sizes and capture fractions in [0, 1]');
      }
      const xs = curve.map(([size]) => Math.log(size));
      for (let i = 0; i < this.g.n; i += 1) {
        const x = Math.log(this.g.size[i]);
        if (x <= xs[0]) out[i] = curve[0][1];
        else if (x >= xs[xs.length - 1]) out[i] = curve[curve.length - 1][1];
        else {
          let j = 0;
          while (xs[j + 1] < x) j += 1;
          const t = (x - xs[j]) / (xs[j + 1] - xs[j]);
          out[i] = curve[j][1] + t * (curve[j + 1][1] - curve[j][1]);
        }
      }
      return out;
    }
    for (let i = 0; i < this.g.n; i += 1) out[i] = gp.max_recovery * (1.0 - Math.exp(-Math.pow(this.g.size[i] / gp.size_scale_um, 2.0)));
    return out;
  }

  /** One steady-state solve with composites scaled by `scale` per class (1 = declared content). */
  private pass(energyPerPass: number, cut: number, scale: Vec): [PassResult, Vec] {
    const { ore } = this;
    const n = this.g.n;
    const rf = this.bypass;
    const bleed = this.bleed;
    const sharp = this.plant.cyclone.sharpness;
    const yHost = reducedPartition(cut, sharp);
    const product: ByMineral = {};
    const under: ByMineral = {};
    const over: ByMineral = {};
    const grav: ByMineral = {};
    const hostSource = new Float64Array(n);
    const demand = new Float64Array(n);
    for (const m of ore.valuable) {
      const spec = ore.spec[m];
      const c = spec.composite_content;
      const lib = ore.liberation[m];
      const yLib = reducedPartition(correctedCut(cut, this.rhoHost, ore.density[m], this.exponent(m)), sharp);
      const yComp = c > 0.0 ? reducedPartition(correctedCut(cut, this.rhoHost, ore.compositeDensity(m)), sharp) : yLib;
      const gc = bleed > 0.0 && spec.gravity ? this.gravityCurve() : null;
      const lockedFraction = new Float64Array(n);
      const freeFraction = new Float64Array(n);
      const aLib = new Float64Array(n);
      const aComp = new Float64Array(n);
      const cUnder = new Float64Array(n);
      const gFrac = new Float64Array(n);
      const returning = new Float64Array(n);
      const discharge = this.atDischarge && bleed > 0.0;
      const gp = this.plant.gravity;
      let survive = 1.0;          // share of the locked class that reaches the cyclone
      if (discharge && gp !== null) survive = spec.gravity ? 1.0 - bleed * gp.composite_recovery : 1.0 - bleed * gp.gangue_yield;
      for (let i = 0; i < n; i += 1) {
        const unliberated = 1.0 - lib[i];
        lockedFraction[i] = c > 0.0 ? unliberated * scale[i] : 0.0;
        freeFraction[i] = 1.0 - lockedFraction[i];
        aLib[i] = rf + (1.0 - rf) * yLib[i];
        aComp[i] = rf + (1.0 - rf) * yComp[i];
        if (discharge && gp !== null) {
          // the unit takes its share of the mill discharge; the cyclone classifies what it leaves
          if (spec.gravity) {
            const take = bleed * (gc as Vec)[i];
            gFrac[i] = take * freeFraction[i] + bleed * gp.composite_recovery * lockedFraction[i];
            cUnder[i] = freeFraction[i] * (1.0 - take) * aLib[i] + lockedFraction[i] * (1.0 - bleed * gp.composite_recovery) * aComp[i];
          } else {
            const gy = bleed * gp.gangue_yield;
            gFrac[i] = gy;
            cUnder[i] = (1.0 - gy) * (freeFraction[i] * aLib[i] + lockedFraction[i] * aComp[i]);
          }
          returning[i] = cUnder[i];
        } else {
          cUnder[i] = freeFraction[i] * aLib[i] + lockedFraction[i] * aComp[i];
          if (gc !== null) {
            gFrac[i] = bleed * (gc[i] * freeFraction[i] * aLib[i] + (gp as NonNullable<Plant['gravity']>).composite_recovery * lockedFraction[i] * aComp[i]);
          } else if (bleed > 0.0) {
            gFrac[i] = bleed * (gp as NonNullable<Plant['gravity']>).gangue_yield * cUnder[i];
          }
          returning[i] = cUnder[i] - gFrac[i];
        }
      }
      const p = solve(minusDiagonal(this.operators[m].inverse(energyPerPass), returning), this.feed[m]);
      const u = new Float64Array(n);
      const gv = new Float64Array(n);
      const o = new Float64Array(n);
      for (let i = 0; i < n; i += 1) {
        u[i] = cUnder[i] * p[i]; gv[i] = gFrac[i] * p[i];
        o[i] = this.atDischarge ? p[i] - gv[i] - u[i] : p[i] - u[i];
      }
      product[m] = p; under[m] = u; grav[m] = gv; over[m] = o;
      if (c > 0.0) {
        for (let i = 0; i < n; i += 1) {
          demand[i] += (1.0 - lib[i]) * p[i] * (1.0 - c) / c;
          const compositeHost = (1.0 - rf) * lockedFraction[i] * p[i] * (1.0 - c) / c * (yComp[i] - yHost[i]);
          hostSource[i] += this.atDischarge ? compositeHost * survive : compositeHost;
        }
      }
    }
    for (const m of ore.ids) {
      if (ore.valuable.includes(m)) continue;
      const y = m === ore.host ? yHost : reducedPartition(correctedCut(cut, this.rhoHost, ore.density[m]), sharp);
      const gYield = bleed > 0.0 ? bleed * (this.plant.gravity as NonNullable<Plant['gravity']>).gangue_yield : 0.0;
      const c0 = new Float64Array(n);
      const returning = new Float64Array(n);
      const rhs = new Float64Array(n);
      for (let i = 0; i < n; i += 1) {
        c0[i] = rf + (1.0 - rf) * y[i];
        returning[i] = (1.0 - gYield) * c0[i];
        const source = m === ore.host ? hostSource[i] : 0.0;
        // at the discharge the unit's gangue yield leaves the mill discharge and the whole underflow returns
        rhs[i] = this.atDischarge ? this.feed[m][i] + source : this.feed[m][i] + (1.0 - gYield) * source;
      }
      const p = solve(minusDiagonal(this.operators[m].inverse(energyPerPass), returning), rhs);
      const u = new Float64Array(n);
      const gv = new Float64Array(n);
      const o = new Float64Array(n);
      for (let i = 0; i < n; i += 1) {
        const source = m === ore.host ? hostSource[i] : 0.0;
        if (this.atDischarge) {
          u[i] = (1.0 - gYield) * c0[i] * p[i] + source;
          gv[i] = gYield * p[i];
          o[i] = p[i] - gv[i] - u[i];
        } else {
          u[i] = c0[i] * p[i] + source;
          gv[i] = gYield * u[i];
          o[i] = p[i] - u[i];
        }
      }
      product[m] = p; under[m] = u; grav[m] = gv; over[m] = o;
    }
    let totalUnder = 0.0;
    for (const u of Object.values(under)) totalUnder += vsum(u);
    // on the underflow the gravity concentrate leaves the loop; on the discharge the whole underflow returns (C-03)
    let returned = totalUnder;
    if (!this.atDischarge) for (const v of Object.values(grav)) returned -= vsum(v);
    return [{ product, underflow: under, overflow: over, gravity: grav, circulatingLoad: totalUnder / this.newFeedTph,
      millFeedTph: this.newFeedTph + returned, compositeConverged: true, loadConverged: true }, demand];
  }

  /** Steady state with host-limited composites, the same rule as species.toSpecies. */
  run(energyPerPass: number, cut: number): PassResult {
    const n = this.g.n;
    let scale = new Float64Array(n).fill(1.0);
    const tolerance = constant('numerics.composite_scale_tolerance');
    let result: PassResult | null = null;
    for (let k = 0; k < constant('numerics.composite_scale_max_iterations'); k += 1) {
      const [r, demand] = this.pass(energyPerPass, cut, scale);
      result = r;
      const host = r.product[this.ore.host];
      const limited = new Float64Array(n).fill(1.0);
      let change = 0.0;
      for (let i = 0; i < n; i += 1) {
        // an empty class carries round-off, which must not divide 0 by 0 (as in grinding.py)
        if (demand[i] > Math.max(host[i], 0.0)) limited[i] = Math.max(host[i], 0.0) / demand[i];
        change = Math.max(change, Math.abs(limited[i] - scale[i]));
      }
      if (change <= tolerance) { this.compositeScale = limited; return r; }
      scale = limited;
    }
    // recorded on the pass and flagged only if it is the pass reported, never at a root search's trial point (K-11)
    (result as PassResult).compositeConverged = false;
    this.compositeScale = scale;
    return result as PassResult;
  }

  /** Underflow fraction (with bypass) of every particle class at the given host cut. */
  speciesUnderflow(cut: number, defs: SpeciesDef[]): Species {
    const rf = this.bypass;
    const sharp = this.plant.cyclone.sharpness;
    const out: Species = {};
    for (const d of defs) {
      const exponent = d.kind === 'liberated' ? this.exponent(d.mineral) : 0.5;
      const y = reducedPartition(correctedCut(cut, this.rhoHost, d.density, exponent), sharp);
      const v = new Float64Array(y.length);
      for (let i = 0; i < y.length; i += 1) v[i] = rf + (1.0 - rf) * y[i];
      out[d.id] = v;
    }
    return out;
  }

  solveCut(energyPerPass: number): number {
    const target = this.op.circulating_load;
    const [lo, hi] = constant<number[]>('grinding.cut_bracket_um').map(v => Math.log(v));
    const floor = constant('numerics.load_log_floor');
    // a zero load stays finite and on the low-load side (K-11)
    const f = (x: number) => Math.log(this.run(energyPerPass, Math.exp(x)).circulatingLoad + floor) - Math.log(target);
    const x = solveDecreasing(f, this.cutGuess, Math.log(constant('numerics.cut_search_step_ratio')), lo, hi);
    this.cutGuess = x;
    return Math.exp(x);
  }

  /** Underflow water and bypass for a circulating load (the design one in the target mode). */
  private setLoad(load: number): void {
    const su = this.plant.cyclone.underflow_solids;
    this.waterUnder = load * this.newFeedTph * (1.0 - su) / su;
    this.bypass = this.waterUnder / (this.waterUnder + this.waterOver);
  }

  /** The cut mode's pass: the bypass follows the achieved circulating load, a fixed point from the last load found. */
  runAtCut(energyPerPass: number, cut: number): PassResult {
    const tolerance = constant('numerics.cut_mode_load_tolerance');
    let load = this.loadGuess;
    let result: PassResult | null = null;
    for (let k = 0; k < constant('numerics.cut_mode_load_max_iterations'); k += 1) {
      this.setLoad(load);
      result = this.run(energyPerPass, cut);
      if (Math.abs(result.circulatingLoad - load) <= tolerance * Math.max(1.0, load)) {
        this.loadGuess = result.circulatingLoad;
        return result;
      }
      load = result.circulatingLoad;
    }
    (result as PassResult).loadConverged = false;
    return result as PassResult;
  }

  /** The energy per pass at which the mill draws `powerKw` with the host cut held at `cut` (CM-02). */
  solveAtCut(cut: number, powerKw: number): [number, PassResult] {
    const [lo, hi] = constant<number[]>('grinding.energy_bracket_kwh_t').map(v => Math.log(v));
    // the mill draws its energy per pass on its own feed, the new feed plus what returns (C-03)
    const f = (x: number) => {
      const e = Math.exp(x);
      return Math.log(powerKw) - Math.log(e * this.runAtCut(e, cut).millFeedTph);
    };
    const guess = Math.log(powerKw / ((1.0 + this.loadGuess) * this.newFeedTph));
    let energy: number;
    try {
      energy = Math.exp(solveDecreasing(f, Math.min(Math.max(guess, lo), hi), Math.log(2.0), lo, hi));
    } catch (error) {
      if (!(error instanceof RootError)) throw error;
      // no steady state at installed power at this cut (E-01): refused, as engine/grinding.py does
      throw new InfeasibleState('power_unreachable_at_cut', 'd50c_um', cut);
    }
    return [energy, this.runAtCut(energy, cut)];
  }

  overflowP80(energyPerPass: number): number {
    const cut = this.solveCut(energyPerPass);
    const result = this.run(energyPerPass, cut);
    const total = this.g.zeros();
    for (const mass of Object.values(result.overflow)) for (let i = 0; i < total.length; i += 1) total[i] += mass[i];
    return this.g.p80(total);
  }

  /** The cut that holds the design load at this energy, its pass, and whether the load was out of reach; out of reach,
   * the cut stays at the bracket end on the side where the root lies (grinding.py _cut_and_pass, K-11). */
  private cutAndPass(energy: number): [number, PassResult, boolean] {
    try {
      const cut = this.solveCut(energy);
      return [cut, this.run(energy, cut), false];
    } catch (error) {
      if (!(error instanceof RootError)) throw error;
      const bracket = constant<number[]>('grinding.cut_bracket_um');
      // the load stays below the design even at the finest cut: the root lies below the bracket; otherwise above
      const cut = error.side === 'below' ? bracket[0] : bracket[1];
      return [cut, this.run(energy, cut), true];
    }
  }

  solve(): GrindingResult {
    const { op, plant, g } = this;
    const feedTotal = g.zeros();
    for (const mass of Object.values(this.feed)) for (let i = 0; i < feedTotal.length; i += 1) feedTotal[i] += mass[i];
    const f80 = g.p80(feedTotal);
    if (op.d50c_um > 0.0) return this.solveCutMode(f80);
    const [lo, hi] = constant<number[]>('grinding.energy_bracket_kwh_t').map(v => Math.log(v));
    const guess = Math.max(bondEnergy(op.work_index_kwh_t, f80, op.target_p80_um), constant('numerics.energy_guess_floor_kwh_t'))
      / (1.0 + op.circulating_load);
    const f = (x: number) => Math.log(this.overflowP80(Math.exp(x))) - Math.log(op.target_p80_um);
    let energy: number;
    try {
      energy = Math.exp(solveDecreasing(f, Math.log(guess), Math.log(2.0), lo, hi));
    } catch (error) {
      if (!(error instanceof RootError)) throw error;
      this.flags.add('target_unreachable', 'The target P80 cannot be reached at the design circulating load within the energy search range.');
      // the side of the failure says which end is nearest the target; nothing is re-evaluated unguarded (K-11)
      energy = error.side === 'below' ? Math.exp(lo) : Math.exp(hi);
    }
    let [cut, result, unreachable] = this.cutAndPass(energy);
    const required = energy * result.millFeedTph;
    const installed = plant.mill.installed_power_kw;
    const limited = required > installed;
    if (limited) {
      this.flags.add('power_limited', 'Required mill power exceeds the installed power; the circuit runs at installed power with a coarser product.');
      // e = P_inst / mill feed at e: the mill feed moves with e only through the gravity unit's take (C-03)
      const tolerance = constant('numerics.power_limit_tolerance');
      let settled = false;
      for (let k = 0; k < constant('numerics.root_max_iterations') && !settled; k += 1) {
        const updated = installed / result.millFeedTph;
        settled = Math.abs(updated - energy) <= tolerance * energy;
        energy = updated;
        [cut, result, unreachable] = this.cutAndPass(energy);
      }
      if (!settled) this.flags.add('power_limit_not_converged', 'The energy at installed power did not settle; the last pass is reported.');
    }
    if (unreachable) this.flags.add('circulating_load_unreachable', 'The design circulating load cannot be held at this energy; the cut is at its search limit.');
    return this.report(energy, cut, result, f80, required, limited);
  }

  /** The cut mode at installed power (CM-02, CM-03): the P80 and the circulating load are results. */
  private solveCutMode(f80: number): GrindingResult {
    const cut = this.op.d50c_um;
    const [energy, result] = this.solveAtCut(cut, this.plant.mill.installed_power_kw);
    const load = result.circulatingLoad;
    const bound = constant<number>('grinding.cut_mode_load_max');
    if (load > bound) throw new InfeasibleState('circulating_load_above_bound', 'd50c_um', cut, bound);
    const [low, high] = constant<number[]>('grinding.cut_mode_load_range');
    if (!(low <= load && load <= high)) {
      this.flags.add('circulating_load_out_of_range',
        `The cut sets a circulating load of ${(100.0 * load).toFixed(0)}%, outside the ${(100.0 * low).toFixed(0)} to ${(100.0 * high).toFixed(0)}% the target mode accepts.`);
    }
    return this.report(energy, cut, result, f80, energy * result.millFeedTph, false, true);
  }

  private report(energy: number, cut: number, r: PassResult, f80: number, required: number, limited: boolean,
    cutMode = false): GrindingResult {
    const { ore, op, plant, g } = this;
    // solver conditions of the reported pass only (K-11)
    if (!r.compositeConverged) this.flags.add('composite_scale_not_converged', 'Host-limited composites did not converge in the grinding circuit; the last pass is reported.');
    if (!r.loadConverged) this.flags.add('cut_mode_load_not_converged', 'The circulating load of the cut mode did not settle; the last pass is reported.');
    const n = g.n;
    const waterDensity = constant('water.density_t_m3');
    let millSolids = 0.0;
    for (const p of Object.values(r.product)) millSolids += vsum(p);
    const smd = plant.mill.discharge_solids;
    const waterMillDischarge = millSolids * (1.0 - smd) / smd;
    const waterCycloneFeed = this.waterOver + this.waterUnder;
    const millAddition = waterMillDischarge - this.waterUnder;
    const sumpAddition = waterCycloneFeed - waterMillDischarge;
    if (millAddition < 0.0) this.flags.add('mill_water_negative', 'The recycled underflow carries more water than the declared mill discharge density allows.');
    if (sumpAddition < 0.0) this.flags.add('sump_water_negative', 'The declared mill discharge is wetter than the cyclone feed; no sump dilution is possible.');
    const discharge = this.atDischarge && this.bleed > 0.0;
    // at the discharge the unit's tails rejoin the cyclone feed and the whole underflow returns
    const recycle: ByMineral = {};
    const cycloneSolids: ByMineral = {};
    for (const m of ore.ids) {
      const v = new Float64Array(n);
      const c = new Float64Array(n);
      for (let i = 0; i < n; i += 1) {
        v[i] = discharge ? r.underflow[m][i] : r.underflow[m][i] - r.gravity[m][i];
        c[i] = discharge ? r.product[m][i] - r.gravity[m][i] : r.product[m][i];
      }
      recycle[m] = v;
      cycloneSolids[m] = c;
    }
    const pick = (source: ByMineral, fn?: (m: string, i: number) => number) => {
      const out: ByMineral = {};
      for (const m of ore.ids) {
        const v = new Float64Array(n);
        for (let i = 0; i < n; i += 1) v[i] = fn ? fn(m, i) : source[m][i];
        out[m] = v;
      }
      return out;
    };
    const streams: Record<string, Stream> = {
      new_feed: new Stream(pick(this.feed), 0.0),
      mill_feed: new Stream(pick(this.feed, (m, i) => this.feed[m][i] + recycle[m][i]), waterMillDischarge),
      mill_discharge: new Stream(pick(r.product), waterMillDischarge),
      cyclone_feed: new Stream(pick(cycloneSolids), waterCycloneFeed),
      cyclone_underflow: new Stream(pick(r.underflow), this.waterUnder),
      cyclone_overflow: new Stream(pick(r.overflow), this.waterOver),
      recycle: new Stream(recycle, this.waterUnder),
    };
    if (discharge) {
      streams.gravity_feed = new Stream(pick(r.product, (m, i) => this.bleed * r.product[m][i]), this.bleed * waterMillDischarge);
      streams.gravity_concentrate = new Stream(pick(r.gravity), 0.0);
      streams.sump_feed = new Stream(pick(cycloneSolids), waterMillDischarge);
    } else if (this.bleed > 0.0) {
      streams.gravity_feed = new Stream(pick(r.underflow, (m, i) => this.bleed * r.underflow[m][i]), this.bleed * this.waterUnder);
      streams.gravity_concentrate = new Stream(pick(r.gravity), 0.0);
    }
    const totalOver = g.zeros();
    for (const mass of Object.values(r.overflow)) for (let i = 0; i < n; i += 1) totalOver[i] += mass[i];
    let solidsVolume = 0.0;
    for (const m of ore.ids) solidsVolume += vsum(cycloneSolids[m]) / ore.density[m];
    let cycloneSolidsTph = millSolids;
    if (discharge) {
      cycloneSolidsTph = 0.0;
      for (const v of Object.values(cycloneSolids)) cycloneSolidsTph += vsum(v);
    }
    const rhoMean = cycloneSolidsTph / solidsVolume;
    const sizing = sizeCluster(plant.cyclone, correctedCut(cut, this.rhoHost, rhoMean), solidsVolume,
      waterCycloneFeed / waterDensity, cycloneSolidsTph, waterCycloneFeed);
    const floor = constant('numerics.curve_class_share_floor');
    // the share of each class of the cyclone feed that reports to the underflow, liberated grains and composites
    // together, as the circuit applies it (P-02); a class holding almost none of the mineral is empty
    const applied = (m: string): Array<number | null> => {
      const feed = cycloneSolids[m];
      const limit = floor * vsum(feed);
      return Array.from(feed, (v, i) => (v > limit ? r.underflow[m][i] / v : null));
    };
    const partition: Record<string, Array<number | null>> = { host: applied(ore.host) };
    for (const m of ore.valuable) partition[m] = applied(m);
    // the gravity-recoverable gold: the minerals with declared grains, the one selector of the GRG (L-3)
    const gold = ore.ids.filter(m => (ore.spec[m].grains ?? null) !== null);
    let goldCl: number | null = null;
    if (gold.length > 0) {
      let feedGold = 0.0;
      let underGold = 0.0;
      for (const m of gold) { feedGold += vsum(this.feed[m]); underGold += vsum(r.underflow[m]); }
      goldCl = feedGold > 0.0 ? underGold / feedGold : 0.0;
    }
    const defs = speciesDefs(ore);
    const productSpecies = toSpecies(new Stream(cycloneSolids, 0.0), ore, defs);
    const overflowSpecies = partitionSpecies(productSpecies, this.speciesUnderflow(cut, defs))[1];
    const rebuilt = toMinerals(overflowSpecies, defs, ore);
    // each mineral against its own overflow, so a trace mineral's split is held as tightly as the gangue's (K-10)
    let consistency = 0.0;
    for (const m of ore.ids) {
      let scale = 0.0;
      let worst = 0.0;
      for (let i = 0; i < n; i += 1) {
        scale = Math.max(scale, Math.abs(r.overflow[m][i]));
        worst = Math.max(worst, Math.abs(rebuilt[m][i] - r.overflow[m][i]));
      }
      if (scale > 0.0) consistency = Math.max(consistency, worst / scale);
    }
    // the energy per pass acts on the mill feed; per tonne of new feed (C-03)
    const specific = energy * r.millFeedTph / this.newFeedTph;
    const p80 = g.p80(totalOver);
    return {
      energy_per_pass_kwh_t: energy, specific_energy_kwh_t: specific, power_kw: energy * r.millFeedTph,
      required_power_kw: required, power_limited: limited, cut_um: cut, bypass: this.bypass,
      // in the cut mode nothing targets the P80: the achieved one is reported in its place
      circulating_load: r.circulatingLoad, target_p80_um: cutMode ? p80 : op.target_p80_um, p80_um: p80, feed_f80_um: f80,
      streams, partition, sizing,
      gravity_response: this.plant.gravity ? Array.from(this.gravityCurve()) : null,
      water: { overflow_tph: this.waterOver, underflow_tph: this.waterUnder, mill_discharge_tph: waterMillDischarge,
        mill_addition_tph: millAddition, sump_addition_tph: sumpAddition },
      gold_circulating_load: goldCl, defs, overflow_species: overflowSpecies, species_consistency: consistency,
      composite_scale: Float64Array.from(this.compositeScale), cut_mode: cutMode,
    };
  }
}
