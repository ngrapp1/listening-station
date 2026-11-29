// Settings idea board, round 1 (owner, 27 Nov): Station's settings interface. User-relevant settings only, of what is
// wired; the instrument's own look (Michroma labels as engraving, Doto letters and Rewind 5 x 7 dot figures with ghosts
// for values, inks from the cover on its ground, thin rules); no effects; a sheet over the running face.
// Three distinct ideas: 1 Rule sheet (a list), 2 Dial (one setting at a time, ticks on an arc), 3 Liner notes (a sleeve
// back, everything at once). Served by Station, every change is Station's own parameter (POST /api/cmd); elsewhere the
// Lathe's settings change the page only.

// ---- the settings: 8 for the Lathe (readers/lathe/params.toml) and 7 for Station (registry/params.toml) ----
// Two ways to present the settings (owner, 28 Nov, after the focus audit, docs/focus-1): "Looks" (default) puts three
// things on the Dial while listening (the look, the label, dimming) and everything else one step down; "Full" is every
// setting, organised by what it changes, with the overlaps merged and names that say what they adjust.
// Composite entries (get/set) drive several of the Lathe's own settings at once.
const kGet = k => k === "info" ? INFO : k === "black" ? (BLACK ? 1 : 0) : +opts[0][k];
const kSet = (k, v) => sSet({ k, id: LATHE_IDS[k], kind: "raw" }, v);
// the four looks (docs/focus-1), each a complete set of the look settings; anything else is "your own"
const LOOKS = [["COVER", { palette: 1, cmode: 0, black: 0, atmo: 0, sink: 0, cover: 1, covt: 0, covb: 1, info: 1 }],
  ["NIGHT", { palette: 1, cmode: 1, black: 1, atmo: 0, sink: 1, cover: 0, covt: 0, covb: 1, info: 1 }],
  ["ROOM", { palette: 1, cmode: 3, black: 0, atmo: 1, sink: 1, cover: 1, covt: 1, covb: 1, info: 1 }],
  ["FIELD", { palette: 1, cmode: 2, black: 0, atmo: 1, sink: 0, cover: 1, covt: 1, covb: 0.8, info: 1 }]];
const LOOK_KEYS = Object.keys(LOOKS[0][1]);
const lookNow = () => { const i = LOOKS.findIndex(([, v]) => LOOK_KEYS.every(k => Math.abs(kGet(k) - v[k]) < 1e-6)); return i < 0 ? LOOKS.length : i; };
// your own look: the last values that matched no named look, kept in Station's own browser profile
const ownGet = () => { try { return JSON.parse(localStorage.getItem("ls.ownLook") || "null"); } catch (e) { return null; } };
const ownKeep = () => { if (lookNow() < LOOKS.length) return; try { localStorage.setItem("ls.ownLook", JSON.stringify(Object.fromEntries(LOOK_KEYS.map(k => [k, kGet(k)])))); } catch (e) {} };
const lookSet = v => { const vals = v < LOOKS.length ? LOOKS[v][1] : ownGet(); if (!vals) return; ownKeep(); for (const k of LOOK_KEYS) if (Math.abs(kGet(k) - vals[k]) > 1e-6) kSet(k, vals[k]); };
const LOOK_ENTRY = { g: "LOOK", id: "look", label: "Look", kind: "pick", opts: [...LOOKS.map(l => l[0]), "YOUR OWN"], get: lookNow, set: lookSet,
  desc: "A complete design for the record: its colours, background, label and outer ring. Changing any of these makes it your own." };
// merged: the colours come from the cover, one hue of it, or the fixed inks (was Colours and Cover colours)
const COLOURS = { g: "COLOUR", id: "colours", label: "Colours", kind: "pick", opts: ["FROM THE COVER", "ONE HUE", "FIXED INKS"],
  get: () => !kGet("palette") ? 2 : kGet("cmode") === 1 ? 1 : 0,
  set: v => { ownKeep(); if (v === 2) return kSet("palette", 0); if (!kGet("palette")) kSet("palette", 1); if (kGet("cmode") < 2) kSet("cmode", v); },
  desc: "Where the record's colours come from. The colour backgrounds always use one hue." };
// merged: the background, set in one place (was Ground, and the colour grounds inside Colours)
const BACKGROUND = { g: "COLOUR", id: "background", label: "Background", kind: "pick", opts: ["BLACK", "DARK GREY", "SOFT COLOUR", "FULL COLOUR"],
  get: () => kGet("cmode") === 3 ? 2 : kGet("cmode") === 2 ? 3 : kGet("black") ? 0 : 1,
  set: v => { ownKeep(); if (v < 2) { if (kGet("cmode") >= 2) kSet("cmode", 0); kSet("black", v === 0 ? 1 : 0); } else { if (kGet("black")) kSet("black", 0); kSet("cmode", v === 2 ? 3 : 2); } },
  desc: "Behind the record: black, dark grey, or the cover's colour, softly or in full." };
// merged: one finish (was Finish and Score finish)
const FINISHES_M = [[0, 0], [1, 0], [1, 1], [2, 0], [3, 1]];
const FINISH = { g: "RECORD", id: "finish", label: "Finish", kind: "pick", opts: ["MATTE", "GROOVED", "GROOVED, LIT OUTER RING", "FOIL LABEL", "FULL FINISH"],
  get: () => { const i = FINISHES_M.findIndex(([f, s]) => f === kGet("finish") && s === kGet("sfin")); return i < 0 ? 0 : i; },
  set: v => { const [f, sf] = FINISHES_M[v]; kSet("finish", f); kSet("sfin", sf); },
  desc: "How the record catches the light: plain, with fine grooves, a lit outer ring, a foil label, or all of it." };
