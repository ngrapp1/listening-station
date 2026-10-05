// Debug face (PLAN.md §5 Phase 0): live L/R level, track metadata and artwork,
// built on the full tuning system. Three layers: ground and object (the
// meter) in the shader, annotation in HTML.

import "./debug.css";
import { FixedStep, Spring } from "../../motion";
import type { Params } from "../../params";
import type { AppState, Frame, MediaState } from "../../types";
import type { Face } from "../face";

const FLOOR_DB = -150;

const el = (tag: string, cls: string, parent: HTMLElement) => {
  const e = document.createElement(tag);
  e.className = cls;
  parent.appendChild(e);
  return e;
};

const fmtDb = (db: number) => (db <= FLOOR_DB + 1 ? "−∞" : (db < 0 ? "−" : "+") + Math.abs(db).toFixed(1));

export class DebugFace implements Face {
  readonly name = "debug";
  readonly webgpuOnly = false;
  private root: HTMLElement;
  private art: HTMLImageElement;
  private title: HTMLElement;
  private sub: HTMLElement;
  private signal: HTMLElement;
  private source: HTMLElement;
  private readouts: HTMLElement[];
  private ticks: HTMLElement;
  private legend: HTMLElement;
  private diag: HTMLElement;
  private note: HTMLElement;
  private level = [new Spring(FLOOR_DB), new Spring(FLOOR_DB)];
  private peak = [FLOOR_DB, FLOOR_DB];
  private peakAge = [0, 0];
  private target: Frame | null = null;
  private sim = new FixedStep();
  private artHash = -1;
  private tickKey = "";
  diagText = "";

  constructor(
    host: HTMLElement,
    private params: Params,
  ) {
    this.root = el("div", "face-debug", host);
    const left = el("div", "left", this.root);
    const artBox = el("div", "art", left);
    this.art = el("img", "", artBox) as HTMLImageElement;
    this.art.alt = "";
    this.title = el("div", "title", left);
    this.sub = el("div", "sub", left);
    this.signal = el("div", "signal", left);
    this.source = el("div", "source", left);
    this.note = el("div", "note", left);
    this.ticks = el("div", "ticks", this.root);
    this.readouts = [el("div", "readout", this.root), el("div", "readout", this.root)];
    this.legend = el("div", "legend", this.root);
    this.diag = el("div", "diag", this.root);
  }

  dispose() {
    this.root.remove();
  }

  onFrame(f: Frame) {
    this.target = f;
  }

  onMedia(m: MediaState) {
    this.title.textContent = m.available ? m.title || "—" : "Nothing playing";
    this.sub.textContent = [m.artist, m.album].filter(Boolean).join(" · ");
    const h = m.artwork?.hash ?? 0;
    if (h !== this.artHash) {
      this.artHash = h;
      this.art.src = m.artwork ? `data:${m.artwork.mime};base64,${m.artwork.b64}` : "";
      this.art.style.visibility = m.artwork ? "visible" : "hidden";
    }
  }

  onState(s: AppState) {
    const f = s.engine.format;
    const khz = (f.sample_rate / 1000).toFixed(1);
    const bits = f.device_bits ? ` · ${f.device_bits}-bit` : "";
    this.signal.textContent = f.sample_rate
      ? f.locked
        ? `Device ${khz} kHz${bits} · locked (a 44.1 kHz source plays unresampled; source rate is inferred)`
        : `Device ${khz} kHz${bits} · not locked (44.1 kHz sources are being resampled)`
      : "";
    const e = s.engine;
    let src = e.source_kind === "live" ? `Live · ${e.source_label}` : e.source_kind === "replay" ? `Replay · ${e.source_label}` : `Synthetic · ${e.source_label}`;
    if (e.error) src += ` · ${e.error}`;
    this.source.textContent = src;
    const notes: string[] = [];
    if (e.volume_compensation_db != null) {
      notes.push(`Output volume ${e.endpoint_volume_db?.toFixed(1)} dB, undone in the reading (+${e.volume_compensation_db.toFixed(1)} dB)`);
    } else if (e.endpoint_volume_db != null && e.endpoint_volume_db < 0) {
      notes.push(`Output volume ${e.endpoint_volume_db.toFixed(1)} dB: not compensated, loopback level may be scaled`);
    }
    if (e.recording) notes.push(`Recording capture ${e.recording.elapsed_s.toFixed(0)} / ${e.recording.total_s.toFixed(0)} s`);
    if (s.lan?.url) notes.push(`Panel: ${s.lan.url}`);
    this.note.textContent = notes.join("   ");
    this.legend.textContent = `Listening Station · debug face · AES17 RMS ${this.params.num("engine.level_window_ms")} ms · dBFS · ${f.device || ""}`;
  }

