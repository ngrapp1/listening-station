# Listening Station — build plan for Claude Code

A full-screen, always-ready hi-fi display for a 50" 4K mini-LED TV, viewed from an armchair while listening on headphones. It visualises whatever the PC is playing (Spotify lossless, VLC, anything) with measurement-grade accuracy and very low visual stimulation.

## 1. Fixed context

- **Machine:** Windows 11 PC with AMD Radeon AI PRO R9700, HDMI to a TCL 50" QD mini-LED TV (4K).
- **Audio:** Spotify desktop (lossless, 44.1 kHz / up to 24-bit) playing locally on this PC, to headphones fed from this PC.
- **Controller:** Microsoft Surface Dial. A separate "Conductor" service and a local voice assistant ("Amni") exist and will become clients later.
- **Non-negotiable:** always ready. Starts with Windows, no prompts, no logins, no window focus requirements.

## 1a. Platform plan (owner, 24 October 2026; supersedes §2 Frontend and the §5 phase order)

**Direction.** Aesthetics, staging and new devices are parked (docs/roadmap.md; the Listening Station Direction Board holds the look rounds). First the base functionality is mastered and wired as a platform that takes any number of readers, including invented functional devices that represent no real medium, and new features later. Then the looks and devices are built on top.

**Change to §1.** "Starts with Windows" is relaxed: the station starts on demand and must be robust while running (owner, 24 October 2026). Everything else in §1 stands.

### The finish line (the base is done when every item passes, demonstrated on the TV in one session)
1. **Sources.** Anything Windows media sessions report (Spotify, Tidal, browsers, players) plus system audio capture; local music files with full tags and artwork; direct streaming APIs (Spotify first) for queue and richer data. Switching sources mid-session updates within 1 s.
2. **Controls.** Surface Dial (rotate, press, press-and-rotate), keyboard letter keys (never function keys), and a phone/tablet remote grown from the tuning panel. Every command works with the station unfocused. Voice (Amni) and Conductor are clients of the same endpoint later; nothing else is needed for them.
3. **Robust while running.** Survives source changes, device format changes, sleep/wake of the TV, a disconnected and reconnected renderer, and a source app restarting, without touching it. A crash of a reader never takes down the station.
4. **Shared signals, computed once in the engine for every reader:** levels and loudness (EBU R128 momentary/short-term/integrated/range, true peak, VU ballistics), spectrum and spectrogram (constant-Q), onsets, beat and tempo, key and harmony, stereo width and correlation, dynamics (crest factor), section changes, silence and gaps. Each has an accuracy check (§5 Phase 2 checks apply).
5. **Metadata.** Title, artist, album, artwork, length, position; plus the local listening history (plays, skips, completions). Credits and lyrics plug in later.
6. **Readers.** At least two very different readers run on one contract: the Turntable and one invented functional device (the owner names it), plus a third built quickly from the template to prove it. Switching readers by dial/remote/voice, cross-faded, each loaded on demand. Mood or time-of-day switching plugs in later.
7. **Screen modes.** Now playing and Meters on every reader. Other modes are plug-ins.
8. **Light.** Lit and Night with a smooth transition. Day cycle, room light sensing and the Atmosphere layer are wired for (see Extension points) but not built.
9. **Quality gates, automated, on every reader:** frame time at 4K native refresh (120-144 fps) in the everyday view, 60 fps allowed only for heavy tiers or Atmosphere; flicker, moiré and trail measured from frame bursts; start-up state; memory. A reader that fails cannot be selected.
10. **Tuning.** Every reader's values live in the registry (its own file), editable live in the panel; presets per reader.

### The reader contract
- A **reader** is a folder: `readers/<id>/` with a manifest, its parameters (`params.toml`), its model and its behaviour. Adding a reader adds a folder; the engine and runtime are not edited.
- The **manifest** declares: id, name, kind (`medium` or `device`), the signals and metadata it uses, its screen modes, its controls (what the dial does in it), its light states, and its quality-gate budget.
- The engine lists readers from their manifests (`reader <id>`, `reader next`); the runtime loads one at a time on demand and cross-fades.
- **Authoring:** Claude builds readers in code from a template; the owner assembles and edits them in a visual editor that reads and writes the same folder. Visual editing for the owner is a selection criterion in the renderer bake-off.

