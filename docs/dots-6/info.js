// Round 6: track information, made of the elements themselves. Letters are Doto 800 and figures are Rewind's 5 x 7 dots (locked 28 Oct 2026):
// every dot of a letter or figure is one element of the study (a disc, a hole, a grain, a facet), so type lands exactly on the element grid.

// ---- what we know about the track, computed here from the signal ----
const KK_MAJ = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88], KK_MIN = [6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17];
const pearson = (a, b) => { const n = a.length, ma = a.reduce((s, v) => s + v, 0) / n, mb = b.reduce((s, v) => s + v, 0) / n; let x = 0, y = 0, z = 0; for (let i = 0; i < n; i++) { x += (a[i] - ma) * (b[i] - mb); y += (a[i] - ma) ** 2; z += (b[i] - mb) ** 2; } return y * z > 0 ? x / Math.sqrt(y * z) : 0; };
const NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const fmt = t => (t < 0 ? "-" : "") + Math.floor(Math.abs(t) / 60) + ":" + String(Math.floor(Math.abs(t) % 60)).padStart(2, "0");
const SESSION = { tracks: 0, listened: 0, key: null };
function trackInfo(s, self, dt) {
  const k = s.name + "|" + Math.round(s.duration); let I = self.I;
  if (!I || I.k !== k || s.time < I.lt - 1) { I = self.I = { k, acc: new Float32Array(12), cs: new Float32Array(12), h: new Float32Array(100 * 1200), hn: 0, bt: 0, bpm: 0, lt: s.time }; if (SESSION.key !== k) { SESSION.key = k; SESSION.tracks++; } }
  I.lt = s.time; if (s.playing) SESSION.listened += dt;
  for (let i = 0; i < 12; i++) { I.acc[i] += s.chroma[i] * dt; I.cs[i] += (s.chroma[i] - I.cs[i]) * Math.min(1, dt / 0.3); }
  let best = -2, key = ""; for (let r = 0; r < 12; r++) { const rot = [...I.acc.slice(r), ...I.acc.slice(0, r)], a = pearson(rot, KK_MAJ), b = pearson(rot, KK_MIN); if (a > best) { best = a; key = NOTE[r] + " MAJOR"; } if (b > best) { best = b; key = NOTE[r] + " MINOR"; } }
  let cb = 0, chord = "N.C.", mx = Math.max(...I.cs);
  if (mx > 0.15) for (let r = 0; r < 12; r++) for (const [q, iv] of [["", [0, 4, 7]], ["M", [0, 3, 7]]]) { const v = iv.reduce((a, o) => a + I.cs[(r + o) % 12], 0) - 0.5 * I.cs.reduce((a, x) => a + x, 0) / 4; if (v > cb) { cb = v; chord = NOTE[r] + (q ? " MINOR" : " MAJOR"); } }
  while (I.hn < Math.min(I.h.length, Math.floor(s.time * 100))) I.h[I.hn++] = bass(s);
  I.bt += dt; if (I.bt > 2 && I.hn > 400) { I.bt = 0; const n = Math.min(I.hn, 800), d = new Float32Array(n); for (let i = 1; i < n; i++) d[i] = Math.max(0, I.h[I.hn - n + i] - I.h[I.hn - n + i - 1]);
    let b = 0, bl = 0; for (let L = 30; L <= 120; L++) { let c = 0; for (let i = L; i < n; i++) c += d[i] * d[i - L]; c /= (n - L); if (c > b) { b = c; bl = L; } } if (bl) { let bpm = 6000 / bl; while (bpm < 80) bpm *= 2; while (bpm > 180) bpm /= 2; I.bpm = bpm; } }
  let l = 0, r = 0, lr = 0; for (let i = 0; i < 1024; i++) { l += s.L[i] * s.L[i]; r += s.R[i] * s.R[i]; lr += s.L[i] * s.R[i]; }
  const db = 10 * Math.log10((l + r) / 2048 + 1e-12), corr = l * r > 1e-12 ? lr / Math.sqrt(l * r) : 0;
  I.db = (I.db ?? db) + (db - (I.db ?? db)) * Math.min(1, dt / 0.3); I.corr = (I.corr ?? corr) + (corr - (I.corr ?? corr)) * Math.min(1, dt / 0.3);
  const m = s.meta || { title: s.name, artist: "", album: "", app: "", device: "", rate: 0, bits: 0 };
  return { title: m.title || s.name, artist: m.artist, album: m.album, app: (m.app || "").replace(/\.exe$/i, ""), device: (m.device || "").replace(/^\d+\s*-\s*/, "").replace(/\s*\(.*\)$/, ""), rate: m.rate, bits: m.bits,
    elapsed: s.time, remaining: s.duration - s.time, duration: s.duration, pct: Math.min(1, s.time / Math.max(1, s.duration)), key, chord, bpm: I.bpm, db: I.db, corr: I.corr, playing: s.playing,
    tracks: SESSION.tracks, listened: SESSION.listened };
}

