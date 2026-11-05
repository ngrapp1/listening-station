# New turntable: locked spec (28 October 2026)

Consolidated from concept rounds 1–15 and idea scans r1–r5 (`README.md` holds every verdict and note verbatim).
Units are millimetres in plinth space: x runs left to right, y runs front to back, z points up. Every number below goes
into the parameter registry. Where two kept ideas compete, the choice ships as a registry option, listed under
**Open** at the end.

## 1. Object

| Part | Spec | Source |
|---|---|---|
| Slab | 640 × 384 × 34, one machined block (8B Cantilever Tray: "the design of the entire turntable object") | 8B |
| Plate | 604 × 348, inset 18 on every side, sits in a 0.4 mm shadow gap fixed from below, nothing fastened on it | 8B, 13B, 15H |
| Record pocket | Platter sunk in a machined tray, record centre (205, 196), record Ø302 | 46, 8B |
| Control pocket | 160 × 286 at x 452–612, y 66–352: a two-column tile grid (14A) | 14A |
| Session strip | 160 × 28 at x 452–612, y 24–52, standard on every build | Session Strip, 7 |
| Edges | Top outer edge has a 0.8 × 0.8 shoulder (15M); every other edge gets a 0.3 crisp break (15K), anodised through | 15K, 15M |
| Feet | Hidden: four Ø30 × 6 feet, 46 in from the edges, under a 6 mm black band stepped in 3 mm (floating plinth) | 13G |
| Colour | Monochrome: every part in the edition's anodise, satin bead blast, tiles and caps 4 % lighter; white ink; red only on Play | 14K, 10D |
| Editions | Signal orange (default), Cobalt, Sage, Dusty rose, Teal (10D, now monochrome) | 10A, 10D, 14K |
| Body tint | Optional: the body takes a desaturated tint of each cover, eased over 4 s | 10E |

## 2. The one moving element (cantilever)

| Part | Spec | Source |
|---|---|---|
| Tower | At (406, 196), centred in the 91 mm between platter well and pocket. Ø64, four stepped rings (Ø64/60/56/52, 2.5 each) with diamond-turned edges and a concave Ø36 top. Turning it cues: one turn = 30 s, with a cue ring of seconds marked 0–30 | 14H, 15D |
| Boom | 165 long, 12 × 8 bar in the body colour with R4 edges. Millimetre scale on top (ticks every 5, numbers every 50). Ribbed light-rail glow in Night | 14H, 15D, C/8 |
| Carriage | Stadium 22 × 46 × 14, riding the boom. 6 × 10 frosted stylus window. Ø2.4 LED (white = on the record). Readout: see Open | 14H |
| No arm | One element only, no arm-and-boom pair | 8B note |

## 3. Controls (control pocket, tiles)

- **Tile system:** 75 mm tiles on a 1.6 mm pitch. Seams are 0.6 wide and 1.5 deep with a black floor; tile edges R0.6. Every tile has a Ø2.4 LED 9 mm from its top-right corner and a 9 mm monoline icon 11 mm from its bottom-left (14A).
- **Rows:**
  1. Time window, two tiles wide (62 tall).
  2. Keys: Prev and Play (64).
  3. Knobs: Speed and Volume (78).
  4. Dusk fader, two tiles wide.
- **Keys:** cylinders Ø42, 9 proud, R2 top edge, 1.5 travel, with a rim glint. Play carries a Ø7 red dot (14B).
- **Knobs:** a Ø54 flush disc in a 0.4 cut ring with a white Ø3.6 dot (14C).
  - **Speed:** a 40 × 12 × 10 bar with detents at 33 and 45.
  - **Volume:** a Ø20 dimple, 1.5 deep, endless.
  - **Lamp:** a Ø43 × 8 dome. It is in 14C, but the grid above has no tile for it (see Open).
