# Roadmap: parked for later

Findings and ideas set aside so the current phase keeps its focus. Each entry
says what was learned, and when it becomes worth doing.

## Rendering quality (parked 18 October 2026, during the Phase 1 model pass)

- **Anisotropic shading is inert in this project.** A plain grey metal
  material at anisotropy -1 and +1 renders identically on the record
  (mean pixel difference 0.001-0.002): with Nanite on or off, with Lumen
  reflections on or off, `r.AnisotropicMaterials` 1, Substrate off. So it is
  neither our material nor Nanite. It blocks the root fix for the groove moire
  (the averaged radial sheen) and brushed metals. Candidate fix: enable
  Substrate, which renders anisotropy natively.
- **Flickering black ring at the platter edge** (owner, 18 Oct). Measured on a
  still platter: single pixels on the bright band at r about 167 mm (the old
  frosted ring and bezel) drop from about 210 to 26-75 for one frame.
  Flipping pixels in that band, out of 229,632:

  | Run | Flipping pixels |
  |---|---|
  | FSR 4 (baseline) | 10,211 |
  | TSR at the same resolution | 1,261 |
  | FSR at native resolution | 13,527 |
  | Shadows off | 16,952 |
  | Lumen off | 10,751 |
  | FSR auto reactive mask off | 12,823 |
  | De-dither off | 13,029 |
  | Reflection hit lighting off | 13,379 |
  | Night state | 12,660 |
  | Stencil reactive mask on the ring | 12,475 |
  | Ring pulled 0.3 mm off the coincident walls | no fix |

  So the cause lives in FSR 4's handling of that band. TSR is no answer: it
  flickers 20x more over the whole frame. Remaining suspect: invalid shading
  values (NaN) from the old plate meshes, which TSR filters and FSR passes
  through as black. Re-measure after the Substrate switch and after the plate
  panels are rebuilt.
- **Groove filtering through anisotropic roughness** (alpha^2 += spread x slope^2)
  is the textbook fix for sub-pixel grooves. It is blocked by the item above.
  For now the grooves are drawn at a pitch the screen can resolve
  (`render.groove_fade` 1, `instrument.groove_min_px` 2.5).
- **Residual moire at grazing angles.** In the oblique hero view there is a
  little moire at the far rim. The TV view is top-down, so this matters only
  if the camera ever tilts.
- **"Living" grooves.** Real records glint as they spin because groove
  modulation varies around the circle. Our grooves are rotationally symmetric,
  so a filtered record looks still. Idea: angular variation of the wall slope
  in loud passages. Worth doing after the model pass, judged on the TV.
- **Other graphics glitches** the owner saw on Ultra (to be captured on video).
- **Tuning the other graphics tiers**, and checking power and fan noise.

## Turntable design ideas (owner, 18 October 2026; after lighting, materials and physics are correct)

Ideas from noticing less obvious connections, to explore as concept cards
(several visual executions each) before any modelling:

- **Night light on the arm head**: in Night, a light on the headshell that
  picks out the record's bridges (the land between grooves) and the passage
  being played.
- **The arm pivot's 1-6 scale as time remaining**: the numbers around the arm's
  rotation origin read the song's remaining time, like a manual gauge.
- **Night lighting as design, not a fix** (owner, 18 October 2026): in Night the
  record, platter and arm vanish inside the ring (room ambient 0.06 is too
  weak). Don't just raise the ambient: treat it as a chance for lighting
  effects true to a dark room. Explore as concept cards with the arm-head
  light idea above.

## Body form and staging (parked 18 October 2026)

- **The white body reads flat:** measured, a plain panel stays at 220-244 with
  a std of 1-2 under six very different lightings. Flat panels facing a
  top-down camera, 1 mm edges, white high in the tone curve.
- **Body form sprint** (design/body_sprint.py: chamfers, soft volume, terraces,
  floating plate as relief previews). The owner judged it the wrong direction
  for now; don't resume without the owner's steer. The camera question
  (strict top-down vs slight perspective) is open.
- **Colour ground from the album art:** owner-approved staging; coded in the
  driver (compiles), not yet packaged or verified on the TV.