const SETTINGS_FULL = [
  COLOURS, BACKGROUND,
  { g: "COLOUR", id: "lathe.atmosphere", k: "atmo", label: "Colour wash", kind: "pick", opts: ["OFF", "AROUND THE RECORD"],
    desc: "A soft wash of the cover's colours across the background, outside the record. The record itself stays one flat colour." },
  { g: "COLOUR", id: "lathe.score_ink", k: "sink", label: "Outer ring colour", kind: "pick", opts: ["LIGHTEST", "MAIN COLOUR", "SECOND COLOUR"],
    desc: "Which of the cover's colours the outer ring of punched marks takes." },
  { g: "LABEL", id: "lathe.cover_label", k: "cover", label: "Label", kind: "pick", opts: ["PAPER", "ALBUM COVER"],
    desc: "Plain paper, or the album cover printed in dots and turning with the record." },
  { g: "LABEL", id: "lathe.label", k: "info", label: "Label text", kind: "pick", opts: ["NONE", "TITLE AND ARTIST", "EVERYTHING"],
    desc: "What is printed around the label." },
  { g: "LABEL", id: "lathe.paper_label", label: "Paper label", kind: "pick", opts: ["PLAIN", "DARKER CENTRE", "LIGHTER CENTRE", "TWO TONES", "COLOUR CENTRE"],
    get: () => Math.max(0, [0, 1, 2, 4, 5].indexOf(kGet("lab"))), set: v => kSet("lab", [0, 1, 2, 4, 5][v]),
    desc: "The paper label's design, when the album cover is not shown." },
  { g: "LABEL", id: "lathe.label_text_colour", k: "labt", label: "Label text colour", kind: "pick", opts: ["CUT TO THE GROUND", "THE CENTRE'S COLOUR"],
    desc: "The names cut through to the background, or printed in the centre's colour (on two tones, the other half's)." },
  { g: "LABEL", id: "lathe.label_foil", k: "lfoil", label: "Text foil", kind: "pick", opts: ["OFF", "ON"],
    desc: "The names stamped in foil: they catch the room's light as the label turns. Works with any label and text colour." },
  { g: "LABEL", id: "lathe.cover_brightness", k: "covb", label: "Cover brightness", kind: "num", min: 0.3, max: 1.5, step: 0.05, fmt: v => String(Math.round(v * 100)), unit: "%",
    desc: "How bright the album cover on the label is." },
  { g: "LABEL", id: "lathe.cover_tone", k: "covt", label: "Cover colours", kind: "pick", opts: ["ITS OWN", "THE RECORD'S"],
    desc: "The cover in its own colours, or redrawn in the record's." },
  { g: "LABEL", id: "lathe.pitch_px", k: "pitch", label: "Print size", kind: "num", min: 1, max: 4, step: 1, fmt: v => String(v), unit: "PIXELS A DOT",
    desc: "The size of the printed letters and figures." },
  FINISH,
  { g: "RECORD", id: "lathe.smoothing", k: "aa", label: "Smoothing", kind: "pick", opts: ["OFF", "ON"],
    desc: "Each pixel shaded at four points and blended: softer edges and less shimmer as the record turns, for more work by the graphics card." },
  { g: "RECORD", id: "lathe.groove", k: "groove", label: "Inner groove", kind: "pick", opts: ["SPIRAL", "RING", "OFF"],
    desc: "The inner band: the song cut as a spiral, a renewing ring, or nothing." },
  { g: "RECORD", id: "lathe.ring_width", k: "ringw", label: "Ring width", kind: "num", min: 0.1, max: 1, step: 0.05, fmt: v => String(Math.round(v * 100)), unit: "%",
    desc: "How wide the renewing ring is, when the inner groove is a ring." },
  { g: "RECORD", id: "lathe.busy", k: "busy", label: "Outer ring density", kind: "num", min: 0.02, max: 0.4, step: 0.01, fmt: v => String(Math.round(v * 100)), unit: "% PUNCHED",
    desc: "How many marks the outer ring punches; each song is calibrated around this." },
  { g: "MOTION", id: "lathe.turn_s", k: "tpt", label: "Turn time", kind: "num", min: 4, max: 60, step: 1, fmt: v => String(v), unit: "SECONDS A TURN",
    desc: "How long one turn of the record takes." },
  { g: "MOTION", id: "lathe.tempo_turn", k: "tempo", label: "Turn with the tempo", kind: "pick", opts: ["OFF", "4 BEATS", "8 BEATS", "16 BEATS"],
    desc: "One turn every few beats of the song, in place of the turn time." },
  { g: "MOTION", id: "lathe.spinup_s", k: "spinup", label: "Spin up and down", kind: "num", min: 0.1, max: 4, step: 0.1, fmt: v => v.toFixed(1), unit: "SECONDS",
    desc: "How long the record takes to stop on pause, and to spin up on play and between songs." },
  { g: "ROOM", id: "system.room_dim", label: "Dim with the room", kind: "pick", opts: ["OFF", "ON"],
    desc: "The webcam reads only how bright the room is, and the picture dims when it is dark." },
  { g: "ROOM", id: "system.room_read", label: "Camera looks", kind: "pick", opts: ["ONCE", "EVERY FEW MINUTES", "ALWAYS"], vals: ["once", "interval", "always"],
    desc: "When the webcam looks: once when turned on, every few minutes, or all the time. Its light is on only while it looks." },
  { g: "ROOM", id: "system.room_every_min", label: "Look every", kind: "num", min: 1, max: 60, step: 1, fmt: v => String(v), unit: "MINUTES",
    desc: "The time between looks, when looking every few minutes." },
  { g: "ROOM", id: "system.room_dim_floor", label: "Darkest picture", kind: "num", min: 0.05, max: 1, step: 0.05, fmt: v => String(Math.round(v * 100)), unit: "% OF FULL",
    desc: "How dark the picture may go in a dark room." },
  { g: "PLAYER", id: "system.player_crossfade_s", label: "Player crossfade", kind: "num", min: 0, max: 12, step: 1, fmt: v => v ? String(v) : "OFF", unit: "SECONDS",
    desc: "Set this to your player's crossfade (Spotify: Settings, Playback). The change from one song to the next then spans it." },
  { g: "PLAYER", id: "engine.evening_gap_h", label: "New evening after", kind: "num", min: 0.5, max: 24, step: 0.5, fmt: v => String(v), unit: "HOURS OF SILENCE",
    desc: "The silence that starts a new evening." },
  { g: "DIAL", id: "system.dial_click_plays", label: "Click", kind: "pick", opts: ["NOTHING", "PLAY / PAUSE"],
    desc: "What a click does while these settings are closed. A double click goes to the next song." },
  { g: "DIAL", id: "system.dial_volume_db_per_turn", label: "Volume per turn", kind: "num", min: 6, max: 72, step: 3, fmt: v => String(v), unit: "DB",
    desc: "How much one full turn changes the loudness, in even 1 dB steps." },
  { g: "DIAL", id: "system.dial_double_s", label: "Double click", kind: "num", min: 0.2, max: 0.8, step: 0.05, fmt: v => v.toFixed(2), unit: "SECONDS",
    desc: "The longest gap between the two clicks. A single click waits this long." },
  { g: "DIAL", id: "system.dial_long_s", label: "Long press", kind: "num", min: 0.3, max: 1.5, step: 0.05, fmt: v => v.toFixed(2), unit: "SECONDS",
    desc: "How long to hold to open or close these settings." },
  { g: "DIAL", id: "system.dial_sheet_step_deg", label: "Settings step", kind: "num", min: 8, max: 45, step: 1, fmt: v => String(v), unit: "DEGREES",
    desc: "How far to turn for one step here." },
  { g: "DIAL", id: "system.dial_haptics", label: "Ticks", kind: "pick", opts: ["OFF", "ON"],
    desc: "A tick under your hand on every step." },
  // Updates (owner, 29 Nov): one quiet line, never on the picture; a click checks, and installs when there is one
  { g: "STATION", id: "w.update", label: "Updates", kind: "pick", act: true, get: () => 0, get opts() { return [SHEET.updLabel || "CLICK TO CHECK"]; },
    set: () => updateStep(true), get desc() { return SHEET.updVersion ? "Version " + SHEET.updVersion + " is ready. Station installs it quietly and starts again, settings kept." : "Checked once a day when these settings open; a click checks now."; } },
  { g: "STATION", id: "system.auto_update", label: "Automatic updates", kind: "pick", opts: ["OFF", "ON"],
    desc: "Install new versions silently when Station starts, before the picture appears." },
  { g: "STATION", id: "w.again", label: "Run setup again", kind: "pick", opts: ["CLICK TO START"], get: () => 0, act: true, set: () => wizardOpen(),
    desc: "The first-start questions again: phone remote, screen, crossfade, dimming, look, start with Windows." },
  { g: "STATION", id: "system.settings_style", label: "Settings", kind: "pick", opts: ["LOOKS", "FULL"], vals: ["looks", "full"],
    desc: "Looks: three things while listening, the rest one step down. Full: every setting in one list." },
  { g: "STATION", id: "system.monitor", label: "Screen", kind: "num", min: -1, max: 3, step: 1, fmt: v => v < 0 ? "LARGEST" : "SCREEN " + (v + 1),
    desc: "Which screen Station fills, from its next start." },
  { g: "STATION", id: "system.hide_cursor", label: "Cursor on the TV", kind: "pick", opts: ["SHOWN", "HIDDEN"],
    desc: "Show the mouse pointer over the picture." },
  { g: "STATION", id: "system.autostart", label: "Start with Windows", kind: "pick", opts: ["NO", "YES"],
    desc: "Open Station when you sign in to Windows." },
  { g: "STATION", id: "system.lan_panel", label: "Phone remote", kind: "pick", opts: ["OFF", "ON"],
    desc: "Let a phone on your network open these settings." },
];
// Looks: the look, the label and dimming; "All settings" opens the full list until the sheet closes
const SETTINGS_LOOKS = [LOOK_ENTRY,
  { g: "LOOK", id: "lathe.cover_label", k: "cover", label: "Label", kind: "pick", opts: ["PAPER", "ALBUM COVER"],
    desc: "Plain paper, or the album cover printed in dots and turning with the record." },
  { g: "LOOK", id: "system.room_dim", label: "Dim with the room", kind: "pick", opts: ["OFF", "ON"],
    desc: "The webcam reads only how bright the room is, and the picture dims when it is dark." },
  { g: "LOOK", id: "more", label: "All settings", kind: "pick", opts: ["CLICK TO OPEN"], get: () => 0, set: () => { SHEET.full = true; sheetList(); SHEET.sel = 0; },
    desc: "Tune this look, and set up the room, the player, the Dial and Station." }];
