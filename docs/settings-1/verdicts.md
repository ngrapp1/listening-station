# Settings, round 1: verdicts

One board (27 November 2026): Station's settings interface over the running Lathe. The owner asked for user-relevant settings only, of what is wired; three distinct ideas on an idea board; the instrument's own look; a sheet over the face; no effects.

Settings (15): the Lathe's 8 (seconds a turn, inner ring, ring width, score busyness, print size, cover colours, label, ground) and Station's 7 (face, screen, cursor, start with Windows, phone remote, dial click, new evening after). Left out as tuning internals: the scope, renderer, engine timings, and the parked turntable and Unreal groups (about 275 more).

| Variant | Idea |
|---|---|
| 1 Rule sheet | every setting on one ruled line, choices printed with the chosen one lit |
| 2 Dial | one setting at a time, large; all 15 as ticks on an arc like the bezel; for the Surface Dial |
| 3 Liner notes | a sleeve back: Side A Lathe, Side B Station, numbered, dotted leaders |

Checked in the in-app browser: all three draw and respond to keys and clicks at 112 to 120 fps; nothing overflows at 1400 × 900. Served by Station (/dots/settings.html) every change is Station's own parameter; on claude.ai changes affect the page only.

## Verdicts

27 Nov: **Dial kept** (owner: "I love the dial option for the settings"). It may not suit other readers; cross that bridge when we get there. Rule sheet and Liner notes not kept. Next: port the Dial into the Lathe reader from this board's source (P opens it over the face), and wire the Surface Dial to it.

### Dial ported (27 Nov)

- **In the Lathe reader.** The Dial comes from this board's own source: `docs/settings-1/sheets.js` is now the one file for both the board and the reader, with the board-only parts in `board.js`. The reader includes it with `SHEET_FIXED = 1`. P opens it over the face and P or Esc closes it; it replaces the old full panel, which stays at http://127.0.0.1:47800/.
- **Surface Dial.**
  - A long press (0.6 s, no turn) opens or closes the Dial.
  - Turning walks the settings, one per 15 degrees.
  - A click starts adjusting; turning then changes the value, and a click ends it. The Dial says which ("turn to choose · press to change" or "turn to change · press when done").
  - While it is open, the face holds the Dial (`dial_capture`), so a click does not play or pause.
  - Dial events now come on `/signals`.
- **Bug fixed.** "Dial click plays and pauses" was read as a number from an on/off setting, so it was always 0 and a click never played or paused.
- **Layout fixed.**
  - The arc's ticks crossed the text on a tall screen. The text now starts 3 units beyond the arc's furthest tick.
  - The sheet is at least wide enough for the arc plus a 30-unit text column.
  - A long value ("PLAY / PAUSE") shrinks to fit.
  - Checked for all 15 settings at 810 × 1206 (portrait), 1600 × 900 (the TV's shape) and 980 × 552: nothing overflows; text 17 to 35 px clear of the arc. Tested with simulated Dial events; not yet tested with the real Dial.
