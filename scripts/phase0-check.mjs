#!/usr/bin/env node
// Phase 0 acceptance checks (PLAN.md §5), run against a running app
// (the Tauri app, or `ls-tool headless`). Prints measured numbers; never
// reports a pass it did not measure.
//
//   node scripts/phase0-check.mjs tuning           presets, A/B time, capture/replay, LAN token
//   node scripts/phase0-check.mjs persist-set      write a marker value (then restart the app)
//   node scripts/phase0-check.mjs persist-verify   confirm the marker survived the restart
//   node scripts/phase0-check.mjs level            Windows: play a 1 kHz −18 dBFS WAV and read it back
//   node scripts/phase0-check.mjs skip [n]         Windows + Spotify playing: time metadata after "next"
//
// LS_PORT overrides the port (default 47800).

import { execFile, spawn } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const PORT = Number(process.env.LS_PORT ?? 47800);
const BASE = `http://127.0.0.1:${PORT}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let failures = 0;

async function cmd(c, base = BASE) {
  const r = await fetch(`${base}/api/cmd`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(c) });
  const j = await r.json();
  if (!j.ok) throw new Error(`${c.cmd}: ${j.error}`);
  return j.result;
}
const state = () => cmd({ cmd: "state" });
function report(name, pass, detail) {
  if (!pass) failures++;
  console.log(`${pass ? "PASS" : "FAIL"}  ${name}  —  ${detail}`);
}

async function waitFor(pred, timeoutMs, stepMs = 20) {
  const t0 = performance.now();
  while (performance.now() - t0 < timeoutMs) {
    const v = await pred();
    if (v) return { v, ms: performance.now() - t0 };
    await sleep(stepMs);
  }
  return null;
}

// ------------------------------------------------------------------ tuning

async function tuning() {
  const s0 = await state();
  const scope = "global";
  const orig = (await cmd({ cmd: "bootstrap" })).values["ground.luma"];

  // Presets: save two looks, assign A/B, toggle and time it.
  await cmd({ cmd: "set", id: "ground.luma", value: 0.02 });
  await cmd({ cmd: "preset_save", scope, name: "check-a" });
  await cmd({ cmd: "set", id: "ground.luma", value: 0.04 });
  await cmd({ cmd: "preset_save", scope, name: "check-b" });
  await cmd({ cmd: "ab_assign", scope, slot: 0, name: "check-a" });
  await cmd({ cmd: "ab_assign", scope, slot: 1, name: "check-b" });
  const times = [];
  const seen = [];
  for (let i = 0; i < 10; i++) {
    const t0 = performance.now();
    const r = await cmd({ cmd: "ab_toggle", scope });
    times.push({ engine: r.ms, roundtrip: performance.now() - t0 });
    seen.push((await cmd({ cmd: "bootstrap" })).values["ground.luma"]);
  }
  const maxEngine = Math.max(...times.map((t) => t.engine));
  const maxRt = Math.max(...times.map((t) => t.roundtrip));
  const alternates = seen.every((v, i) => v === (i % 2 === 0 ? 0.02 : 0.04));
  report("A/B toggle under 100 ms", maxEngine < 100 && maxRt < 100 && alternates,
    `10 toggles; engine max ${maxEngine.toFixed(3)} ms, HTTP round trip max ${maxRt.toFixed(1)} ms; values alternated: ${alternates}`);

  // Face apply latency (needs a face connected).
  if (s0.face_stats?.frames) {
    const lat = [];
    for (const v of [0.021, 0.022, 0.023, 0.024, 0.025]) {
      const prev = (await state()).latency?.seq ?? 0;
      await cmd({ cmd: "set", id: "ground.luma", value: v });
      // Wait for the face's acknowledgement rather than a fixed time: a slow
      // (software-rendered) face may take several hundred ms per frame.
      const got = await waitFor(async () => {
        const l = (await state()).latency;
        return l && l.seq > prev ? l : null;
      }, 5000, 25);
      lat.push(got?.v ?? null);
    }
    const ok = lat.every((l) => l && l.frames <= 1);
    const fps = (await state()).face_stats.fps;
    report("Parameter visible within one frame", ok,
      `frames between receipt and first draw: ${lat.map((l) => l?.frames).join(", ")}; set→drawn ${lat.map((l) => l?.ms.toFixed(1)).join(", ")} ms at ${fps.toFixed(1)} fps`);
  } else {
    console.log("SKIP  Parameter visible within one frame  —  no face connected");
  }
  await cmd({ cmd: "set", id: "ground.luma", value: orig });

  // Capture and replay: record 5 s, replay it, and read the level back.
  const before = s0.engine.source_kind;
  const name = `check-${Date.now()}`;
  await cmd({ cmd: "capture", name, seconds: 5 });
  const done = await waitFor(async () => (await state()).captures.includes(name), 15000, 200);
  report("Capture writes a file", !!done, done ? `${name}.lscap after ${(done.ms / 1000).toFixed(1)} s` : "not written within 15 s");
  if (done) {
    await cmd({ cmd: "source", kind: "replay", name });
    await sleep(1500);
    const st = await state();
    const lv = (await cmd({ cmd: "level" })).frame.level;
    report("Replay runs from the capture", st.engine.source_kind === "replay", `${st.engine.source_label}; level L ${lv.rms_dbfs[0].toFixed(2)} R ${lv.rms_dbfs[1].toFixed(2)} dBFS; media "${st.media.title}"`);
    await cmd({ cmd: "source", kind: before === "replay" ? "synthetic" : before });
  }

  // LAN panel: token required, transport refused.
  await cmd({ cmd: "set", id: "system.lan_panel", value: true });
  const lan = await waitFor(async () => (await state()).lan.url, 5000, 100);
  if (lan) {
    const url = new URL(lan.v);
    const token = url.searchParams.get("t");
    const base = `${url.protocol}//${url.host}`;
    const noTok = (await fetch(`${base}/api/state`)).status;
    const withTok = (await fetch(`${base}/api/state?t=${token}`)).status;
    const tr = await (await fetch(`${base}/api/cmd?t=${token}`, { method: "POST", headers: { "content-type": "application/json" }, body: '{"cmd":"next"}' })).json();
    report("LAN panel needs the pairing token", noTok === 403 && withTok === 200 && !tr.ok,
      `${url.host}: no token → ${noTok}, token → ${withTok}; "next" over LAN → ${tr.error}`);
  } else {
    console.log("SKIP  LAN panel  —  no LAN address found on this machine");
  }
  await cmd({ cmd: "set", id: "system.lan_panel", value: false });
  for (const n of ["check-a", "check-b"]) await cmd({ cmd: "preset_delete", scope, name: n }).catch(() => {});
}

