# Pixel dots, round 3: verdicts

18 studies on three boards (19 November 2026), built on the 14 studies kept in round 2. Brief from the owner: the display complements listening and must not pull focus; explore colour variants and atmosphere; the album cover is the colour source; be experimental. No motion rule was set: the owner judges distraction by eye.

Every colour comes from the cover (key C cycles: album cover when live, six made-up test covers, round 2's inks). The palette is five colours: the three clusters with most area (weighted toward vivid ones), the lightest, and a very dark tint used as the ground when true black is off.

| Board | Link | Local (live audio and album cover) | Studies |
|---|---|---|---|
| Colour | https://claude.ai/artifact/Q91PiNQy4fZobvxNNTkExQ | http://127.0.0.1:47800/dots/colour.html | Marbled pressing, Tinted relief, Coloured shadows, Mineral frost, Pigment, Dyed spiral |
| Atmosphere | https://claude.ai/artifact/78ciEdT9yTvefznMgWXs7u | http://127.0.0.1:47800/dots/atmosphere.html | Pointillist air, Edge light, Pool floor, Dust in the beam, Leadlight, Day of the song |
| Hybrids | https://claude.ai/artifact/2G62mbHYshq2KFPaVCctz1 | http://127.0.0.1:47800/dots/hybrids.html | Ripple tank, Frosted side, Living plate, Island, Proof sheet, Sundial |

Source: colour.js (palette, cover, shared shader pieces), c1.js to c3.js; shell, signal.js and lib.js are round 2's, read from docs/dots-2. Rebuild: `python docs/dots-3/build.py`. Engine: `/art` serves the current cover; `/dots/<name>` looks in docs/dots-3 first, then docs/dots-2.

Measured at 3840 x 2160 (ms per frame, GPU included): slowest is Coloured shadows at 8.3 ms (120 fps); all others 159 fps or more.

## Verdicts

Owner, 19 November 2026, on rounds 3 and 4 together: what really landed came from round one (Whole-song spiral, Phosphor scope, Pinhole plate) and the record (Sequin record); everything else does not use the singular and collective pixel concept in an interesting way.

Kept (19 Nov): Marbled pressing, Tinted relief, Coloured shadows, Dyed spiral; Pool floor; Ripple tank, Proof sheet. Dropped: Mineral frost, Pigment, Pointillist air, Edge light, Dust in the beam, Leadlight, Day of the song, Frosted side, Living plate, Island, Sundial.