// The setup wizard (owner, 29 Nov: on the TV, in the instrument's own type, driven by the Dial): the settings sheet with
// one question a step and the record running behind it. It runs on first start (system.setup_done) and from Station ›
// Run setup again; closing it at any step counts as done. Steps with act() do their thing on a click.
const note = (label, opts, desc, act) => ({ g: "SETUP", id: "w." + label, label, kind: "pick", opts: [opts], get: () => 0, set: act || (() => {}), act: !!act, desc });
const lanUrl = () => SHEET.lan || "";
const SETTINGS_WIZARD = [
  note("Welcome", "TURN TO BEGIN", "Listening Station shows what this PC is playing as a record being cut. A few questions, one at a time. Turn the Dial to move between them; click to change one; each step ticks under your hand."),
  { g: "SETUP", id: "system.lan_panel", label: "Phone remote", kind: "pick", opts: ["OFF", "ON"],
    get desc() { return SHEET.lan ? "On your phone, on the same network, open " + SHEET.lan + " to change everything from there." : "No Surface Dial? Turn this on and the address for your phone appears here. The arrow keys, Enter and P work too."; } },
  { g: "SETUP", id: "system.monitor", label: "Screen", kind: "num", min: -1, max: 3, step: 1, fmt: v => v < 0 ? "LARGEST" : "SCREEN " + (v + 1),
    desc: "Which screen Station fills, from its next start." },
  { g: "SETUP", id: "system.player_crossfade_s", label: "Player crossfade", kind: "num", min: 0, max: 12, step: 1, fmt: v => v ? String(v) : "OFF", unit: "SECONDS",
    desc: "Read from Spotify's own settings where it can be. The change from one song to the next spans it." },
  { g: "SETUP", id: "system.room_dim", label: "Dim with the room", kind: "pick", opts: ["OFF", "ON"],
    desc: "The webcam reads only how bright the room is, every few minutes, and the picture dims in the dark. Its light is on for about two seconds each time; no image is kept or sent." },
  { ...LOOK_ENTRY, g: "SETUP" },
  { g: "SETUP", id: "system.autostart", label: "Start with Windows", kind: "pick", opts: ["NO", "YES"],
    desc: "Open Station when you sign in to Windows." },
  note("What you see", "TURN ON", "The needle stays at three o'clock and cuts the song into the turning record as you hear it: the inner groove is the song, its colour the sound's brightness, its width the loudness. The outer ring punches the notes. The label carries the names."),
  note("Ready", "CLICK TO FINISH", "Long press the Dial any time for the settings; this setup is under Station › Run setup again.", () => sheetOpen(false)),
];
const SETTINGS = [];
// the list the sheet shows: Full, or Looks (with "All settings" opened, the full list until the sheet closes)
function sheetList() { const full = SHEET.full || STV["system.settings_style"] === "full"; const L = SHEET.wizard ? SETTINGS_WIZARD : full ? SETTINGS_FULL : SETTINGS_LOOKS;
  if (SETTINGS.length !== L.length || SETTINGS[0] !== L[0]) { SETTINGS.length = 0; SETTINGS.push(...L); SHEET.sel = Math.min(SHEET.sel || 0, SETTINGS.length - 1); SHEET.dirty = true; } }
const RECG = new Set(["SETUP", "LOOK", "COLOUR", "LABEL", "RECORD", "MOTION"]);
const ON_STATION = location.port === "47800";
const STV = { "system.auto_update": false, "system.setup_done": true, "system.settings_style": "looks", "system.room_dim": false, "system.player_crossfade_s": 0, "system.room_dim_floor": 0.2, "system.room_read": "interval", "system.room_every_min": 5, "system.player": "instrument", "system.monitor": -1, "system.hide_cursor": true, "system.autostart": false, "system.lan_panel": false, "system.dial_click_plays": true, "system.dial_volume_db_per_turn": 30, "system.dial_double_s": 0.45, "system.dial_long_s": 0.6, "system.dial_sheet_step_deg": 20, "system.dial_haptics": true, "engine.evening_gap_h": 3 };
// Station's own settings changed elsewhere (the phone remote, a command) reach the face on /ws with the Lathe's (s1.js
// latheApply); 28 Nov: before this, dimming switched from outside never started the camera.
if (typeof latheApply === "function") { const la0 = latheApply; latheApply = v => { la0(v); let n = 0; for (const id in STV) if (v && id in v) { STV[id] = v[id]; n++; } if (n) { sheetList(); SHEET.dirty = true; } }; }
// the phone remote's address, for the wizard's phone step
setInterval(() => { if (!ON_STATION || !SHEET.open || !SHEET.wizard) return; fetch("/api/state").then(r => r.json()).then(st => { const u = st.lan && st.lan.url || ""; if (u !== SHEET.lan) { SHEET.lan = u; SHEET.dirty = true; } }).catch(() => {}); }, 2000);
// check (and on a second click, install); also once a day when the settings open
function updateStep(byHand) {
  if (!ON_STATION || SHEET.updBusy) return; const install = byHand && !!SHEET.updVersion; SHEET.updBusy = true; SHEET.updLabel = install ? "INSTALLING…" : "CHECKING…"; SHEET.dirty = true;
  // installing: Station answers at once and works on; the line follows the download from Station's state
  if (install) { fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "update_install" }) }).catch(() => {});
    const poll = setInterval(() => fetch("/api/state").then(r => r.json()).then(st => { const pm = st.update_pm;
      if (pm < 0) { clearInterval(poll); SHEET.updBusy = false; SHEET.updLabel = "COULD NOT UPDATE · CLICK TO TRY AGAIN"; }
      else SHEET.updLabel = pm >= 1000 ? "INSTALLING…" : "DOWNLOADING " + Math.floor(pm / 10) + " %"; SHEET.dirty = true; }).catch(() => {}), 500);
    return; }
  fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "update_check" }) }).then(r => r.json()).then(j => {
    const r = j && j.result; SHEET.updVersion = r && r.available ? r.version : ""; SHEET.updLabel = r && r.available ? "UPDATE TO " + r.version : r ? "UP TO DATE" : "CANNOT CHECK NOW";
    try { localStorage.setItem("ls.updAt", String(Date.now())); } catch (e) {} }).catch(() => { SHEET.updLabel = "CANNOT CHECK NOW"; }).finally(() => { SHEET.updBusy = false; SHEET.dirty = true; }); }
function wizardOpen() { SHEET.wizard = true; SHEET.full = false; sheetList(); SHEET.sel = 0; if (!SHEET.open) sheetOpen(true); else SHEET.dirty = true;
  if (ON_STATION) fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "spotify_crossfade" }) }).then(r => r.json()).then(j => {
    const r = j && j.result; if (r && r.found && r.seconds > 0 && !+STV["system.player_crossfade_s"]) sSet(SETTINGS_WIZARD.find(x => x.id === "system.player_crossfade_s"), r.seconds); }).catch(() => {}); }
if (ON_STATION) fetch("/api/bootstrap").then(r => r.json()).then(b => { for (const id in STV) if (id in b.values) STV[id] = b.values[id]; sheetList(); SHEET.dirty = true;
    // first start: the setup wizard, a few seconds after the picture is up (not during the measured checks)
    if (!STV["system.setup_done"] && !new URLSearchParams(location.search).has("measure")) setTimeout(wizardOpen, 4000); }).catch(() => {});

// value as the sheet shows it: a number, or the index of the chosen option
function sGet(s) {
  if (s.get) return s.get();
  if (s.k) { if (s.k === "info") return INFO; if (s.k === "black") return BLACK ? 1 : 0; return +opts[0][s.k]; }   // the Lathe's settings live in opts[0] (the board shares it)
  const v = STV[s.id]; return s.kind === "num" ? +v : s.vals ? Math.max(0, s.vals.indexOf(v)) : v ? 1 : 0;
}
function sSet(s, v) {
  if (s.kind === "num") v = Math.round(Math.min(s.max, Math.max(s.min, v)) / s.step) * s.step; else if (s.kind !== "raw") v = Math.min(s.opts.length - 1, Math.max(0, v));
  if (s.kind === "num") v = +v.toFixed(2);
  if (s.set) { s.set(v); SHEET.dirty = true; return; }
  if (s.k) {
    if (s.k === "info") { INFO = v; FONTREV++; } else if (s.k === "black") setBlk(!!v); else { opts[0][s.k] = v; const inp = document.getElementById("o-0-" + s.k); if (inp) { inp.value = v; inp.nextSibling.textContent = v; } }
    if (ON_STATION) fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "set", id: s.id, value: toParam(s.k, v) }) }).catch(() => {});
  } else {
    STV[s.id] = s.kind === "num" ? v : s.vals ? s.vals[v] : !!v;
    if (s.id === "system.settings_style") sheetList();
    if (ON_STATION) fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "set", id: s.id, value: STV[s.id] }) }).catch(() => {});
  }
  SHEET.dirty = true;
}
const sStep = (s, d) => sSet(s, sGet(s) + d * (s.kind === "num" ? s.step : 1));
const sText = (s, v = sGet(s)) => s.kind === "num" ? s.fmt(v) : s.opts[v];

