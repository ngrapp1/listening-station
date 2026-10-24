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