// ---- type as dots ----
// Doto is itself a dot-matrix face. Its dot pitch and the place of its first dot are measured once from a rendered "I";
// after that, any text is rendered once at 100 px and read back dot by dot, so a letter becomes a small pattern of whole dots.
let DOTO = null;
function calibrate() { try { const S = 100, c = Object.assign(document.createElement("canvas"), { width: 300, height: 300 }), x = c.getContext("2d", { willReadFrequently: true }); x.font = "800 " + S + "px Doto"; x.textBaseline = "top"; x.fillStyle = "#fff"; x.fillText("I", 50, 50);
  const d = x.getImageData(0, 0, 300, 300).data, A = (i, j) => d[(j * 300 + i) * 4 + 3]; let bx = 0, bs = 0; for (let i = 0; i < 300; i++) { let t = 0; for (let j = 0; j < 300; j++) t += A(i, j); if (t > bs) { bs = t; bx = i; } }
  const ys = []; let on = false, st = 0; for (let j = 0; j < 300; j++) { const a = A(bx, j) > 127; if (a && !on) { on = true; st = j; } if (!a && on) { on = false; ys.push((st + j - 1) / 2); } }
  if (ys.length < 4) return null; const p = (ys[ys.length - 1] - ys[0]) / (ys.length - 1), y0 = Math.round(ys[0]); let a = bx, b = bx; while (a > 0 && A(a - 1, y0) > 127) a--; while (b < 299 && A(b + 1, y0) > 127) b++;
  let x0 = (a + b) / 2; while (x0 - p > 50) x0 -= p; return { p, ox: x0 - 50, oy: ys[0] - 50, rows: ys.length }; } catch (e) { return null; } }
const FONT_READY = (document.fonts ? document.fonts.load("800 100px Doto") : Promise.resolve()).then(() => { DOTO = calibrate(); PAT.clear(); }).catch(() => {});
const PAT = new Map();
// a pattern: { w, h, a } in dots; a[j * w + i] = 2 lit, 1 ghost (figures only), 0 nothing
function figPat(txt) { const cols = [...txt].map(ch => { const g = GLY[ch] || GLY[" "]; return { g, w: g.length / 7 }; }), w = cols.reduce((s, c) => s + c.w + 1, -1), a = new Uint8Array(Math.max(1, w) * 7); let x = 0;
  for (const c of cols) { for (let j = 0; j < 7; j++) for (let i = 0; i < c.w; i++) a[j * w + x + i] = c.g[j * c.w + i] === "1" ? 2 : 1; x += c.w + 1; } return { w: Math.max(1, w), h: 7, a }; }