### The runtime (render side), shared by every reader
Connection and protocol to the engine; quality tiers; camera views (top-down TV view, perspective hero view, switchable); staging and light (Lit/Night); the screen system; captures and measurement (bursts, flicker maps, frame time); the quality gates. A reader brings only its object and its behaviour. Today's single Unreal actor (`LSDriver`) is split along this line, whichever renderer wins.

### Extension points (wired now, built later)
Playlists and queue; voice (Amni) and Conductor; room light sensing (webcam, `docs/ambient-light-scope.md`); the Atmosphere layer (camera drift, dust, smoke, daylight shifts, as switchable options in an Atmosphere category); credits and lyrics; mood/time-of-day reader choice; day cycle. Each is a module that publishes into the engine's signal stream or the command endpoint; readers opt in through their manifest.

### The renderer bake-off (decides the runtime's engine; time box one day, rough)
- **Candidates:** Unreal Engine 5.8 (current), Godot 4, Babylon.js on WebGPU (inside the Tauri WebView).
- **Held identical:** the Turntable as built for Unreal (platter, arm, record with grooves; `unreal/parts/*.glb`), its materials, both camera views at 4K, live motion and data from the same engine stream (platter, arm, meter, screen), and the same measurements. Lighting: the same light layout (positions, sizes, colours), each engine using its best technology.
- **Measured:** frame time at 4K native refresh, flicker/moiré/trail from bursts, power draw, start-up time; then viewed on the TV.
- **Decision rule:** a candidate must pass the artifact gates and reach native refresh in the everyday view; among those, the best visual fidelity on the TV wins; then iteration speed and the owner's visual editing.

## 2. Architecture

One Tauri app (Rust backend, WebView2 frontend), shipped as a single executable.

**Why this split:** the readers and modes live or die on typography and shader iteration speed, which web tech does best; loopback capture and Windows media APIs need native code. A browser alone cannot capture system audio without a permission prompt.

### Rust backend (the engine)

- **Capture:** WASAPI loopback on the default render device (`wasapi` crate). Float PCM, stereo, at the device mix format.
- **Metadata:** Windows `GlobalSystemMediaTransportControlsSessionManager` (`windows` crate): title, artist, album, artwork, duration, position, play state. No Spotify API.
- **Transport:** play/pause/next/previous through the same media session.
- **DSP, computed once and shared by every reader and mode:**
  - EBU R128 loudness: momentary, short-term, integrated, loudness range (`ebur128` crate)
  - True peak (4x oversampled), per channel
  - VU level with 300 ms ballistics, per channel
  - Stereo correlation and mid/side pairs for the vectorscope
  - Constant-Q spectrum, about 10 octaves, 24 bins per octave
- **Signal path:** report the device mix format (rate, bit depth). "Locked" means the device is at 44.1 kHz, so Spotify is not being resampled. The source rate is inferred, not read; say so in the UI wording.
- **Track cache:** per-track analysis stored in the app data folder, keyed by artist + title + album + duration. Holds the spectrogram columns, the per-revolution groove data and loudness summary. Seeks and skips leave marked gaps that later plays fill.
- **Command endpoint:** HTTP + WebSocket on `127.0.0.1` only. Commands: `play`, `pause`, `next`, `previous`, `reader <name>`, `reader next`, `screen <mode>`, `label_size <0..1>`, `dim`, `wake`. This is the single control surface for the dial now and for voice later.

### Frontend (the readers and modes)

- WebGPU (fall back to WebGL2) for rendering, HTML/CSS for all type.
- Receives analysis frames from the backend at display rate over Tauri events.
- Borderless full-screen on the TV, vsync-locked. Drops to about 5 fps when dimmed.

Verify crate names and current APIs before starting; substitute equivalents if any are stale.

## 3. Design rules (apply to every reader and mode)