## Parked for the platform phase (owner, 24 October 2026)

The look rounds and reader concepts are parked, not dropped: the Listening
Station Direction Board (https://claude.ai/artifact/BqfSnYGvbEwfaXWZkKveuR)
holds round 1 (colour ground, hi-fi bar, walnut body), round 2 (capsule,
kissa, machine) and four readers (movement, fold, fresnel, glass stack),
with the scripts design/concepts_r2.py and design/readers_r1.py. Resume
them after the base functionality passes its finish line (PLAN.md §1a).

## Bake-off parity, Godot (parked 24 October 2026)

- **Screen renders a static white shape over the dots.** The live dot texture is correct and applied (saved from Godot), yet the frame never changes with it, so Godot is not drawing the material being edited. Ruled out: emission add vs multiply, clearcoat, SSR, other meshes or children using `dot_matrix`. Present since round 1. Update: in Night the screen renders correctly, so the shape appears only with the keys on: most likely a key light reflected in the glossy screen (roughness 0.08, 20 cm light size), not the material.
- **Engine loopback reads -150 dBFS while Spotify plays** (24 Oct), so the gel meter shows empty in every renderer. Check the Windows output device.
- **Godot Lit background is darker than Unreal** (median 43 vs 84). Tripling the ground albedo moved it only 41 -> 46, so the ground is not the cause; unexplained.
- **Godot knob vs arm base:** one room level cannot match both (knob 57, arm base 92 in Unreal); set at 0.03, giving knob 80, arm base 87.
- **Godot platter rim dark** where Unreal's aluminium wall is bright with visible strobe dots. Not the room level, not a reflection probe (once or per frame), not the radial anisotropy. Most likely Lumen reflecting the white plinth in the wall, which Godot cannot do from straight above: an engine capability gap.
- **Record:** Unreal's reads grey (49) from reflecting the room; Godot's is darker (22) with a stronger bowtie. Owner, 25 Oct: Unreal's is right in kind: an uneven bowtie, one lobe brighter than the other, a wide range of highlight and shading ("heartbeat"); see the hi-fi bar reference. Godot's equal keys give a symmetric bowtie. After the TV session.
- **Godot chrome reads near-black** (27 Oct) once screen-space reflections are off (they smeared and ghosted it). A reflection probe, a reflections-only studio sky and a pale lower sky barely change it (pillar 31.6 -> 36.3 at 5x sky): most likely SDFGI supplies the reflections. A Godot reflection gap for the bake-off verdict; Unreal's Lumen handles it.

## New turntable from scratch (owner, 27 October 2026)

The fidelity push on the Plate stopped: "we're finicking with a lot of little things". The owner is not sure this turntable is the design they will accept. What stays: the record (its groove material, uneven bowtie, per-song pressing) and the freedom for everything else to change dramatically. Next: design the turntable we really want with the idea-pass method, nuanced and detail-oriented.

Carry into the new design brief:
- **Night ring light must be continuous**: individual point lights read as "amateur and poor level of craft" (owner). Use an emissive surface lighting the object (GI or a light shaped like the ring), never visible discrete sources.
- Lessons from the Plate in Godot: screen-space reflections smear chrome; chrome needs something to reflect; Godot's light size over-widens highlights; HDR works on D3D12; the lamp tinted by the cover's colour; ribbed glass.

## New turntable: parked from the Night build (5 November 2026)

- The base layer (16B) glows but does not light the ground under the floating slab: Godot emissive surfaces cast no
  light without SDFGI/GI. Options: a soft area-like light under the slab (no visible source), or GI on.
- Paint-filled engraving is flat ink (Label3D); the V-cut edge highlight (13E) needs a normal-mapped legend texture.
- Screw sockets are dark discs, not Torx stars; the tower cue ring (15D) is not drawn yet.
- Windows output is 48 kHz; CLAUDE.md asks for 44.1 kHz (the spec column reports what the system really runs).
- Frame rate (5 Nov, corrected): the "~52 fps" was mostly the old built-in face running in Station's window on the
  same GPU, and its stats overwriting the turntable's (owner spotted the two instances). With it stopped (0.2.3):
  Night 148 fps (GPU 6.4 ms), Lit 99 fps (GPU 9.6 ms). Lit's cost is likely its shadowed omni lights (lamp + two
  keys, six shadow passes each): try spots / a directional key to reach 120+ in Lit.