function letPat(txt) { const key = "L" + txt; if (PAT.has(key)) return PAT.get(key); let P;
  if (DOTO) { const S = 100, c = document.createElement("canvas"), x = c.getContext("2d", { willReadFrequently: true }); x.font = "800 " + S + "px Doto"; const tw = Math.ceil(x.measureText(txt).width) + 20, h = Math.ceil(S * 1.4);
    c.width = tw + 40; c.height = h + 40; x.font = "800 " + S + "px Doto"; x.textBaseline = "top"; x.fillStyle = "#fff"; x.fillText(txt, 20, 20); const d = x.getImageData(0, 0, c.width, c.height).data;
    const w = Math.ceil(tw / DOTO.p) + 1, rows = DOTO.rows + 3, a = new Uint8Array(w * rows), top = Math.round((DOTO.rows - 7) / 2);
    for (let j = 0; j < rows; j++) for (let i = 0; i < w; i++) { const X = Math.round(20 + DOTO.ox + i * DOTO.p), Y = Math.round(20 + DOTO.oy + j * DOTO.p); if (X < c.width && Y < c.height && d[(Y * c.width + X) * 4 + 3] > 127) a[j * w + i] = 2; }
    P = { w, h: rows, a, top }; }
  else { const t = clean(txt), w = Math.max(1, t.length * 4 - 1), a = new Uint8Array(w * 5); [...t].forEach((ch, k) => { const b = f3(ch); for (let r = 0; r < 5; r++) for (let q = 0; q < 3; q++) if (b >> (14 - (r * 3 + q)) & 1) a[r * w + k * 4 + q] = 2; }); P = { w, h: 5, a, top: 0 }; }
  if (PAT.size > 400) PAT.clear(); PAT.set(key, P); return P; }
// fit a letter pattern into maxW dots by cutting characters and adding an ellipsis
function letFit(txt, maxW) { txt = String(txt || ""); let p = letPat(txt); if (p.w <= maxW) return p; let n = txt.length; while (n > 1) { n = Math.max(1, Math.floor(n * maxW / p.w) - 1); p = letPat(txt.slice(0, n).trimEnd() + "…"); if (p.w <= maxW) return p; } return p; }
// a grid of cells, one per element
class Grid { constructor(c, r) { this.c = c; this.r = r; this.a = new Uint8Array(c * r); }
  put(P, x, y, m = 1, ghosts = true) { for (let j = 0; j < P.h; j++) for (let i = 0; i < P.w; i++) { const v = P.a[j * P.w + i]; if (!v || (v === 1 && !ghosts)) continue; const X = x + i * m, Y = y + j * m; if (X >= 0 && Y >= 0 && X < this.c && Y < this.r && v > this.a[Y * this.c + X]) this.a[Y * this.c + X] = v; } return P.w * m; }
  // text: figures for digits and their symbols, Doto for everything else; tops aligned on the 7-row figure line
  text(str, x, y, m = 1, maxW = 1e9, ghosts = true, dry = false) { let cx = x; const runs = String(str).match(/[0-9:.\-+\/ ]+|[^0-9:.\-+\/ ]+/g) || [];
    for (const r of runs) { const isFig = /^[0-9:.\-+\/ ]+$/.test(r) && /[0-9]/.test(r); const P = isFig ? figPat(r) : letFit(r, Math.max(1, Math.floor((x + maxW - cx) / m)));
      if (cx + P.w * m > x + maxW) break; cx += (dry ? P.w * m : this.put(P, cx, y - (isFig ? 0 : (P.top || 0)) * m, m, ghosts)) + m; } return Math.max(0, cx - x - m); }
  bar(x, y, w, h, f) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.a[(y + j) * this.c + x + i] = i < Math.round(w * f) ? 2 : 1; } }