// ------------------------------------------------------------- persistence

const MARKER = 0.0333;
// The owner's value is put back after the check, via this file.
const ORIG_FILE = join(tmpdir(), "ls-persist-orig.json");
async function persistSet() {
  const orig = (await cmd({ cmd: "bootstrap" })).values["ground.luma"];
  writeFileSync(ORIG_FILE, JSON.stringify(orig));
  await cmd({ cmd: "set", id: "ground.luma", value: MARKER });
  await sleep(1200); // state is flushed every 500 ms
  console.log(`set ground.luma = ${MARKER}. Restart the app, then run: node scripts/phase0-check.mjs persist-verify`);
}
async function persistVerify() {
  const v = (await cmd({ cmd: "bootstrap" })).values["ground.luma"];
  report("Value persists across restart", v === MARKER, `ground.luma after restart = ${v}`);
  const orig = JSON.parse(readFileSync(ORIG_FILE, "utf8"));
  await cmd({ cmd: "set", id: "ground.luma", value: orig });
  console.log(`restored ground.luma = ${orig}`);
}

// ------------------------------------------------------------------- level

function wav16(seconds, freq, dbfs, rate = 44100) {
  const n = Math.round(seconds * rate);
  const b = Buffer.alloc(44 + n * 4);
  b.write("RIFF", 0); b.writeUInt32LE(36 + n * 4, 4); b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(rate, 24);
  b.writeUInt32LE(rate * 4, 28); b.writeUInt16LE(4, 32); b.writeUInt16LE(16, 34); b.write("data", 36); b.writeUInt32LE(n * 4, 40);
  const a = Math.pow(10, dbfs / 20) * 32767;
  for (let i = 0; i < n; i++) {
    const s = Math.round(a * Math.sin((2 * Math.PI * freq * i) / rate));
    b.writeInt16LE(s, 44 + i * 4); b.writeInt16LE(s, 46 + i * 4);
  }
  return b;
}

