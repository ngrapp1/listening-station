// Parity check for milestone step 3: the engine's analyser (src-tauri/src/engine/signals.rs) against the page code it was
// ported from (docs/dots-2/signal.js live branch, docs/dots-6/info.js trackInfo), on the same samples, frame by frame.
//   node scripts/signals-parity.mjs        (builds and runs the signals_dump example; prints the largest differences)
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { join, dirname } from "node:path";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const RATE = 48000, HOP = 400, SECS = 12, POS0 = 20, DUR = 200, TITLE = "Parity", ARTIST = "Station";

// ---- a music-like test signal: four chords (2.5 s each), a kick at 2 Hz, hats, a different stereo mix per side ----
const N = RATE * SECS, x = new Float32Array(N * 2);
const CH = [[220, 277.18, 329.63], [196, 246.94, 293.66], [174.61, 220, 261.63], [164.81, 207.65, 246.94]];
let seed = 1; const rnd = () => ((seed = (seed * 1103515245 + 12345) >>> 0) / 4294967296) - 0.5;
for (let i = 0; i < N; i++) {
  const t = i / RATE, ch = CH[Math.floor(t / 2.5) % 4], beat = (t * 2) % 1, kick = Math.exp(-beat * 9) * Math.sin(2 * Math.PI * 55 * t) * 0.5;
  let l = 0, r = 0; ch.forEach((f, j) => { l += Math.sin(2 * Math.PI * f * t) / 3; r += Math.sin(2 * Math.PI * f * t + j * 0.7 + t * 0.2) / 3; });
  const hat = rnd() * 0.15 * Math.exp(-((t * 4 + 0.5) % 1) * 14);
  x[2 * i] = 0.3 * l + kick + hat; x[2 * i + 1] = 0.3 * r + kick - hat;
}
const dir = mkdtempSync(join(tmpdir(), "ls-parity-")), inp = join(dir, "in.f32");
writeFileSync(inp, Buffer.from(x.buffer));

// ---- the engine ----
const out = execFileSync("cargo", ["run", "-q", "--example", "signals_dump", "--", inp, String(RATE), TITLE, ARTIST, String(DUR), String(POS0)],
  { cwd: join(root, "src-tauri"), maxBuffer: 1 << 30, encoding: "utf8" });
const eng = out.trim().split("\n").map(l => JSON.parse(l));

// ---- the page, in a sandbox with a fake socket and clock ----
let now = 0, sock = null;
class FakeWS { constructor() { sock = this; setTimeout(() => this.onopen && this.onopen()); } close() {} }
const ctx = vm.createContext({ performance: { now: () => now }, WebSocket: FakeWS, fetch: () => Promise.reject(new Error("no")), location: { port: "", host: "" },
  document: { createElement: () => ({ getContext: () => null }) }, Math, Float32Array, Uint8Array, Array, JSON, String, Promise, setTimeout, console, Map, Object });
const src = ["docs/dots-2/signal.js", "docs/dots-6/info.js"].map(f => readFileSync(join(root, f), "utf8")).join("\n");
vm.runInContext(src + "\nconst bass = s => { let j = 0; for (let k = 1; k < 7; k++) j += s.bands[k]; return j / 6; };\nglobalThis.makeSignal = makeSignal; globalThis.trackInfo = trackInfo;", ctx);
const sig = ctx.makeSignal(); await sig.live("ws://x/pcm");
const self = {}, page = [];
for (let i = 0; i < eng.length; i++) {
  const end = POS0 + ((i + 1) * HOP) / RATE;
  sock.onmessage({ data: JSON.stringify({ rate: RATE, available: true, app: "", title: TITLE, artist: ARTIST, album: "", duration_s: DUR, position_s: end, playing: true }) });
  sock.onmessage({ data: x.slice(i * HOP * 2, (i + 1) * HOP * 2).buffer });
  now += 1000 / 120; sig.update(1 / 120);
  const I = ctx.trackInfo(sig, self, 1 / 120);
  page.push({ time: sig.time, bands: [...sig.bands], slow: [...sig.slow], level: sig.level, slow_level: sig.slowLevel, chroma: [...sig.chroma], key_pc: sig.key, flux: sig.flux, corr: sig.corr,
    key: I.key, chord: I.chord, bpm: I.bpm, db: I.db, corr_s: I.corr });
}

// ---- compare ----
const worst = {}, words = { key: 0, chord: 0, key_pc: 0 };
const bump = (k, d, i) => { if (!worst[k] || d > worst[k].d) worst[k] = { d, frame: i }; };
for (let i = 0; i < eng.length; i++) {
  const e = eng[i], p = page[i];
  for (const k of ["time", "level", "slow_level", "flux", "corr", "bpm", "db", "corr_s"]) bump(k, Math.abs(e[k] - p[k]), i);
  for (const k of ["bands", "slow", "chroma"]) bump(k, Math.max(...e[k].map((v, j) => Math.abs(v - p[k][j]))), i);
  for (const k of Object.keys(words)) if (e[k] !== p[k]) words[k]++;
}
console.log(`${eng.length} frames (${SECS} s at ${RATE} Hz, hop ${HOP})`);
console.log("largest difference per signal:"); for (const [k, v] of Object.entries(worst)) console.log(`  ${k.padEnd(10)} ${v.d.toExponential(2)}  (frame ${v.frame})`);
console.log("frames that differ:", JSON.stringify(words));
const last = eng.length - 1; console.log("last frame, engine vs page:", JSON.stringify({ key: [eng[last].key, page[last].key], chord: [eng[last].chord, page[last].chord], bpm: [eng[last].bpm, page[last].bpm] }));
