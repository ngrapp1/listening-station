// The Plate's display (owner, 15-16 October 2026): a vertical pill of lit dots
// under black glass. Top: a play or pause mark. Then the title and artist
// scrolling, the elapsed time (blinking while paused), a progress bar, and the
// speed. Drawn to a canvas each frame and shown as the glass's emission; the
// grid size and dot look come from the registry (display.dot_*).

import type { Params } from "../params";

export interface ScreenInfo {
  title: string;
  artist: string;
  album: string;
  position: number;
  duration: number;
  playing: boolean;
  format: string;
  /// Platter speed, rpm.
  rpm: number;
  /// Interleaved L, R samples, oldest first.
  scope: number[];
}

// 5 x 7 glyphs, row-major, "1" lit.
const F5: Record<string, string> = {
  " ": "00000000000000000000000000000000000",
  A: "01110100011000111111100011000110001", B: "11110100011000111110100011000111110", C: "01110100011000010000100001000101110",
  D: "11110100011000110001100011000111110", E: "11111100001000011110100001000011111", F: "11111100001000011110100001000010000",
  G: "01110100011000010111100011000101111", H: "10001100011000111111100011000110001", I: "01110001000010000100001000010001110",
  J: "00111000100001000010000101001001100", K: "10001100101010011000101001001010001", L: "10000100001000010000100001000011111",
  M: "10001110111010110101100011000110001", N: "10001100011100110101100111000110001", O: "01110100011000110001100011000101110",
  P: "11110100011000111110100001000010000", Q: "01110100011000110001101011001001101", R: "11110100011000111110101001001010001",
  S: "01111100001000001110000010000111110", T: "11111001000010000100001000010000100", U: "10001100011000110001100011000101110",
  V: "10001100011000110001100010101000100", W: "10001100011000110101101011010101010", X: "10001100010101000100010101000110001",
  Y: "10001100010101000100001000010000100", Z: "11111000010001000100010001000011111",
  "0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100010001000100011111",
  "3": "11111000100010000010000011000101110", "4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110",
  "6": "00110010001000011110100011000101110", "7": "11111000010001000100010000100001000", "8": "01110100011000101110100011000101110",
  "9": "01110100011000101111000010001001100", ":": "00000011000110000000011000110000000", "-": "00000000000000011111000000000000000",
  ".": "00000000000000000000000000110001100", "'": "00100001000100000000000000000000000", "&": "01100100101010001000101011001001101",
  "/": "00000000010001000100010001000000000", "!": "00100001000010000100001000000000100", "?": "01110100010000100010001000000000100",
};
const ADV = 6; // glyph advance in dots (5 wide + 1 gap)

