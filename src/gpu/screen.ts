// The instrument's display screen (black glass in the display module): a
// small, high-resolution monochrome screen. Top: a stereo Lissajous scope
// with phosphor persistence (rotated 45°, so mono is a vertical line; PLAN.md
// §4 Scope lineage). Below: title, artist, album, progress with elapsed and
// remaining time, and the signal format. Drawn to a canvas each frame and
// shown as the glass's emission. Sizes are in millimetres on the glass.

import type { Params } from "../params";

export interface ScreenInfo {
  title: string;
  artist: string;
  album: string;
  position: number;
  duration: number;
  playing: boolean;
  format: string;
  /// Interleaved L, R samples, oldest first.
  scope: number[];
}

const fmtTime = (s: number) => {
  const t = Math.max(0, Math.round(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
};

export class Screen {
  readonly canvas = document.createElement("canvas");
  private ctx: CanvasRenderingContext2D;
  private scope = document.createElement("canvas");
  private sctx: CanvasRenderingContext2D;
  private ppm = 0;
  /// Slow envelope of the trace's size, for automatic gain.
  private env = 0;

  constructor(
    private widthMm: number,
    private heightMm: number,
    private params: Params,
  ) {
    this.ctx = this.canvas.getContext("2d")!;
    this.sctx = this.scope.getContext("2d")!;
  }

  private resize() {
    const ppm = this.params.num("display.px_per_mm");
    if (ppm === this.ppm) return;
    this.ppm = ppm;
    this.canvas.width = Math.round(this.widthMm * ppm);
    this.canvas.height = Math.round(this.heightMm * ppm);
    this.scope.width = this.canvas.width;
    this.scope.height = this.canvas.width;
  }

  /// Phosphor scope: fade what is there by the persistence time constant,
  /// then add the new trace additively.
  private drawScope(samples: number[], dt: number) {
    const P = this.params;
    const c = this.sctx;
    const w = this.scope.width;
    const fade = 1 - Math.exp(-dt / P.num("display.scope_persistence_s"));
    c.globalCompositeOperation = "source-over";
    c.fillStyle = `rgba(0,0,0,${fade})`;
    c.fillRect(0, 0, w, w);
    if (samples.length < 4) return;
    let peak = 0;
    for (const v of samples) peak = Math.max(peak, Math.abs(v));
    this.env += (peak - this.env) * (1 - Math.exp(-dt / P.num("display.scope_agc_s")));
    const r = w / 2 - P.num("display.margin_mm") * this.ppm;
    const g = (P.num("display.scope_gain") * r) / Math.max(this.env, P.num("display.scope_floor"));
    c.globalCompositeOperation = "lighter";
    c.strokeStyle = `rgba(255,255,255,${P.num("display.scope_alpha")})`;
    c.lineWidth = P.num("display.scope_line_mm") * this.ppm;
    c.lineJoin = c.lineCap = "round";
    c.beginPath();
    for (let i = 0; i + 1 < samples.length; i += 2) {
      const l = samples[i];
      const rr = samples[i + 1];
      const x = w / 2 + ((l - rr) * Math.SQRT1_2) * g;
      const y = w / 2 - ((l + rr) * Math.SQRT1_2) * g;
      if (i === 0) c.moveTo(x, y);
      else c.lineTo(x, y);
    }
    c.stroke();
  }

  draw(info: ScreenInfo, dt: number) {
    this.resize();
    const P = this.params;
    const c = this.ctx;
    const mm = this.ppm;
    const W = this.canvas.width;
    const H = this.canvas.height;
    const m = P.num("display.margin_mm") * mm;
    const dim = P.num("display.secondary");
    const lead = P.num("display.leading");
    const strong = P.num("type.weight_strong");
    const regular = P.num("type.weight_regular");

    this.drawScope(info.scope, dt);
    c.globalCompositeOperation = "source-over";
    c.fillStyle = "#000";
    c.fillRect(0, 0, W, H);
    c.drawImage(this.scope, 0, 0);

    const family = '"Inter Variable", sans-serif';
    const text = (s: string, x: number, y: number, sizeMm: number, weight: number, alpha: number, align: CanvasTextAlign = "left", maxW = W - 2 * m) => {
      c.font = `${weight} ${sizeMm * mm}px ${family}`;
      c.textAlign = align;
      c.fillStyle = `rgba(255,255,255,${alpha})`;
      let t = s;
      while (t.length > 1 && c.measureText(t).width > maxW) t = t.slice(0, -2) + "…";
      c.fillText(t, x, y);
    };

    let y = W + P.num("display.title_mm") * mm;
    text(info.title || "—", m, y, P.num("display.title_mm"), strong, 1);
    y += P.num("display.body_mm") * mm * lead;
    text(info.artist, m, y, P.num("display.body_mm"), regular, dim);
    y += P.num("display.body_mm") * mm * lead;
    text(info.album, m, y, P.num("display.small_mm"), regular, dim * dim);

    // Progress: hairline track, filled part, playhead tick; times beneath.
    y += P.num("display.body_mm") * mm * lead * 2;
    const frac = info.duration > 0 ? Math.min(1, info.position / info.duration) : 0;
    const lw = P.num("display.line_mm") * mm;
    c.fillStyle = `rgba(255,255,255,${dim * dim})`;
    c.fillRect(m, y - lw / 2, W - 2 * m, lw);
    c.fillStyle = "#fff";
    c.fillRect(m, y - lw / 2, (W - 2 * m) * frac, lw);
    const tick = P.num("display.tick_mm") * mm;
    c.fillRect(m + (W - 2 * m) * frac - lw, y - tick / 2, 2 * lw, tick);
    y += P.num("display.small_mm") * mm * lead * 2;
    text(fmtTime(info.position), m, y, P.num("display.small_mm"), regular, dim);
    text(info.duration > 0 ? `−${fmtTime(info.duration - info.position)}` : "", W - m, y, P.num("display.small_mm"), regular, dim, "right");

    // Signal format below the times, centred: the pill narrows toward its end.
    y += P.num("display.small_mm") * mm * lead * 2;
    text(info.format, W / 2, y, P.num("display.small_mm"), regular, dim * dim, "center", W - 2 * m);
  }
}
