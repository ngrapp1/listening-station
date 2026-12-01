// Milestone step 7: the checks on an installed beta. Start the installed Station first (from the Start menu, not from a
// terminal inside another app), then:   node scripts/beta-check.mjs
// Uses only Station's HTTP API and the registry (no file reads: a process inside a packaged app may see a redirected
// copy of AppData). Runs the step 6 measurements on the TV through `reader_query`, then puts the face back.
import { execFileSync } from "node:child_process";
import { writeFileSync, readFileSync, existsSync, rmSync, mkdtempSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";

const BASE = "http://127.0.0.1:47800", results = [];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const get = p => fetch(BASE + p).then(r => { if (!r.ok) throw new Error(p + " " + r.status); return r; });
const cmd = body => fetch(BASE + "/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }).then(r => r.json());
const check = (name, ok, detail) => { results.push({ name, ok, detail }); console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? "  (" + detail + ")" : ""}`); };

const state = await get("/api/state").then(r => r.json()).catch(e => null);
check("Station answers on 127.0.0.1:47800", !!state);
if (!state) process.exit(1);
const boot = await get("/api/bootstrap").then(r => r.json());
const exe = (() => { try { return execFileSync("powershell", ["-NoProfile", "-Command", "(Get-Process listening-station -ErrorAction SilentlyContinue | Select-Object -First 1).Path"], { encoding: "utf8" }).trim(); } catch { return ""; } })();
check("Running the installed build, not a dev build", /AppData\\Local\\Listening Station|Program Files/i.test(exe) && !/target\\(debug|release)/i.test(exe), exe || "process not found");
const ver = (() => { try { return execFileSync("powershell", ["-NoProfile", "-Command", `(Get-Item '${exe}').VersionInfo.ProductVersion`], { encoding: "utf8" }).trim(); } catch { return ""; } })();
check("Version 0.4.7", ver.startsWith("0.4.7"), ver);

const readers = await get("/api/readers").then(r => r.json());
check("The Lathe reader is listed", readers.some(m => m.id === "lathe"), readers.map(m => m.id).join(", "));
for (const f of ["index.html", "Doto-Variable.ttf", "Michroma-Regular.ttf", "states.jsonl"]) {
  const ok = await get("/readers/lathe/" + f).then(() => true).catch(() => false); check("Reader file served: " + f, ok); }
const page = await get("/readers/lathe/index.html").then(r => r.text());
check("The page loads no fonts from the web", !/fonts\.googleapis/.test(page));
check("Lathe settings in the registry", Object.keys(boot.values).filter(k => k.startsWith("lathe.")).length >= 8);
check("Start with Windows is off by default", boot.values["system.autostart"] === false);
// The Run key as Windows sees it: queried by a script File Explorer starts, outside any packaged app (a process inside
// one, such as a terminal in the Claude app, can see that app's private copy of the registry instead).
const tdir = mkdtempSync(join(tmpdir(), "ls-beta-")), cmdf = join(tdir, "run.cmd"), outf = join(tdir, "run.txt");
writeFileSync(cmdf, `@echo off\r\nreg query "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" > "${outf}" 2>&1\r\n`);
try { execFileSync("explorer.exe", [cmdf]); } catch {}   // explorer exits with 1 even when it ran the file
for (let i = 0; i < 50 && !existsSync(outf); i++) await sleep(100);
await sleep(300);
const run = existsSync(outf) ? readFileSync(outf, "utf8") : "";
check("No Run key entry for Station (as Windows sees it)", !!run && !/listening.station/i.test(run), run ? "" : "could not query");
rmSync(tdir, { recursive: true, force: true });

const frame = await new Promise(res => { const ws = new WebSocket(BASE.replace("http", "ws") + "/signals"); const t = setTimeout(() => { ws.close(); res(null); }, 4000);
  ws.onmessage = e => { clearTimeout(t); ws.close(); res(JSON.parse(e.data)); }; });
check("Shared signals flow on /signals", !!frame, frame ? `${frame.name}, ${frame.rate} Hz, playing ${frame.playing}` : "no frame in 4 s");
const ev = await get("/api/evening").then(r => r.json()).catch(() => null);
check("The evening is served", !!ev && Array.isArray(ev.tracks), ev ? `${ev.tracks.length} tracks` : "");

// ---- the step 6 measurements, in the installed build, full screen ----
const before = (state.face_stats && state.face_stats.face && state.face_stats.face.at) || "";
console.log("measuring on the screen (about a minute)...");
const q = await cmd({ cmd: "reader_query", query: "measure&frames=states.jsonl" });
check("reader_query reopens the face", q.ok !== false, JSON.stringify(q));
let m = null;
for (let i = 0; i < 60 && !m; i++) { await sleep(2500); const s = await get("/api/state").then(r => r.json()).catch(() => null); const f = s && s.face_stats && s.face_stats.face; if (f && f.at && f.at !== before) m = f; }
await cmd({ cmd: "reader_query", query: "" });
if (!m) check("Measurements reported", false, "no result in 150 s");
else {
  check(`Frame rate ${m.timing.fps} fps (60 minimum, 120 target)`, m.timing.fps >= 59, `p99 ${m.timing.p99_ms} ms, max ${m.timing.max_ms} ms, ${m.timing.late_frames} late of ${m.timing.frames}`);
  check("120 fps target", m.timing.fps >= 118);
  check("Every dot on whole device pixels, the picture exactly the screen", m.pixels.exact && m.pixels.canvas[1] === m.pixels.screen[1], `${m.pixels.canvas.join(" x ")} canvas, screen ${m.pixels.screen.join(" x ")}, viewport ${m.pixels.viewport ? m.pixels.viewport.join(" x ") : "?"}`);
  check("True black outside the disc", m.true_black.outside_not_000 === 0, `${m.true_black.outside_disc} pixels`);
  check("No flicker in a still picture", m.flicker_paused.one_frame_flips === 0, `${m.flicker_paused.one_frame_flips} flips in ${m.flicker_paused.frames} frames`);
  if (m.song_change) {
    check("Song change: the groove never dims more than 5 % in a frame", m.song_change.max_drop_pct <= 5, `${m.song_change.max_drop_pct} % largest drop of the groove's brightness (${m.song_change.groove_px_before}), over ${m.song_change.frames} frames`);
    check("Song change: the disc turns evenly (no jump)", m.song_change.rot_step_dev_deg <= 0.1, `step ${m.song_change.rot_step_deg}°, largest deviation ${m.song_change.rot_step_dev_deg}°`);
    check("Song change: no stalled frame", m.song_change.longest_frame_ms <= 25, `longest frame ${m.song_change.longest_frame_ms} ms (8.3 ms at 120 Hz)`);
  } else check("Song change measured", false, "no result");
  if (m.ring_resume) check("Disc ahead of the song: the outer ring is never rewritten full or empty", m.ring_resume.max_jump_pct <= 10, `${m.ring_resume.max_jump_pct} points largest change in the share of the ring punched, ${m.ring_resume.samples} samples`);
  else check("Outer ring measured", false, "no result");
  if (m.paused_draws !== undefined) check("Paused and still: the record is drawn at most 20 times a second", m.paused_draws <= 20, `${m.paused_draws} draws a second while paused`);
  if (m.details) check("Details on request: shown at a song's start, gone after 8 s", m.details.at_start > 0.9 && m.details.later < 0.05 && m.details.centre_pixels_changed > 50, `fade ${m.details.at_start} at the start, ${m.details.later} later; ${m.details.centre_pixels_changed} centre pixels differ`);
  if (m.keep) {
    check("Resizing the window keeps the groove", m.keep.after_resize_pct >= 90, `${m.keep.after_resize_pct} % of ${m.keep.groove_px} groove pixels`);
    check("Opening the settings keeps the groove", m.keep.after_settings_pct >= 95, `${m.keep.after_settings_pct} %`);
  } else check("Groove kept measured", false, "no result");
  console.log(`  (turning: ${m.flicker_playing.one_frame_flips} one-frame changes over ${m.flicker_playing.pixels_that_flipped} pixels of a 1024² crop: motion, for the owner to judge)`);
}
const failed = results.filter(r => !r.ok);
console.log(failed.length ? `\n${failed.length} check(s) failed` : "\nAll checks passed");
process.exit(failed.length ? 1 : 0);