- **Dusk fader:** a 3 mm slot with 94 mm travel. Stadium cap 8 × 22 × 7 with a white dot, and a 0.3 white hairline at half-dusk. 0 = Lit, 1 = Night (14D).
- **Status rail:** the right 18 mm margin carries legends rotated 90°: SOURCE, HDR, LIGHT, STANDBY, each with a Ø2 LED. Two side keys stand 3 mm proud of the right face: Light (L) and Standby (S) (14I).
- **Keyboard:** letter keys only (F full screen, L light preset, S standby). No function keys.

## 4. Screens

- **Window:** frosted dot windows in the body colour, flush with a 0.3 gap. White dot LEDs with a small halo, applied to the dot emission only. In Night the frost goes dark (14E). Black glass was dropped (14F).
- **Type:**
  - Screen letters are Doto 800.
  - Figures and symbols use Rewind's 5×7 round-dot set with ghost dots (`dot_glyphs.json`).
  - Dot pitch is a whole number of device pixels.
  - Chivo Mono only where dots get too small.
- **Time window:** 4.6 pitch. Vertical legends 33 / 45 with LEDs beside it.
- **Session strip:** 2 mm pitch. Time plus a two-channel waveform. Standard on every build.
- **Content:** shaped and dynamic content stays possible (8D Contour Dial, 8G Dynamic Slot kept): the contents must be tuned to the screen's shape, never linear content jammed in.

## 5. Markings (information on every surface, all true)

| Zone | Content | Source |
|---|---|---|
| Front face | LISTENING STATION · {EDITION} · No. {serial}, white fill, 2.2 caps, right-aligned 20 from the corner | 13I |
| Front margin | Wordmark (Michroma 6 caps, 20 from left) + grille of 4 × 24 Ø2.2 holes on 4 pitch, glowing in Night | 14J |
| Left margin | Spec column, reading upward: 33⅓ · 45 RPM, then W&F, RIAA, 44.1 kHz · 24 BIT, resolution · refresh, PQ peak. Display values read live | 15B |
| Back margin | Standards row: RIAA, IEC 60098, DIN 45500, ISO 2768-f, ISO 7599, BT.2100, our own 20 × 9 marks, codes at 1.4 mm, three each side of the centre-back screw; captions dropped (below the 1.4 mm minimum, illegible at 4K) | 15C |
| Platter side | Strobe rows: dots = refresh × 60 / rpm (216 and 160 at 120 Hz). **Must pass a burst flicker check** (no-artifacts) | 15D |
| Corners, tower | Datums A and B, ISO 1302 Ra 0.8 (frame) and Ra 0.4 (plate), GD&T frames at the tower (flatness 0.01, runout 0.02 to A) | 15E |
| Right side face | Signal chain, live: SOURCE → 44.1 kHz · 24 BIT → STATION → HDMI 2.1 → 3840 × 2160 · 144 Hz · PQ | 15F |
| Underside | Test record plate: model, serial, edition, date, self-measured speed error and W&F, inspector, QC stamp. **No torque seal** | 15G |
| Screws | Ten M2.5 countersunk Torx T8 on the frame margin, clocked to one angle and flush. Each has a Ø8 engraved ring with its sequence number and 0.6 N·M | 13A, 15H, 15J |
| Record | Label: cover art Ø76, a 12 mm ring of type (title · artist · side · 33⅓ · serial), duration in dot figures. Spindle Ø7.2. Run-out: hand-cut matrix LS-{serial}-A · {title} | 14G |

Method: legends that are engraved and filled use a 90° V-cut, 0.15 deep, paint-filled (13E). Lines with 1.4 mm caps
are pad-printed. Type is Michroma throughout, at four cap heights only: 6, 3.2, 2.2 and 1.4.

## 6. Light

- **Lit presets:** 11A Cover Lamp (default, locked numbers: 300 left, 220 forward, 450 up, 50 soft source, hue cap 60 %, energy 0.6, specular 3.0, HDR highlight 3.0), 11B Window Daylight, 11C Raking Studio. The ground is a saturated colour taken from the album art.
- **Night presets:** 11D Glowing Layer (emissive surfaces only), 11E Light from Within, 11F Rim Light. **No visible point lights**: the ring and the light are continuous.
- **Dusk:** 4 s between Lit and Night (11G), also driven by the dusk fader.
- **Display:** HDR on D3D12. The target is 4K at 120–144 Hz.