  /// Advance the meter bodies and return the shader's dynamic inputs.
  tick(frameDt: number): number[] {
    const P = this.params;
    const alpha = this.sim.run(frameDt, P.num("motion.sim_rate_hz"), (dt) => {
      for (let c = 0; c < 2; c++) {
        const t = this.target ? Math.max(this.target.level.rms_dbfs[c], -P.num("debug.meter_range_db")) : FLOOR_DB;
        this.level[c].step(t, dt, P.num("motion.meter_freq_hz"), P.num("motion.meter_damping"));
        const pk = this.target?.level.peak_dbfs[c] ?? FLOOR_DB;
        this.peakAge[c] += dt;
        if (pk >= this.peak[c]) {
          this.peak[c] = pk;
          this.peakAge[c] = 0;
        } else if (this.peakAge[c] > P.num("debug.peak_hold_s")) {
          this.peak[c] = Math.max(pk, this.peak[c] - P.num("debug.peak_fall_db_s") * dt);
        }
      }
    });
    const l = [this.level[0].at(alpha), this.level[1].at(alpha)];
    for (let c = 0; c < 2; c++) {
      const raw = this.target?.level.rms_dbfs[c] ?? FLOOR_DB;
      this.readouts[c].textContent = `${c ? "R" : "L"} ${fmtDb(raw)}  pk ${fmtDb(this.peak[c])}`;
    }
    this.diag.textContent = this.diagText;
    return [l[0], l[1], this.peak[0], this.peak[1]];
  }

  /// Place HTML annotation that must line up with shader geometry.
  layout(viewW: number, viewH: number) {
    const P = this.params;
    const mh = P.num("debug.meter_height") * viewH;
    const top = 0.5 * (viewH - mh);
    const w = P.num("debug.meter_width") * viewH;
    const gap = P.num("debug.meter_gap") * viewH;
    const cx = P.num("debug.meter_x") * viewW;
    const range = P.num("debug.meter_range_db");
    const step = P.num("debug.meter_tick_db");
    const key = [viewW, viewH, mh, w, gap, cx, range, step].join();
    if (key === this.tickKey) return;
    this.tickKey = key;
    this.ticks.replaceChildren();
    for (let db = 0; db >= -range - 1e-6; db -= step) {
      const s = document.createElement("span");
      s.textContent = db === 0 ? "0" : `−${Math.abs(db).toFixed(0)}`;
      s.style.top = `${top + (-db / range) * mh}px`;
      s.style.right = `${viewW - (cx - 1.5 * gap - 2 * w)}px`;
      this.ticks.appendChild(s);
    }
    // The title may run until one margin short of the widest tick label.
    const margin = P.num("scale.margin") * viewH;
    const labelsRight = cx - 1.5 * gap - 2 * w;
    const widest = Math.max(0, ...Array.from(this.ticks.children, (c) => (c as HTMLElement).offsetWidth));
    this.root.style.setProperty("--meter-clear", `${Math.max(0, labelsRight - widest - 2 * margin)}px`);
    // L reads out to the left of its bar, R to the right of its bar.
    this.readouts.forEach((r, c) => {
      r.style.top = `${top + mh}px`;
      r.style.left = `${cx + (c ? 1 : -1) * (0.5 * gap + w)}px`;
      r.classList.toggle("left-of", c === 0);
    });
  }
}
