# Pixel dots, round 11: the Instrument, spinning

One board (26 November 2026), from the owner's words "idle fascination, just watching a vinyl spin". The Instrument as kept (dots-10/i1.js) with its disc turning under a fixed needle and comb; bezel and lamps stay in the room. Agreed order: this board, then the beta (milestone steps 3 to 7), then a full visual round.

| Board | Published | Local |
|---|---|---|
| Spin | https://claude.ai/artifact/K5SP6LqFwsiUenXjMjgcqT | /dots/spin.html (Station running) |

Variants: 1 Lathe (one turn a minute, needle always on now); 2 Platter, 33⅓ (spin-up and coast-down, dyed groove); 3 Platter, record finish and strobe.

## Measured (26 Nov, in-app browser, 120 Hz display, canvas forced to 3840 × 2160, generated track)

| Variant | Mean fps | 99th pct frame | Script per frame | Strobe |
|---|---|---|---|---|
| Lathe | 120.2 | 16.8 ms | 2.1 ms | none |
| Platter, 33⅓ | 118.3 | 19.7 ms | 1.9 ms | none |
| Record finish and strobe | 110.7 | 19.4 ms | 3.7 ms | 216 dots; 0 pixels changed over 119 consecutive frames |

Not measured: on the TV itself, GPU time (WebView cannot report it), a burst flicker map of the rotating label. Rotation takes each pixel from the nearest disc pixel (no blending); at 33⅓ the rim moves about 30 px a frame at 120 Hz, so judge any shimmer by eye.

## Verdicts

26 Nov: **Lathe kept** ("the answer for now"); Station's face now shows it (/dots/spin.html?face). Owner's settings, now the defaults:
- print pitch 1 device pixel per dot;
- 4 seconds a turn (the shortest). The old "score seconds a turn" slider did nothing in the Lathe; now one setting turns disc, groove and score together, so the needle stays on now;
- punch threshold calibrated per song: it starts at 0.1 on each new track and drifts toward a set share of punched slots (0.25).

Added on request:
- K: cover's colours on or off.
- G: inner ring steps spiral → renewing ring (overwritten each turn, as the score is; width up to half the band by loudness) → off → spiral.
- I: label information steps title and artist only (the start) → nothing → everything as kept (elapsed, remaining, tempo, key, chord) → back.

Owner: "almost too much movement already and too much information to process passively." Platter variants 2 and 3 not kept.

26 Nov, later:
- **Moiré fixed in the score band.** Tracks are now a whole number of pixels (2 or more), the line is centred, and ring membership comes from each screen pixel's own radius, so rotation can't jitter the edges. At 1618 × 910 that gives a 3-pixel pitch with a 1-pixel line, checked at 2× with no swirls. The spiral groove is computed exactly per pixel and was not changed.
- **Renewing ring narrower:** a new "Renewing ring: width" setting, at 20 % of the groove band by default (it was the whole band).
- **Settings are stored:** in Station (registry group `lathe`, P opens the panel over the face) and, on claude.ai, in this board's database (`settings/lathe`), so Claude can read either.
- **Ground** defaults to the dark grey; B switches true black.
- Parked for the full visual round: record-finish effects; a breathing colour transition between songs.
