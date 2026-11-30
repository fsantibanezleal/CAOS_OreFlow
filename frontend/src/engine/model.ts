/**
 * Typed inputs of the process engine (port of engine/model.py). Field names are the Python field
 * names, so a case artifact's `definition` and `nominal` are read as they are.
 */
export type Flotability = {
  floatability: number;
  optimum_size_um: number;
  fine_width: number;
  coarse_width: number;
  half_dose_gpt: number;
  unresponsive_fraction: number;
};
export type Carrier = { mineral: string; share: number; mode: string };
export type Payable = { species: string; unit: string; carriers: Carrier[]; head_grade: number };
export type MineralSpec = {
  id: string;
  fraction: number;
  grindability: number;
  liberation_size_um: number;
  liberation_slope: number;
  composite_content: number;
  host: string;
  flotation: Flotability | null;
  magnetic: boolean;
  gravity: boolean;
  /** Gravity-recoverable grains (E-11): the mineral enters the mill liberated with these sizes. */
  grains?: GrainSize | null;
};
/** A mineral's own grain sizes, as a GRG test measures them: cumulative passing at descending sieves, all passing the
 * first; the fraction passing the last sieve spreads log-uniformly down to `lower_um` (engine/model.py GrainSize). */
export type GrainSize = { size_um: number[]; passing: number[]; lower_um: number };
export type Ore = {
  minerals: MineralSpec[];
  payables: Payable[];
  work_index_kwh_t: number;
  crushing_work_index_kwh_t: number;
  quality_species: string[];
};
export type Crusher = {
  feed_f80_um: number; feed_slope: number; k1_css: number; k2_css: number; k3: number;
  beta0: number; beta1: number; beta2: number;
};
export type Mill = {
  installed_power_kw: number; alpha0: number; alpha1: number; alpha2: number; critical_size_um: number;
  reference_work_index_kwh_t: number; beta0: number; beta1: number; beta2: number; discharge_solids: number;
};
export type Cyclone = {
  sharpness: number; underflow_solids: number; diameter_cm: number; inlet_cm: number; vortex_cm: number;
  apex_cm: number; free_vortex_height_cm: number;
};
export type Bank = {
  cell_volume_m3: number; gas_holdup: number; cells: number; jg_cm_s: number; feed_solids: number; wash_factor: number;
};
export type FlotationPlant = {
  rougher: Bank; cleaner: Bank; d32_base_mm: number; d32_slope_mm_per_cm_s: number; water_floatability: number;
  entrainment_size_um: number; drainage: number; recleaner: Bank | null; regrind_energy_kwh_t: number;
  /** The cleaner tail returns to the rougher feed (the default); false sends it to the final tail (the ablation). */
  cleaner_tail_to_rougher?: boolean;
};
export type GravityPlant = {
  max_recovery: number; size_scale_um: number; composite_recovery: number; gangue_yield: number;
  /** The stream a share of which the unit treats: 'underflow' (the default) or 'mill_discharge' (E-11). */
  position?: string;
  /** Measured (size_um, per-pass capture fraction) pairs for liberated GRG. */
  size_recovery?: [number, number][];
};
export type MagneticPlant = {
  max_capture: number; fine_scale_um: number; composite_threshold: number; entrapment_base: number;
  entrapment_fines: number; entrapment_scale_um: number; cleaner_factor: number; concentrate_solids: number;
};
/** The desliming cyclone: its sharpness and declared underflow solids (mass fraction); the water split follows (P-04). */
export type DeslimePlant = { sharpness: number; underflow_solids: number };
export type GradeSpec = { species: string; minimum: number };
export type Family = 'rougher' | 'gravity_rougher' | 'magnetic' | 'deslime_rougher';
export type Plant = {
  family: Family;
  crusher: Crusher;
  mill: Mill;
  cyclone: Cyclone;
  flotation: FlotationPlant | null;
  gravity: GravityPlant | null;
  magnetic: MagneticPlant | null;
  deslime: DeslimePlant | null;
  grade_spec: GradeSpec | null;
  water_limit_m3_t: number;
};
export type OperatingPoint = {
  throughput_tph: number;
  target_p80_um: number;
  circulating_load: number;
  water_m3_t: number;
  crusher_css_mm: number;
  work_index_kwh_t: number;
  head_grade: number;
  collector_gpt: number;
  jg_cm_s: number;
  rougher_cells: number;
  gravity_bleed: number;
  deslime_cut_um: number;
  /** The host's corrected cut in the cut mode (CM-01); 0 is the target mode. */
  d50c_um: number;
};

export type Flag = { code: string; message: string };

/** A state the contract accepts but the engine cannot bring to a steady state (E-01, review of 2026-10-02): a
 * cut-mode cut at which the mill cannot draw its installed power, or that sets a circulating load above the declared
 * bound. A refusal with a code the contract's messages carry, never a solved state; engine/model.py's twin. */
export class InfeasibleState extends Error {
  constructor(readonly code: string, readonly input: string, readonly value: number, readonly limit: number | null = null) {
    super(`${code}: ${input}=${value}`);
    this.name = 'InfeasibleState';
  }

  error(): { code: string; input: string; value: number; max?: number } {
    return this.limit === null ? { code: this.code, input: this.input, value: this.value } : { code: this.code, input: this.input, value: this.value, max: this.limit };
  }
}

export class Flags {
  readonly items: Flag[] = [];

  add(code: string, message: string): void {
    if (this.items.every(item => item.code !== code)) this.items.push({ code, message });
  }
}
