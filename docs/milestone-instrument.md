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

## After the beta (owner, 27 November 2026)

In parallel: the owner lives with beta 0.3.0 from the armchair for the keep/drop gate, while the full visual round starts. A drop stops the round.
1. Settings, round 1 (docs/settings-1, https://claude.ai/artifact/7rufrbbHYNBaG5xsm1AQvW): Station's settings over the face. User-relevant settings only, in the instrument's own look; three ideas (rule sheet, dial, liner notes).
2. Record finish on the Lathe (bowtie highlights fixed in the room, foil label).
3. Song-to-song breath in the colours.

## Media from the player (27 November 2026)

- **What happened:** the owner's radio in UMP showed only the station name. UMP gives Windows' media controls just the station ("Atmospheric dnb s0urce") and shows the playing track in its window title ("SEBA/PARADOX - Offchord").
- **Window titles:** when a session has no artist, Station now reads the player's window, matching the app ID to the program's folder (`engine/win.rs`, `player_window_title`). "Artist - Title" there becomes the artist and title, and the session's title becomes the station.
- **Every field passed through:** `MediaState` carries everything the media controls publish (album artist, subtitle, genres, track number, kind) plus `station` and `title_from`. All of it goes through `/signals`, `/pcm` and `/api/state`.
- **Verified live** on UMP radio, with the engine-only tool on a test port: title "Offchord", artist "SEBA/PARADOX", station "Atmospheric dnb s0urce", `title_from` "window". Each radio song is now its own track for the evening and the per-song settings.
- **Not in the installed 0.3.0 yet.**

## Queue (owner, 27 November 2026)

1. Settings round 2 verdict. The owner likes the dot type (brighter if the pixels allow) and wants smaller titles ("consistency of interface over style"). Rotate in, redone as a real drum:
   - earlier settings above, later below, the neighbours shown faintly;
   - arrows above and below the current setting, each disappearing at its end of the list;
   - the list stops at its ends.
2. Song transitions, round 2: made visible, with a next-song control and automatic changes on the board.
3. A 0.3.1 installer with everything since 0.3.0: the Dial, Finish, tempo turning, the pixel type, motion, and radio titles from the player window.
4. **Next robust step: full control from the Surface Dial alone, so no other control is needed.** Plan it properly first: every action Station has (play, pause, next and previous track, volume if wanted, settings, the evening view, the screen and light modes, waking and sleeping), mapped to turn, press, press-and-turn and long press, with a clear indication on screen of where you are. Then build and test it on the real Dial.

## Beta 0.3.1 (27 November 2026)

Everything decided since 0.3.0:
- the settings Dial (drum, dot type);
- Finish and Turn with the tempo;
- one-sentence descriptions;
- the Slow crossfade between songs;
- radio titles from the player window;
- the Surface Dial click fix.

The owner installed it from File Explorer. `node scripts/beta-check.mjs`: all checks pass full screen on the TV (120 fps, p99 12 ms, max 19 ms, 9 late of 1,200; exactly 3840 × 2160; true black; 0 flips in a still picture). The first run failed the pixel check only because the owner had moved Station into a window; the re-run after a normal restart passes. Live signals showed the radio track from UMP's window ("Dynamicz - Celestial (original mix)").

Next in the queue: full control from the Surface Dial alone (plan first).

## Fixes after living with 0.3.1 (owner, 27 November 2026)

1. **Settings opening** ("looks cheap, like a shortcut"): the Dial now simply appears and disappears; the drum's rotation is kept only for moving between settings.
2. **Window dragging:** when Station is not full screen, press and drag anywhere on the picture. The face asks Station (`reader_query` with `drag`), which starts the system's own window move. Not tried in the installed app yet.
3. **Clipped label tops:** Michroma was rasterised on a strip 2 px above the cap height; letters rise about 3 px above it (accented capitals much more) and lost their tops. The headroom is now 0.75 × cap + 2. Checked: plain and accented capitals at caps 9 and 34 all start below row 0. The label arcs may sit a few pixels further in; judge on the TV.
4. **Lathe reset mid-song:** the engine re-synced its clock to the player whenever they differed by 1.5 s. Radio players (UMP) report jumpy positions, so the clock went back and the face wiped the disc. It now follows the player only when the difference lasts a whole second (a real seek). Tests pass; replay stays deterministic.
5. **Inner ring solid on loud music:** the groove's width now follows loudness calibrated to the song (its mean and spread, learned over about 8 s and faster in the first 4 s), so a loud song uses the whole width range as a quiet one does.
6. **Next:** a 0.3.2 installer with these fixes; then the Surface Dial full-control plan (queued after these).

## Beta 0.3.2 (27 November 2026)

The five fixes above. The owner installed it from File Explorer. `beta-check`: all pass full screen (120 fps, p99 11 ms, max 13.9 ms, 4 late of 1,200; exactly 3840 × 2160; true black; 0 flips in a still picture). The first run was in a window the owner had made, so only the full-screen pixel check failed, as with 0.3.1. Next: the Surface Dial full-control plan.

## Wire faults found on 0.3.2 with Spotify (owner, 27 November 2026: "the glitches are still ever present")

40 s of live `/signals` from the installed 0.3.2 showed two real faults:
1. **No media at all.** Frames read "Windows audio" with no app: Windows had no media session (Spotify published none at the time; confirmed by listing the sessions). Station then ran a clock that **wrapped at 240 s, resetting the disc every 4 minutes**, with no title.
   - **Fix:** with no session, a known player's window title ("Artist - Title") is read instead (Spotify, UMP's Rewind, VLC, foobar2000, AIMP, MusicBee, TIDAL).
   - **Fix:** with no length from the player, the clock no longer wraps; the length grows in 4-minute steps ahead of it.
