// Milestone step 3 evidence: a replayed capture gives the shared signals that live gave.
// With music playing on the PC and Station running: records a capture of live audio (the engine also saves the frames a
// fresh analyser made on exactly those live blocks, <name>.signals.jsonl), replays it, collects the replay's frames from
// /signals, switches back to live, and compares frame by frame.   node scripts/signals-replay-check.mjs [seconds]
import { readFileSync, existsSync, rmSync } from "node:fs";
import { join } from "node:path";

const BASE = "http://127.0.0.1:47800", SECS = +(process.argv[2] || 15), NAME = "signals-check";
const DIR = join(process.env.APPDATA, "com.listeningstation.app", "captures");
const cmd = body => fetch(BASE + "/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }).then(r => r.json());
const sleep = ms => new Promise(r => setTimeout(r, ms));

const lscap = join(DIR, NAME + ".lscap"), side = join(DIR, NAME + ".signals.jsonl");
for (const f of [lscap, side]) rmSync(f, { force: true });   // never read an earlier run's frames
setTimeout(() => { console.log("FAIL: timed out"); process.exit(2); }, (SECS * 3 + 60) * 1000).unref();
console.log(`recording ${SECS} s of live audio as ${NAME}`);
console.log(" ", JSON.stringify(await cmd({ cmd: "source", kind: "live" })));
await sleep(1500);
console.log(" ", JSON.stringify(await cmd({ cmd: "capture", seconds: SECS, name: NAME })));
for (let i = 0; i < SECS * 10 + 100 && !existsSync(side); i++) await sleep(100);
await sleep(500);
if (!existsSync(side)) { console.log("FAIL: no live frames saved at", side); process.exit(1); }
const live = readFileSync(side, "utf8").trim().split("\n").map(l => JSON.parse(l));
console.log(`live: ${live.length} frames saved beside the capture`);

const ws = new WebSocket(BASE.replace("http", "ws") + "/signals"), replay = [];
let armed = false;
ws.onmessage = e => { if (!armed) return; const f = JSON.parse(e.data); if (f.n === 1) replay.length = 0; if (f.n <= live.length && (replay.length || f.n === 1)) replay.push(f); };
await new Promise((r, j) => { ws.onopen = r; ws.onerror = () => j(new Error("/signals did not open")); });
armed = true;
console.log("replaying:", JSON.stringify(await cmd({ cmd: "source", kind: "replay", name: NAME })));
for (let i = 0; i < SECS * 20 + 200 && replay.length < live.length; i++) await sleep(100);
ws.close();
console.log("back to live:", JSON.stringify(await cmd({ cmd: "source", kind: "live" })));

const n = Math.min(live.length, replay.length);
const num = ["time", "duration", "level", "slow_level", "flux", "corr", "bpm", "db", "corr_s", "peak_db"], arr = ["bands", "slow", "chroma"], str = ["playing", "active", "key_pc", "key", "chord", "name", "title", "artist"];
const worst = {}, differ = {};
for (let i = 0; i < n; i++) {
  const a = live[i], b = replay[i];
  if (a.n !== b.n) { console.log("FAIL: frame numbers out of step at", i, a.n, b.n); process.exit(1); }
  for (const k of num) { const d = Math.abs(a[k] - b[k]); if (!(worst[k] >= d)) worst[k] = d; }
  for (const k of arr) { const d = Math.max(...a[k].map((v, j) => Math.abs(v - b[k][j]))); if (!(worst[k] >= d)) worst[k] = d; }
  for (const k of str) if (a[k] !== b[k]) differ[k] = (differ[k] || 0) + 1;
}
console.log(`compared ${n} frames (${(n / 120).toFixed(1)} s); replay delivered ${replay.length}`);
for (const k of [...arr, ...num]) console.log(`  ${k.padEnd(10)} largest difference ${worst[k]}`);
console.log("  frames whose words differ:", JSON.stringify(differ));
for (const i of [0, 1, 2, 119, 600, n - 1]) console.log(`  frame ${i}: live time ${live[i].time.toFixed(3)} playing ${live[i].playing} | replay time ${replay[i].time.toFixed(3)} playing ${replay[i].playing}`);
const exact =[...arr, ...num].every(k => worst[k] === 0) && !Object.keys(differ).length;
console.log(exact ? "PASS: replay identical to live" : "DIFFERENT: see above");
process.exit(exact ? 0 : 1);
