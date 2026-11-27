// Milestone step 5: a scripted run through every player state, made from real shared-signal frames (the live frames saved
// by scripts/signals-replay-check.mjs), for the face's test mode (/readers/lathe/index.html?face&frames=states.jsonl).
// Each state's frames follow what the engine does in it (src-tauri/src/engine/signals.rs). Writes
// readers/lathe/states.jsonl and prints the timeline.   node scripts/states-frames.mjs
import { readFileSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const src = readFileSync(join(process.env.APPDATA, "com.listeningstation.app", "captures", "signals-check.signals.jsonl"), "utf8").trim().split("\n").map(l => JSON.parse(l));
const HZ = 120, out = [], timeline = [];
let k = 0;                                                    // next real frame (cycled)
const real = () => src[k++ % src.length];
// Quiet frames as the engine makes them: no sound, so the bands are 0 and the slow bands, slow level and chroma decay
// smoothly (0.6 s) from where the sound left them, instead of taking another recorded frame's values.
const KS = 1 - Math.exp(-(1 / 120) / 0.6);
const quiet = f => { const p = out[out.length - 1] || f;
  return Object.assign(f, { bands: f.bands.map(() => 0), slow: p.slow.map(v => v * (1 - KS)), slow_level: p.slow_level * (1 - KS), chroma: p.chroma, key_pc: p.key_pc,
    key: p.key, chord: p.chord, bpm: p.bpm, level: 0, flux: 0, active: false, peak_db: -180 }); };
const track = (title, artist, dur) => ({ name: `Live · ${artist} - ${title}`, title, artist, album: "Station test", app: "Spotify.exe", duration: dur });
const A = track("First Song", "Test Artist", 214), B = track("Second Song", "Other Artist", 187), NONE = { name: "Live · Windows audio", title: "Windows audio", artist: "", album: "", app: "", duration: 240 };
function seg(state, secs, make) { timeline.push({ state, from_s: +(out.length / HZ).toFixed(2), to_s: +((out.length + secs * HZ) / HZ).toFixed(2) });
  for (let i = 0; i < secs * HZ; i++) out.push(Object.assign(make(i / HZ), { state, n: out.length + 1 })); }

let t = 0;
seg("no media", 4, () => quiet({ ...real(), ...NONE, time: 0, playing: true }));                               // no player session: a 240 s loop clock, nothing heard
seg("start", 6, s => ({ ...real(), ...A, time: (t = s), playing: true }));                                      // first sound of the first track, at 0:00
seg("playing", 10, s => ({ ...real(), ...A, time: (t = 6 + s), playing: true }));
const tp = 16;
seg("pause", 5, () => quiet({ ...real(), ...A, time: tp, playing: false }));                                    // paused and silent: the clock holds
seg("resume", 4, s => ({ ...real(), ...A, time: tp + s, playing: true }));
seg("seek", 6, s => ({ ...real(), ...A, time: 110 + s, playing: true }));                                       // jumped forward to 1:50
seg("track change", 8, s => ({ ...real(), ...B, time: s, playing: true }));                                     // the next track from 0:00
seg("silence", 5, s => quiet({ ...real(), ...B, time: 8 + s, playing: true }));                                 // the player says playing, nothing is heard
seg("playing again", 4, s => ({ ...real(), ...B, time: 13 + s, playing: true }));

writeFileSync(join(root, "readers", "lathe", "states.jsonl"), out.map(f => JSON.stringify(f)).join("\n"));
console.log(`${out.length} frames, ${(out.length / HZ).toFixed(0)} s`);
for (const s of timeline) console.log(`  ${s.state.padEnd(14)} ${s.from_s}–${s.to_s} s`);