2. **Frames arrived in clumps.** 120 a second on average, but bunched about every 87 ms (median gap 0 ms, p99 87 ms). The face showed the newest frame, so the picture moved in jerks about 11 times a second.
   - **Fix:** the face keeps a short queue and plays it out at 120 frames a second, about 100 ms behind the newest frame, never more than 0.25 s.
   - **Checked:** a simulation against the measured arrival pattern advanced exactly one frame per display frame (540 of 540).

**Verified:** engine tests pass (22); media is read live (UMP session plus window: "PFM - Check It Out").
**Not yet verified:** the window fallback with Spotify itself, and the smoothness on the TV. That needs a 0.3.3 build and the owner's eye.

## Open (owner, 27 November 2026, on 0.3.3/0.3.4)

- **0.3.4 built:** 80 MB, down from 161 MB. Godot and the turntable files are gone, the Dial's Face setting is gone, and the media-service connection is re-made after an RPC failure. A 60 s Spotify recording on 0.3.3 was clean: title from the session, a steady clock, no resets. Installing 0.3.4 and running beta-check are pending. Old turntable files may stay in the install folder after the upgrade; they are unused.
- **The score draws full lines.** Slots stay punched. Suspects to measure, not guess:
  - `holds()` (docs/dots-5/common.js via i00) releases a note only on a 15 % drop, so sustained engine bands never release;
  - the per-song threshold controller only moves the onset threshold;
  - since step 3 the bands are the engine's 120 Hz frames, played out by the new buffer.
  Measure the punched share and how long holds last on real songs.
- **"Not responsive meaningfully; every song should be its own visual signature and dynamic."** Plan:
  - record the shared signals over several different songs (quiet, dense, dynamic);
  - measure each visual input's range per song (groove width and dye, score onsets, label colour);
  - calibrate every input to the song's own range and character, as the inner ring and the punch threshold now are, so the disc reads differently for each song;
  - show it as a board of the same songs side by side.
- **Then:** full control from the Surface Dial (plan first).

## Queue from the owner (27 November 2026, after the song survey), in order