// ---- drawing helpers: inks from the cover (or the round-2 inks), units from the stage ----
const ink = (a = 1) => { const c = (opts[0].palette ? PAL.kl : INK.map(x => x / 255)).map(x => Math.round(x * 255)); return `rgba(${c},${a})`; };
const accent = () => { const c = (opts[0].palette ? PAL.k1 : AMBER.map(x => x / 255)).map(x => Math.round(x * 255)); return `rgb(${c})`; };
// a value in Rewind's 5 x 7 dot figures (ghost dots dim), every dot on whole device pixels; letters fall back to Doto
function dots(text, hCss, color) {
  const dpr = devicePixelRatio || 1, d = Math.max(1, Math.round(hCss * dpr / 8)), gap = d >= 3 ? 1 : 0, cell = d + gap;
  const chars = [...text]; if (!chars.every(ch => GLY[ch])) { const sp = document.createElement("span"); sp.className = "doto"; sp.textContent = text; sp.style.cssText = `font-size:${hCss * 1.05}px;color:${color}`; return sp; }
  const cols = chars.map(ch => GLY[ch].length / 7), w = cols.reduce((a, c) => a + c + 1, -1);
  const cv = document.createElement("canvas"); cv.width = w * cell; cv.height = 7 * cell; cv.style.cssText = `width:${cv.width / dpr}px;height:${cv.height / dpr}px;display:block`;
  const x = cv.getContext("2d"); let ox = 0;
  chars.forEach((ch, i) => { const g = GLY[ch], cw = cols[i]; for (let r = 0; r < 7; r++) for (let c = 0; c < cw; c++) { const on = g[r * cw + c] === "1"; if (!on && BLACK) continue; x.fillStyle = on ? color : ink(0.07); x.fillRect((ox + c) * cell, r * cell, d, d); } ox += cw + 1; });
  return cv;
}
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };

// ---- the sheet: one at a time, over the stage, P shows or hides it ----
// SHEET_FIXED: the reader shows one sheet (the Dial, kept 27 Nov), closed until P or a long press of the Surface Dial
const SHEET_ONE = typeof SHEET_FIXED === "number";
const SHEET = { variant: -1, open: !SHEET_ONE, sel: 0, adjust: false, dirty: true, root: null };
sheetList();
const CSS = `
#sheet { position: absolute; top: 0; bottom: 0; right: 0; z-index: 5; box-sizing: border-box; overflow: hidden; font-family: Michroma, sans-serif; text-transform: uppercase; user-select: none; }
#sheet .doto { font-family: Doto, monospace; font-weight: 800; letter-spacing: 0.04em; line-height: 1; }
#sheet .hd { letter-spacing: 0.32em; }
#sheet .row { display: flex; align-items: center; justify-content: space-between; cursor: pointer; }
#sheet .picks { display: flex; gap: calc(var(--u) * 1.6); flex-wrap: wrap; justify-content: flex-end; }
#sheet .picks span { cursor: pointer; }
#sheet .lead { flex: 1; margin: 0 calc(var(--u) * 0.8); border-bottom: 1px dotted currentColor; opacity: 0.35; align-self: flex-end; margin-bottom: calc(var(--u) * 0.45); }
`;
function mountSheet() {
  if (!SHEET.root) { document.head.append(el("style", null, CSS)); SHEET.root = el("div"); SHEET.root.id = "sheet"; }
  stage.append(SHEET.root); SHEET.dirty = true;
}
function sheetUnits() { const u = stage.clientHeight / 100; stage.style.setProperty("--u", u + "px"); return u; }

// 1 · Rule sheet: every setting on one ruled line; choices printed with the chosen one lit
function drawRule(root, u) {
  root.style.cssText += `;width:${Math.max(30 * u, stage.clientWidth * 0.3)}px;padding:${4 * u}px ${3.4 * u}px;background:${GROUND};border-left:1px solid ${ink(0.18)};color:${ink()};font-size:${1.25 * u}px`;
  let g = "";
  SETTINGS.forEach((s, i) => {
    if (s.g !== g) { g = s.g; const h = el("div", "hd", g); h.style.cssText = `color:${ink(0.45)};font-size:${1.05 * u}px;margin:${i ? 3.2 * u : 0}px 0 ${1.2 * u}px`; root.append(h); }
    const row = el("div", "row"), sel = i === SHEET.sel; row.style.cssText = `height:${4.6 * u}px;border-bottom:1px solid ${ink(0.12)};position:relative`;
    const lab = el("span", null, s.label); lab.style.cssText = `color:${ink(sel ? 1 : 0.62)};letter-spacing:0.06em`;
    if (sel) { const bar = el("i"); bar.style.cssText = `position:absolute;left:${-1.6 * u}px;top:${1.2 * u}px;bottom:${1.2 * u}px;width:${Math.max(2, Math.round(0.35 * u))}px;background:${accent()}`; row.append(bar); }
    row.append(lab);
    if (s.kind === "num") { const v = dots(sText(s), 2.2 * u, sel ? accent() : ink()); row.append(v); }
    else { const p = el("div", "picks"); s.opts.forEach((o, k) => { const w = el("span", "doto", o); w.style.cssText = `font-size:${1.7 * u}px;color:${k === sGet(s) ? (sel ? accent() : ink()) : ink(0.2)}`; w.onclick = e => { e.stopPropagation(); SHEET.sel = i; sSet(s, k); }; p.append(w); }); row.append(p); }
    row.onclick = () => { SHEET.sel = i; if (s.kind === "num") sStep(s, 1); SHEET.dirty = true; };
    root.append(row);
  });
  const f = el("div", null, "↑ ↓ choose   ← → change   P close"); f.style.cssText = `position:absolute;bottom:${2.2 * u}px;left:${3.4 * u}px;font-size:${0.9 * u}px;letter-spacing:0.2em;color:${ink(0.35)}`; root.append(f);
}

// 2 · Dial: one setting at a time, large; all fifteen as ticks on an arc, as on the bezel; made for the Surface Dial
function drawDial(root, u) {
  // wide enough for the arc (it reaches 18 % of the height into the sheet) plus a text column of 30 units
  const H = stage.clientHeight, W = Math.max(34 * u, stage.clientWidth * 0.34, 0.18 * H + 33 * u);
  root.style.cssText += `;width:${W}px;background:${GROUND};border-left:1px solid ${ink(0.18)};color:${ink()}`;
  const dpr = devicePixelRatio || 1, cv = el("canvas"); cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.cssText = `position:absolute;inset:0;width:${W}px;height:${H}px`;
  const x = cv.getContext("2d"), cx = -H * 0.32 * dpr, cy = H / 2 * dpr, R = H * 0.5 * dpr, n = SETTINGS.length, span = 1.6, d = Math.max(1, Math.round(0.28 * u * dpr));
  SETTINGS.forEach((s, i) => { const a = (i - (n - 1) / 2) / (n - 1) * span + (i >= 8 ? 0.04 : -0.04), sel = i === SHEET.sel, len = sel ? 3.2 : 1.6;
    for (let q = 0; q < len * u * dpr / (d + 1); q++) { const r = R - q * (d + 1); x.fillStyle = sel ? accent() : ink(RECG.has(s.g) ? 0.55 : 0.32); x.fillRect(Math.round(cx + Math.cos(a) * r), Math.round(cy + Math.sin(a) * r), d, d); } });
  root.append(cv);
  // the text starts a clear gap beyond the arc's furthest tick, at any screen shape (it overlapped on a tall screen)
  const tx = Math.max(W * 0.3, (cx + R) / dpr + 3 * u);
  const s = SETTINGS[SHEET.sel], box = el("div"); box.style.cssText = `position:absolute;left:${tx}px;right:${3 * u}px;top:${H * 0.36}px`;
  const g = el("div", "hd", s.g + "  ·  " + (SHEET.sel + 1) + " / " + n); g.style.cssText = `font-size:${1 * u}px;color:${ink(0.45)};margin-bottom:${1.6 * u}px`;
  const lab = el("div", null, s.label); lab.style.cssText = `font-size:${2.3 * u}px;letter-spacing:0.05em;margin-bottom:${2.4 * u}px;line-height:1.3`;
  box.append(g, lab);
  const mode = el("div", "hd", SHEET.adjust ? "turn to change  ·  press when done" : "turn to choose  ·  press to change"); mode.style.cssText = `font-size:${0.85 * u}px;color:${SHEET.adjust ? accent() : ink(0.4)};margin:-${1.2 * u}px 0 ${1.6 * u}px`; box.append(mode);
  if (s.kind === "num") box.append(dots(sText(s), 7 * u, SHEET.adjust ? accent() : ink()));
  else { const big = el("div", "doto", sText(s)), fs = Math.min(5.4 * u, (W - tx - 3 * u) / (sText(s).length * 0.7)); big.style.cssText = `white-space:nowrap;font-size:${fs}px;color:${SHEET.adjust ? accent() : ink()}`; box.append(big);
    const all = el("div", "picks"); all.style.cssText = `justify-content:flex-start;margin-top:${2 * u}px`; s.opts.forEach((o, k) => { const w = el("span", "doto", o); w.style.cssText = `font-size:${1.4 * u}px;color:${k === sGet(s) ? ink() : ink(0.25)}`; w.onclick = () => sSet(s, k); all.append(w); }); box.append(all); }
  if (s.note) { const nt = el("div", null, s.note); nt.style.cssText = `margin-top:${2 * u}px;font-size:${0.9 * u}px;letter-spacing:0.2em;color:${ink(0.4)}`; box.append(nt); }
  root.append(box);
  const f = el("div", null, "turn or ↑ ↓ choose   press or ← → change   P close"); f.style.cssText = `position:absolute;bottom:${2.2 * u}px;left:${tx}px;right:${2 * u}px;font-size:${0.85 * u}px;letter-spacing:0.18em;line-height:1.6;color:${ink(0.35)}`; root.append(f);
  cv.onclick = e => { SHEET.sel = (SHEET.sel + (e.offsetY < H / 2 ? -1 + n : 1)) % n; SHEET.dirty = true; };
}

