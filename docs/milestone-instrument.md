# Milestone: the Instrument on the TV (beta)

Chosen by the owner on 20 November 2026, replacing open-ended pixel exploration (parked; see docs/roadmap.md and docs/atlas).

## End point

A tested beta installer in which Station shows **the Instrument** full screen on the 50" TV, driven by the engine, and the owner has lived with it for a few evenings. Done when every check below passes and the owner says so from the armchair.

The face, as kept in round 10 (docs/dots-10/i1.js, variant 1 "Instrument"):
- outer band: music-box score (24 tracks, punched while a note holds, head turns every 12 s);
- middle band: timbre groove, one turn per minute, dyed by spectral centroid, width by loudness, red needle at now;
- centre: printed label (Michroma title and artist arcs, solid Rewind time, remaining, tempo, key, chord);
- watch bezel (60 ticks, 0/15/30/45);
- cover-colour option; evening view = Evening rings (docs/dots-10/i2.js, variant 1).
Round-9 notes apply: album-art colours as an option, better typography.

## Decisions (owner, 20 November 2026)

- Renderer: decided after the audit (step 1 reports what Station can do today and recommends WebView2 + WebGL or a native renderer).
- Order: vertical slice first: the Instrument visible on the TV inside Station early, then the platform work underneath it.
- Done: checks only. The beta is done when every measured check passes; no living-with-it period.

## Steps (in order; each ends with evidence)

1. **Audit and renderer choice.** PLAN.md §1a, Station's current faces and frontend, what the engine provides; recommend the renderer with reasons. Evidence: gap list and recommendation, owner decides.
2. **Vertical slice.** The Instrument running inside Station full screen on the TV, using the board's own code (analysis may still run on the page). Evidence: capture on the TV, side by side with the board at the same size.
3. **Engine signals.** Move the analysis into the engine as shared signals (bands fast/slow, level, chroma, chord, key, tempo, centroid, stereo correlation, metadata, cover palette), PLAN §1a item 4; the face switches to them. Evidence: tests, a replayed capture identical to live.
4. **Reader contract** (PLAN §1a item 6): signals in, state across tracks, the evening stored on disk by the engine. Evidence: contract doc; the Instrument using it.
5. **Behaviour.** Start, playing, pause, seek, track change, silence, no media; evening view (Evening rings). Evidence: a capture per state.
6. **Measured checks at 4K on the TV machine.** At least 60 fps (target 120), every dot on whole device pixels, true black, no flicker (burst flicker map), all states pass. Evidence: the numbers.
7. **Beta installer.** Build, install, run the checks on the installed build. Done when all pass.

## Not in this milestone

New visual exploration; other faces; finishes beyond what the Instrument already has.

## Step 1 result: audit (20 November 2026)

**Station today.** The shipped beta (0.2.4) uses Godot as the visible player; Station's own WebView2 window is only the settings sheet. Faces are hard-coded (`debug`, `cover`, `cover3d` in `src-tauri/src/core.rs`); the frontend (`src/`, Vite) renders with WebGPU, falling back to WebGL2, and receives engine frames over the `ls` event or `/ws`.

**PLAN.md §1a status.** Sources partial; controls partial (no Surface Dial); robustness partial; **shared signals missing** (the engine has RMS/peak, scope and media only); metadata partial (no history); **readers missing** (no manifest or contract); screen modes missing; light done; quality gates partial; tuning done for the old faces.

**Gaps for the Instrument.**
1. Everything the face uses beyond level and media is computed in the page: 64-band FFT, chroma, centroid, key, chord, tempo, correlation, cover palette (step 3).
2. The evening is in browser storage (step 4: move to the engine, on disk).
3. Fonts come from Google Fonts; they must be bundled locally (Doto and Michroma are already in the repo and the installer).
4. `/dots/` serves from the working folder, which breaks in an installed build; the face must ship inside the app.
5. Only one renderer may run at a time (0.2.3 showed Godot and a hidden face fighting over the GPU).
6. Pixel alignment needs `devicePixelContentBoxSize`, not rounding, at Windows scaling.
7. WebView2 cannot report GPU time, and frame pacing is set by the compositor.

