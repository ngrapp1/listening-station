# Settings, round 2: verdicts

27 November 2026. From the owner's notes on motion round 1: Dissolve kept; add Rotate in (the circle theme); pixel for pixel was not coming through (hierarchy overdone); Michroma is for titles, not long copy; a clear title and one sentence per setting.

| Variant | Motion | Type |
|---|---|---|
| 1 | Dissolve (kept) | Doto solid, one pixel per pixel |
| 2 | Dissolve | Doto as dots, one dot per screen pixel on a 2 px or larger pitch |
| 3 | Rotate in: swings about the disc's centre, 420 ms; each change turns 0.14 rad like a detent | solid |
| 4 | Rotate in | dots |

- **Type:** Michroma only for the setting's title (cap 1.25 % of the height, down from 2.1 %); values in Rewind figures or Doto near the title's size (down from 7 %); the body is one sentence in Doto (cap 0.85 %); the hints are in Doto.
- **Checked:** every setting fits at 1300 × 2160 (the sheet at 4K) in all four variants; each sheet has 12 distinct colours (no smoothing). The dot type is faint at preview sizes and needs judging on the TV.

## Verdicts

27 Nov: **dot type liked** ("perhaps a little brighter, but that's okay given the pixel nature"); **titles smaller** ("we're prioritising style over consistency of interface"); **rotation liked, but the execution was low quality**. Wanted: a real rotation, with neighbours faintly above and below, arrows that disappear at the ends, and earlier settings above, later below (owner's choice).

### Version 2 (same day)
- **Rotate in is now a drum.** Each setting's block is drawn once and rotated about the disc's centre every frame without smoothing; the current one is in full, its neighbours above and below faint (title and value). The angle between them is set so blocks never overlap. Down turns the drum up (the next setting rises from below); Up turns it down. 300 ms, cubic ease-out.
- **Arrows:** single-pixel dots above and below the current setting; each disappears at its end of the list, and the list no longer wraps round.
- **Type:** titles at cap 0.95 % (were 1.25 %); body dots brighter (85 % ink, hints 55 %, unchosen options 45 %).

### Version 3 (same day)
- **Owner:** "displaying the previous and next is not an aesthetic choice": they should fade in and out as they slide, with only the current setting visible.
- **Change:** neighbours are no longer shown at rest. While the drum turns, the outgoing setting rotates away and the incoming one rotates in, each fading by the kept Dissolve's pixel order (density = 1 − distance), so the fade stays one pixel per pixel.
- **Checked:** at rest only the current setting shows, with its arrows. The fade during a turn was not caught on screen in this pass (the pane was throttled); check it on the board at 0.2×.

27 Nov: **variant 4 kept: Rotate in with dot type** (version 3: only the current setting at rest). Now the Lathe reader's Dial (`docs/dots-11/build.py` sets `SHEET.motion = "rotate"`, `SHEET.type = "dots"`).
