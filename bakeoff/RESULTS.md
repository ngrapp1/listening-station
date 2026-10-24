# Renderer bake-off, round 1 (24 October 2026; one day, rough)

The same turntable (unreal/parts + plate.glb), the same light layout and cameras
(bakeoff/scene.json), driven by the same engine stream, measured the same way
(engine stats; 12-frame bursts on a paused platter, pixels changing by more than
60 of 255 between frames, the display column excluded). 4K output on the TV.

| | Unreal 5.8 | Godot 4.7 | Babylon.js 9.32 WebGPU |
|---|---|---|---|
| Internal resolution | 67% (FSR 4 Quality) | 100% native | 100% native |
| Lighting tech | Lumen HW ray tracing, reflections with hit lighting | SDFGI, SSR, SSAO | SSR, SSAO2, TAA, shadow maps |
| Playing: fps / frame p50 / p99.9 | 56.7 / 17.6 ms / 26.4 ms | 110 / 9.1 ms / 9.1 ms | 107 / 7.0 ms / 14.5 ms |
| GPU time | 15.4 ms | 8.8 ms | not measurable in WebView2 (no timestamp queries) |
| Flicker, paused (pixels > 60) | 22,823 | 57 | 0 (suspect: verify the capture) |
| Visible artifacts | platter-edge flicker (FSR 4) | none seen | TAA ghosting: doubled arm base and lever |
| Port effort | the existing build | about 250 lines, one script | about 250 lines, one page |

Caveats: Unreal is the tuned build (live display, tuned materials, groove filter);
the other two are one-day ports (static display, approximate materials, no grooves,
looks not matched). Power draw and start-up time were not measured.

## Round 2: Godot at parity (24 October 2026)

Godot now runs Unreal's own logic and materials: the groove material (M_LS_Surface port,
per-song pressing), the driver's motion (track clock, platter spin-up and coast, arm on
the groove with spring and cue, gel meter), the Lit/Night blend with the driver's
strengths, and the live dot-matrix display (`bakeoff/godot/station.gd`, self-check in
`test_station.gd`). Night calibrated against an Unreal Night burst; Lit plate within 10
levels. Same script for both (`bakeoff/measure.sh`), same engine stream, 4K output.

| | Unreal 5.8 | Godot 4.7 |
|---|---|---|
| Internal resolution | 67% (FSR 4 Quality) | 100% native |
| Playing: fps / frame p50 / p99.9 | 57-60 / 16.7 ms / 25-31 ms | 107-110 / 9.1 ms / 9.1-11.4 ms |
| GPU time | 15.5 ms | 8.7 ms |
| Flicker, paused (pixels > 60 of 255, display column excluded) | 22,552 | 140 (scattered single pixels) |
| Open visual gaps | | Lit screen shows a key-light reflection; Night ring more orange, less bloom; record bowtie stronger; background darker |

Side by side on the TV: `bakeoff/switch.sh unreal` / `bakeoff/switch.sh godot`.
Comparison images: `parity_day1.jpg`, `parity_day1_lights.jpg`.