**Renderer options.**
- **WebView2 + WebGL2 (recommended):** the board's own code, fed by `/pcm` and `/art` as it is now; Station's window shown full screen in an `instrument` mode instead of Godot. About a day to the vertical slice, no engine change. Native only if the 4K measurement fails.
- **Native (Godot or Rust/wgpu):** rewrite the shaders and the type rasteriser and move every signal into the engine first. Weeks. Gains direct timing control; Godot already reached 100 to 148 fps at 4K in the bake-off.

**Decision (owner, 20 November 2026): WebView2 + WebGL2.** Native only if the 4K measurement in step 6 fails.

## Steering review (26 November 2026)

The owner reviewed all five directions (debug face, Plate, Cantilever, Caged deck, Instrument) and chose **A: ship the Instrument and hold the line**. No new direction until this milestone's beta passes its checks; one keep/drop gate from the armchair, and a drop means finishing the Cantilever, not a new round.

## Step 2 progress: vertical slice (26 November 2026)

- `system.player` (instrument / turntable / faces, default instrument) picks what Station shows. With `instrument`, Godot does not start; Station's own window opens `/dots/instrument.html?face`, placed full screen unless `LS_WINDOWED`.
- `docs/dots-10/face.js` (added to the Instrument and Evening boards by `build.py`) is face mode: the board's own code with the board chrome, readout and loupe hidden, the stage filling the window at device pixels. H brings the readout back.
- `/dots/` also looks one folder up, so the dev build (working folder `src-tauri`) finds the boards.
- Evidence so far: Station's window (debug build, windowed 1618 × 910) shows the Instrument live from Windows audio; in face mode at 125 % scaling the canvas is 675 × 1387 for 540 × 1109.6 CSS px, exactly one dot per device pixel.
- TV capture (26 Nov): Station full screen on the TV, 3840 × 2160, live: docs/evidence/instrument-face-tv.png.
- Side by side with the board at the same size: the board's own label code (`instMask`) run at 3840 × 2160 with the same track gives the same picture, including one defect: the artist · album arc runs into the key line. The board has it too, at 1920 × 1080 as well; only at 1618 × 910 does the text come out small enough to clear. Fold options: docs/evidence/instrument-label-fold-options.jpg. Owner to choose. Gaps carried to step 7: Google Fonts still load from the web; `/dots/` serves from the working folder, so an installed build does not have the face yet.
- Label fold (owner, 26 Nov): A, artist only on the lower arc, cut at 120 degrees with '...' when too long (docs/dots-10/i1.js arcFit). Checked at 3840 x 2160, 1920 x 1080, 1618 x 910 and with a long artist: no overlap (docs/evidence/instrument-label-fold-a.jpg).

## Order agreed (owner, 26 November 2026)

1. One spin board on the Instrument (round 11, docs/dots-11): the disc actually turning, "idle fascination, just watching a vinyl spin". One keep goes straight into the face.
2. Then the beta: steps 3 to 7 above.
3. Then a full visual round (colour, type, motion) on the shipped face.

## Spin board result (26 November 2026)

Kept: **Lathe** (docs/dots-11/s1.js, variant 1), now Station's face (`/dots/spin.html?face`). Defaults: 4 s a turn for disc, groove and score; 1 device pixel per dot; punch threshold calibrated per song; keys K (cover colours), G (inner ring: spiral, renewing ring, off), I (label: names, nothing, everything). Details and numbers: docs/dots-11/verdicts.md. Next: the beta, steps 3 to 7, on this face.

## Lathe settings (26 November 2026)