// 3 · Liner notes: the back of a sleeve, Side A (the Lathe) and Side B (Station), dotted leaders to each value
function drawNotes(root, u) {
  root.style.cssText += `;width:${Math.max(40 * u, stage.clientWidth * 0.36)}px;padding:${5 * u}px ${4 * u}px;background:${GROUND};border-left:1px solid ${ink(0.18)};color:${ink()};font-size:${1.1 * u}px`;
  const t = el("div", "hd", "Listening Station"); t.style.cssText = `font-size:${1.6 * u}px;margin-bottom:${0.6 * u}px`;
  const st = el("div", "hd", "Settings  ·  this evening"); st.style.cssText = `font-size:${0.9 * u}px;color:${ink(0.45)};margin-bottom:${3.4 * u}px`;
  root.append(t, st);
  let g = "", no = 0;
  SETTINGS.forEach((s, i) => {
    if (s.g !== g) { g = s.g; no = 0; const h = el("div", "hd", (RECG.has(g) ? "Side A  ·  " : "Side B  ·  ") + g); h.style.cssText = `font-size:${1 * u}px;color:${accent()};margin:${i ? 3 * u : 0}px 0 ${1.4 * u}px`; root.append(h); }
    no++; const sel = i === SHEET.sel, row = el("div", "row"); row.style.cssText = `height:${3.4 * u}px;align-items:flex-end;padding-bottom:${0.5 * u}px`;
    const n = el("span", "doto", (RECG.has(g) ? "A" : "B") + no); n.style.cssText = `font-size:${1.2 * u}px;width:${3 * u}px;color:${ink(0.4)}`;
    const lab = el("span", null, s.label); lab.style.cssText = `letter-spacing:0.05em;color:${ink(sel ? 1 : 0.7)};${sel ? `border-bottom:1px solid ${accent()}` : ""}`;
    const v = el("span", "doto", (sel && s.kind === "num" ? "‹ " : "") + sText(s) + (sel && s.kind === "num" ? " ›" : "")); v.style.cssText = `font-size:${1.45 * u}px;color:${sel ? accent() : ink()}`;
    row.append(n, lab, el("span", "lead"), v);
    row.onclick = () => { SHEET.sel = i; if (s.kind === "pick") sStep(s, 1); SHEET.dirty = true; };
    root.append(row);
  });
  const f = el("div", null, "↑ ↓ choose   ← → change   P close"); f.style.cssText = `position:absolute;bottom:${2.2 * u}px;left:${4 * u}px;font-size:${0.85 * u}px;letter-spacing:0.2em;color:${ink(0.35)}`; root.append(f);
}

const SHEETS = [drawRule, drawDial, drawNotes];
function sheetFrame() {
  requestAnimationFrame(sheetFrame);
  if (!PAL || cur < 0) return;
  const vi = SHEET_ONE ? SHEET_FIXED : cur;
  if (SHEET.variant !== vi) { SHEET.variant = vi; mountSheet(); SHEET.vis = null; SHEET.target = null; SHEET.shownOpen = false; }
  if (vi === 1) return dialFrame();   // the Dial is drawn pixel-exact on a canvas (below); the other two sheets are the round-1 HTML drafts
  const key = [vi, SHEET.sel, SHEET.open, SHEET.adjust, stage.clientWidth, stage.clientHeight, COVER.map, BLACK, INFO, JSON.stringify(opts[cur]), JSON.stringify(STV), SETTINGS.length, (SETTINGS[SHEET.sel] || {}).id, SHEET.updLabel || "", SHEET.lan || ""].join("|");
  if (!SHEET.dirty && SHEET.key === key) return; SHEET.dirty = false; SHEET.key = key;
  const r = SHEET.root; r.innerHTML = ""; r.style.cssText = ""; r.style.display = SHEET.open ? "block" : "none"; if (!SHEET.open) return;
  SHEETS[vi](r, sheetUnits());
}
addEventListener("keydown", e => {
  if (/TEXTAREA|INPUT/.test(e.target.tagName) && e.target.type !== "range") return;
  const k = e.key, s = SETTINGS[SHEET.sel];
  if (k.toLowerCase() === "p" || (k === "Escape" && SHEET.open)) { sheetOpen(!SHEET.open); return; }
  if (!SHEET.open) return;
  if (k === "ArrowDown") SHEET.sel = Math.min(SETTINGS.length - 1, SHEET.sel + 1); else if (k === "ArrowUp") SHEET.sel = Math.max(0, SHEET.sel - 1);
  else if (k === "ArrowRight") sStep(s, 1); else if (k === "ArrowLeft") sStep(s, -1); else if (k === "Enter") sStep(s, 1); else return;
  e.preventDefault(); SHEET.dirty = true;
});


// ---- the Dial, pixel-exact (owner, 27 Nov: "why we deviated from the 1 pixel per pixel philosophy") ----
// Drawn on one canvas at device pixels with the label's own type: Michroma rasterised at the cap height and thresholded
// (michPat: every pixel ink or ground), figures in Rewind's dots as solid (m - 1) x (m - 1) blocks on an m pitch with
// ghosts on the grey ground (as Grid.figs). No browser text, no smoothing.
const pxW = (str, cap, tr) => michPat(str, cap, tr).w;
function pxText(x, str, cap, X, Y, color, tr) { const P = michPat(str, cap, tr); x.fillStyle = color; putPat(x, P, X, Y - P.top, 1); return P.w; }
const WRAPS = new Map();   // wrapping measures every partial line by rasterising it, so results are kept (a redraw went from about 26 ms to a few)
function pxWrap(str, cap, tr, maxW) { const key = str + "|" + cap + "|" + tr + "|" + maxW; if (WRAPS.has(key)) return WRAPS.get(key); if (WRAPS.size > 500) WRAPS.clear(); const out = []; let line = ""; for (const w of String(str).split(" ")) { const t = line ? line + " " + w : w; if (line && pxW(t, cap, tr) > maxW) { out.push(line); line = w; } else line = t; } if (line) out.push(line); WRAPS.set(key, out); return out; }
function pxFigs(x, txt, m, X, Y, color) { const P = figPat(txt), s = Math.max(1, m - 1);
  for (let j = 0; j < P.h; j++) for (let i = 0; i < P.w; i++) { const v = P.a[j * P.w + i]; if (!v || (v === 1 && BLACK)) continue; x.fillStyle = v === 2 ? color : ink(0.075); x.fillRect(X + i * m, Y + j * m, s, s); } return P.w * m; }
const isFig = t => [...t].every(ch => GLY[ch]);
// draws the whole sheet into a device-pixel 2D context of W x H; k scales the type if it would not fit; returns whether it fits
// Round 2 (owner, 27 Nov: "the type hierarchy is overdone; Michroma is for titles, not long copy; a clear title and one
// sentence"): Michroma only for the setting's title, small; Doto for everything else, either solid at one pixel per pixel
// (SHEET.type "solid") or as single-pixel dots on a 2 px pitch (SHEET.type "dots": one Doto dot is one screen pixel).
const DOTOS = new Map();
function dotoPat(txt, cap) {   // Doto rasterised at a cap height and thresholded, as michPat does for Michroma
  txt = String(txt || "").toUpperCase(); const key = txt + "|" + cap; if (DOTOS.has(key)) return DOTOS.get(key);
  const S = Math.round(cap / 0.72), c = document.createElement("canvas"), x = c.getContext("2d", { willReadFrequently: true }); x.font = "800 " + S + "px Doto, monospace";
  const W = Math.ceil(x.measureText(txt).width) + 4, Hh = cap + 6; c.width = Math.max(4, W); c.height = Hh; x.font = "800 " + S + "px Doto, monospace"; x.textBaseline = "alphabetic"; x.fillStyle = "#fff"; x.fillText(txt, 2, cap + 2);
  const d = x.getImageData(0, 0, c.width, Hh).data, a = new Uint8Array(c.width * Hh); for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3] > 120 ? 2 : 0;
  const P = { w: c.width, h: Hh, a, top: 2 }; if (DOTOS.size > 400) DOTOS.clear(); DOTOS.set(key, P); return P; }
