# Phase 1 — Instrument renderer, Cover and Sleeve: build plan

Scope (PLAN.md §5): the full instrument from §3c in Night and Lit, with the motion rules and checks from §3d, driving the Cover and Sleeve faces. Pressings are Phase 2b; the signal-cut groove and its cache are Phase 2.

## The instrument, from the references

Top-down plinth built from modular panels on a grid with hairline part lines (03, 09). Platter left of centre, near full height. Tonearm pivot upper right of the platter, on a turned bearing plate with an engraved scale (04). A pill-shaped black-glass display window with a dot-matrix readout and a dial below it, upper right (03, 07). Concentric machined ridges as surface texture (05, 06). Visible fasteners with concentric machining (06). Night state: body nearly black, light carried by the platter rim arcs, the dot-matrix and one red point (10). Brand marks from the references are not reproduced.

## How it renders

- **Two layers.**
  - The static body (plinth, panels, fasteners, ridges, engraved labels) is rendered once into a cached `rgba16float` texture, and again only when a parameter, the light state or the colourway changes.
  - The moving parts (disc, label, tonearm, emissives, dot-matrix) are drawn over it every frame.
  - This is what keeps 4K under 8 ms.
- **Every part is a 2D signed-distance shape with a height profile.** Normals come from the height, lit by one large area light, with contact occlusion from the height field (§3c). Edges are anti-aliased analytically.
- **Artwork becomes a texture.**
  - The label is drawn from a polar copy of the artwork with prefix sums along the angle. Rotational motion blur is then an exact box integral over the frame's exposure in two lookups: analytic, not sampled (§3d).
  - Blur length scales with radius automatically.
- **Rotation comes from the audio clock** (engine `clock_s`), interpolated between analysis frames, never from frame count.
- **Motion is simulated bodies on the existing fixed-step loop** (`motion.ts`): platter (torque-limited spin-up, friction coast solved to land the label upright), tonearm (cue lift, swing, damped cue-down, inertial seeks), light (raise and lower over seconds), dot-matrix (per-dot response with stagger).
- **Tonearm geometry is real.**
  - *Pivoted:* effective length, pivot-to-spindle distance and offset angle, so the arm angle follows from the groove radius.
  - *Linear:* a carriage along the radius.
  - *None:* the red playhead mark on the groove.
  - Track position maps to the groove radius between lead-in and lead-out. The plinth layout swaps the arm mount for a panel when the arm type changes, so nothing is left orphaned.
- **Colourway:** for now, one tint from the artwork's mean colour in OKLab, crossfaded in OKLab over seconds. The full palette clustering arrives with Pressings in Phase 2b and replaces it.
- **Every value is in the registry.** That includes layout grid, part dimensions, materials, light, physics constants and stimulation caps. The literal lint stays on.

## Milestones (each ends with a look on the TV from the chair)

1. **Skeleton and timing.** Instrument face, static-layer cache, artwork texture upload, GPU pass timing via WebGPU timestamp queries, shown in the panel. Plinth panels and the platter as flat shapes. *Measured:* GPU ms per frame at 4K.
2. **Platter and disc.** Clock-driven rotation, spin-up and coast-to-upright, label with analytic blur, groove surface (pitch, ridges, the fixed reflection wedge). *Measured:* rpm against the audio clock, label angle at rest.
3. **Tonearm.** All three types with their geometry and motion; the plinth adapts. *Judged:* motion quality from the chair.
4. **Light and material.** Night and Lit, area light, bevels, grain, colourway tint and crossfade. *Judged:* look; *measured:* banding (dither) and luminance caps.
5. **Display and detail.** Dot-matrix readout (track, format, state), engraved labels, strobe ring, registration marks, run-out inscription. *Judged:* walk-up detail.
6. **Choreography and Sleeve.** Track-change sequence (about 4 s, one thing moves at a time, rapid skips collapse), the Sleeve face on pause, stimulation-budget logging. *Measured:* stimulation caps.
7. **Acceptance.** `scripts/phase1-check.mjs`:
   - Rotation: reference frames at timed intervals, label angle found by image analysis, then rpm.
   - Upright stop to 0.1°.
   - GPU frame time.
   - A 10-minute soak for dropped frames and p99.9.

## Phase 1 acceptance checks (PLAN.md §5 and §3d)

- Rotation measured from screen captures is 33⅓ rpm ±0.5% (and ±0.1% against the audio clock).
- Pause stops with the label upright, within 0.1°.
- No visible judder at the rim (owner, from the chair).
- Frame time under 8 ms at 4K (GPU timestamp).
- 10 minutes of playback: zero dropped frames, p99.9 under 1.5× the frame period.
- Default presets stay inside the stimulation caps.

## Known risk

The Phase 0 soak dropped 2 frames in 10 minutes on the debug face. Milestone 1 measures this again on the new face before anything heavy is added.

## Owner decisions (5 October 2026)

1. **WebGPU only for the instrument faces.** If WebGPU fails, the app falls back to the debug face, which keeps its WebGL2 twin, and says why.
2. **Groove:** Phase 1 builds the physical groove surface. The signal-cut groove and its cache come in Phase 2.
3. **Layout:** the reference's arrangement (platter left, pivoted arm, pill display and dial upper right, modular panels), designed as our own with every position in the registry and no brand marks.
4. **Check-ins:** at milestones 2, 4 and 7.

## Milestone 4 check-in (5 October 2026)

