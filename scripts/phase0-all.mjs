#!/usr/bin/env node
// Runs every Phase 0 acceptance check unattended and writes one report.
//
//   node scripts/phase0-all.mjs
//
// Builds the release app if needed, starts it, waits for the face, runs the
// checks in scripts/phase0-check.mjs, restarts the app for the persistence
// check, saves a reference frame from the TV, and writes everything to
// docs/evidence/phase0-windows.log (+ phase0-windows-face.png).
//
// Needs: Spotify open with a playlist or album queued (for the skip check).
// The script pauses Spotify for the tone check and resumes it afterwards.
//
// LS_EXE overrides the app binary; LS_PORT the port; LS_NO_BUILD=1 skips the build.

import { execSync, spawn, spawnSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const WIN = process.platform === "win32";
const PORT = Number(process.env.LS_PORT ?? 47800);
const BASE = `http://127.0.0.1:${PORT}`;
const EXE = process.env.LS_EXE ?? join(ROOT, "src-tauri", "target", "release", WIN ? "listening-station.exe" : "listening-station");
const OUT_DIR = join(ROOT, "docs", "evidence");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const lines = [];
const log = (s = "") => {
  console.log(s);
  lines.push(s);
};

async function api(path, body) {
  const r = await fetch(`${BASE}${path}`, body ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) } : undefined);
  return r.json();
}
const cmd = async (c) => {
  const j = await api("/api/cmd", c);
  if (!j.ok) throw new Error(j.error);
  return j.result;
};
const state = () => api("/api/state");

async function waitFor(pred, ms, step = 250) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    try {
      const v = await pred();
      if (v) return v;
    } catch {
      /* not up yet */
    }
    await sleep(step);
  }
  return null;
}

function killExisting() {
  if (WIN) spawnSync("taskkill", ["/IM", "listening-station.exe", "/F"], { stdio: "ignore" });
}

let app = null;
async function startApp() {
  killExisting();
  await sleep(1000);
  app = spawn(EXE, [], { detached: true, stdio: "ignore", env: { ...process.env, LS_PORT: String(PORT) } });
  app.unref();
  const up = await waitFor(() => state().then((s) => s.face && s), 60000);
  if (!up) throw new Error(`app did not answer on ${BASE} within 60 s (${EXE})`);
  // The face reports stats once a second after its first frames.
  return waitFor(() => state().then((s) => s.face_stats?.frames > 0 && s), 30000);
}

async function stopApp() {
  try {
    if (app?.pid) process.kill(app.pid);
  } catch {
    /* already gone */
  }
  killExisting();
  await waitFor(async () => {
    try {
      await state();
      return false;
    } catch {
      return true;
    }
  }, 15000);
}

function check(step, ...args) {
  const r = spawnSync(process.execPath, [join(ROOT, "scripts", "phase0-check.mjs"), step, ...args], {
    encoding: "utf8",
    env: { ...process.env, LS_PORT: String(PORT) },
  });
  const out = `${r.stdout ?? ""}${r.stderr ?? ""}`.trim();
  out.split("\n").forEach((l) => log(`  ${l}`));
  return r.status === 0;
}

async function main() {
  log(`# Phase 0 checks on ${WIN ? "Windows" : process.platform}, ${new Date().toISOString()}`);
  log(`app: ${EXE}`);
  log();

  if (!existsSync(EXE) && !process.env.LS_NO_BUILD) {
    log("## Building the release app (first time: several minutes)");
    execSync("npx tauri build --no-bundle", { cwd: ROOT, stdio: "inherit", shell: true });
  }

  log("## Start");
  const s = await startApp();
  if (!s) {
    log("FAIL  face did not report any frames within 30 s");
  } else {
    const f = s.face_stats;
    const e = s.engine;
    log(`face: ${f.renderer} · ${f.output} · ${f.width}×${f.height} · ${f.fps.toFixed(1)} fps · p99.9 ${f.frame_ms_p999.toFixed(2)} ms · dropped ${f.dropped}`);
    log(`source: ${e.source_kind} · ${e.source_label}${e.error ? " · ERROR " + e.error : ""}`);
    log(`device: ${e.format.device} · ${e.format.sample_rate} Hz${e.format.device_bits ? " / " + e.format.device_bits + "-bit" : ""} · ${e.format.mix_channels} ch · ${e.format.locked ? "locked" : "not locked"}`);
    log(`output volume: ${e.endpoint_volume_db != null ? `${e.endpoint_volume_db.toFixed(2)} dB${e.endpoint_mute ? " (muted)" : ""}` : "n/a"}`);
    log(`media: ${s.media.available ? `${s.media.title} — ${s.media.artist} (${s.media.app}), ${s.media.playing ? "playing" : "paused"}` : "no media session"}`);
  }
  log();

  log("## Tuning system");
  check("tuning");
  log();

  log("## Level: 1 kHz at −18 dBFS through loopback");
  const media0 = (await state()).media;
  if (media0.playing) {
    await cmd({ cmd: "pause" }).catch(() => {});
    await sleep(1500);
  }
  check("level");
  log();

  log("## Skip: metadata within 1 s");
  await cmd({ cmd: "play" }).catch(() => {});
  const playing = await waitFor(() => state().then((x) => x.media.available && x.media.playing), 8000);
  if (playing) check("skip", "5");
  else log("  SKIP  no media session is playing; open Spotify with a playlist queued and rerun");
  log();

  log("## Reference frame from the TV");
  await sleep(2000);
  try {
    const r = await cmd({ cmd: "screenshot" });
    mkdirSync(OUT_DIR, { recursive: true });
    copyFileSync(r.path, join(OUT_DIR, "phase0-windows-face.png"));
    log(`  saved ${r.path} → docs/evidence/phase0-windows-face.png`);
  } catch (err) {
    log(`  FAIL  screenshot: ${err.message}`);
  }
  log();

  log("## Persistence across restart");
  check("persist-set");
  await stopApp();
  const again = await startApp();
  log(`  app restarted${again ? "" : " (face not reporting)"}`);
  check("persist-verify");
  log();

  log("## Autostart");
  if (WIN) {
    const q = spawnSync("reg", ["query", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run"], { encoding: "utf8" });
    const entry = (q.stdout ?? "").split("\n").find((l) => /listening/i.test(l));
    log(entry ? `  Run key entry: ${entry.trim()}` : "  FAIL  no Run key entry (system.autostart off, or not a release build)");
    log("  Reboot to confirm it starts full screen on the TV with no prompts.");
  } else {
    log("  (Windows only)");
  }

  mkdirSync(OUT_DIR, { recursive: true });
  writeFileSync(join(OUT_DIR, "phase0-windows.log"), lines.join("\n") + "\n");
  log();
  log(`Report: docs/evidence/phase0-windows.log. The app is still running.`);
}

main().catch((e) => {
  log(`ERROR ${e.message}`);
  mkdirSync(OUT_DIR, { recursive: true });
  writeFileSync(join(OUT_DIR, "phase0-windows.log"), lines.join("\n") + "\n");
  process.exit(1);
});
