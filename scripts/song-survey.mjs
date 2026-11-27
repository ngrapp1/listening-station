// Measure how the Lathe's inputs behave per song (owner, 27 Nov: "the score is just full lines"; "every song should be its
// own visual signature"). Records Station's /signals for N seconds as songs play, and per song reports the ranges of the
// level and spectral centroid, and the score exactly as the face computes it: the page's own holds() (docs/dots-5/common.js)
// with the per-song threshold controller from docs/dots-11/s1.js (busyness 0.25).   node scripts/song-survey.mjs [seconds]
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const root = join(dirname(fileURLToPath(import.meta.url)), ".."), SECS = +(process.argv[2] || 180), BUSY = 0.25;
// --save <dir>: also write each song's raw frames to <dir>/<song>.jsonl, for the face's test mode (?frames=) on boards.
const SAVE = process.argv.includes("--save") ? process.argv[process.argv.indexOf("--save") + 1] : "";
const ctx = vm.createContext({ Math, Float32Array });
const common = readFileSync(join(root, "docs/dots-5/common.js"), "utf8");
const hs = common.indexOf("function holds("), he = common.indexOf("\n}\n", hs) + 3;
vm.runInContext(common.slice(hs, he) + "\nglobalThis.holds = holds;", ctx);

const songs = new Map(), frames = [];
const ws = new WebSocket("ws://127.0.0.1:47800/signals");
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error("Station is not reachable on 47800")); });
const t0 = Date.now();
const raw = new Map();
ws.onmessage = e => { const f = JSON.parse(e.data); if (f.type) return;
  if (SAVE && f.active) { if (!raw.has(f.name)) raw.set(f.name, []); raw.get(f.name).push(e.data); }
  let w = 0, t = 0; f.bands.forEach((b, k) => { w += b; t += b * k / 63; });
  frames.push({ name: f.name, time: f.time, playing: f.playing, active: f.active, level: f.level, cen: w > 0.01 ? t / w : 0.3, bands: f.bands, flux: f.flux, bpm: f.bpm, key: f.key }); };
await new Promise(r => setTimeout(r, SECS * 1000)); ws.close();

for (const f of frames) { if (!f.active) continue; let s = songs.get(f.name);
  if (!s) songs.set(f.name, s = { name: f.name, n: 0, lv: [], cen: [], held: [], runs: Array(24).fill(0), holdLens: [], releases: 0, onsets: 0, self: {}, thr: 0.1, prev: null, bpm: 0, key: "" });
  s.n++; s.lv.push(f.level); s.cen.push(f.cen); s.bpm = f.bpm; s.key = f.key;
  const hv = ctx.holds({ bands: f.bands }, s.self, 24, s.thr), held = hv.reduce((a, v) => a + v, 0) / 24; s.held.push(held);
  for (let k = 0; k < 24; k++) { if (hv[k]) { if (!s.runs[k]) s.onsets++; s.runs[k]++; } else if (s.runs[k]) { s.holdLens.push(s.runs[k] / 120); s.runs[k] = 0; s.releases++; } }
  s.thr = Math.min(0.5, Math.max(0.005, s.thr * Math.exp(0.3 * (held - BUSY) / 120))); }
const q = (a, p) => { const b = [...a].sort((x, y) => x - y); return b.length ? b[Math.min(b.length - 1, Math.floor(p * b.length))] : 0; };
const out = [...songs.values()].filter(s => s.n > 600).map(s => ({ song: s.name.replace(/^Live · /, ""), seconds: +(s.n / 120).toFixed(0), bpm: Math.round(s.bpm), key: s.key,
  level: { p5: +q(s.lv, 0.05).toFixed(2), p50: +q(s.lv, 0.5).toFixed(2), p95: +q(s.lv, 0.95).toFixed(2) },
  centroid: { p5: +q(s.cen, 0.05).toFixed(2), p50: +q(s.cen, 0.5).toFixed(2), p95: +q(s.cen, 0.95).toFixed(2) },
  score: { heldShare: +(s.held.reduce((a, v) => a + v, 0) / s.n).toFixed(2), onsetsPerSecond: +(s.onsets / (s.n / 120)).toFixed(1), releasesPerSecond: +(s.releases / (s.n / 120)).toFixed(1),
    holdSeconds: { p50: +q(s.holdLens, 0.5).toFixed(2), p95: +q(s.holdLens, 0.95).toFixed(2) }, stuckTracks: s.runs.filter(r => r > s.n * 0.5).length, finalThreshold: +s.thr.toFixed(3) } }));
if (SAVE) { mkdirSync(SAVE, { recursive: true });
  for (const [name, lines] of raw) if (lines.length > 600) writeFileSync(join(SAVE, name.replace(/^Live · /, "").replace(/[^\w -]+/g, "").trim().slice(0, 60) + ".jsonl"), lines.join(String.fromCharCode(10)) + String.fromCharCode(10)); }
writeFileSync(join(root, "docs/evidence/song-survey.json"), JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
