// The instrument faces (PLAN.md §4: Cover, later Sleeve and Lathe). The
// object is drawn in the shader; HTML carries only annotation.
// Platter on the audio clock with analytic label blur, the tonearm following
// the track position, and the Night and Lit light states. The body is neutral;
// the album's colour lives only in the Plate's ring and level gel (owner,
// 15 October 2026, superseding "no colour from the artwork" of 5 October).

import "./instrument.css";
import { AudioClock, FixedStep, Platter, Spring } from "../../motion";
import { armAngle, offsetAngle, Tonearm, type Pt } from "./arm.ts";
import type { ModelGeometry } from "../../gpu/three-renderer";
import type { ScreenInfo } from "../../gpu/screen";
import type { Params } from "../../params";
import type { AppState, Frame, MediaState } from "../../types";
import type { Face } from "../face";

/// Beyond this gap between the face's clock and the engine's, jump instead of
/// slewing (source switch, engine restart).
const CLOCK_JUMP_S = 0.5;
/// Smoothing of the frame interval used for the blur exposure, in frames.
const EXPOSURE_FRAMES = 30;

export class InstrumentFace implements Face {
  readonly webgpuOnly = true;
  private root: HTMLElement;
  private diag: HTMLElement;
  private clock = new AudioClock();
  private platter = new Platter();
  private playing = false;
  private duration = 0;
  private frameDt = 0;
  private rate = 0;
  private available = false;
  private position = 0;
  private media: MediaState | null = null;
  private format = "";
  private scope: number[] = [];
  /// Loudest channel's RMS, dBFS, and the gel meter's smoothed fill (0..1).
  private rmsDb = -Infinity;
  private meter = 0;
  private sim = new FixedStep();
  private arm = new Tonearm(0);
  private armType = -1;
  /// Arm geometry from the 3D model (plinth-height units, screen axes, y
  /// down), replacing the 2D registry layout when the face draws the model.
  private model: { pivot: Pt; spindle: Pt; len: number; outer: number; inner: number; nullR: number; rest: number } | null = null;
  /// Light level: 0 Night, 1 Lit; raised and lowered like a physical light.
  private light = new Spring(0);
  diagText = "";

  constructor(
    readonly name: string,
    host: HTMLElement,
    private params: Params,
  ) {
    this.root = document.createElement("div");
    this.root.className = "face-instrument";
    this.diag = document.createElement("div");
    this.diag.className = "diag";
    this.root.appendChild(this.diag);
    host.appendChild(this.root);
  }

  dispose() {
    this.root.remove();
  }

  onFrame(f: Frame) {
    this.clock.onFrame(f.clock_s, performance.now());
    this.playing = f.playing;
    this.position = f.position_s;
    this.scope = f.scope ?? [];
    this.rmsDb = Math.max(...f.level.rms_dbfs);
  }

  /// What the instrument's screen shows (3D face).
  screenInfo(): ScreenInfo {
    const m = this.media;
    return {
      title: m?.available ? m.title : "",
      artist: m?.artist ?? "",
      album: m?.album ?? "",
      position: this.position,
      duration: this.duration,
      playing: this.playing,
      format: this.format,
      rpm: this.params.num("motion.platter_rpm"),
      scope: this.scope,
    };
  }

  onMedia(m: MediaState) {
    this.media = m;
    this.available = m.available;
    this.duration = m.available ? m.duration_s : 0;
  }

  /// Arm target and rest, in the arm type's own position unit: the arm angle
  /// for a pivoted arm, the stylus radius for a linear arm or a bare mark.
  setModelGeometry(g: ModelGeometry) {
    const d = g.plinth[1];
    const pt = ([x, y]: [number, number]) => ({ x: x / d, y: (d - y) / d });
    // The model's angles are counter-clockwise seen from above; screen angles
    // here are clockwise (y down).
    this.model = { pivot: pt(g.pivot_mm), spindle: pt(g.spindle_mm), len: g.arm_length / d, outer: g.groove_outer_r / d, inner: g.groove_inner_r / d, nullR: g.null_r / d, rest: -g.rest_angle };
  }

  private armTarget(type: number) {
    const P = this.params;
    const m = this.model;
    if (m) {
      const frac = this.duration > 0 ? Math.min(1, Math.max(0, this.position / this.duration)) : 0;
      const r = m.outer - frac * (m.outer - m.inner);
      const target = this.available ? (armAngle(m.pivot, m.spindle, m.len, r) ?? m.rest) : m.rest;
      return { target, rest: m.rest, beta: offsetAngle(m.pivot, m.spindle, m.len, m.nullR), travel: m.len };
    }
    const pivot = { x: P.num("instrument.pivot_x"), y: P.num("instrument.pivot_y") };
    const spindle = { x: P.num("instrument.platter_x"), y: P.num("instrument.platter_y") };
    const len = P.num("instrument.arm_length");
    const rDisc = P.num("instrument.disc_r") * P.num("instrument.platter_r");
    const outer = P.num("groove.outer_r") * rDisc;
    const inner = P.num("groove.inner_r") * rDisc;
    const rest = type === 0 ? (P.num("instrument.arm_rest_deg") * Math.PI) / 180 : type === 1 ? rDisc + P.num("instrument.linear_rest") : outer;
    let target = rest;
    if (this.available) {
      // Constant pitch: the groove radius falls linearly with time.
      const frac = this.duration > 0 ? Math.min(1, Math.max(0, this.position / this.duration)) : 0;
      const r = outer - frac * (outer - inner);
      target = type === 0 ? (armAngle(pivot, spindle, len, r) ?? rest) : r;
    }
    const beta = offsetAngle(pivot, spindle, len, P.num("instrument.arm_null_r") * rDisc);
    return { target, rest, beta, travel: type === 0 ? len : 1 };
  }

