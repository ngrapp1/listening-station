// The instrument faces (PLAN.md §4: Cover, later Sleeve and Lathe). The
// object is drawn in the shader; HTML carries only annotation.
// Milestone 2: the platter turns on the audio clock and the label blurs
// analytically; tonearm, light and display come in later milestones.

import "./instrument.css";
import { AudioClock, Platter } from "../../motion";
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
  }

  onMedia(m: MediaState) {
    this.duration = m.available ? m.duration_s : 0;
  }

  onState(_s: AppState) {}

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

    this.diag.textContent = P.num("system.show_diagnostics") ? this.diagText : "";
    return [a - turn * Math.floor(a / turn), blur, pitch, 0];
  }

  /// Measured state for the acceptance checks (scripts/phase1-check.mjs).
  report() {
    const t = this.clock.now;
    return { clock_s: t, engine_clock_s: this.clock.engine(performance.now()), revolutions: this.platter.angle(t) / (2 * Math.PI), rpm: (this.platter.omega(t) * 60) / (2 * Math.PI), playing: this.platter.playing };
  }

  layout(_viewW: number, _viewH: number) {}
}