## 7. Motion

- **Needle drop (12A):** spin-up 0.8 s, then the boom swings in (critically damped, 0.6 Hz), the carriage lowers over 1.6 s, then time starts and the strip draws.
- **Between songs:** quiet cut and relabel. The carriage lifts and returns while the grooves and label cross-fade to the new pressing in about 1 s.
- **Start-up (12D):** the ring traces once, a dot test runs, then the screens settle.
- **Standby (12E):** the ring breathes and a dim clock drifts to protect the panel.
- **Camera drift (12G):** optional, ±6° over 120 s.
- **Music:** nothing reacts to it beyond the readouts themselves (12F dropped).

## Settled 5 November 2026 (round 16)

1. **Carriage readout:** ~~LED only (16A A)~~ superseded by round 17: the Ø2.4 LED **plus the progress light bar** (17G): nine Ø1.6 mm pinholes, 6 mm pitch, along the carriage spine, lit = played. No screen.
2. **Night layer:** both built as switches, judged in action on the TV (owner: "I'm not sure like the glowing grill and I
   think the glowing layer could overwhelm so one needs to s need to see this in action and even make it an option to
   turn off").
   Grille glow and the base layer (3 mm frosted, edge-lit, z 12–15) each have their own on/off and level.
3. **Screen content:** the session strip changes with the state (16C B): PLAYING duration + waveform; PAUSED title ·
   artist in Doto; BETWEEN SONGS NEXT + title for the cut; STANDBY blank with the clock in the time window.
4. **Lamp knob:** the Lamp dome replaces Prev (16D B): keys row = Lamp (Ø43 dome, lamp energy 0–1) and Play;
   Prev = hold Play 0.6 s, Next = double-press Play.

## Settled 5 November 2026 (round 17)

- **Night switches** (each on/off plus a level in the registry, letter keys): grille (14J, G), base layer (16B, Y),
  lit tower rings with the boom light rail (17C), halo round the record from the platter gap (17D). Defaults from 17E:
  grille 0.66, layer 0.33. Dropped: lit seams (17A), glowing shadow gap (17B).
- **Carriage LED states** (17F): parked off; lifted or moving 30 % (0.2 s ease); on the record 100 %; seek two 80 ms
  blinks; standby 0–15 % on a 6 s breath. Dropped: lit window ring (17H).
- **Session strip** (17I, 17J): playing (duration + waveform), paused (title · artist, Doto), between songs (NEXT +
  title for the cut), start-up (all dots 0.4 s), standby (blank), seek (cursor), long titles scroll at 12 dots/s after
  2 s with a 3 s end pause. Transitions are spatial (fold 0.3 s, wipe 0.3 s, draw 0.6 s); no whole-layout fades; dots
  switch with the 120 ms glyph fade.
- **Time window** (17K): elapsed; paused = colon blinks 1 Hz; standby = dim wall clock at 25 % drifting 1 dot every
  10 min in a 3 × 2 orbit; start-up dot test; option: elapsed / remaining.
- **Lamp control:** build both and choose on the TV: the dome (17L: 270°, 24 detents, eleven-pinhole level ring,
  engraved 0–10 scale) or the press-to-cycle key (17M: off / 33 / 66 / 100 %). Play gestures either way: tap
  play/pause, hold 0.6 s previous, double tap next.
- **Paused pose** (17N): platter coasts 3 s, carriage lifts 1 mm and holds, strip folds into the title, colon blinks,
  carriage LED 30 %.
- **Lit ground** (17O): saturated cover-colour ground, 2 s ease at a track change, lamp shadow. Owner's switch: "with
  everything that inherits the colors from the album art, make this an option to turn off and just live in a world
  where the atmosphere is a fixed definition, but the album art is the only thing that changes for its self, but does
  not influence other things." One switch, **Atmosphere: follows the cover / fixed**, governs every cover-derived
  colour (ground, lamp tint, Night glows, body tint); fixed uses a defined palette and only the label art changes.