// the standard readout of a track, laid into a grid region (x, y, w in cells); returns rows used
function lines(I) { return {
  title: I.title || "", sub: [I.artist, I.album].filter(Boolean).join(" · "),
  time: fmt(I.elapsed), left: fmt(-I.remaining), notes: "KEY " + I.key + "  CHORD " + I.chord,
  meter: (I.bpm ? Math.round(I.bpm) + " BPM  " : "") + Math.round(I.db) + " DB  STEREO " + (I.corr >= 0 ? "+" : "") + I.corr.toFixed(2),
  source: [I.app, I.rate ? (I.rate / 1000).toFixed(1) + " KHZ" + (I.bits ? " " + I.bits + " BIT" : "") : "", I.device].filter(Boolean).join(" · "),
  session: I.tracks + " TRACKS  " + fmt(I.listened) + " LISTENED", key: "KEY " + I.key, chord: "CHORD " + I.chord, bpm: I.bpm ? Math.round(I.bpm) + " BPM" : "" }; }
const maskCanvas = (G) => { const c = Object.assign(document.createElement("canvas"), { width: G.c, height: G.r }), x = c.getContext("2d"), d = x.createImageData(G.c, G.r);
  for (let i = 0; i < G.a.length; i++) { d.data[i * 4] = G.a[i] === 2 ? 255 : G.a[i] === 1 ? 64 : 0; d.data[i * 4 + 3] = 255; } x.putImageData(d, 0, 0); return c; };

// Lay the readout into a box of cells. spec: rows of items { k: a key of lines(), or "bar"; m: dot spacing; al: "l" | "r" | "c" }.
// If it does not fit, the largest spacings shrink first. Returns the number of dots placed.
function layout(G, I, spec, box, gap = 3) {
  const L = lines(I), hOf = it => it.k === "bar" ? 2 * it.m : (/^[0-9:.\-+\/ ]+$/.test(L[it.k] || "") ? 7 : 10) * it.m;
  spec = spec.map(r => r.map(it => Object.assign({}, it)));
  for (let guard = 0; guard < 40; guard++) { const tot = spec.reduce((s, r) => s + Math.max(...r.map(hOf)) + gap, -gap); if (tot <= box.h) break;
    let big = null; for (const r of spec) for (const it of r) if (it.m > 1 && (!big || it.m > big.m)) big = it; if (!big) break; big.m--; }
  let y = box.y;
  for (const r of spec) { const rh = Math.max(...r.map(hOf));
    for (const it of r) { if (it.k === "bar") { G.bar(box.x, y + rh - 2 * it.m, box.w, 2 * it.m, I.pct); continue; }
      const t = L[it.k] || "", w = G.text(t, 0, 0, it.m, box.w, true, true), x = it.al === "r" ? box.x + box.w - w : it.al === "c" ? box.x + Math.floor((box.w - w) / 2) : box.x;
      G.text(t, x, y + rh - hOf(it) + (hOf(it) === 10 * it.m ? 0 : 0), it.m, box.w); }
    y += rh + gap; }
}
// rebuild a grid only when what it shows has changed
function readout(self, cols, rows, I, build) { const key = cols + "x" + rows + JSON.stringify(lines(I)) + (DOTO ? 1 : 0) + Math.round(I.pct * 400);
  if (self.rk === key) { if (self.rdy) { self.rdy = false; return true; } return false; }
  self.rk = key;
  // Two grids, reused in turn (a fresh 8.3 million cell grid at every song change cost a frame at 120 Hz; two, because the
  // renderer may still be uploading the previous one in bands). After the first, each is built in its own task after
  // the frame (28 Nov: building inside the frame dropped one frame at every song change); the old label shows until then.
  const go = () => { if (self.rk !== key) return; const Gs = self.Gs || (self.Gs = []), k = self.gi = (self.gi || 0) ^ 1;
    if (!Gs[k] || Gs[k].c !== cols || Gs[k].r !== rows) Gs[k] = new Grid(cols, rows); else { Gs[k].a.fill(0); if (Gs[k].b) Gs[k].b.fill(0); }
    build(Gs[k]); self.G = Gs[k]; self.rdy = true; };
  if (!self.G || self.G.c !== cols || self.G.r !== rows) { go(); self.rdy = false; return true; }
  setTimeout(go, 0); return false; }