async function level() {
  if (process.platform !== "win32") throw new Error("the level check plays audio through Windows; run it on the PC");
  const st = await state();
  if (st.engine.source_kind !== "live") await cmd({ cmd: "source", kind: "live" }), await sleep(2000);
  const dir = mkdtempSync(join(tmpdir(), "ls-"));
  const f = join(dir, "sine-1k-minus18.wav");
  writeFileSync(f, wav16(8, 1000, -18));
  console.log("Playing 8 s of 1 kHz at −18 dBFS through the default output (pause other audio)…");
  const player = spawn("powershell", ["-NoProfile", "-Command", `(New-Object Media.SoundPlayer '${f}').PlaySync()`], { stdio: "ignore" });
  await sleep(3000); // settle past the 300 ms window and any start-up
  const r = [];
  for (let i = 0; i < 20; i++) {
    r.push((await cmd({ cmd: "level" })).frame.level.rms_dbfs);
    await sleep(150);
  }
  await new Promise((res) => player.on("exit", res));
  const s = await state();
  const L = r.map((x) => x[0]), R = r.map((x) => x[1]);
  const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
  const worst = Math.max(...[...L, ...R].map((x) => Math.abs(x + 18)));
  const e = s.engine;
  report("1 kHz sine at −18 dBFS reads −18 dBFS ±0.1", worst <= 0.1,
    `20 readings: L mean ${mean(L).toFixed(3)}, R mean ${mean(R).toFixed(3)} dBFS, worst error ${worst.toFixed(3)} dB; ` +
    `device ${e.format.device} ${e.format.sample_rate} Hz; output volume ${e.endpoint_volume_db?.toFixed(2)} dB (slider ${(e.endpoint_volume * 100).toFixed(0)} %)${e.endpoint_mute ? " MUTED" : ""}`);
  console.log("To learn whether output volume scales loopback on this device, run again with the volume slider at 50 % and compare.");
}

// -------------------------------------------------------------------- skip

async function skip(n = 5) {
  const s = await state();
  if (s.engine.source_kind !== "live" || !s.media.available) throw new Error("start playback in Spotify first (live source, media session present)");
  const times = [];
  for (let i = 0; i < n; i++) {
    const before = (await state()).media.title;
    const t0 = performance.now();
    await cmd({ cmd: "next" });
    const got = await waitFor(async () => {
      const m = (await state()).media;
      return m.title && m.title !== before ? m.title : null;
    }, 5000);
    times.push(got ? performance.now() - t0 : Infinity);
    console.log(`  next → "${got?.v ?? "(no change)"}" in ${got ? (performance.now() - t0).toFixed(0) : ">5000"} ms`);
    await sleep(3000);
  }
  const worst = Math.max(...times);
  report("Skip updates metadata within 1 s", worst <= 1000, `${n} skips, worst ${worst.toFixed(0)} ms (includes Spotify's own reaction time)`);
}

// --------------------------------------------------------------------- main

const [what, arg] = process.argv.slice(2);
const steps = { tuning, "persist-set": persistSet, "persist-verify": persistVerify, level, skip: () => skip(Number(arg) || 5) };
if (!steps[what]) {
  console.error("usage: node scripts/phase0-check.mjs tuning | persist-set | persist-verify | level | skip [n]");
  process.exit(2);
}
try {
  await steps[what]();
} catch (e) {
  console.error(`ERROR ${e.message}`);
  failures++;
}
process.exit(failures ? 1 : 0);
