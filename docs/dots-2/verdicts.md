# Pixel dots, round 2: verdicts

36 new studies on six boards plus round 1's six on the same shell (19 November 2026). Every study follows the true-black switch (key B) and names its pixel rule. Verdicts are saved in each board's page data; Claude copies them here before the next round.

| Board | Link | Studies |
|---|---|---|
| Instruments | https://claude.ai/artifact/WKfKok6nRiEfUGT2rraZTp | Bit ledger, Contact sheet, Helicorder, Key wheel, Dust spectrum, Test card |
| Light | https://claude.ai/artifact/Ve9a6gXwp9HhAdPdTZTz9K | Sequin record, Engraving, Contour map, Pin shadows, Louvre, Three grains |
| Type | https://claude.ai/artifact/8erocAkvcySPYToZueisvh | One millisecond one pixel, Microprint, Eye chart, Paper tape, Odometer, Log printer |
| Systems | https://claude.ai/artifact/NVbCtd1zTgi7F8f5J8TGjH | Life, Frost, Loom, Coral, Ants, Domains |
| Alchemy | https://claude.ai/artifact/TPanmchaW8oFYQ1U5FC44u | One sample one pixel, Three primaries, Comb clock, Sediment, Gray-code register, Exclusive or |
| Perception | https://claude.ai/artifact/2pfthn3idcZRJ9ME1PXUzX | One pixel, Phase secret, Quadtree, Folded song, The same 65,536, Developing |
| Round 1 | https://claude.ai/artifact/A3cz4UYmgXadVPc676qCVi | Pinhole plate, Phosphor scope, Spectrogram tape, Dithered light, Dots of dots, Whole-song spiral |

Source: shell.html (from make_shell.py), signal.js, lib.js, b1.js to b6.js, b0.js (from port_round1.py). Rebuild: `python docs/dots-2/build.py`. Checks in a board's console: `await __test()`.

## Live audio (added 19 November 2026)

The boards can run on whatever Windows is playing. Station's engine streams the stereo samples it captures on `ws://127.0.0.1:47800/pcm` (binary f32 blocks, plus a JSON line twice a second with rate and track) and serves these boards at `http://127.0.0.1:47800/dots/<board>.html`. Opened from there, a board goes live by itself; the published artifacts cannot reach the PC, so there the Live button only explains this. Run the engine without a window from the project folder: `src-tauri\target\debug\ls-tool.exe headless`. The installed Station app does not have `/pcm` until it is rebuilt.

Flags raised on the boards for the owner to rule on: Sequin record (glints that turn are flicker), Domains (shimmers when hot), Comb clock (deliberate moire).

## Verdicts

Read from the boards' page data on 19 November 2026. No notes were left. 14 kept of 42.

| Board | Kept | Dropped |
|---|---|---|
| Instruments | Contact sheet, Key wheel, Dust spectrum | Bit ledger, Helicorder, Test card |
| Light | Sequin record, Contour map, Pin shadows, Three grains | Engraving, Louvre |
| Type | Eye chart | One millisecond one pixel, Microprint, Paper tape, Odometer, Log printer |
| Systems | Life, Frost | Loom, Coral, Ants, Domains |
| Alchemy | none | all six |
| Perception | none | all six |
| Round 1 | Pinhole plate, Phosphor scope, Whole-song spiral | Spectrogram tape, Dithered light, Dots of dots |

Owner's direction with the verdicts: the display complements listening and must not pull focus from the music; next round explores colour variants, atmosphere, and album art as the colour source, built on the kept concepts, and experimental rather than safe.