The Lathe's settings are Station parameters (registry group `lathe`): seconds a turn, inner ring, ring width, score busyness, print pitch, cover colours, label information, true black. Station's face reads them over `/ws`, follows panel changes live, and writes back what its keys change (K, G, I, B). P opens Station's panel over the face. On claude.ai the review board saves the same values to its database (`settings/lathe`). The ground now defaults to the dark grey (owner: "a nice atmosphere").

Known rough edge: P opens the whole existing panel (older groups, presets); the Lathe group has to be scrolled to. A Lathe-only settings sheet belongs to the beta's platform work.

## For the full visual round (after the beta), from the owner on 26 Nov

- Effects from the record finish (round 11, variant 3) are liked: bowtie highlights fixed in the room, foil label glint.
- Song-to-song transition as a breath: a gradual pulse or fading pulse in the colours from one song to the next, especially across a crossfade; subtle, never abrupt. This is about colour, not the lathe.

## Step 3 result: engine signals (26 November 2026)

- `src-tauri/src/engine/signals.rs`: the page's analysis ported line for line (`docs/dots-2/signal.js` live branch with the round-2 additions, `docs/dots-6/info.js` trackInfo): 64 bands fast and slow, level, chroma, key pitch class, flux, stereo correlation, song clock, and per track the key, chord, tempo, loudness and smoothed correlation. It steps in whole hops of 1/120 s counted in samples, never by wall clock or block size. It runs in the audio thread on real samples only, starts fresh when the source changes, and publishes on `/signals` (one JSON frame per hop).
- The face (`docs/dots-11/engine.js`) uses `/signals` whenever Station serves it; on claude.ai the board keeps its own analysis.
- Evidence:
  - `cargo test`: 20 pass, including frames independent of block size (480, 1031 and 7 samples give identical frames), a tone in its band and pitch class, an A major triad read as A MAJOR, and the clock following the player and holding when paused.
  - `node scripts/signals-parity.mjs`: the page's own code and the engine on the same 12 s of music-like signal, 1,440 frames. The largest difference is 1.2e-6 (float rounding); key, chord and key pitch class are identical in every frame; tempo is 120 in both.
  - `node scripts/signals-replay-check.mjs 15`: 15 s of live music recorded, with the frames a fresh analyser made on exactly those live blocks saved beside the capture; then the capture replayed. **All 1,800 frames are identical, difference 0 in every signal and word.** Two fixes made this exact: the replay reads the player's state before each block (it was 11 ms late, and its loop point looked like a seek), and a capture records the very position the analyser used.
  - Live: the face runs on engine signals (Akira Yamaoka, "The Day Of Night Shadows": G minor, F# minor chord, 103 BPM).
- Deviation: the cover palette stays in the page. The face needs the cover image itself for its 8 × 8 colour map, so moving only the palette would duplicate the work and shift colours slightly (the browser scales images differently from Rust). Revisit in step 4 if another reader needs it.

## Step 4 result: reader contract (26 November 2026)

- Contract: docs/reader-contract.md.
- The Lathe is the first reader on it. `readers/lathe/` holds `manifest.toml`, `params.toml` (its settings moved out of registry/params.toml) and `index.html` (built by docs/dots-11/build.py).
- Station:
  - merges reader settings at build (`src-tauri/build.rs`);
  - lists readers (`GET /api/readers`) and serves their files (`/readers/<id>/<file>`, `src-tauri/src/readers.rs`);
  - opens the Lathe through its manifest entry.
- The evening is kept by the engine on disk (`src-tauri/src/engine/evening.rs`, `GET /api/evening`, `evening.json`, a new one after `engine.evening_gap_h` hours of silence). It is a port of the Evening board's `eveUpdate`, with three deliberate differences: tracks the player has not named are skipped; a track joined part-way records the unheard part as 0, not as the level on arrival; and a track is keyed by its name only.
- Bug found and fixed: keying a track by name plus rounded length (as the page did) split a browser stream into a new track every second, because its length grows. That also reset the per-track tempo to 0 and the Lathe's punch threshold. All three now key on the name. Parity with the page still holds.
- Evidence:
  - `cargo test`: 21 pass, including the evening recorded, saved, continued after a restart, and archived after a long gap.
  - Live: `GET /api/readers` lists the Lathe; the Lathe's settings load from its own file; Station's window shows the Lathe (docs/evidence/lathe-reader-window.png); the evening recorded live tracks and kept them across a Station restart (23 records before, the same 23 plus new ones after).
- Not yet checked: a clean live evening after the name fix, because nothing was playing when I re-ran it. Re-run the restart check with music playing.

## Step 5 result: behaviour and the evening view (26 November 2026)

- Evening view: the Evening board's "Evening rings", taken by the build from its own source (docs/dots-10/i2.js), is the Lathe reader's fourth study. E switches between the Lathe and the evening. Served by Station, it reads the engine's evening (`/api/evening`) and redraws when new data arrives, also while paused (the board redrew only as playback advanced, so a paused view kept its first, empty draw).
- States, without touching the real player: `node scripts/states-frames.mjs` writes `readers/lathe/states.jsonl`, 52 s of real shared-signal frames with each state scripted the way the engine produces it. The face plays it with `?frames=states.jsonl`; `__goto(seconds)` jumps within it. Captures in docs/evidence/states/:

  | State | Capture | What the Lathe does |
  |---|---|---|
  | No media | 01 | label "WINDOWS AUDIO", nothing cut |
  | Start | 02 | first notes punched, the groove starts at the needle |
  | Playing | 03 | groove spirals inward, the score fills |
  | Pause | 04 | the disc stops, the clock holds, everything written stays |
  | Resume | 05 | turning and cutting resume from the same place |
  | Seek | 06 | the needle jumps inward to the new time, leaving a gap in the groove |
  | Track change | 07 | the disc clears, new label, the new song's score begins |
  | Silence (player says playing) | 08 | the disc turns, the score renews blank, the groove runs thin |
  | Playing again | 09 | punching resumes |
  | Evening view | 10 | 16 tracks since 23:14, one ring each, titles along the rings |

- Fixed while checking:
  - The punch threshold was NaN, so the score was never punched ("the lathe isn't writing the song", owner). I caused this in step 4: an edit put a `//` comment mid-line and silenced the per-song reset.
  - At 192 kHz the 4,096-point FFT put the ten lowest bands in the same one or two bins (flat bass, wrong tempo). The engine now scales the FFT with the sample rate (16,384 points at 192 kHz), so it reads like 48 kHz. A test checks this; parity with the page is unchanged at 48 kHz; replay still matches live on every audio signal.
- Note for the owner: Windows output is currently 192 kHz, while the setup in CLAUDE.md asks for 44.1 kHz / 24-bit.
- Not yet: these states run on scripted frames in the browser pane. Live player transitions on the TV are covered by step 6. `readers/lathe/states.jsonl` (11.5 MB) is test data and must stay out of the installer.

## Step 6 result: measured checks at 4K on the TV (27 November 2026)

How: the face measures itself (`docs/dots-11/measure.js`, active with `?measure`; Station opens it with `LS_FACE_QUERY=measure&frames=states.jsonl`) on the scripted states, full screen on the TV, and reports to Station (`/api/state` → `face_stats.face`). Debug build, WebView2 (Chrome 158), Windows scaling 125 %.

| Check | First run | After the fix | Label showing everything (I) |
|---|---|---|---|
| Frame rate (10 s while playing) | **22.5 fps**, p99 107.6 ms, script 64 ms a frame | **120 fps**, p50 8.3 ms, p99 10.9 ms, max 14.5 ms, 3 late of 1,200 | **120 fps**, p99 11.0 ms, max 14.3 ms, 1 late of 1,200 |
| Every dot on whole device pixels | 3840 × 2160 canvas = the screen's device pixels | same | same |
| True black (B on) | 4,927,120 pixels outside the disc, all 0,0,0 | same | same |
| Flicker, still (120 frames held) | 0 one-frame flips | 0 | 0 |
| Flicker, turning (120 frames, 1/120 s apart) | 755,530 one-frame changes over 131,654 pixels of a 1024² crop | 737,641 over 131,383 | — |

- **Fix: the label mask.** The label's dot mask is the whole 3840 × 2160 screen at one dot per pixel. It was rebuilt and uploaded almost every frame, because its cache key held values the label never shows (loudness, stereo correlation, progress). It is now keyed on what the label shows. Script time per frame fell from 64 ms to 0.2 ms.
- **Fix: dots of the spiral still to come.** These were picked by a hash of the rotated nearest pixel, so the selection reshuffled every frame. They are now picked by their place on the disc (lane and arc length), so each dot travels with the disc.
- **Turning: the one-frame changes are motion.** Per band, over 8–20 s of the script: groove 3.3 % of its pixels a frame, label 0.6 %, score 0.3 %. Most are the dots of the spiral still to come, about 5 px apart along the lane and moving about 5 px a frame, so a pixel sees one dot pass and the next arrive. A disc turning once every 4 s at one dot per pixel moves 5 to 13 px a frame; this burst measure cannot separate that motion from shimmer.
- **Measurement artefacts fixed along the way.** Reading pixels slowed the page and pushed the "still" burst into the resume state. The test clock alternated between neighbouring frames. Quiet test frames borrowed other frames' slow bands. Each was traced and fixed before the numbers above.
- **Two wrong diagnoses, reverted.** I tried a dither in screen pixels and a wider write of the groove; neither changed the measure.
- **Still to judge:** whether the turning disc shimmers is the owner's call, on the TV. Numbers: docs/evidence/step6-tv-label-all.json.

## Step 7 result: the beta installer (27 November 2026)

`Listening Station_0.3.0_x64-setup.exe` (NSIS, per-user, 161 MB; most of it is the Godot turntable, still shipped as the alternative player). The owner installed it from File Explorer, not inside the Claude app, so Windows installed it normally. `node scripts/beta-check.mjs` against the installed build: **all 21 checks pass.**

- **Installed build:**
  - `C:\Users\Nick\AppData\Local\Listening Station\listening-station.exe`, version 0.3.0.
  - The Lathe is served from the app's own copy (`readers/` bundled; `readers.rs` falls back to it).
  - Fonts load from the reader folder (Doto and Michroma, OFL), with no request to Google.
  - Lathe settings are in the registry.
- **No start with Windows:** `system.autostart` is off by default, and there is no Run key entry as Windows sees it (queried through File Explorer, outside the Claude app).
- **Signals and evening:** live signals flow (Radio Meuh, 192 kHz); the evening is served (22 tracks).
- **Measured full screen on the TV:** 120 fps (p99 11.1 ms, max 14.5 ms, 1 late of 1,200); the picture exactly the screen, 3840 × 2160; true black outside the disc; 0 flips in a still picture. Turning: about 741,000 one-frame changes over 131,600 pixels of a 1024² crop, which is motion, for the owner to judge.
- **New for this step:**
  - `reader_query` reopens the face with a query, so an installed build can run the measurements without environment variables.
  - Reader files can be fonts and text.
  - The pixel check now compares heights too.
- **Registry leftovers from the first, redirected install:**
  - The Claude app's private registry copy still showed a "Listening Station" Run value; it is removed. Windows' own Run key never had it.
  - A real `StartupApproved` flag from that install did nothing without a Run value, but is removed too.
- **Seen once, not reproduced:** the first measurement right after the owner started Station read a 3840 × 2198 picture (38 px below the screen). Every reading since, and the web view's native windows, are exactly 3840 × 2160. If the bottom of the picture is ever cut off after starting, press F twice or restart Station.

**The milestone's checks all pass.** What remains is the owner's single keep/drop gate from the armchair: keep means the Instrument is the face; drop means finishing the Cantilever (26 Nov decision).
