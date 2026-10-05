// The instrument faces (PLAN.md §4: Cover, later Sleeve and Lathe). The
// object is drawn in the shader; HTML carries only annotation.
// Milestone 4: platter on the audio clock with analytic label blur, the
// tonearm following the track position, Night and Lit light states and the
// artwork's colourway. The display comes in a later milestone.

import "./instrument.css";
import { AudioClock, FixedStep, Platter, Spring } from "../../motion";
import { Colourway } from "./colourway.ts";
import { armAngle, offsetAngle, Tonearm } from "./arm.ts";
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
  private sim = new FixedStep();
  private arm = new Tonearm(0);
  private armType = -1;
  /// Light level: 0 Night, 1 Lit; raised and lowered like a physical light.
  private light = new Spring(0);
  private colourway = new Colourway();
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
  }

  onMedia(m: MediaState) {
    this.available = m.available;
    this.duration = m.available ? m.duration_s : 0;
  }

  /// Arm target and rest, in the arm type's own position unit: the arm angle
  /// for a pivoted arm, the stylus radius for a linear arm or a bare mark.
  private armTarget(type: number) {
    const P = this.params;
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

  onState(_s: AppState) {}

  onArtwork(img: ImageBitmap | null) {
    this.colourway.setArtwork(img);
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
    const type = P.num("instrument.arm_type");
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
    const tint = this.colourway.step(frameDt, P.num("palette.tint_chroma"), P.num("palette.chroma_ref"), P.num("palette.tint_lightness"), P.num("palette.crossfade_s"));
    const progress = this.duration > 0 ? Math.min(1, Math.max(0, this.position / this.duration)) : 0;

    this.diag.textContent = P.num("system.show_diagnostics") ? this.diagText : "";
    const level = Math.min(1, Math.max(0, this.light.at(alpha)));
    return [a - turn * Math.floor(a / turn), blur, pitch, 0, this.arm.pos.at(alpha), this.arm.liftAt(alpha), arm.beta, progress, level, ...tint];
  }

  /// Measured state for the acceptance checks (scripts/phase1-check.mjs).
  report() {
    const t = this.clock.now;
    return { clock_s: t, engine_clock_s: this.clock.engine(performance.now()), revolutions: this.platter.angle(t) / (2 * Math.PI), rpm: (this.platter.omega(t) * 60) / (2 * Math.PI), playing: this.platter.playing, arm_pos: this.arm.pos.x, arm_lift: this.arm.lift, light: this.light.x };
  }

  layout(_viewW: number, _viewH: number) {}
}