- **Lit:** "too flat" at first. Separation was raised twice and approved: highlights 2.0, chamfers 8 px, contact shadows 0.85, fill 0.08, gradient 0.55, light at 45°. These are now the defaults.
- **Night:** "body too invisible". Raised to body 0.024 and rim light 0.22 (tentative defaults, not yet judged).
- **Colour:** the owner rejected colour inheritance from the artwork. The instrument and the ground are now neutral (PLAN.md §3c updated). The colourway code is removed.
- **Form:** "it feels childish and cheap". The parts lack the references' craft: fasteners, recesses, engraved labels, a properly formed arm with bearing, headshell, cue lever and rest, layered covers. Lighting and colour tuning stop here.

**Decision:** design the instrument first as a still in Blender, iterating with the owner until the form is right (Claude proposes, the owner judges). Then decide how the app renders it: baked top-down layers relit live, or SDF built to match. Milestones 5–7 wait for that.

## Live 3D (5 October 2026)

The owner approved design v2's direction and chose to render the Blender model live in the app instead of 2D SDF shapes: export to glTF, a WebGPU 3D engine in the face, orthographic top-down. PLAN.md §3c is updated. Next: a spike proving the exported model renders at 4K within the frame budget with the dither and present pass intact, then continued form refinement in Blender.

## Next: materials, lighting and effects (owner, 5 October 2026)

With the 3D face wired, the owner wants a detail-oriented pass on materials and light before more form work:
- physically based materials per finish (bead-blasted, satin anodised, polished, machined, black glass, vinyl)
- contact shadows and ambient occlusion
- reflections (screen-space, environment)
- soft area-light shadows, and ray-traced effects where WebGPU allows
- the face's dither and present pass on the 3D output
- Night emissives (rim arcs) and the red playhead as real emissive materials

Each step is measured against the 8 ms budget and the zero-drop soak.

## Step back: the bigger picture (owner, 5 October 2026)

The owner judged that the work went too deep, too fast into one face without sketching the overall idea. Building interfaces as 3D models in Blender is the right tool and stays; detailed iteration pauses until the whole family is sketched.

New requirements:
- **Themes.** The colours of materials (metals, finishes), lights and the screen's ink are user-customisable: from a royal-blue high-fidelity luxury metal to a "dopamine deco" palette. Materials are defined by role (body metal, accent metal, polished parts, glass, screen ink, emissive, ground), so a theme fills the roles.
- **Speaker grille:** a minimal dot (perforated) grille instead of the wave fins.
- **All faces first:** Cover, Sleeve, Lathe, Scope, Needle, Plate and Instrument are sketched together as 3D blockouts before any one is detailed.

## Blockout review (owner, 5 October 2026)

Sheets: design/renders/sheet_{modular,family,themes}.png.