// Doto text in the chosen treatment; size is the cap height in pixels (dots: the dot pitch follows from it)
function dotoDraw(x, str, size, X, Y, color) {
  if (SHEET.type === "dots") { const P = letPat(String(str).toUpperCase()), p = Math.max(2, Math.round(size / 7)); x.fillStyle = color;
    for (let j = 0; j < P.h; j++) for (let i = 0; i < P.w; i++) if (P.a[j * P.w + i] === 2) x.fillRect(X + i * p, Y + j * p, 1, 1); return P.w * p; }
  const P = dotoPat(str, size); x.fillStyle = color; putPat(x, P, X, Y - P.top, 1); return P.w; }
// the height a Doto line takes: its cap height, or in dots the font's full dot grid (taller than the capitals)
const dotoH = size => SHEET.type === "dots" ? letPat("H").h * Math.max(2, Math.round(size / 7)) : size;   // dots: the whole pattern box
const dotoW = (str, size) => SHEET.type === "dots" ? letPat(String(str).toUpperCase()).w * Math.max(2, Math.round(size / 7)) : dotoPat(str, size).w;
// the hint under a setting, in the Dial's own words (a click, not a press), wrapped to the column (28 Nov: it ran off the screen)
const sheetHint = s => SHEET.adjust ? "TURN TO CHANGE · CLICK WHEN DONE" : s.act || s.id === "more" ? "TURN TO MOVE · CLICK TO GO" : "TURN TO MOVE · CLICK TO CHANGE";
function dotoWrap(str, size, maxW) { const out = []; let line = ""; for (const w of String(str).split(" ")) { const t = line ? line + " " + w : w; if (line && dotoW(t, size) > maxW) { out.push(line); line = w; } else line = t; } if (line) out.push(line); return out; }
function drawDialPx(x, W, H, k = 1) {
  const u = H / 100, n = SETTINGS.length, s = SETTINGS[SHEET.sel], c = q => Math.max(6, Math.round(q * u * k)), g = q => Math.round(q * u * k);
  x.fillStyle = GROUND; x.fillRect(0, 0, W, H); x.fillStyle = ink(0.18); x.fillRect(0, 0, 1, H);
  const cx = -H * 0.32, cy = H / 2, R = H * 0.5, d = Math.max(1, Math.round(0.2 * u));
  SETTINGS.forEach((t, i) => { const a = (i - (n - 1) / 2) / (n - 1) * 1.6 + (!RECG.has(t.g) ? 0.04 : -0.04), sel = i === SHEET.sel, len = (sel ? 2.4 : 1.2) * u;
    x.fillStyle = sel ? accent() : ink(RECG.has(t.g) ? 0.5 : 0.3); for (let q = 0; q < len / (d + 1); q++) { const r = R - q * (d + 1); x.fillRect(Math.round(cx + Math.cos(a) * r), Math.round(cy + Math.sin(a) * r), d, d); } });
  const tx = Math.round(Math.max(W * 0.3, cx + R + 3 * u)), colW = W - tx - Math.round(3 * u);
  let y = Math.round(H * 0.36);
  dotoDraw(x, s.g + "  " + (SHEET.sel + 1) + "/" + n, c(0.75), tx, y, ink(0.45)); y += dotoH(c(0.75)) + g(1.4);
  const lc = c(0.95), ltr = Math.max(1, Math.round(lc * 0.1)); for (const l of pxWrap(s.label, lc, ltr, colW)) { pxText(x, l, lc, tx, y, ink(), ltr); y += lc + g(0.8); }
  y += g(0.8);
  const vcol = SHEET.adjust ? accent() : ink(), txt = sText(s), vs = c(1.3);
  if (s.kind === "num" && isFig(txt)) { let m = Math.max(2, Math.round(vs / 7)); pxFigs(x, txt, m, tx, y, vcol); y += 7 * m; }
  else { let v = vs; while (v > 8 && dotoW(txt, v) > colW) v--; dotoDraw(x, txt, v, tx, y, vcol); y += dotoH(v); }
  if (s.kind === "pick") { y += g(1.2); const oc = c(0.75), gap = g(1.4); let ox = tx;
    s.opts.forEach((o, i) => { const w = dotoW(o, oc); if (ox > tx && ox + w > tx + colW) { ox = tx; y += dotoH(oc) + g(1); } dotoDraw(x, o, oc, ox, y, i === sGet(s) ? ink() : ink(0.45)); ox += w + gap; }); y += dotoH(oc); }
  y += g(2); const dc = c(0.85); for (const l of dotoWrap(s.desc || "", dc, colW)) { dotoDraw(x, l, dc, tx, y, ink(0.85)); y += dotoH(dc) + g(0.9); }
  y += g(1.4); const mc = c(0.7); for (const l of dotoWrap(sheetHint(s), mc, colW)) { dotoDraw(x, l, mc, tx, y, SHEET.adjust ? accent() : ink(0.55)); y += dotoH(mc) + g(0.6); }
  return y <= H - g(4);
}

// ---- transitions (motion round 1): the sheet opening and closing and each change, in whole pixels ----
// "none" (as built), "dissolve" (pixels switch in a fixed 8 x 8 order), "drawer" (slides in from the edge; changes are
// instant), "cut" (a one-pixel line like the lathe's tool travels across, the new picture behind it)
const MOTION_MS = { dissolve: { open: 320, change: 180 }, drawer: { open: 280, change: 0 }, cut: { open: 260, change: 200 }, rotate: { open: 420, change: 240 } };
const B8M = (() => { const p = [], q = []; for (let t = 0; t <= 64; t++) { const a = document.createElement("canvas"), b = document.createElement("canvas"); a.width = b.width = a.height = b.height = 8;
  const xa = a.getContext("2d"), xb = b.getContext("2d"); xa.fillStyle = xb.fillStyle = "#fff"; for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) (B8[y * 8 + x] < t ? xa : xb).fillRect(x, y, 1, 1); p.push(a); q.push(b); } return { on: p, off: q }; })();