1. **Fix at the source:** the engine measures bands against the song's own recent peak (a slow automatic level per song), not a fixed scale. The survey (docs/evidence/song-survey.json) showed loudness pinned at 1.0 and the score stuck (12 of 24 tracks on Miles Davis), most likely from "undo Windows volume" boosting a 10 % (−33 dB) Windows volume by up to 33 dB.
2. **Settings titles are cut off at the top:** the drum's blocks draw the Michroma title above the block's top edge (the strip's new headroom is subtracted). Start the block below it.
3. **When the settings open, the turntable moves left** so the disc is fully visible while it changes, in whole-pixel steps.
4. **Remove the quarter figures (0, 15, 30, 45) on the bezel** (the owner had asked before; check the exact element with the owner if unsure).
5. **Label showing everything: the frame rate drops when the chord changes.** Each change rebuilds the whole 3840 × 2160 dot mask. Rebuild only the label's region, or move the build off the frame.
6. **Webcam room brightness:** read the room's brightness through the webcam and dim the picture when the room is dark, so the screen doesn't pull attention from the listening. Needs camera permission in the WebView, a sampling rate, a brightness mapping and a setting to turn it off. Plan first.
7. **Out-of-date settings:** remove everything that refers to stripped readers and faces (Face is already gone in 0.3.4); audit the rest of the Dial.
8. **Turn with the tempo has no visible effect:** measure the locked tempo and the resulting turn on real songs; 8 beats at 120 BPM is 4 s, the same as the default, so the effect may need to be the beat itself (phase), not only the speed.
9. **Then:** the per-song signature board, then full control from the Surface Dial.

### Queue progress (27 November 2026)
- **1 done in code:** the engine measures bands against the song's own peak. The reference snaps to each track's first peak, rises within 0.3 s and falls back over about 3 s; the 60 dB below it map to 0..1. New test: the same music 30 dB quieter reads the same, and the level is no longer pinned (23 tests pass). Replay stays deterministic. The page-parity script now differs on bands by design.
- **2 done:** drum blocks start below the title's headroom.
- **4 done:** the bezel quarter figures (0, 15, 30, 45) are removed in docs/dots-10/i1.js and in the Lathe's label override in docs/dots-11/s1.js.
- **Still to do:** 3 (move the disc left while the settings are open), 5 (label rebuild cost on chord changes), 6 (webcam brightness, plan first), 7 (settings audit), 8 (tempo effect), then a 0.3.5 build and a re-run of `node scripts/song-survey.mjs` on it.

### Queue progress, continued (27 November 2026)
- **"Quarter breathings" were the chord readings** (owner). The bezel figures 0, 15, 30, 45 are restored from the commit; the label prints the key only (`docs/dots-10/i1.js`). This also settles item 5: chord changes no longer rebuild the label mask.
- **3 done:** while the settings are open, the disc eases left by half the sheet's width (300 ms, whole device pixels), centred beside the Dial.
- **7 done:** with Face gone, the Dial's settings are all current.
- **8 fixed:** the engine's tempo flips between readings (The xx, "Reunion": 111, 150, 109, 150 within 20 s), so the lock took a near-random value. It now takes the median of every reading in the first 16 s. The effect is still only the speed, since a phase lock would move the needle off "now"; judge on the TV.
- **6, webcam room brightness, planned and awaiting the owner's go-ahead:**
  - the face reads the default camera at 1 frame every 2 s at 64 × 48;
  - the mean luminance, smoothed over about 20 s, sets a picture brightness factor between a floor (about 35 %) and 100 %;
  - a Dial setting turns it on or off, and it is off until the owner turns it on;
  - no image is stored or sent; only the number is used;
  - this needs camera permission in WebView2 (a Tauri permission handler).
- **Next:** build 0.3.5 and re-run the song survey on it.
- **Webcam dimming approved (owner, 27 Nov):** as planned, with a **floor of about 20 %** (not 35 %), and "Dim with the room" on the Dial, off until turned on. Build it after 0.3.5 is installed and checked.

## Beta 0.3.5 (27 November 2026)

Installed by the owner; `beta-check` passes full screen (120 fps, p99 10.5 ms, 1 late of 1,200; exact pixels; true black; 0 flips in a still picture).

Song survey on 0.3.5 (Tash Sultana, "Gemini", 166 s), against the first survey:

| | First survey | 0.3.5 |
|---|---|---|
| Score tracks stuck | 0 to 12 of 24 | 0 |
| Share held | 0.51 to 0.55 | 0.26 (target 0.25) |
| Punch threshold | up to 0.50 (the limit) | 0.195 |
| Onsets a second | 1.3 to 2.7 | 7.4 |

Raw loudness still sits high on dense music (median 0.87); the groove's width is recalibrated per song in the face. Next: webcam dimming (approved, 20 % floor), then the per-song signature board, then full Surface Dial control.

### Dim with the room (27 November 2026)
- **Built in `docs/dots-11/room.js`, in the Lathe reader.** The Dial gains "Dim with the room" (off by default) and "Darkest picture" (0.20), both Station settings; the face follows Station settings live.
- **How it reads the room:** one 64 × 48 webcam frame every 2 s, fixed exposure where the camera allows it, mean luminance smoothed over about 20 s. The picture brightness eases from the floor to full as a plain multiply.
- **Tested in the real WebView2 (dev build):** the camera opened without a prompt, with fixed exposure supported. The daytime room read 0.345, so the picture stayed at full.
- **Not yet tested:** a dark room. The mapping (0.04 dark to 0.34 bright) is a guess and needs calibrating in the owner's room at night. The face writes its readings to Station's log ("reader: room: ...") for that.

### Beta 0.3.6 (27 November 2026)
- **Inner ring cut only at the needle** (owner: "originate just from the starting point, instead of the visible reacting shape"). The groove and the inner ring are written only within `cut` seconds behind the needle (1.6 frames, about 13 ms at 120 fps), and the newest-moment highlight is twice that. Before, the last 0.35 s were rewritten and the last 0.6 s highlighted, a large live shape.
- **Includes room dimming** (above).
- **beta-check on the installed 0.3.6: all pass.** 120 fps (p99 10.9 ms, 1 late of 1200), 3840 x 2160 exact, true black, 0 flips in a still picture. Captures on the TV at the needle show only a point of new cut on the inner ring.

### Per-song signature board (27 November 2026, in progress)
- **Board:** `docs/signature-1` (build.py, board.html, variants.json). Six songs recorded from Station (`node scripts/song-survey.mjs 900 --save docs/signature-1/songs`, which now saves raw frames) replay side by side, each through the Lathe page itself (`disc.html?face&frames=…&art=…&hz=60&sigv=N`). Variants: 0 as built, 1 every input in the song's own range, 2 the song's character sets each input's base (brightness, dynamic range, density, tempo).
- **Page changes:** recorded frames play anywhere (`?frames=`, `?speed=`, `?hz=`), and a recorded song's cover comes from `?art=` instead of Station's `/art`.
- **Wire fixed: tempo read 0 on long streams.** The engine's bass history was indexed from 0:00 and capped at 20 minutes, so a UMP radio stream heard 27 minutes in never grew and the tempo stayed 0 (all frames of three recorded streams). It now follows the clock from where the track was first heard and keeps the last 8 to 16 s. New test `tempo_reads_on_a_stream_joined_late` fails on the old code (tempo 0) and passes now (120); 24 engine tests pass. Ships with the next build.
- **Signature verdict:** "Calibrated to the song" kept: the groove's colour is now placed within the song's own brightness range (the Lathe's default; `?sigv=0` shows 0.3.6 for boards). The "character" variant was dropped and its code removed.
- **Cover label (boards cover-1 to cover-4):** the album cover as the label, always turning with the disc. Kept after four rounds: irregular dots on the disc, one per 2 x 2 cell at a fixed random spot, full colour. Round 2's regular dot grid had strong moire (1.4 % of dots pairing into sweeping bands); measured on a grey test cover, the kept variant has no bands (grain sd 0.010). New Lathe setting Label art: paper (default) / album cover (`lathe.cover_label`). The dropped variants' code is removed.
- **Score finish:** new Lathe setting (`lathe.score_finish`, kept / bowtie, default kept): the outer ring's punched slots lit like a record by the two bowtie highlights.
- **Fixed on the way:** a mid-line `//` in colour.js swallowed the cover-loading code (cover colours stopped loading) and one in the shader broke the GLSL; both caught before a build. The JS parse check misses both kinds, so every build now also loads the page and reads its error line.

## 0.3.8 (27 Nov)

- **Room dimming calibrated** from two hours in the owner's room with a fixed exposure. Lamps on read a steady 0.145, and the old mapping dimmed the picture to 48 %. Lights off read 0.000. The picture is now at full from 0.12 up and at the floor (20 %) at 0.01 and below.
- **The cover label now follows the song.** It used to fetch `/art?<cover name>`, but that name is always "Album cover", so it never fetched again. It now draws from the cover the colours re-fetch on each track change.

## 0.3.9 to 0.3.11 (27–28 Nov): the Dial as the only control

- **0.3.9:** gestures (turn, click, double click, long press, press and turn), volume, double click for the next track, and Station's own haptic ticks.
- **0.3.10:** Station's window owns the Dial through Windows' RadialController. In 0.3.9 Windows' wheel kept the Dial: Windows now gives raw reports only to the window in front, and it had changed the Dial's resolution. Your test with 0.3.10: every gesture worked.
- **0.3.11, your tuning:**
  - volume in even 1 dB steps, 30 dB per turn;
  - the double click window 0.3 s → 0.45 s (you double-clicked 0.39 s apart, which counted as two clicks);
  - one settings step per 20° (was 15°);
  - the long press hold set from the Dial (0.6 s);
  - the stuck "long vibrate" fixed: waveform 4 is continuous and needs a stop, now sent after 60 ms.
- **0.3.11, room camera:** reads once, every N minutes (5 by default) or all the time. A single read keeps the camera (and its light) on for about 2.5 s. The Dell WB7022's light is wired to the camera being on.