- Lamp dome / Lamp key variants (17L/17M) and Play's gestures need a body rebuild and clickable controls.
- The strip's letters use the 5x7 driver set, not Doto (Doto needs rasterising into the dot grid).

## Parked from the one-window work (17 November 2026)

- **The player always starts full screen.** `--windowed --resolution 1920x1080` is ignored (the project's mode 4,
  exclusive full screen, wins), and setting windowed mode from the script at start (DisplayServer or the Window
  node, after 1 or 30 frames, HDR on or off) leaves `window_get_mode()` at 4 and the size at 3840 x 2160. Not
  caused by HDR. Untested: whether key F leaves full screen, the Vulkan driver, mode 0 in project.godot with the
  script entering full screen instead.
- The settings sheet is Station's panel in a window owned by the player (key P, Escape closes). Its layout is the
  old panel's; the panel redesign (review item 35) replaces it.

- After the Unity baked-finish round is reviewed: Caged deck believability passes (who/where/community, how it is made, functional necessity, material physics, photographic context), per the universal "From concept to 3D" checks. Parked 18 Nov 2026 by the owner until the new graphics are judged.

- Live route (Unity, Caged deck): grey veil on the screen glass. Parked 19 Nov 2026 after four wrong theories. Measured on the top view, screen patch in display values: benchmark 65; live 147; without the glass 90; glass at one smoothness 0.97 -> 147, 0.5 -> 109 (smoother = more veil); traced reflections off on the glass -> 172; room light off -> 172. Ruled out: unlit panel dots emitting (fixed anyway), baked smudge roughness, the room. Not yet tried: glass as an opaque clear-coat on the panel instead of a transparent part; HDRP recursive rendering for the glass. Trims left in DeckScene.cs: LS_NOGLASS, LS_GLASS, LS_GLASS_SSR, LS_SKY.
- Live route: the aluminium dial reflects hard-edged shapes where the benchmark shows soft bands; the Bar Lamp cone falls off differently (12 % off even at the best strength). Both parked with the veil.

