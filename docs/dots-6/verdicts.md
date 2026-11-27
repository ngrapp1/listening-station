# Pixel dots, round 6: verdicts

Readout board, 5 studies (19 November 2026). Owner: "what about putting track titles and track information, such as time, remaining time, notes, etc. All the stuff that we can wire up."

Everything wired: title, artist, album, player, elapsed, remaining, duration, progress, key (Krumhansl-Kessler profiles on the note strengths so far), chord (best major/minor triad, 0.3 s), tempo (bass-onset autocorrelation), level (dB), stereo correlation, sample rate, bit depth, output device, tracks and time listened this session. Signal changes: `sig.meta` (title, artist, album, app, device, rate, bits) in docs/dots-2/signal.js; `setImg` in docs/dots-2/lib.js lets a shader study receive a page-drawn picture.

Type follows the locked choice of 28 Oct 2026: Doto 800 letters, Rewind's 5 x 7 figures (design/fidelity/dot_glyphs.json). Doto's dot pitch is measured from the font and every text is read back dot by dot, so one dot of a letter is exactly one element (disc, grain, hole, print cell).

| Study | One pixel is |
|---|---|
| Departure board | a flip disc |
| Scope readout | a phosphor grain, refreshed by the beam |
| Punched plate | a hole with the lamps behind |
| Label | a dot of print on the record label (print = pixels off) |
| Minute spiral | a moment in a groove where one turn = one minute; bezel and centre printed in dots |

Published: see urls.json. Local with live audio: http://127.0.0.1:47800/dots/readout.html. Rebuild: `python docs/dots-6/build.py`.

Script time per frame at 3840 x 2160: Departure board 1.3 ms, Scope readout 15 ms (before lowering the default afterglow); shader studies not re-measured at 4K for this board.

## Verdicts

Kept (19 Nov): Label, Minute spiral. Unmarked: Departure board, Scope readout, Punched plate.
