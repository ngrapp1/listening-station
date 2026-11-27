// Round 10 shared: better typography (owner, round 9: "album art colors and better typography").
// Printed and engraved legends in Michroma (locked 28 Oct 2026), rasterised to the element grid; Rewind figures with solid dots; Doto only for screen letters.
let FONTREV = 0;
(document.fonts ? document.fonts.load("40px Michroma") : Promise.resolve()).then(() => { FONTREV++; MICH.clear(); }).catch(() => {});
const MICH = new Map();
// Michroma text as a pattern of cells, caps `cap` cells tall, letter-spaced by `track` cells
function michPat(txt, cap = 9, track = 1) { txt = String(txt || "").toUpperCase(); const key = txt + "|" + cap + "|" + track; if (MICH.has(key)) return MICH.get(key);
  const S = Math.round(cap / 0.7), c = document.createElement("canvas"), x = c.getContext("2d", { willReadFrequently: true }); x.font = S + "px Michroma, sans-serif";
  const chars = [...txt], ws = chars.map(ch => x.measureText(ch).width), W = Math.ceil(ws.reduce((a, b) => a + b, 0) + track * chars.length) + 4, T = Math.ceil(cap * 0.75) + 2, Hh = cap + T + 4;   // headroom T: Michroma rises above the cap height, accented capitals most (owner, 27 Nov: the tops of the letters were cut off)
  c.width = Math.max(4, W); c.height = Hh; x.font = S + "px Michroma, sans-serif"; x.textBaseline = "alphabetic"; x.fillStyle = "#fff"; let px = 2; chars.forEach((ch, i) => { x.fillText(ch, px, cap + T); px += ws[i] + track; });
  const d = x.getImageData(0, 0, c.width, Hh).data, a = new Uint8Array(c.width * Hh); for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3] > 120 ? 2 : 0;
  const P = { w: c.width, h: Hh, a, top: T }; if (MICH.size > 300) MICH.clear(); MICH.set(key, P); return P; }
// Rewind figures with solid dots: each figure dot is an (m − 1) × (m − 1) block (1 × 1 when m = 1); unlit dots as ghosts
Grid.prototype.figs = function (txt, x, y, m = 2, ghosts = true) { const P = figPat(txt), s = Math.max(1, m - 1);
  for (let j = 0; j < P.h; j++) for (let i = 0; i < P.w; i++) { const v = P.a[j * P.w + i]; if (!v || (v === 1 && !ghosts)) continue; for (let b = 0; b < s; b++) for (let a = 0; a < s; a++) { const X = x + i * m + a, Y = y + j * m + b; if (X >= 0 && Y >= 0 && X < this.c && Y < this.r && v > this.a[Y * this.c + X]) this.a[Y * this.c + X] = v; } }
  return P.w * m; };
const figW = (txt, m) => figPat(txt).w * m;
// the inks: round 2's, or the cover's (the "album art colours" option)
const INKS = `uniform float palette;
vec3 inkA() { return palette > 0.5 ? kl : INK; } vec3 inkB() { return palette > 0.5 ? k1 : AMBER; } vec3 inkC() { return palette > 0.5 ? k2 : TEAL; } vec3 paper() { return palette > 0.5 ? k3 * 0.32 : AMBER * 0.3; }
vec3 tint4(float t, float thr) { if (palette > 0.5) return pick(t, thr); float x = clamp(t, 0.0, 0.9999) * 3.0; int i = int(x); i = thr < x - float(i) ? i + 1 : i; return i <= 0 ? AMBER * 0.6 : i == 1 ? AMBER : i == 2 ? TEAL : INK; }`;
const COVOPT = ["palette", "Colours: round-2 inks (0) or the cover's (1)", 0, 1, 1, 1];

// 2D-canvas inks and print
const inkRGB = (o, k) => o.palette ? rgb(PAL[k].map(v => Math.round(v * 255))) : rgb(k === "kl" ? INK : k === "k1" ? AMBER : k === "k2" ? TEAL : INK);
const tintRGB = (o, t) => { const q = Math.max(0, Math.min(3, Math.floor((t - 0.15) * 8))); return o.palette ? rgb(PAL.q[q].map(v => Math.round(v * 255))) : rgb([AMBER.map(v => v * 0.6), AMBER, TEAL, INK][q]); };
const putPat = (x, P, X, Y, s) => { for (let j = 0; j < P.h; j++) for (let i = 0; i < P.w; i++) if (P.a[j * P.w + i] === 2) x.fillRect(X + i * s, Y + j * s, s, s); };
const ROOTN = c => NOTE.indexOf((c || "").split(" ")[0]);
const bassHit = (self, s, dt) => { const v = bass(s), j = v - (self.bp ?? v); self.bp = v * 0.15 + (self.bp ?? v) * 0.85; self.cool = (self.cool || 0) - dt; if (dt > 0 && j > 0.12 && self.cool <= 0) { self.cool = 0.2; return true; } return false; };