- **Family: separate instruments.** Each face is its own designed object, not a module in one plinth.
- **Style direction for the whole family:** extremely high craft, "Highcraft", mixed with 1970s science-fiction space-age design. Objects are designed, not assembled.
- **Rethink before detailing:** Instrument (the meter bridge read as dense and generic) and Plate (read like a chart).
- **Themes:** the role system is right. Added roles: controls (knobs, dial, buttons, cue lever), trim and bezels, grille and perforation.
- **Next:** a reference board of the Highcraft x 70s space-age language, for the owner to react to before any modelling.
- **Reference library (5 October 2026):** a living board at https://claude.ai/artifact/3uyaCVXzcTXDq3KoX8gWyz. References live in the page's database (collection `refs`); `design/references.json` is the seed copy kept in git. The owner adds finds and marks keep or drop. Read the library, especially the kept cards and the owner's notes, before every design pass. Sources: Behance, Dribbble, designboom, Wikipedia. Yanko Design blocks automated browsing.
- **CD players** are now a candidate for a future face (owner, 5 October 2026); they have their own section in the library.
- **Screen studies (6 October 2026):** the library page now runs six live screen styles on the same content: phosphor (current), dot matrix, reflective LCD, VFD, labelled tiles, flush-glass graphic. The owner marks each keep or drop (database collection `studies`). The winners become selectable screen styles in `src/gpu/screen.ts`, with every value in the registry.
- **Owner signals so far:** kept precise, graphic, grid-based work (Rams, Revox, Jensen, Teenage Engineering, Designnina tiles, the oscilloscope); dropped glowing single-colour moods (McIntosh blue, Analog Dreams, Verč's filament, the Ricoh low-key render).
- **Owner find, Pro-Ject VT-E (a vertical turntable):** the TV is a wall. Consider reading the Instrument as a wall-mounted turntable seen face-on, with light from above and shadows falling down.
- **Hi-fi listening bars** (jazz kissa and successors) added as the setting the TV lives in: dim, quiet, the record leads.
- **Screen study verdicts so far (owner, 5 October 2026):** keep Phosphor, Reflective LCD and Labelled tiles. Three studies added on 6 October at the owner's request: Tape (after OP–1 field tape mode), Plates (thin line on black: harmonograph, contour sphere, hex dot field) and Grain (Sonnet-style poster). These await verdicts.
- **Owner's image folder integrated (6 October 2026):** 53 files plus 10 attachments (10 duplicates) are now 16 library cards with image galleries, stored as the page's private assets. Patterns: the Nothing Turntable (1) is the anchor (14 images; a top-down plate close to the Instrument layout, and a night ring-light shot); orange is the accent; machined silver and white; tinted translucent glass; perforation and fins; dark tiled screens with big type; single-colour objects.
- **Studies extended (owner request):** besides 11 screen studies (Pill dot matrix and Icon LCD added), the page now has live material studies (8, a three.js specimen), lighting studies (6, including On the wall and Day cycle) and motion studies (4 track-change characters). All take keep or drop verdicts in the `studies` collection.
- **Fidelity (owner, 6 October 2026):** the target is a 4K, 144 Hz HDR panel. Render at full resolution and full frame rate; no simulated low-fidelity artefacts; HDR used for real highlights, not showiness. Retro display languages stay as languages, drawn crisp. To verify in the app: HDR canvas output from WebGPU in WebView2.
- **Removable media as album art (owner idea, 6 October 2026):** beyond the record player, the album shown as the removable medium it could have shipped on, held in a reader with a window, its art turning under glass. Sources: the owner's study folders (Object, Screen, Visual language, Color, Lighting, Material and Motion; 72 unique images and 5 videos, now 15 library cards) and a 27-format timeline (Compact Cassette to the 2026 disc-cartridge concept). The board has 10 live media studies at real dimensions (CD, MiniDisc, cassette, floppy, Zip, Game Pak, SD, UMD, album card, disc cartridge) wearing invented covers, plus colour studies (10 palettes from the owner's folder), a Glass widgets screen study, a Glow in acrylic lighting study and an Insert motion study. Verdicts decide which formats become faces.
- **Studies are sketches (owner, 6 October 2026):** every kept media format is rebuilt as a high-fidelity Blender model before it reaches the app: measured dimensions, real mechanical details (MiniDisc shutter, spring and metal hub plate; UMD shell, window and disc; moulded text, tabs, ribs, screws), PBR materials (tinted transmission, iridescent disc, brushed shutter), baked detail maps, glTF export with the album art as a swappable texture, judged on the TV at full resolution.
- **Media studies continue:** the first ten are a start. Candidates for more format studies: DCC, DAT, Hi-MD, Mini CD single, DataPlay, Memory Stick, Dreamcast VMU (it has its own screen), GBA cartridge, Switch game card, CompactFlash, USB stick, PlayStation memory card, Tonies figure, 7-inch single. New kinds of media study: art placement (where the cover sits on each format), shell colourways per album, packaging (the jewel case or MiniDisc case opening), reader and insertion, and the collection view (a shelf of an artist's albums as media).
- **Media order (owner, 6 October 2026):** 1) a high-fidelity model of one kept format: MiniDisc, UMD or cassette (all three kept); 2) more format sketches; 3) new media study types; 4) the reader blockout. Media verdicts so far: keep CD, MiniDisc, cassette, floppy, SD and UMD; drop Zip, album card and disc cartridge.
- **MiniDisc v1 built (6 October 2026):** `design/media/minidisc_model.py` (Blender 5.2, run headless; `-- export render`, `preview`, `shot=name`) builds the cartridge from named dimensions measured from the owner's reference photos: 72 × 68 × 5 mm, 64 mm disc at (33, 34.8). Measured shell: 72.00 × 68.00 × 5.11 mm (moulded text is 0.1 mm proud of each face); 23,920 vertices. Exports `public/models/minidisc.glb` (4.1 MB) with drivable parts `md_disc`, `md_shutter` (19 mm travel) and `md_label` (material `label_art`, swappable) plus dimension extras. Label art: `design/media/label_art.py`, 1200 dpi. Renders in `design/renders/minidisc/`.
- **MiniDisc v2 list:** the disc's rainbow is a Cycles node effect (angle-dependent grating colour) and needs an equivalent app-side material; the shutter spring is a placeholder wire (the real part is a moulded slider and a torsion spring); shutter lighting in the app should keep it mid-grey; add the clear label variant (art on clear film, disc visible), shell colourways per album, and the open/close animation curve.
- **MiniDisc studies (6 October 2026):** `design/media/minidisc_studies.py` renders the v1 model in 8 shell colourways, 6 materials and 6 lighting setups (Cycles), plus 3 motion clips in EEVEE (open and spin, insert, orbit). All on the board as keep/drop cards. Four more screen studies were added: MD deck, Album map, Liner notes, Media window.
- **Real-time check (6 October 2026):** `design/media/viewer.html` (served by `npm run dev` at /design/media/viewer.html) renders minidisc.glb live with the app's stack (three.js 0.186 WebGPU). Construction, labels, the shutter animation, transmission and shadows hold up. Gaps: the disc's rainbow (Cycles-only shader; needs a TSL grating material), studio environment reflections, ambient occlusion. EEVEE needed per-material ray-traced refraction for the clear shell to render as glass: the app will need the same care.
- **MiniDisc editions (owner decision, 6 October 2026): both, combined.** Your own listening sets the tier (play counts recorded by the app: basic, then premium, then gold for the albums you return to most). Artist data adds details: hometown on the disc rim (MusicBrainz artist area), popularity as a ten-tick meter on the shutter (Spotify's 0–100 popularity score, once a Spotify developer sign-in exists). Monthly listeners are not in Spotify's developer API, so they are not used. What the player already reports to Windows (title, artist, album, art, track number and count) drives the disc print, rim text and label.
- **Edition design (v1):** basic = tinted shell, the cover printed across the disc face with rim text, paper label; premium = smoke shell, track-list label, emblem pressed into the shutter, popularity ticks; gold = dark shell, gold-plated disc with the cover engraved (edges as rougher, darker lines), gold ink on a clear label film, gold shutter. Every tier prints the play count and first-played date in the disc's inner ring and on the spine. `design/media/edition_art.py` and `minidisc_editions.py`; renders in `design/renders/minidisc/editions/`.

### 6 October 2026: MiniDisc v2 and editions on the board

- v2 renders (anatomy measured from photos, wire spring removed) replace v1 across the colour, material, lighting and motion studies.
- Editions (basic, premium, gold) added under MiniDisc studies for keep/drop. Known flaw: the moulded INSERT THIS END overlaps the disc's printed rim text.
- Screen studies: the NTT terminal was rebuilt and a graphic LCD added, both in a new fourteen-segment vector font (crisp at any scale), with ink shadow as on real STN panels.

### 7 October 2026: editions deeper; studies on the specimens; formats, study types, reader

- **Edition studies** (`design/media/minidisc_edition_studies.py`, maps from `edition_masks.py`): nine more editions, three per tier, each traced to a real disc or finishing process. Basic: Crystal (Victor Crystal), Ring window (Maxell XL), Sparkle (Victor PopBeat). Premium: Teardrop window (Maxell GS) with a blind-embossed label, Pearl (Sony Neige) with in-mould ring texture, Hologram foil. Gold: Gold in clear (TDK Music Jack), Shattered chrome (Axia Major Hits), Soft-touch and gold. The first three editions stay.
- **The disc is unique per album:** an album ships as a pressed (pre-recorded) disc, whose pits run only as far as the programme. The rainbow band ends at r = sqrt(r0² + (r1² − r0²)·t/80 min), with a faint ring at each track gap. Telemetry (50.8 min) ends at 26.3 mm.
- **Edition lighting, colour, material and motion studies:** raking on the emboss, a backlit window, a strip on the foil, kissa on gold; ring and crystal shells in three album colours (a dark colour reads near-black in clear plastic: crystal suits light album colours); four shutter finishes; tilt, gold spin and light-sweep clips in EEVEE.
- **Specimen studies, live in three.js:** six materials (ceramic, bead-blasted titanium, chrome, pearl with real-time iridescence, metal-flake paint, soft-touch and gold), five rigs (raking, showroom strip with a RectAreaLight, rim, window blind with a projected spotlight, split gel), six palettes (Neige, crystal orange, black and gold, widget blocks, sage and olive, telephone amber).
- **Format sketches:** DAT, DCC, CD single, Memory Stick, VMU (the cover in its real 48 × 32 one-bit LCD), Switch game card, CompactFlash, 7-inch single.
- **Media study types:** art placement, colourway from the cover (the mean of its saturated pixels), packaging, reader and insertion, collection.
- **Screen studies:** five more (Session, Complications, Modules, Line glyphs, Blocks). The amber terminal is a full-frame 240 × 150 dot matrix drawn in device pixels with an integer pitch (pixel alignment is now a rule for every pixel-grid screen).
- **Reader blockout** (`design/media/reader_blockout.py`): primary forms after the owner's reader references. Bead-blasted plate 120 × 130 × 16 mm, slot in the bottom edge (the cartridge goes in insert end first), round window with a raised bezel over the disc, an oxblood block with the display, a brass knob and two buttons, Torx screws. The cartridge is the clear pre-recorded type so the printed disc turns under the glass.

### 7 October 2026: faces become readers (owner decision)

- The seven faces are replaced by **readers**: a device that reads one medium. Core readers: **Turntable** (vinyl; absorbs Cover, Sleeve, Lathe and Pressings), **MiniDisc**, **CD**, **Cassette**. More readers join when they earn it on motion and visuals (candidates: UMD, floppy, SD and cards as a calm scanner, DAT, VMU).
- The measurement views become **screen modes on every reader**: Now playing, Meters (was Needle), Scope, Spectrogram (was Plate), Loudness (was Instrument). Paused is a state of every reader. PLAN.md §4 and §5 are updated; the command endpoint uses `reader` and `screen`.
- **Real-time disc grating** (design/media/grating.js, TSL): the rainbow from the grating equation at 1.6 µm pitch, the pressed band ending at the album's length, track-gap rings. Live in design/media/viewer.html; visible through the clear shell and moving with the view. Not yet measured: frame time at 4K. Known artefact: white speckles on the shell's edges in the WebGPU viewer (the clear shell, not the disc).
- **Reader blockouts, set two** (design/media/readers.py): Clear (clear shells, SYITREN, CA-T), Plate (Nothing Turntable, Beogram bridge), Blocks (modular toys), Scanner (the card-scanner recording), Monolith (PP-1, SL-10, Beogram). A clear wall thinner than three bevel widths folds over itself and renders black: keep bevels under a third of the wall.

### 7 October 2026: Cassette and CD at high fidelity; their readers

- **Cassette** (`design/media/cassette_model.py`, labels `cassette_art.py`): 100.4 × 63.8 mm (IEC 60094), anatomy measured from a straight-on photo of a clear TDK D90 (Wikimedia Commons) at 14.8 px/mm: screws, hubs 42.5 mm apart (the IEC value; the photo read 43.6, likely lens distortion) with six-tooth bores and slot rings, leader clips, packs, reference holes, tab cavities, ribbed head area and trapezoid, capstan, side and head openings, felt pad, spring and shield, guide rollers. The packs follow area conservation, so each hub turns at v / r. Clips: play at 4.76 cm/s, and a side in six seconds. Export `public/models/cassette.glb` (2.9 MB).
- **CD** (`design/media/cd_model.py`, art `cd_art.py`): 120 mm, 1.2 mm, 15 mm hole; hub rings measured from a read-side photo (14.0 px/mm); programme r 25–58 mm at constant linear velocity, so Telemetry (50.8 min) ends at r 50.05 mm. Label print leaves a silver band where the metal's rainbow shows. Jewel case 142 × 125 × 10.4 mm with tray, 12-tooth rosette, ribbed spine, four booklet tabs, booklet and inlay; logos left out. Export `public/models/cd.glb` (7.3 MB with WebP textures; 30 MB with PNG).
- **Readers:** cassette: Deck (Revox, Nakamichi, piano keys; VU meters), Pioner (the white cassette deck reference), Ring (CA-T). CD: Turntable (Vivia), Sandwich (SYITREN RM1), Wall (Fukasawa, MUJI). Script `design/media/readers_media.py`.
- **To refine:** the CD rosette's teeth (real ones are thin sloped fingers); the cassette edge close-up's focus; clear media read dark on a near-black floor (use a mid-grey floor for media shots; inside a reader the reader body is the ground).

### 7 October 2026: readers from the owner's references (owner direction)

- **Owner feedback:** the first cassette and CD readers mimicked real products (Revox/Nakamichi, Vivia, CA-T, SYITREN, MUJI) and read as boring; the CD turntable duplicates the real turntable. "Pay a lot more attention to references that I've provided and kept." The verdicts agree: the MiniDisc readers kept were all drawn from the owner's images; the dropped ones came from real products.
- **Rule:** every reader starts from a named owner image and keeps its form, colour and ground. Measured accuracy applies to the media only.
- **New readers** (`design/media/readers_ref.py`): CD: Octagon (the white-and-violet octagonal player, arcs of light per track round the disc), Pocket (the saffron player with the red module), D (the D-shaped reader recording). Cassette: Gradient (the pink-to-lavender player), Recorder (the charcoal-and-orange recorder), Silver (the silver sci-fi recorder, porthole and pill windows over the hubs). Pioner and Deck stay.
- **Window shapes** (owner note on the teardrop): porthole, pill, octagon and D windows, each from an owner image, on the premium graphite edition. The label and shutter cover most of the disc, so the windows live in the clear upper right.

### 7 October 2026: readers as hybrids (owner direction)

- **Set four** (`design/media/readers_ref2.py`, art `reader_art3.py`): six more readers, each from an owner image not used before: Bowl and Column (CD), Sampler and Salmon (cassette), Glow and Orange (MiniDisc).
- **Owner direction:** cross any references, not only those about the medium. Forms, materials, lighting, devices and mechanisms combine freely, aiming for readers that are beautiful, clever, authentic and full-featured. This applies to every reader. Each design names the sources it crosses.
- **MiniDisc hybrids** (`readers_ref3.py`): Tiles, TM, Field, Terrazzo, Lightbox, Breadboard.
- **Turntable hybrids** (`readers_ref3.py`): Halo (Nothing plate × frosted acrylic × light ring), Crater (blue bowl × linear-tracking gantry), Terrazzo (stone and chrome × sampler tiles × VU), Lantern (backlit window × vertical turntable, face-on), Cobalt (one colour × fins × dot-matrix levels), Toybox. The record is the instrument model's turned 12-inch profile with a pressed label (`rd_tt_label.png`).
- **CD and cassette hybrids** (`readers_ref4.py`, art `reader_art4.py`): Dial (Swiss railway clock: the disc is the face, one index per track), Prism (tinted glass × titanium × strip light × phosphor scope), Totem (Brionvega Totem wings in orange lacquer, VFD), Algol (Brionvega Algol in red lacquer, pillowed glass, scope), Lagonda (black glass dash, red LEDs, touch keys), Monolith (2001 slab, HAL's eye as play).
- **Studio:** the light rig and floor now scale with the reader's size; at MiniDisc scale, big readers saw the lamps.

### 7 October 2026: concept sprints replace render-first ideation (owner decision)

- The rendered blockouts were "okay but not excellent". Ideation now starts as **concept cards with flat top-down thumbnails** (`design/concepts.py` writes the board's Concepts section). Each card has a hook, its hero moment, the trick, and the references it crosses; the media are drawn to real size. The owner keeps or drops; only kept ideas go to 3D. A live three.js remix bench may follow once this process works.
- **Sprint one:** 31 concepts. Turntable: Orrery, Lathe, Sundial, Grid wall, Binnacle, Comb, Mirror pool, Crank. MiniDisc: Carousel, Specimen, Dispenser, Cartridge, Seismograph, Glyph, Rangefinder, Ledger. CD: Sun catcher, Fresnel, Jewel case, Turbine, Honeycomb, Pedestal, Poster, Glass stack. Cassette: Reel-out, Exploded, Reel wheel, Deco case, Graticule, Conveyor, Pinwheels.
- **Sprint one verdicts:** kept Rangefinder, Deco case, Conveyor, Exploded, Fresnel, Glass stack, Grid wall, Jewel case, Ledger, Comb, Orrery, Pedestal, Poster, Reel-out, Reel wheel; dropped Binnacle, Carousel, Crank, Graticule, Dispenser, Glyph, Honeycomb, Lathe, Pinwheels, Cartridge, Seismograph, Specimen, Sun catcher, Sundial, Turbine. Keeps lean to crafted physical objects, layers and glass, visible queues, poster type and grids, and mechanisms made big.
- **Sprint two** (24 cards, each naming the keeps it builds on). Turntable: Astrolabe, Music room, Ledger wall, Cantilever, Exploded deck, Poster deck. MiniDisc: Twin lens, Abacus, Exploded cartridge, Type case, Glass stack, Belt. CD: Lighthouse, Type specimen, Booklet, Vanity, Little orrery, Comb. Cassette: Loom, Gauges, Compact, Paternoster, Patent drawing, Glass stack.
- **Sprint two verdicts:** kept Astrolabe, Cantilever, Poster deck, Glass stack (MiniDisc), Type specimen, Little orrery; dropped Music room, Ledger wall, Exploded deck, Twin lens, Abacus, Exploded cartridge, Type case, Belt, Lighthouse, Booklet, Vanity, Comb (CD). The cassette row is not yet judged.
- **Sprint three** (owner: "high end and elegant, not silly or goofy"; 19 cards): celestial and horological instruments, refined type, glass, single sculptural gestures; no wood. Turntable: Complication, Travertine, Imprint, Glass deck, Meridian. MiniDisc: Planisphere, Specimen sheet, Float glass, Fold, Enamel. CD: Armillary, Float glass, Gimbal, Colophon, Moonrise. Cassette: Movement, Ceramic, Binary, Spine.
- **Sprint three verdicts:** kept Complication, Meridian, Fold, Armillary, Colophon, Movement, Ceramic, Spine; sprint-two cassette keeps: Loom, Glass stack.
- **Sprint four** (owner: "meaningfully thought through, critically considered, and refined"): 9 argued concepts with two-state sketches: Grand complication, Meridian, Broadside (turntable); Fold, Pane (MiniDisc); Armillary, Colophon (CD); Movement, Lithophane, Signature (cassette). Playlists added to the PLAN.md roadmap.

### 8 October 2026: concept sprints are the default; modes

- **Owner:** sprint four's format (fewer, argued cards with two-state sketches) is the default way to explore ideas.
- **App architecture (owner idea):** a Readers section plus other modes: some show now-playing information, some are enhanced and less conventional. **Modes sprint one** (12 argued cards, 16:9 sketches): Now playing: Label, Liner, Gallery, Complications, Grain. Enhanced: Long exposure, Score, Almanac, Atlas, Constellation, Plates, Nocturne. Several need data we do not have yet: a local play log (Almanac, Constellation), MusicBrainz credits and areas (Liner, Atlas), the Phase 2 analysis cache (Score, Long exposure).
- **Modes sprint one verdicts:** kept Label, Liner, Grain, Long exposure, Score, Almanac, Atlas, Nocturne; dropped Complications, Gallery, Constellation, Plates. Keeps reveal something true and specific; drops were decorative metaphors.
- **Modes sprint two** (10 argued cards): Enhanced: Discography, Personnel, Profile, Set list, Key, Verse, Archive, Itinerary, Parts. Now playing: Shelf. Data sources named per card (MusicBrainz and Cover Art Archive, LRCLIB, the local play log, the analysis cache, Bandsintown or setlist.fm behind an optional key).
- **Later phases reviewed (owner approved, 10 October 2026):** PLAN.md §5 reordered: Phase 2 Listening data (analysis cache, play log, metadata services), Phase 3 Modes and control, Phase 4 the other readers with editions and pressings, Phase 5 Enhanced modes; an optional online module on the roadmap. Rules updated for modes (rule 2 subject, rule 5, rule 7 "true and specific").
- **Phase 1 gate:** the owner asked for one more Turntable sprint before choosing. Five candidates, argued against the Phase 1 checks with Lit and Night sketches: Grand complication (Night as watch lume), Meridian, Broadside (Night needs a frontlight), Observatory (Meridian plus one track ring), Halo plate (the original anchor with craft).

### 10 October 2026: consolidated direction

- **Highcraft Direction** (https://claude.ai/artifact/D6CcwbCxB3Nubrp3p9Ssng, generated by `design/direction.py`): the reference board merged into one direction. Readers: Turntable candidates Instrument, Stone and line, Plate; MiniDisc Fold, Clear and layered, Colour block; CD Lens, Held aloft, Type and orbit; Cassette Movement, Porcelain, Spine and colour. Modes: Label, Liner, Grain; Enhanced consolidated to Anatomy (Score, Profile, Key, Parts), Provenance (Atlas, Personnel), Your listening (Almanac, Set list), Long exposure, Verse; Nocturne everywhere. The live board stays the working surface.

### 15 October 2026: the Phase 1 Turntable is Plate (owner decision)

- **Direction:** Plate, the original anchor made with the craft it lacked (Highcraft Direction, Turntable).
- **Body:** a precise white plate (not pearl soft-touch, not acrylic over ceramic).
- **Light:** a frosted acrylic ring lit from below around the platter; it is the Night ring and shows with a record on.
- **Review:** 4K Lit and Night stills full screen on the TV, the same stills on the reference board, and the model itself saved for EEVEE so the owner can open it and look around.
- **Kept from the old model:** layout and arm geometry (`design/instrument_model.py`, matching the registry proportions); the record, arm maths and glTF export.
- **Later:** how the app draws it (baked relit layers or the glTF live) is decided after the model is approved. The colour wedge from the first Midjourney reference is a pressing variant (Phase 4).

### 16 October 2026: Plate working in the app (owner: function first)

- Plate v3 exported to `public/models/instrument.glb` and drawn live. Wired: the frosted ring takes the album's dominant hue (chroma-weighted, fixed saturation and lightness; `palette.*`), frosted white by day and the album colour at night (`instrument.ring_*`); the level gel fills with loudest-channel RMS (`motion.meter_*`) and glows in the album colour (`instrument.gel_*`); the display is a dot matrix (`display.dot_*`, marquee, pause blink): play/pause mark, title and artist, elapsed time, progress, speed.
- **Frame rate, measured** (windowed 1600 × 900, debug build, 60 s each): debug face 147 fps, 0 dropped (baseline). 3D face with the old model 131 fps, 10 % dropped (the problem predates the Plate). v3 as exported 100 fps, 37 % dropped; with shadows off 143.5 fps, 1.9 %. Fixes: the key's shadow map is redrawn only when the arm or the light moves (`light.shadow_update_deg`), and rigid parts are merged into one mesh per material (412 meshes to a few dozen draws). Result: **143.2 fps, 0.3 % dropped, GPU 0.46 ms**. The 4K soak on the TV is still to run (milestone 7).
- The browser pane cannot create a WebGPU device; verification runs the Tauri app windowed (`LS_WINDOWED=1 LS_DATA_DIR=./ls-data`) with face captures through `/api/cmd`.

### 16 October 2026: look pass (owner: bake + live extras; motion blur)

- **Bake:** `design/plate_bake.py` renders the fixed parts in Cycles from the app's exact camera (4K, the app's key azimuth and elevation): `lit.exr`, `night.exr`, and `ring.exr` (only the ring's light). The app removes those parts and draws the bake beneath the live ones (platter, record, arm, ring, gel, capsule, screen, dial, jewels); the ring's spill is tinted live with the album colour; the arm's shadow falls on a catcher at the plinth's top. Night balance: `light.rim_strength` 0.35, `light.env_night` 0.02 (live parts no longer glow against the dark plate). Measured: 143.9 fps, 0.05 % dropped, GPU 0.39 ms (1600 × 900).
- **Motion blur:** the label's artwork averaged along the arc it turns through in the exposure (`motion.shutter`, now up to 4× for an exaggerated look; `motion.blur_samples` 24). Measured at 2773 × 1698: 143.5 fps, 0.17 % dropped, GPU 0.66 ms.
- **Next:** live extras (bloom for the night ring and screen, softer arm shadow, a matched environment for the live parts), then the indications (owner: physical and dot matrix): the dial turns with the volume and will follow the Surface Dial when it drives the app; the arm lifts on pause; the Play dome dips or flashes on a skip; a brief dot-matrix readout of volume or the new track.
- **Look pass finished (16 October 2026):** bloom on what glows (`light.bloom_*`; off by day); arm shadow softened (VSM, `light.arm_shadow_soft`); reflections from a studio environment matching Blender (dark surround, one large disc in the key's direction: `light.env_disk_*`, `light.env_surround`), so vinyl reads black and chrome reflects the key. **Glows light their surroundings** (owner: light must act, not only look): the screen is baked as six bands and the gel as four segments (white emitters, `plate_bake.py -- glows`, quarter resolution); the app weights each band by its lit dots and each gel segment by the level, in the album colour, so the bezel brightens and shifts as the title scrolls and the gel's pocket fills with light. Live point lights at the ring (eight), screen and gel light the moving parts from the same values (`light.live_emitter_gain`, `light.bake_emitter_gain`). Fixed: a platter shadow flickering at its edge about once a second (the mesh merge had turned the platter's shadow casting back on; its shadow is in the bake). Measured 143.7 fps, 0.13 % dropped, GPU 0.52 ms (1600 × 900). Not yet: shadows cast by the glows, and the glows reflected in chrome.
- **Controls on the face:** L switches Lit and Night; F (or a double-click) toggles full screen; Esc leaves it; S saves a reference frame.

### 16 October 2026: real light physics; Unreal 5 spike (owner decision)

- **Owner requirement:** light, shadow and reflection must behave physically between all parts, moving ones included (the screen's reflection sliding along the arm as it tracks; the ring's light casting the arm's shadow). Baked layers and faked effects cannot do this; it needs ray tracing.
- **Constraint found:** WebGPU in WebView2 exposes no hardware ray tracing (the GPU, an AMD Radeon AI PRO R9700, RDNA 4, 32 GB, has it).
- **Decision:** a time-boxed Unreal Engine 5 spike before more rendering work: the Plate with hardware ray-traced reflections and shadows and Lumen (emissive screen, ring and gel as real light sources), the screen driven live by the Rust engine over its WebSocket, a near-orthographic long lens (Lumen's orthographic limits), judged on the TV beside the WebGPU face, with 4K frame rate measured. The Rust engine, the Blender model and the parameter registry carry over; the three.js face and its bake would not.
- **Owner installs:** Epic Games Launcher and Unreal Engine 5 (Epic account), and Visual Studio's "Game development with C++" workload.
- **Indications:** designed now as behaviour and timing (concept cards), built on whichever platform wins.

### 17 October 2026: Unreal spike results; Unreal continues (owner decision)

- **Built:** Plate v3 in Unreal 5.8 (`unreal/Station`), hardware ray-traced Lumen with MegaLights; the glows are emissive surfaces plus diffuse-only area lights (screen rect, gel tube, 48 ring points), glossy reflections from Lumen. Driven live from the engine's WebSocket by `LSDriver` (C++ port of the face's motion: platter, arm with cue lift, gel meter, Lit/Night fade, dot-matrix screen as a live texture); answers face captures with `frame_png`. Scripts: `design/unreal_export.py`, `unreal/scripts/*`.
- **Seen:** the ring lights the plate and record edge, the screen lights its bezel, the gel its pocket; glow shadows are ray traced; the ring's reflection slides along the arm as it moves, and the screen's dots show on the arm.
- **Measured at 4K** (R9700): native 40 fps (GPU 19.3 ms); 50 % internal + TSR 108 fps (GPU 7.4 ms; Lumen reflections 2.5, TSR 1.9, MegaLights 1.2). Packaged build: cap 60 steady (p99 16.7 ms); cap 120 reaches 78 (render thread 11 ms, windowed). Halving reflection resolution saved nothing.
- **Power** (owner's overlay, board power): idle 55 W; WebGPU face 137 W (4K, 145 fps, GPU 1.4 ms); Unreal 221 W at a 60 fps cap (the GPU stays at full clocks when half busy, so a cap alone saves little).
- **Owner decision:** Unreal continues. The light reads as a living, crafted simulation rather than an impersonation. Cost is handled like a game: **graphics settings the user chooses** (frame rate versus fidelity), with every lever tuned so each setting stays premium.
- **Open:** a packaged-build render-thread hang once at start-up (GameThread waited 120 s); the MegaLights runtime switch has another name in 5.8; album colour, dial, indications not yet ported.
- **Graphics settings (owner, 17 October 2026):** named presets (e.g. Efficient, Balanced, High, Cinematic), each hand-tuned on the TV, plus an Advanced section with every lever; levers live in the registry (`render.*`) and apply live. **Default: smooth 60 at 4K** (50 % internal, full ray-traced light, idle cap when paused). A lever is offered only if measured to change cost or look.
- **Built (17 October 2026):** AMD FSR 4 (plugin 4.1.1, its UE 5.8 build) is the default upscaler; it is cleaner than TSR on the turning label and the dot text at the same 50 % and 0.75 ms cheaper; its frame generation is off by default (a separate lever). Shadow grain beside the arm traced to MegaLights sampling the 1.6 m soft key: the key now uses standard shadow maps (`render.key_shadow` 3; clean, +1 ms), MegaLights keeps the 50 small glow lights. Levers measured and kept: frame cap and idle cap, FSR mode or internal resolution, upscaler history, reflection hit lighting (-1.6 ms), GI probe spacing (-0.5 ms); dropped as no saving: reflection roughness, shadow samples, bloom and motion-blur quality. **Graphics tiers** in `render.quality` (Efficient, Balanced = default, High refresh, Cinematic, Custom), tables in `registry/graphics.toml`; choosing a tier sets its levers, moving a lever makes it Custom (engine tests). Full screen is exclusive at the display's native 3840 x 2160; keys F (full screen), Esc, L (Lit/Night), S (reference frame), never function keys.
- **Next:** tune each tier by eye on the TV with the owner and measure its power; the render-thread hang at start-up (seen twice) is open.

### 17 October 2026: ground-up model pass for Unreal (owner decision)

- **Why:** on the TV the model reads low quality: faceted curves, then (after finer curves) sliver-triangle shading distortions. Cause: the design-sketch generator builds flat caps as single giant polygons and cuts pockets with booleans; converted glTF materials.
- **Decision:** rebuild the generator for Unreal, still **code-built** (every dimension named and versioned): quad-based hard-surface topology (profiles swept along circles and rounded rectangles, caps filled with even rings, real bevels, deliberate normals, no booleans); detail as geometry (engraving, knurling, speaker holes, grooves); an **Unreal-native material library** (painted plate, brushed and anodised aluminium, chrome, vinyl, frosted acrylic, glass, rubber). Hand modelling only where a part needs a freer form.
- **Review:** each part in close-up renders in Unreal for the owner's approval, then the assembled instrument on the TV. Mesh quality is checked by measurement (triangle shape, normals on flats) before anything is shown.
- **Part 1, platter and record (owner, 17 October 2026):** approved with groove detail. One track per record: a single continuous groove (no track lands), lead-in at the edge and a smooth run-out before the label; grooves at the real 0.1 mm pitch in the vinyl material (fade to sheen below a pixel), irregular loudness banding; judged on the TV. The engraved track scale by the arm becomes a **time scale** for the current track (the arm reads as a hand on elapsed time).

### 18 October 2026: light rigs, editions, GPU stability

- **Review stage:** light rigs (studio, product, daylight, lamp, club, moving and moving-high) and record editions (black, smoke, red, orange, silver, iridescent) from the owner's vinyl references; `unreal/scripts/lookdev.sh` renders the set. Findings: the record's anisotropy ran the wrong way (highlights smeared around the record; fixed: negative, radial bowtie); from the TV's top view the sheen only shows when a light sits high near the viewing axis.
- **GPU stability (open):** Unreal crashes with DXGI_ERROR_DEVICE_RESET. The AMD R9700 driver times out under heavy load: live dumps show episodes on 2 October (before Unreal), 17 and 18 October (Windows Error Reporting counts are re-filings of these few). Not the undervolt, the local model or MSI Afterburner (crashes continued with each removed). Lumen moved off async compute. Next: latest AMD driver, then rerun the render set as the test.
- **Vinyl, physically (18 October 2026):** an A/B showed the bowtie comes from the grooves themselves: groove walls kept at full strength (`GrooveFade` 0) and averaged by the renderer give the reference look; the light type made no difference. Default for grooved vinyl. **Every song presses its own record** (owner): groove pitch is the cut for the track's length across the groove band (a 10-minute track 0.25 mm, a 4-minute one about 0.6 mm), loudness banding seeded from title and artist (the same song, the same record); `LSDriver::PressRecord`. Live at 60 fps, GPU 8.8 ms (Balanced). To judge on the TV: look, and any shimmer while it spins.
- **Driver (18 October 2026):** Adrenalin 32.0.31041.1004 replaced the PRO driver; a 21-render editor run then completed without a crash (earlier runs crashed within minutes).
- **Owner review (18 October 2026):** the per-song record reads as real vinyl; slight shimmer while spinning, acceptable (recheck per preset); records distinct per song. Part 1 approved. **GPU fault resolved by the Adrenalin driver:** no live dumps after 15:03 (switch at about 15:30), through 25 minutes of renders and the live Station.
- **Next:** part 2, the tonearm (rebuilt hard-surface, Unreal materials, review under the light rigs, then on the TV).