const fmtTime = (s: number) => {
  const t = Math.max(0, Math.round(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
};

/// Width in dots of a string; ':' is narrow.
const textCols = (s: string) => [...s].reduce((w, ch) => w + (ch === ":" ? 3 : ADV), 0);

export class Screen {
  readonly canvas = document.createElement("canvas");
  private ctx: CanvasRenderingContext2D;
  private scroll = 0;
  private clock = 0;
  private lastTitle = "";
  /// What was last drawn; the canvas is redrawn only when it changes.
  private lastKey = "";
  /// The last dot pattern, for the light it throws (bandLight).
  private lit = new Uint8Array(0);
  private cols = 1;
  private rows = 1;

  constructor(
    private widthMm: number,
    private heightMm: number,
    private params: Params,
  ) {
    this.ctx = this.canvas.getContext("2d")!;
  }

  /// Light leaving the screen in `n` horizontal bands, top first: the share
  /// of each band's area that glows (lit dots, plus unlit dots at their
  /// faint level), relative to a fully lit screen.
  bandLight(n: number): number[] {
    const P = this.params;
    const fill = P.num("display.dot_fill");
    const area = (Math.PI * fill * fill) / 4;
    const off = P.num("display.dot_off_luma");
    const out = new Array(n).fill(0);
    const per = this.rows / n;
    for (let r = 0; r < this.rows; r++) {
      let on = 0;
      for (let k = 0; k < this.cols; k++) on += this.lit[r * this.cols + k];
      out[Math.min(n - 1, Math.floor(r / per))] += ((on + off * (this.cols - on)) / this.cols) * area / per;
    }
    return out;
  }

  /// Draw if anything changed; returns whether the canvas changed.
  draw(info: ScreenInfo, dt: number): boolean {
    const P = this.params;
    const ppm = P.num("display.px_per_mm");
    const W = Math.round(this.widthMm * ppm);
    const H = Math.round(this.heightMm * ppm);
    if (this.canvas.width !== W || this.canvas.height !== H) Object.assign(this.canvas, { width: W, height: H });
    const cols = Math.round(P.num("display.dot_cols"));
    const pitch = W / cols;
    const rows = Math.floor(H / pitch);
    const lit = new Uint8Array(cols * rows);
    const set = (c: number, r: number) => {
      if (c >= 0 && c < cols && r >= 0 && r < rows) lit[r * cols + c] = 1;
    };
    const stamp = (s: string, c0: number, r0: number) => {
      let c = c0;
      for (const ch of s) {
        const g = F5[ch] ?? F5[" "];
        const narrow = ch === ":";
        for (let r = 0; r < 7; r++) for (let k = 0; k < 5; k++) if (g[r * 5 + k] === "1") set(c + k - (narrow ? 1 : 0), r0 + r);
        c += narrow ? 3 : ADV;
      }
    };
    const centred = (s: string, r0: number) => stamp(s, Math.round((cols - textCols(s) + 1) / 2), r0);

    // Rows from the pill's straight section (it starts and ends a radius in).
    const rad = cols / 2;
    const top = Math.round(rad);
    const bottom = rows - Math.round(rad);
    this.clock += dt;

    // Play or pause mark in the top cap.
    const mr = Math.round(rad / 2) - 3;
    const mc = Math.round(cols / 2) - 3;
    if (info.playing) for (let r = 0; r < 7; r++) for (let k = 0; k <= Math.min(r, 6 - r); k++) set(mc + k + 1, mr + r);
    else for (let r = 0; r < 7; r++) for (const k of [1, 2, 4, 5]) set(mc + k, mr + r);

    // Title and artist, scrolling when they do not fit.
    const line = [info.title, info.artist].filter(Boolean).join(" - ").toUpperCase();
    if (line !== this.lastTitle) {
      this.lastTitle = line;
      this.scroll = 0;
    }
    const span = textCols(line);
    if (span <= cols) centred(line, top);
    else {
      const gap = ADV * 3;
      this.scroll = (this.scroll + dt * P.num("display.marquee_cols_per_s")) % (span + gap);
      const x = -Math.floor(this.scroll);
      stamp(line, x, top);
      stamp(line, x + span + gap, top);
    }

    // Elapsed time, blinking while paused.
    const blinkOn = info.playing || this.clock % P.num("display.blink_s") < P.num("display.blink_s") / 2;
    if (blinkOn && (info.duration > 0 || info.playing)) centred(fmtTime(info.position), top + 9);

    // Progress bar.
    const frac = info.duration > 0 ? Math.min(1, info.position / info.duration) : 0;
    const bar0 = 2;
    const barW = cols - 2 * bar0;
    for (let k = 0; k < Math.round(barW * frac); k++) set(bar0 + k, top + 18);

    // Speed in the bottom cap.
    centred(String(Math.floor(info.rpm)), bottom + 2);

    this.lit = lit;
    this.cols = cols;
    this.rows = rows;

    // Dots, clipped to the pill; only when the pattern or its look changed.
    const key = `${W}x${H}:${cols}:${P.num("display.dot_fill")}:${P.num("display.dot_off_luma")}:${lit.join("")}`;
    if (key === this.lastKey) return false;
    this.lastKey = key;
    const c = this.ctx;
    c.fillStyle = "#000";
    c.fillRect(0, 0, W, H);
    const dotR = (pitch * P.num("display.dot_fill")) / 2;
    const off = Math.round(255 * P.num("display.dot_off_luma"));
    const capR = W / 2;
    for (let r = 0; r < rows; r++) {
      const y = (r + 0.5) * pitch + (H - rows * pitch) / 2;
      for (let k = 0; k < cols; k++) {
        const x = (k + 0.5) * pitch;
        const cy = Math.min(Math.max(y, capR), H - capR);
        if (Math.hypot(x - capR, y - cy) > capR - pitch * 0.5) continue;
        c.fillStyle = lit[r * cols + k] ? "#fff" : `rgb(${off},${off},${off})`;
        c.beginPath();
        c.arc(x, y, dotR, 0, 2 * Math.PI);
        c.fill();
      }
    }
    return true;
  }
}