const easeOut = t => 1 - Math.pow(1 - t, 3);
function sheetCompose(vis, tr) {
  const x = vis.getContext("2d"), W = vis.width, H = vis.height, t = Math.min(1, (performance.now() - tr.t0) / tr.ms), prev = tr.prev, next = tr.next;
  x.globalCompositeOperation = "source-over"; x.clearRect(0, 0, W, H);
  // two scratch canvases, kept between frames (making new ones every frame cost up to 27 ms a frame)
  const scratch = i => { const m = (SHEET.scr = SHEET.scr || [])[i] || (SHEET.scr[i] = document.createElement("canvas")); if (m.width !== W || m.height !== H) { m.width = W; m.height = H; } return m; };
  const masked = (src, pat, i) => { const m = scratch(i), mx = m.getContext("2d"); mx.globalCompositeOperation = "source-over"; mx.clearRect(0, 0, W, H); mx.drawImage(src, 0, 0); mx.globalCompositeOperation = "destination-in"; mx.fillStyle = mx.createPattern(pat, "repeat"); mx.fillRect(0, 0, W, H); return m; };
  if (tr.kind === "dissolve") { const k = Math.round(t * 64); if (prev) x.drawImage(masked(prev, B8M.off[k], 0), 0, 0); if (next) x.drawImage(masked(next, B8M.on[k], 1), 0, 0); }
  else if (tr.kind === "drawer") { const e = easeOut(t); if (tr.what === "close") { if (prev) x.drawImage(prev, Math.round(e * W), 0); } else if (next) x.drawImage(next, tr.what === "open" ? Math.round((1 - e) * W) : 0, 0); }
  else if (tr.kind === "cut") { const cx = Math.round(easeOut(t) * W);
    if (prev) { x.save(); x.beginPath(); x.rect(cx, 0, W - cx, H); x.clip(); x.drawImage(prev, 0, 0); x.restore(); }
    if (next) { x.save(); x.beginPath(); x.rect(0, 0, cx, H); x.clip(); x.drawImage(next, 0, 0); x.restore(); }
    if (t < 1) { x.fillStyle = accent(); x.fillRect(Math.min(W - 1, cx), 0, 1, H); } }
  else if (tr.kind === "rotate") {
    // Rotate in (owner, 27 Nov: "rotates them in, playing into the idea of the circle theme"): the sheet swings about the
    // disc's centre, drawn without smoothing (each pixel taken whole). Opening swings in from below, closing swings out
    // upward; a change turns the old picture out and the new one in by a small step, like a detent.
    const dpr = devicePixelRatio || 1, px = Math.round((stage.clientWidth / 2) * dpr - (stage.clientWidth * dpr - W)), py = H / 2, e = easeOut(t);
    const draw = (img, ang) => { x.save(); x.imageSmoothingEnabled = false; x.translate(px, py); x.rotate(ang); x.translate(-px, -py); x.drawImage(img, 0, 0); x.restore(); };
    const A = tr.what === "change" ? 0.14 : 0.55;
    if (tr.what === "close") { if (prev) draw(prev, -A * e); } else { if (prev && tr.what === "change") draw(prev, -A * e); if (next) draw(next, A * (1 - e)); } }
  else if (next) x.drawImage(next, 0, 0);
  return t >= 1;
}
// the pixel Dial's frame: render the target picture when anything shown changes, then compose any transition
function dialFrame() {
  const r = SHEET.root, dpr = devicePixelRatio || 1, Hc = stage.clientHeight, u = Hc / 100;
  const Wc = Math.round(Math.max(34 * u, stage.clientWidth * 0.34, 0.18 * Hc + 33 * u) * dpr) / dpr, W = Math.round(Wc * dpr), H = Math.round(Hc * dpr);
  if (!SHEET.vis) { SHEET.vis = document.createElement("canvas"); SHEET.vis.onclick = e => { SHEET.sel = (SHEET.sel + (e.offsetY < SHEET.vis.clientHeight / 2 ? SETTINGS.length - 1 : 1)) % SETTINGS.length; SHEET.dirty = true; }; }
  const vis = SHEET.vis; if (vis.parentNode !== r) { r.innerHTML = ""; r.append(vis); }
  if (vis.width !== W || vis.height !== H) { vis.width = W; vis.height = H; SHEET.target = null; SHEET.key = ""; }
  r.style.cssText = `width:${Wc}px;background:transparent`; vis.style.cssText = `display:block;width:${Wc}px;height:${Hc}px;cursor:auto`;
  const key = [SHEET.type || "", SHEET.sel, SHEET.open, SHEET.adjust, W, H, COVER.map, BLACK, GROUND, INFO, JSON.stringify(opts[0]), JSON.stringify(STV), SHEET.inkKey || "", SETTINGS.length, (SETTINGS[SHEET.sel] || {}).id, SHEET.updLabel || "", SHEET.lan || ""].join("|");
  if (SHEET.dirty || SHEET.key !== key) { SHEET.dirty = false; const was = SHEET.target, wasOpen = SHEET.shownOpen; SHEET.key = key;
    let next = null; if (SHEET.open) { next = document.createElement("canvas"); next.width = W; next.height = H; const nx = next.getContext("2d"); if (SHEET.motion === "rotate") drumDraw(nx, W, H, SHEET.sel); else if (!drawDialPx(nx, W, H)) { for (let k = 0.95; k > 0.5; k -= 0.05) if (drawDialPx(nx, W, H, k)) break; } }
    SHEET.target = next; SHEET.shownOpen = SHEET.open;
    const kind = SHEET.motion || "none", what = !wasOpen && SHEET.open ? "open" : wasOpen && !SHEET.open ? "close" : "change", ms = kind === "none" || (kind === "rotate" && what !== "change") ? 0 : MOTION_MS[kind][what === "change" ? "change" : "open"] / Math.max(0.05, speed);   // Rotate in: opening and closing are instant (owner, 27 Nov); the drum turns between settings
    SHEET.tr = ms > 0 && (was || next) ? { kind, what, ms, t0: performance.now(), prev: was, next } : null;
    if (!SHEET.tr) { const x = vis.getContext("2d"); x.clearRect(0, 0, W, H); if (next) x.drawImage(next, 0, 0); } }
  // Rotate in: changes turn the drum (drawn every frame while it turns); opening and closing still swing the sheet in
  if (SHEET.motion === "rotate" && SHEET.open && !(SHEET.tr && SHEET.tr.what !== "change")) { SHEET.tr = null; drumFrame(vis); r.style.display = "block"; discShift(Wc, dpr); return; }
  if (SHEET.tr && sheetCompose(vis, SHEET.tr)) SHEET.tr = null;
  r.style.display = SHEET.open || SHEET.tr ? "block" : "none";
  discShift(Wc, dpr);
}
function discShift(Wc, dpr) {
  // the disc moves left while the settings are open, so it stays fully visible as it changes (owner, 27 Nov): by half the
  // sheet's width, centring it in the space beside the Dial; eased over 300 ms in whole device pixels
  const want = SHEET.open ? Math.round(Wc / 2 * dpr) : 0;
  SHEET.shift = SHEET.shift ?? 0; if (SHEET.shiftTo !== want) { SHEET.shiftFrom = SHEET.shift; SHEET.shiftTo = want; SHEET.shiftT0 = performance.now(); }
  const st = Math.min(1, (performance.now() - (SHEET.shiftT0 || 0)) / (300 / Math.max(0.05, speed)));
  SHEET.shift = Math.round(SHEET.shiftFrom + (SHEET.shiftTo - SHEET.shiftFrom) * easeOut(st));
  if (canvas) canvas.style.transform = SHEET.shift ? `translateX(${-SHEET.shift / dpr}px)` : "";
}

// ---- the drum (owner, 27 Nov: "a genuine rotation"): the settings sit on a drum turning about the disc's centre ----
// Earlier settings above, later below (owner's choice). Only the current setting shows at rest; while turning, the
// outgoing one rotates away and the incoming one rotates in, each fading by the Dissolve's pixel order. Down turns the drum up (the next setting rises from below); Up turns it down. Arrows
// above and below the current setting show there is a setting that way; each disappears at its end of the list. Each
// block is drawn once, then rotated about the disc's centre every frame without smoothing (every pixel taken whole).
const DRUM = { pos: null, from: 0, t0: 0, blocks: new Map(), key: "" };
const DRUM_STEP = 0.2, DRUM_MS = 300;
function drumBlock(i, full, W, H) {   // one setting's block, cached until anything it shows changes
  // keyed on what the block shows (29 Nov: a line that changes by itself, as "Click to check" to "Update to 0.4.4", kept its
  // old drawing; and the wizard's and the settings' first entries shared a key)
  const se = SETTINGS[i] || {}, shows = (se.id || "") + ":" + (se.label || "") + ":" + (se.opts ? sText(se) : "") + ":" + (se.desc || "");
  const key = [i, shows, full, W, H, SHEET.type, SHEET.adjust && i === SHEET.sel, GROUND, BLACK, COVER.map, JSON.stringify(opts[0]), JSON.stringify(STV)].join("|");
  if (DRUM.blocks.has(key)) return DRUM.blocks.get(key);
  const u = H / 100, s = SETTINGS[i], c = q => Math.max(6, Math.round(q * u)), g = q => Math.round(q * u), tx = Math.round(Math.max(W * 0.3, -H * 0.32 + H * 0.5 + 3 * u)), colW = W - tx - g(3);
  const cv = document.createElement("canvas"); cv.width = colW; cv.height = Math.round(H * 0.4); const x = cv.getContext("2d");
  const lc = c(0.95); let y = Math.ceil(lc * 0.75) + 2;   // below the title's headroom (its tops were cut off, owner 27 Nov)
  const ltr = Math.max(1, Math.round(lc * 0.1)); for (const l of pxWrap(s.label, lc, ltr, colW)) { pxText(x, l, lc, 0, y, ink(), ltr); y += lc + g(0.7); }
  y += g(0.5); const vcol = SHEET.adjust && i === SHEET.sel ? accent() : ink(), txt = sText(s, sGet(s)), vs = c(1.1);
  if (s.kind === "num" && isFig(txt)) { const m = Math.max(2, Math.round(vs / 7)); pxFigs(x, txt, m, 0, y, vcol); y += 7 * m; } else { let v = vs; while (v > 8 && dotoW(txt, v) > colW) v--; dotoDraw(x, txt, v, 0, y, vcol); y += dotoH(v); }
  if (full) {
    if (s.kind === "pick") { y += g(1); const oc = c(0.75), gap = g(1.4); let ox = 0; s.opts.forEach((o, k) => { const w = dotoW(o, oc); if (ox > 0 && ox + w > colW) { ox = 0; y += dotoH(oc) + g(0.8); } dotoDraw(x, o, oc, ox, y, k === sGet(s) ? ink() : ink(0.45)); ox += w + gap; }); y += dotoH(oc); }
    y += g(1.6); const dc = c(0.85); for (const l of dotoWrap(s.desc || "", dc, colW)) { dotoDraw(x, l, dc, 0, y, ink(0.85)); y += dotoH(dc) + g(0.8); }
    y += g(1.2); const mc = c(0.7); for (const l of dotoWrap(sheetHint(s), mc, colW)) { dotoDraw(x, l, mc, 0, y, SHEET.adjust ? accent() : ink(0.55)); y += dotoH(mc) + g(0.6); }
  }
  const b = { cv, h: Math.min(cv.height, y), tx }; if (DRUM.blocks.size > 120) DRUM.blocks.clear(); DRUM.blocks.set(key, b); return b;
}
function drumArrow(x, X, Y, up, size, color) {   // a small triangle of single-pixel dots on a 2 px pitch
  x.fillStyle = color; const rows = Math.max(3, Math.round(size / 2)); for (let r = 0; r < rows; r++) for (let q = -r; q <= r; q++) x.fillRect(X + q * 2, Y + (up ? r : rows - 1 - r) * 2, 1, 1); return rows * 2; }