  onState(s: AppState) {
    const f = s.engine.format;
    const rpm = this.params.num("motion.platter_rpm");
    this.format = f.sample_rate
      ? `${(f.sample_rate / 1000).toFixed(1)} kHz${f.device_bits ? ` · ${f.device_bits}-bit` : ""} · ${f.locked ? "locked" : "resampled"} · ${rpm.toFixed(rpm % 1 ? 2 : 0)} rpm`
      : "";
  }


  tick(frameDt: number): number[] {
    const P = this.params;
    const t = this.clock.tick(frameDt, performance.now(), P.num("motion.clock_lock_s"), P.num("motion.clock_max_slew"), CLOCK_JUMP_S);
    const rate = (P.num("motion.platter_rpm") * 2 * Math.PI) / 60;
    if (this.playing !== this.platter.playing || (this.playing && rate !== this.rate)) {
      this.platter.set(this.playing, t, rate, P.num("motion.spinup_s"), P.num("motion.coast_s"));
      this.rate = rate;
    }
    this.frameDt += (frameDt - this.frameDt) / EXPOSURE_FRAMES;

    const a = this.platter.angle(t);
    const turn = 2 * Math.PI;
    const blur = Math.max(0, this.platter.omega(t)) * this.frameDt * P.num("motion.shutter");
    // Groove pitch from the track length: revolutions across the groove band.
    const revs = (this.duration * P.num("motion.platter_rpm")) / 60;
    const band = (P.num("groove.outer_r") - P.num("groove.inner_r")) * P.num("instrument.disc_r") * P.num("instrument.platter_r");
    const pitch = revs > 1 ? band / revs : 0;

    // Tonearm: cue lifted while paused (and, with no arm, while nothing plays).
    // The 3D model has a pivoted arm.
    const type = this.model ? 0 : P.num("instrument.arm_type");
    const arm = this.armTarget(type);
    if (type !== this.armType) {
      this.arm = new Tonearm(arm.rest);
      this.armType = type;
    }
    const wantLift = this.available ? !this.playing : type === 2;
    const motion = {
      freqHz: P.num("motion.arm_freq_hz"),
      damping: P.num("motion.arm_damping"),
      raiseS: P.num("motion.arm_raise_s"),
      lowerS: P.num("motion.arm_lower_s"),
      seek: P.num("motion.arm_seek"),
      swingLift: P.num("motion.arm_swing_lift"),
    };
    // Critically damped light: within 5 % of its target after light.transition_s
    // (a critically damped spring settles to 5 % in 4.74 / omega).
    const lightHz = 4.74 / (2 * Math.PI * P.num("light.transition_s"));
    const alpha = this.sim.run(frameDt, P.num("motion.sim_rate_hz"), (dt) => {
      this.arm.step(dt, arm.target, arm.travel, wantLift, motion);
      this.light.step(P.num("light.state"), dt, lightHz, 1);
    });
    const progress = this.duration > 0 ? Math.min(1, Math.max(0, this.position / this.duration)) : 0;

    this.diag.textContent = P.num("system.show_diagnostics") ? this.diagText : "";
    const level = Math.min(1, Math.max(0, this.light.at(alpha)));
    // Gel meter: RMS mapped from floor to ceiling, rising and falling at
    // their own rates (silent when nothing plays).
    const floor = P.num("motion.meter_floor_db");
    const want = this.playing ? Math.min(1, Math.max(0, (this.rmsDb - floor) / (P.num("motion.meter_ceiling_db") - floor))) : 0;
    const tau = want > this.meter ? P.num("motion.meter_attack_s") : P.num("motion.meter_release_s");
    this.meter += (want - this.meter) * (1 - Math.exp(-frameDt / tau));
    return [a - turn * Math.floor(a / turn), blur, pitch, 0, this.arm.pos.at(alpha), this.arm.liftAt(alpha), arm.beta, progress, level, this.meter, 0, 0];
  }

  /// Measured state for the acceptance checks (scripts/phase1-check.mjs).
  report() {
    const t = this.clock.now;
    return { clock_s: t, engine_clock_s: this.clock.engine(performance.now()), revolutions: this.platter.angle(t) / (2 * Math.PI), rpm: (this.platter.omega(t) * 60) / (2 * Math.PI), playing: this.platter.playing, arm_pos: this.arm.pos.x, arm_lift: this.arm.lift, light: this.light.x };
  }

  layout(_viewW: number, _viewH: number) {}
}