## Build routes (parked 19 November 2026 by the owner, after the "ways to build" boards)
- Boards: docs/ways-1/ (verdicts.md lists the eight links). The owner found them "not really what I was looking for"; the "how I'd build it" part did not come across.
- Finding that stands: route A (Cycles layers mixed live) is already proven on the Caged deck (0.26 % off the still at 4K, 538 fps, 0 flicker; star-fi-20) and runs in a browser page (docs/ways-1/a-layers.html, 1.8 ms a frame at 1280 x 720 on integrated graphics). It has not been applied to the turntable.
- Live routes measured on the deck: C 5.59 % / 6.7 fps, D 5.20 % / 4.4 fps, D + FSR 2 16.6 fps. Bakery (Unity lightmapper) cannot bake on AMD.
- Revisit when a device is ready to leave Godot; show it as one object built each way, animated, or as a step-by-step walkthrough (owner's options, not yet chosen).

## Pixel studies (active visual track from 19 November 2026)
- Round 1: docs/dots-1 (six studies). Round 2: docs/dots-2 (36 new studies on six boards, plus round 1 on the same shell; links in docs/dots-2/verdicts.md). Every study has the true-black switch and names its pixel rule.
- Live audio works (19 Nov): the engine streams raw PCM on /pcm and serves the boards on /dots/; the page computes its own spectrum from the samples. Still to do for the platform: the shared signals computed once in the engine (finish line item 4), so readers stop doing their own analysis; and the reader contract (item 6). Nothing has been judged on the TV yet.
- For the owner to rule on: Sequin record (turning glints are flicker), Domains (shimmers when hot), Comb clock (deliberate moire).

Round 3 (19 November 2026, docs/dots-3): round 2 verdicts were 14 kept of 42 (docs/dots-2/verdicts.md). Owner's brief: complement the music, do not distract; colour, atmosphere, album cover as colour source. 18 studies on three boards (Colour, Atmosphere, Hybrids), all coloured from the cover through a five-colour palette. Engine gained `/art`. Open: covers with little colour give greyish palettes (no saturation control yet); palette extraction belongs in the engine with the other shared signals (finish-line item 4).
Round 4 (19 November 2026, docs/dots-4): owner called round 3 too safe. 12 studies on Consume and Extremes boards; the cover is material (burned, melted, collapsed, sand on a Chladni plate, cyclic war, palimpsest of the evening). Shatter is below 60 fps at 4K while in flight (49): needs a cheaper shard lookup if kept.
Round 5 (19 November 2026, docs/dots-5): 32 studies on eight boards built from the four that landed (spiral, phosphor, pinhole, record), combined, new objects, improvisers, and type from researched precedents. See docs/dots-5/verdicts.md.
Round 6 (19 November 2026, docs/dots-6): Readout board, five studies showing all wired track information (title to session) in Doto + Rewind figures, one dot per element. Key, chord and tempo are estimated in the page; they belong in the engine's shared signals (finish-line item 4).
Round 7 (19 November 2026, docs/dots-7): refinements of the 13 kept studies, one board each (kept + 2 refinements). See docs/dots-7/verdicts.md.
Round 8 (19 November 2026, docs/dots-8): 11 dimensional illusions (glass, liquid, surface, space) over kept scenes. See docs/dots-8/verdicts.md.
Atlas (19 November 2026): docs/atlas (build.py, thumbs/), published https://claude.ai/artifact/LgBQF2kB55kEdrrcEu1gH2. 166 studies over 9 rounds, 33 kept; observations, hypotheses H1-H4, next experiments E1-E6.
Round 10 (19 November 2026, docs/dots-10): one instrument, evening, finishes, harmony, phenomena; 18 studies. Round 9 verdicts in docs/dots-9/verdicts.md. See docs/dots-10/verdicts.md.

Pixel exploration PARKED (20 November 2026) after round 10 by the owner: circling, no visible end point. Final keeps: Instrument and Evening rings (round 10), plus the round 9 keeps (docs/dots-9/verdicts.md). Overview: docs/atlas (https://claude.ai/artifact/LgBQF2kB55kEdrrcEu1gH2). Live audio for boards (/pcm, /dots, /art in src-tauri/src/server.rs) stays available.
Milestone chosen 20 Nov 2026: ship the Instrument face to the TV as a beta (docs/milestone-instrument.md).

Native to this screen, round 1 (20 November 2026, docs/native-1): one board of eight studies, one per native property of the TV (single pixels, real black, light above white, refresh strobe, life size, falloff, lamp in the room, tonight). Keeps feed the Instrument beta. Published https://claude.ai/artifact/2gLT8WUgPj3ZrcQoUMJ7jX.

## Full-size album covers (parked 27 November 2026)
- Windows gives Station a 300 px cover. The kept cover label (irregular dots, one per 2 x 2 cell) needs about 390 cells across at 4K, so 300 px is close to enough; a full-size cover would sharpen it slightly.
- Tried on the boards: Apple's public iTunes catalogue (artist + album), accepting a candidate only when it matches Windows' own cover by eye (32 x 32 mean difference under 12). It found 4 of 6; it sends each song's artist and album out of the house, so it needs the owner's yes before it goes in Station. Script: the board's hires.py approach (docs/cover-1).

## Setup wizard and built-in updates (owner, 28 Nov)

- **Setup wizard, first run:** ask everything up front, so nothing interrupts the listening later:
  - camera access for Dim with the room (0.3.12 already allows the face's own camera without a prompt);
  - which screen; the player's crossfade; the Dial (including Windows' wheel settings);
  - smart lamps; start with Windows.
- **Update in place:** an "Update" action in Station that installs a newer build over the running one, without uninstalling. Options:
  - keep settings (the default);
  - clear previous installations' data.
  Tauri's updater plugin covers signed update bundles. For local builds, a "check this folder" source is enough to start.
  Note: today's NSIS installer already installs over an existing version without an uninstall. The wizard should say so.
