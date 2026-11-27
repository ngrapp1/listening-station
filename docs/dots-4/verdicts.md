# Pixel dots, round 4: verdicts

12 studies on two boards (19 November 2026). Owner's response to round 3: "almost no experimentation… extremely safe… Go extreme." Round 4 treats the album cover as material the song acts on, and pushes single properties to their limits. Round 3 is not judged yet.

| Board | Link | Local (live audio and album cover) | Studies |
|---|---|---|---|
| Consume | https://claude.ai/artifact/HrctukjvVZxSWyG2jJUChA | http://127.0.0.1:47800/dots/consume.html | Burn, Melt, Avalanche, Chladni, Turf war, Palimpsest |
| Extremes | https://claude.ai/artifact/EcxQ9MRQ4kGDfLaze7cyZv | http://127.0.0.1:47800/dots/extremes.html | Negative, Eclipse, Sixteen by nine, Approach, Shatter, Shear |

Source: extreme.js (cover at whole-number scale, swap rules, hit detector), x1.js, x2.js; reuses round 2's shell, signal.js and lib.js and round 3's colour.js. Rebuild: `python docs/dots-4/build.py`.

Measured at 3840 x 2160: all 120 fps or more except Shatter, 49 fps while the shards are in flight (full speed while whole). Burn spread has a tipping point: 0.005 burns about half the cover over a song, 0.0065 nearly all (generated track).

Flagged on purpose: Approach and Shear move every pixel every frame (tests the no-flicker and no-trails rules); Negative is full-screen at full brightness.

## Verdicts

Owner, 19 November 2026, on rounds 3 and 4 together: what really landed came from round one (Whole-song spiral, Phosphor scope, Pinhole plate) and the record (Sequin record); everything else does not use the singular and collective pixel concept in an interesting way.

No verdicts given (19 Nov): treated as dropped.