function drumDraw(x, W, H, pos) {
  const u = H / 100, n = SETTINGS.length, cx = -H * 0.32, cy = H / 2, R = H * 0.5, d = Math.max(1, Math.round(0.2 * u));
  x.fillStyle = GROUND; x.fillRect(0, 0, W, H); x.fillStyle = ink(0.18); x.fillRect(0, 0, 1, H);
  // the bezel ticks turn with the drum: setting i sits at its offset from the current position
  SETTINGS.forEach((t, i) => { const a = (i - pos) * DRUM_STEP * 0.5, near = Math.abs(i - pos) < 0.5, len = (near ? 2.4 : 1.2) * u; if (Math.abs(a) > 0.9) return;
    x.fillStyle = near ? accent() : ink(RECG.has(t.g) ? 0.5 : 0.3); for (let q = 0; q < len / (d + 1); q++) { const r = R - q * (d + 1); x.fillRect(Math.round(cx + Math.cos(a) * r), Math.round(cy + Math.sin(a) * r), d, d); } });
  const cur = SHEET.sel;
  for (let i = Math.max(0, Math.floor(pos) - 1); i <= Math.min(n - 1, Math.ceil(pos) + 1); i++) {
    // the angle between neighbours: enough that the current block and a neighbour never overlap, at the text's distance from the disc's centre
    const bc0 = drumBlock(cur, true, W, H), small = drumBlock(Math.min(n - 1, cur + 1), false, W, H), step = (bc0.h / 2 + small.h / 2 + 3 * u) / (bc0.tx - cx);
    // owner, 27 Nov: neighbours are not shown at rest; while the drum turns, the outgoing setting rotates away and the
    // incoming one rotates in, each fading by the kept Dissolve's pixel order (density = 1 - distance), so at rest only
    // the current setting is on the sheet
    const off = i - pos, dens = 1 - Math.abs(off); if (dens <= 0) continue;
    const b = drumBlock(i, true, W, H), ang = off * step, k = Math.round(dens * 64);
    let src = b.cv; if (k < 64) { const m = (DRUM.scr = DRUM.scr || document.createElement("canvas")); m.width = b.cv.width; m.height = b.h; const mx = m.getContext("2d"); mx.drawImage(b.cv, 0, 0); mx.globalCompositeOperation = "destination-in"; mx.fillStyle = mx.createPattern(B8M.on[k], "repeat"); mx.fillRect(0, 0, m.width, m.height); src = m; }
    x.save(); x.imageSmoothingEnabled = false; x.translate(cx, cy); x.rotate(ang); x.translate(-cx, -cy);
    x.drawImage(src, 0, 0, b.cv.width, b.h, b.tx, Math.round(cy - b.h / 2), b.cv.width, b.h);
    x.restore(); }
  // arrows above and below the current setting, only where there is a setting that way
  const bc = drumBlock(cur, true, W, H), ax = bc.tx + Math.round(2 * u), gap = Math.round(1.6 * u), as = Math.max(6, Math.round(0.9 * u));
  if (cur > 0) drumArrow(x, ax, Math.round(cy - bc.h / 2 - gap - as), true, as, ink(0.7));
  if (cur < n - 1) drumArrow(x, ax, Math.round(cy + bc.h / 2 + gap), false, as, ink(0.7));
}
// per frame while the drum turns (and once on any change): ease the drum's position toward the chosen setting
function drumFrame(vis) {
  const W = vis.width, H = vis.height, x = vis.getContext("2d");
  if (DRUM.pos === null) DRUM.pos = SHEET.sel;
  if (DRUM.target !== SHEET.sel) { DRUM.from = DRUM.pos; DRUM.target = SHEET.sel; DRUM.t0 = performance.now(); }
  const t = Math.min(1, (performance.now() - DRUM.t0) / (DRUM_MS / Math.max(0.05, speed))); DRUM.pos = DRUM.from + (DRUM.target - DRUM.from) * easeOut(t);
  drumDraw(x, W, H, DRUM.pos); return t < 1;
}

// open or close; served by Station, the reader holds the Surface Dial while open (its click adjusts instead of playing)
function sheetOpen(on) { SHEET.open = on; SHEET.adjust = false; SHEET.dirty = true;
  if (on) { let at = 0; try { at = +localStorage.getItem("ls.updAt") || 0; } catch (e) {} if (Date.now() - at > 864e5) updateStep(false); }
  if (!on) { if (SHEET.wizard) { SHEET.wizard = false; STV["system.setup_done"] = true; if (ON_STATION) fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "set", id: "system.setup_done", value: true }) }).catch(() => {}); } SHEET.full = false; sheetList(); }
  if (ON_STATION) fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "dial_capture", on }) }).catch(() => {}); }
// The Surface Dial, as Station's gestures (dial.rs, docs/dial-plan.md): a long press opens or closes; turning walks the
// settings, or changes the value while adjusting; a click starts and ends adjusting. One step per
// system.dial_sheet_step_deg (20 degrees; 15 overshot, owner 27 Nov). Press and
// turn: jumps to the next or previous group while choosing, or steps ten at a time while adjusting. Each step ticks the
// Dial under the hand; a firm tick where it stops (the first or last setting, the end of a value's range).
{ let acc = 0;
  const tick = kind => { if (ON_STATION) fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "dial_tick", kind }) }).catch(() => {}); };
  const group = d => { let i = SHEET.sel; const g = SETTINGS[i].g;
    if (d > 0) { while (i < SETTINGS.length - 1 && SETTINGS[i].g === g) i++; }
    else { while (i > 0 && SETTINGS[i - 1].g === g) i--; if (i === SHEET.sel && i > 0) { const h = SETTINGS[i - 1].g; i--; while (i > 0 && SETTINGS[i - 1].g === h) i--; } }
    return i; };
  addEventListener("station-dial", e => { const m = e.detail;
    if (m.event === "open_settings") { SHEET.wizard = false; SHEET.full = true; sheetList(); SHEET.sel = 0; if (!SHEET.open) sheetOpen(true); SHEET.dirty = true; return; }
    if (m.event === "setup") { wizardOpen(); return; }
    if (m.event === "long") { sheetOpen(!SHEET.open); acc = 0; return; }
    if (!SHEET.open) return;
    if (m.event === "click") { if (SETTINGS[SHEET.sel].id === "more" || SETTINGS[SHEET.sel].act) { SETTINGS[SHEET.sel].set(); tick("tick"); return; } SHEET.adjust = !SHEET.adjust; SHEET.dirty = true; tick("tick"); return; }
    if (m.event !== "turn" && m.event !== "press_turn") return;
    const per = Math.max(1, +(STV["system.dial_sheet_step_deg"] ?? 20)); acc += m.degrees; const n = acc > 0 ? Math.floor(acc / per) : Math.ceil(acc / per); if (!n) return; acc -= n * per;
    const coarse = m.event === "press_turn", before = SHEET.adjust ? sGet(SETTINGS[SHEET.sel]) : SHEET.sel;
    if (SHEET.adjust) sStep(SETTINGS[SHEET.sel], coarse ? n * 10 : n);
    else if (coarse) { for (let k = 0; k < Math.abs(n); k++) SHEET.sel = group(Math.sign(n)); }
    else SHEET.sel = Math.min(SETTINGS.length - 1, Math.max(0, SHEET.sel + n));
    const after = SHEET.adjust ? sGet(SETTINGS[SHEET.sel]) : SHEET.sel;
    tick(after === before ? "firm" : "tick"); SHEET.dirty = true; }); }
// start drawing (the board starts it after building its variants)
if (SHEET_ONE) setTimeout(sheetFrame, 0);