1. **Slow time scale.** Nothing reacts at beat scale. No flashing, no beat-synced motion. Smoothing constants are in hundreds of milliseconds or longer.
2. **A 50" screen must never look empty.** Minimal means few elements, not small ones or bare black. Fill with scale and material:
   - In a reader, the primary object spans at least 80% of screen height. In a flat mode (Label, Liner, Score), the subject (the label, the spread, the score) takes that role.
   - Every reader and mode has three layers: a *ground*, a *subject* (the object, or the mode's main form) and *annotation*.
   - The ground is never pure black. It is a very dark neutral field with slow, barely perceptible variation (it no longer takes colour from the artwork; see 3c).
   - Richness comes from fine detail inside the object (groove texture, scale markings, grain), not from adding elements.
3. **Mini-LED aware.** Thin bright lines on black bloom. Use the lifted ground, strokes of at least 3 px at 4K, and moderate peak brightness.
4. **Typography like a record label.** One typeface family, two weights, a strict grid. Sizes are derived from a single `viewing_distance_m` config value.
5. **Orthographic, no perspective.** Readers are seen top-down (or face-on when wall-hung); modes are flat compositions. Objects are complete designed instruments (see 3c), with no nostalgia props: no wood, dust or crackle.
6. **Idle behaviour.** After 60 s without input, luminance falls to about 15% (Nocturne, the designed late-night state, replaces a plain fade). Any dial touch or command wakes it.
7. **True and specific.** Enhanced modes reveal real facts about the music or your listening, and say where their data comes from; when data is missing they degrade to a complete-looking fallback, never an empty or broken screen. No decorative metaphors (owner verdicts, 10 October 2026).

## 3a. Two scales of craft

Every reader and mode is designed twice: once for the chair, once for someone standing at the screen.

**Chair scale (large, impactful).** Readable in one glance from the armchair: the object's silhouette, one dominant light shape, one line of type. If it does not read from the chair it does not belong at this scale.

**Walk-up scale (small, passive).** Details that are invisible or subliminal from the chair and reward a close look. They never move fast and never ask for attention. Candidates:

- Run-out groove inscription: a matrix-style string per disc (date first cut, play count, analysis version)
- Lead-in and lead-out grooves, and a visible band between cached and uncached regions
- Strobe ring with correctly spaced dots; spindle hole; faint paper grain on the label
- Meter scales with a three-level tick hierarchy and tabular numerals
- Hairline registration marks and a small format legend set on the type grid
- Edge bevel on the disc picked up by the fixed light

**Finish quality (applies everywhere).**

- Dark gradients must not band. Render in a 16-bit float target, output 10-bit if the display chain allows, and apply blue-noise dither before quantising. Banding on the ground is the fastest way to look cheap on a 50" panel.
- All edges analytically anti-aliased in the shader; no stair-stepping on the disc rim or needle.
- All motion uses physical models (inertia, damping), never linear tweens.

## 3c. Style definition (first pass)

Derived from the owner's reference set: monochrome industrial design with exposed structure, soft studio light and dot-matrix displays. Every value below is a registry parameter.

**Character.** Connoisseur, not luxury. No gold, wood, leather or decoration. Value is shown through tolerances, visible fasteners and legible mechanism.

**The object.** A complete instrument seen top-down: plinth built from modular panels on a grid, platter, tonearm, a pill-shaped display window, fasteners, engraved labels. It fills the screen with a margin.

**Tonearm is a user setting with three options:** *pivoted* (default; curved arm from a corner pivot), *linear tracking* (straight arm travelling across the radius), *none* (the red playhead mark sits directly on the groove). All three are fully built, each with its own correct geometry and motion, and the plinth layout adapts so no option leaves a hole or an orphaned mount. Switchable live from the tuning panel and stored per preset.

**Two lighting states of the same object.**
- *Night* (default): near-black body, visible only by faint rim light on edges. Emissive elements carry the image: platter rim arcs, dot-matrix display, the groove's reflection wedge, one red point.
- *Lit*: one very large soft light. Broad slow gradients across surfaces, thin sharp highlights on chamfers only, tight shallow contact shadows. Graphite and white variants.
- Moving between states is a light being raised or lowered over several seconds.

**Materials.** One material family, separated by finish, not hue: bead-blasted metal with fine grain; satin anodised; polished metal on moving parts (tonearm, spindle); clear or smoked cover layers over mechanism; black glass for the display. Fine grain on every surface; it also masks banding.

**Colour.**
- Monochrome, tone-on-tone, and neutral: the instrument and the ground take no colour from the album artwork (owner decision, 5 October 2026; this replaces the earlier artwork colourway tint).
- Saturated colour lives only on the record: the label artwork and the vinyl itself (see 4a, Pressings). The instrument stays monochrome, like a white turntable carrying a coloured record.
- In Night the label artwork can be switched to a dithered dot-matrix rendering instead (preset).
- Red is reserved for one meaning: "now", the playhead. Under 0.5% of screen area.

**Precision.**
- Hairline part lines between panels. A small radius family: circle, pill, stadium.
- Fasteners with concentric machining. Concentric ridges as surface texture, echoing the groove.
- All edges analytically anti-aliased.

**Type.** Two voices: dot-matrix for what the instrument displays (track, format, state); tiny engraved technical labels, tone-on-tone, legible only at walk-up distance. One large grotesque line is allowed per face for the track title.

**Data carried by the object.** Rim light arcs show track progress. Strobe dots show sample-rate lock. The tonearm (or the bare playhead mark) is the track position, computed from the real geometry of the selected arm type.

**Rendering approach.** (Owner decision, 5 October 2026; replaces "no 3D engine, 2D SDF parts".) The instrument is designed as a real-scale 3D model in Blender (`design/instrument_model.py`), exported as glTF and rendered live in the face by a WebGPU 3D engine with an orthographic top-down camera. Moving parts move the real geometry. One area light (Lit) and rim light plus emissives (Night) are real lights. Data-driven surfaces (the analytically blurred label, the groove, the rim arcs, the dot-matrix) are custom materials on those objects. The face keeps the 16-bit float target, dither and present pass.

**Mini-LED note.** Night mode puts bright emissive shapes on near-black, the worst case for blooming. Give emissive elements soft falloff, keep the body slightly above black, and cap emissive peak luminance. Tune on the panel.

## 3d. Animation quality

Motion is the main carrier of perceived quality here, and the main risk to calm.

**Physical models only.**
- Every moving thing is a simulated body: mass, stiffness, damping, friction, all in the registry. No linear tweens and no stock easing curves.
- Simulation runs on a fixed timestep, decoupled from rendering, with interpolation between steps.

**The platter.**
- Rotation angle is derived from the audio clock, not from frame count, so it never drifts or stutters with frame time.
- Start: torque-limited spin-up. Stop: friction coast, with deceleration solved so the label lands exactly upright; never a snap or a correction at the end.
- Rotational motion blur is integrated analytically over the frame's exposure, not sampled.
- Optional walk-up detail: a very slight eccentricity so the tonearm sways once per revolution, default near zero.

**The tonearm.**
- Cue up, swing, damped cue down, like a hydraulic lift. Tracks inward over the track's duration. Returns to rest at the end of a queue.
- Seeks move the arm with inertia; it never teleports.

**Light.**
- All fades computed in linear light. Emissive elements have a short rise and decay, as real LEDs behind a diffuser do. Nothing pops on or off.
- Colourway changes interpolate in a perceptual colour space (OKLab) over several seconds.

**Dot-matrix.**
- Each dot has its own response time. Text changes resolve dot by dot with slight stagger. No marquee scrolling unless a title cannot fit, and then slowly.

**Choreography.**
- One thing moves at a time. Track change sequence: arm lifts, rim light dims, disc and tint cross over, arm lowers, rim light rises. About 4 s total.
- Animation is cosmetic and always follows the audio; it never delays or blocks playback. Rapid skips collapse the sequence rather than queueing it.

**Stimulation budget (measured, not judged).**
- A cap on the rate of change of whole-frame average luminance.
- A cap on on-screen velocity for anything other than the disc.
- Both are parameters, and both are logged so a preset that exceeds them is flagged.

**Frame delivery.**
- Vsync-locked at the display's native rate; use 120 Hz if the TV and HDMI link support it at 4K.
- TV in game mode with motion smoothing off, or the TV will invent frames and ruin the blur.
- **Checks:** over 10 minutes of playback, zero dropped frames and 99.9th-percentile frame interval under 1.5× the frame period. Label stops within 0.1° of upright. Rotation rate holds 33⅓ rpm ±0.1% against the audio clock. Stimulation caps never exceeded by the default presets.

## 3b. Tuning system (build this in Phase 0, before any face)

Expect every visual value to be wrong at first. Nothing visual is hard-coded.

- **One parameter registry.** Every tunable value is declared once with: id, label, group, face scope (global or per face), type, range, default, unit. Shaders and layout read only from the registry. No magic numbers in shader or CSS source; a lint check fails the build if a literal appears where a parameter belongs.
- **Parameter groups:** scale and layout, ground, light and material, groove, motion and ballistics, typography, palette extraction, dimming, walk-up details (each detail has its own on/off and intensity).
- **Live panel, generated from the registry.** Served by the app as a web page, so it is used from a tablet or phone in the chair while looking at the TV. Changes apply on the next frame. LAN access is off by default; when enabled it binds to the local network with a pairing token. The command endpoint stays on `127.0.0.1`.
- **Dial as fine adjust.** Selecting a parameter in the panel maps the Surface Dial to it for the duration.
- **Presets.** Named snapshots per face, saved as JSON files in the app data folder. Instant A/B toggle between two presets. One preset per face is marked as the default. Presets are plain files, diffable and safe to hand-edit.
- **Capture and replay.** Record 60 s of engine output (analysis frames, metadata, artwork) to a file and loop it. Tuning is done against identical material, with no music playing. Ship three reference captures: a dense modern master, a dynamic acoustic recording, a near-silent passage.
- **Hot reload.** Shader and stylesheet edits reload without restarting or losing state.
- **Reference frames.** A key saves a 4K screenshot with the active preset embedded, so a look can be restored exactly.
- **Check:** change any parameter from the tablet and see it on the TV within one frame; restart and the value persists; switching presets A/B takes under 100 ms.

## 4. The readers

(Owner decision, 7 October 2026; replaces the seven faces.) The display shows one **reader**: a device that reads one medium, the way a turntable reads vinyl and a MiniDisc player reads a MiniDisc. The playing album is shown as that medium, held and turned by its reader. Everything that was a face is now either a reader or a screen mode.

**Core readers.** All share one engine; the disc readers share one disc renderer and the grating material.

| Reader | Medium | Absorbs | Character |
|---|---|---|---|
| **Turntable** (default) | Vinyl | Cover, Sleeve, Lathe, Pressings (4a) | The groove cut from the signal, the label art turning, the tonearm options (3c); the most developed object |
| **MiniDisc** | MiniDisc | | The cartridge in a reader with a window, its shutter opening, the disc turning; editions and the pressed band (4b) |
| **CD** | Compact Disc | | The disc on show (after Vivia, SYITREN, Orion), the printed disc as the cover, the rainbow from the grating material |
| **Cassette** | Compact Cassette | | Reels turning, tape running over the heads, the J-card as the art; the most kinetic |

**More readers** join when they earn it on motion and visuals (owner, 7 October 2026). Candidates from the media studies: UMD, floppy, SD and other cards (a calm card-scanner reader, art framed, no motion), DAT, VMU. Each is judged as a study first.

**Screen modes, on every reader.** Each reader carries a screen. The measurement views that were faces become modes of that screen, drawn in the chosen screen style (the screen studies):

| Mode | Was | What it shows |
|---|---|---|
| Now playing | Sleeve's metadata | Title, artist, album, position, signal format |
| Meters | Needle | Two VU meters with engraved scales, true 300 ms ballistics |
| Scope | Scope | The vectorscope (stylus path rotated 45° on the turntable), phosphor-style persistence |
| Spectrogram | Plate | Constant-Q spectrogram over the track's length; the whole track on replay, from cache |
| Loudness | Instrument | LUFS (M/S/I), true peak, loudness range, correlation, spectrum, signal format |

**Paused** is a state of every reader, not a face: the medium stops (a disc with its art upright), the screen shows full metadata, zero motion.

**Editions.** Every medium has editions (basic, premium, gold, set by your own listening; details from artist data). Vinyl's editions are its pressings (4a). MiniDisc editions: design/media/minidisc_editions.py and minidisc_edition_studies.py.

### Disc renderer specifics

- One disc per track. A 4-minute track is about 133 revolutions at 33⅓ rpm; at 4K that is roughly 4 px per groove.
- Groove appearance is driven by per-angle band energy and L/R balance, using 45/45 geometry (lateral = L+R, vertical = L−R). It is an accurate envelope, not the literal waveform, which is far below pixel scale. Only the Scope shows waveform-level motion.
- Fixed wedge of anisotropic reflection; the disc turns under it at a true 33⅓ rpm.
- Per-pixel rotational motion blur on the artwork, proportional to radius.
- Rotation is state: spin-up under one second on play, coast to upright on pause.

## 4a. Pressings (special-edition vinyl)

Each album is pressed in its own vinyl, the way special editions are. The pressing is the material of the disc; the groove, label and motion are unchanged. Applies to the Turntable reader. Edition tiers from the play log unlock the variants (Phase 4).

**Variants.**

| Variant | Look | Colours used |
|---|---|---|
| Black | Standard lacquer black | none |
| Solid | Opaque single colour | 1 |
| Translucent | Tinted clear; the platter shows through; light scatters inside | 1 |
| Clear / smoke | Untinted or grey translucent, optional opaque wisps | 0–1 |
| Neon | Fluorescent; appears self-lit in Night | 1 |
| Marble | Two colours folded together | 2 |
| Colour-in-colour | Inner disc of one colour inside a ring of another | 2 |
| Split | Halves or thirds in different colours | 2–3 |
| Splatter | Base colour with streaked droplets | 2–3 |
| Picture disc | Artwork across the whole disc (the existing `label_size` at maximum) | artwork |

**Colour source.** Extract a palette from the artwork by clustering in OKLab: dominant, secondary, accent, plus a neutral. The pressing takes its colours from this palette. The instrument itself stays neutral (3c).

**Assignment.**
- *Automatic and deterministic.* The variant and its exact pattern are seeded from the album's identity, so an album is the same physical record every time, on every restart. All tracks of an album share the pressing.
- *Chosen from the artwork's character.* Near-monochrome art gives black, clear or smoke. One strong hue gives solid, translucent or neon. Two strong hues give marble, colour-in-colour or split. Many hues give splatter.
- *Rarity.* A `special_edition_rate` parameter sets how many albums get a non-black pressing. Default 40%, so coloured records stay special.
- *Manual.* Any album can be re-pressed by hand from the tuning panel and pinned. A "pressing plant" view exposes every material parameter, and custom pressings save as JSON presets.

**First play.** Until a track is fully analysed, the disc is plain black; once cached, later plays show the pressing its edition allows. (The cutting-lacquer visual was dropped with the Lathe concept.)

**Material accuracy.**
- Patterns follow how records are actually pressed: a puck squeezed outward from the centre. Marble and splatter are generated with a radial flow field, so streaks run outward and fold; they are not generic noise.
- Translucent and clear vinyl use a cheap subsurface approximation: softer groove contrast, a brighter rim, and the platter and its rim light visible through the disc. In Night the rim arcs light translucent pressings from beneath.
- Opacity, tint density, scatter, pattern scale, streak length, droplet count and fluorescence are all registry parameters.
- The groove reflection wedge stays readable on every variant; reduce pattern contrast under the wedge if needed.

**Calm.** A patterned disc turning at 33⅓ rpm is far more active than a black one. A split disc sweeps a hard colour boundary across the screen every 0.9 s.
- Each pressing has a measured *angular contrast* (how much it changes around the circle). Radially symmetric variants (solid, translucent, neon, colour-in-colour) score zero.
- The stimulation budget from 3d applies. If a pressing exceeds it, the renderer lowers the contrast between its colours until it passes, and automatic assignment in Night prefers low-angular-contrast variants.
- Rotational motion blur applies to the vinyl pattern as it does to the label.
- Neon on a near-black body is the worst case for mini-LED blooming; cap its peak luminance.

**Checks.** The same album produces a pixel-identical disc across restarts. Palette extraction returns the same colours for the same artwork. Every variant at default settings stays inside the stimulation caps. Frame time stays under 8 ms at 4K with the most expensive variant.

## 4b. The pressed disc (MiniDisc and CD)

An album ships as a pressed disc, whose pits run only as far as the programme. The recorded band ends at the radius the album's length reaches, r = sqrt(r0² + (r1² − r0²)·t / t_full), with a faint ring at each track gap, so no two albums' discs look alike. The band's colour is a reflection grating, d·|(L+V)·r̂| = mλ at the 1.6 µm track pitch, rendered in real time by design/media/grating.js.

## 5. Phases and acceptance checks

Each phase ends with checks that can fail. Do not mark a phase done on self-report; show the evidence.

**Phase 0 — Skeleton**
- App launches full-screen on the TV at Windows start with no prompts.
- A debug face shows live L/R level, track metadata and artwork.
- The full tuning system from section 3b is working against the debug face: registry, live panel, presets, capture and replay, hot reload.
- Check: a 1 kHz sine at −18 dBFS reads −18 dBFS ±0.1. Skipping a track in Spotify updates metadata within 1 s.

**Phase 1 — The Turntable reader (was: Instrument renderer, Cover and Sleeve)**
- Build the full instrument from section 3c in Night and Lit states, with the motion rules and checks from section 3d.
- Check: rotation measured from a screen recording is 33⅓ rpm ±0.5%. Pause stops with art upright. No visible judder at the rim. Frame time under 8 ms at 4K.

**Phase 1 gate (owner, 10 October 2026).** The Turntable's design is chosen through one more concept sprint (Turntable only) from the kept concepts (Grand complication, Meridian, Broadside). Milestones 5–7 of `docs/phase-1-plan.md` are then re-planned for the live 3D renderer: model the chosen design in Blender, export glTF, display and detail, track-change choreography and the paused state, acceptance.

(Phase order revised on 10 October 2026, after the readers, modes and editions decisions. The former Phase 2 Lathe visual is dropped as a hero (owner dropped the Lathe concept); its cache becomes the foundation below.)

**Phase 2 — Listening data**
- *Analysis engine and cache:* per-track features computed once from the loopback and stored (EBU R128 momentary and short-term series, true peak, constant-Q spectrogram, chroma, onsets and novelty, mid/side and correlation, the groove envelope for vinyl). Replays read from the cache.
- *Play log:* local only. Per-track plays with timestamps, skips and completions. It sets edition tiers and feeds Almanac, Set list, Shelf, Archive and Discography.
- *Metadata services:* MusicBrainz (release groups, credits, artist area), Cover Art Archive and LRCLIB, each cached on disk, rate-limited, never called during playback, and never blocking a frame.
- *Scope checks* move here as analysis checks.
- Check: integrated LUFS on EBU R128 test signals within 0.1 LU; VU reaches 99% of a step in 300 ms ±10%; a mono file gives a vertical Scope line and an out-of-phase file a horizontal one; the second play of a track has its full analysis from second zero; metadata hit rates measured on the owner's library and reported.

**Phase 3 — Modes and control**
- *App sections:* **Readers** (the album as its medium), **Now playing** (the track as information) and **Enhanced** (modes built on the listening). One navigation model across them.
- *Control:* command endpoint live (`section`, `reader`, `mode`, `screen` and transport commands); Surface Dial mapped (rotate within a section, press-and-rotate across sections, press for play/pause).
- *Screens:* the kept screen styles from the studies become real styles in `src/gpu/screen.ts`; the reader screen modes (Now playing, Meters, Scope, Spectrogram, Loudness) render in them.
- *First modes:* Label, Liner and Grain (Now playing); Nocturne as the idle and late-night state (webcam room light per `docs/ambient-light-scope.md` when enabled).
- Check: every command works with the app unfocused and another window in front; a section switch completes within one second; Nocturne never reaches pure black and never bands.

**Phase 4 — The other readers, editions and pressings**
- MiniDisc, CD and Cassette readers, each from a kept concept chosen through a sprint (design gate), built on the existing media models (`public/models/*.glb`) and the grating material.
- *Editions for every medium,* tiers set by the play log. Vinyl's editions are its pressings (§4a), reconciled: the artwork chooses the variant; the edition tier unlocks it (basic black, premium coloured, gold special).
- Check: frame time under 8 ms at 4K with the most expensive edition; media motion follows the audio clock (3d); the same album renders the same disc across restarts.

**Phase 5 — Enhanced modes**
- The kept enhanced modes, each built on Phase 2 data: Long exposure and Archive, Score, Almanac, Atlas, and the keeps of modes sprint two.
- Check per mode: its data fallback renders complete; it stays inside the stimulation caps.

**Roadmap, not in this build**
- *Optional online module* (the app is complete without it): Spotify Web API sign-in for playlists (context, order, cover), popularity for editions, and "switch album"; concert dates (Bandsintown or setlist.fm) for Itinerary.
- Voice: Amni calls the command endpoint. Nothing else is needed for transport and mode commands.
- Collection views (Shelf, Archive, Discography) replace the earlier "album view" idea.
- Atmosphere explorations and the visual ambitions below (see "Roadmap: atmosphere and visual ambitions").

## 6. Known caveats to verify early

- **Spotify volume normalisation must be off** and Spotify's own volume at 100%, or every loudness reading is wrong. Detect implausibly uniform loudness across tracks and show a hint.
- **Loopback and system volume:** confirm whether the endpoint volume affects the captured level on this device. If it does, compensate using the endpoint volume value.
- **Device format:** set the output device to 44.1 kHz / 24-bit in Windows for a locked path; the app only reports this, it does not change system settings.
- **Mini-LED tuning:** final stroke weights and ground luminance must be judged on the TCL itself, from the chair, in the dark.

### Roadmap: playlists (owner, 7 October 2026; to revisit)
- **The gap:** Windows media sessions report the current track only, not the playlist it came from. The playlist name, its order and its cover need the optional Spotify Web API module (the `context` of the currently playing item; the queue endpoint). Without sign-in, a run of tracks from different albums is the only hint.
- **The question to design:** an album is one medium, but a playlist mixes albums. Options to study as concept cards: a playlist always plays on a recordable medium (a mixtape cassette or a recordable MiniDisc whose label is set from the playlist's name and track list); the medium swaps per track; or the playlist's own cover becomes the art.
- **Data model:** each track keeps its own album, art and editions; the playlist adds a name, an order and a position, which the reader's ledger or track scale can show.

### Roadmap: atmosphere and visual ambitions (owner, 16 October 2026; part of the end goal)
Bookmarked as where the look is headed; each is weighed realistically (cost, frame budget, power and heat on an always-on display, how it reads from the chair) before it is built, as the Unreal spike is.
- **Light that behaves:** every glow lights, shadows and reflects in its surroundings, moving parts included (standing requirement; see the Unreal spike).
- **Caustics, even approximated:** the bright patterns glass and acrylic throw onto the plate (the frosted ring, the gel capsule, lenses). Real-time caustics are not available in mainline engines; approximations (projected caustic textures driven by the light and the object) are acceptable, checked against path-traced stills.
- **Glass that moves:** refraction that bends what is behind it, animated (the capsule wobbling with the level, a lens swelling, a ripple across a pane); rough refraction for true frosted acrylic.
- **Special finishes:** thin-film iridescence (lens coatings, soap-bubble sheen), clear coats, anisotropic brushed metal, light through thin translucent plastic, layered paints.
- **Atmosphere, a jazz club or hi-fi bar at night:** dust motes drifting through a light beam; a faint haze that catches the ring's glow (volumetric light); smoke, occasionally and never constantly. To be explored as its own concept sprint ("atmosphere explorations"): when it appears (Night, Nocturne, late hours), how much, how it reacts to the music, and the stimulation caps it must respect.
- **Film finish and HDR:** lens-true bloom, subtle grain, grading; native HDR output on the mini-LED so glows and glints sit far above paper white.
- **Fine detail as geometry:** engraving, knurling and perforations as real geometry rather than textures.
