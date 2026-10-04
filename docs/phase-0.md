# Phase 0 — Skeleton: status

**Phase 0 is not done.** Everything is built, and every check that can run off Windows has passed with measured evidence. The checks that need the PC, the TV and Spotify have not been run yet, so Phase 1 must not start until they pass.

The container results are in [evidence/phase0-container.log](evidence/phase0-container.log). The screenshots are [the face in the real Tauri app on Linux](evidence/phase0-face-tauri-linux.png) and [the tuning panel](evidence/phase0-panel.png).

## Acceptance checks (PLAN.md §5)

| Check | Status | Evidence / how to run |
|---|---|---|
| 1 kHz sine at −18 dBFS reads −18 dBFS ±0.1 | **DSP verified; loopback path needs the PC.** | Meter unit test: −18.0000 dBFS RMS at 44.1, 48 and 96 kHz. Through the engine and command endpoint: −18.00 (synthetic source and replayed capture). On the PC: `node scripts/phase0-check.mjs level` |
| Skipping a track in Spotify updates metadata within 1 s | **Needs the PC** | Metadata is polled every 200 ms (`engine.metadata_poll_ms`). On the PC: `node scripts/phase0-check.mjs skip` |
| App launches full screen on the TV at Windows start with no prompts | **Needs the PC** | The release build registers an HKCU Run entry (no UAC) and goes borderless full screen on the largest monitor. On Linux the window covers the display (screenshot). |
| Debug face shows live L/R level, track metadata and artwork | **Verified with replay and synthetic sources; live needs the PC** | See the screenshot. Live WASAPI loopback and media-session code type-checks against the Windows target but has never run. |
| Tuning: registry, live panel, presets, capture/replay, hot reload | **Verified** | `phase0-check.mjs tuning`: A/B in 0.7 ms (engine) / 12 ms (HTTP round trip); every change drawn on the first frame after it arrived; 5 s capture written and replayed at −18.00 dBFS; LAN panel 403 without token. Persistence across restart passed. Hot reload: shader edit applied with no page reload. |
| Change a parameter from the tablet, see it on the TV within one frame | **Verified in a browser; needs the TV** | The face acknowledges each change with the number of frames from receipt to first draw: always 1 so far. The panel shows this as "Apply latency". |
| Restart and the value persists | **Verified** | `persist-set`, restart, `persist-verify` |
| A/B under 100 ms | **Verified** | 0.70 ms max over 10 toggles |

## What was built

- **Engine** (`src-tauri/src/engine/`):
  - WASAPI loopback on the default render device (`wasapi` 0.25). It reopens when the default device changes and keeps the clock running through silence.
  - System media session via the `windows` 0.62 crate: title, artist, album, artwork, duration, position, play state and transport.
  - Endpoint volume, in both the slider value and dB.
  - AES17 RMS and sample-peak meter.
  - Capture/replay and synthetic sources.
- **Tuning system**:
  - `registry/params.toml` is the single declaration of every parameter, with id, label, group, scope, type, range, default and unit.
  - The store has persistence, presets per scope, a default preset and A/B.
  - HTTP + WebSocket server on 127.0.0.1, plus the optional LAN panel with a pairing token.
  - The panel is generated from the registry.
  - Reference frames embed the look in the PNG.
  - `scripts/lint-literals.mjs` runs as part of `npm run build`.
- **Face**:
  - WebGPU renderer that renders into an `rgba16float` scene and presents to an `rgba16float` canvas with blue-noise dither (void-and-cluster).
  - WebGL2 fallback, chosen automatically by a start-up self-test or by the `system.renderer` parameter.
  - Fixed-timestep spring model for meter motion.
  - Frame-pacing statistics (p50 and p99.9 frame interval, dropped frames) reported to the panel.
- **Verified crate names (October 2026):**
  - `tauri` 2.12, `wasapi` 0.25, `windows` 0.62, `ebur128` 0.1.10 (for Phase 3), `axum` 0.8, `xcap` 0.9.
  - Tauri plugins: autostart 2.7, single-instance 2.5.
  - Front end: Vite 8, TypeScript 7.

## Decisions and deviations

1. **Captures store raw PCM, not analysis frames.** A capture holds 60 s of PCM, the metadata timeline and the artwork. Replay runs the current DSP again, so captures stay valid as Phases 1–3 add analysis (groove data, constant-Q, loudness).
2. **The reference captures are not musical yet.** On first run the app writes three short synthetic captures (a tone, dynamic pink noise, near-silence), so replay works out of the box. The plan's three musical references must be recorded on the PC from real playback.
3. **The Surface Dial fine adjust is deferred to Phase 4,** where dial input (RadialController) arrives. The registry and panel are ready for it. `dim` and `wake` also wait for Phase 4 and currently return an error that says so.
4. **Metadata is polled, not subscribed.** Polling every 200 ms meets the 1 s target with less code than GSMTC event subscriptions. Artwork is re-read for 4 s after a track change, because players often publish the title before the thumbnail.
5. **Level convention.** The meter reads RMS in AES17 dBFS over a 300 ms rectangular window, plus sample peak. A sine reads the same on both, so the −18 check is unambiguous. VU ballistics and true peak come in Phase 3.
6. **Each face shader exists twice,** in WGSL and in GLSL for the WebGL2 fallback. That is cheap for the debug face. If the instrument shaders grow large, generating the GLSL with naga is the alternative.
7. **The panel is not linted.** It is a tool page, not a face, and its look is not tuned from the TV.

## Things to watch on the PC

- **WebGPU is unverified.** The container's headless Chromium cannot create a working WebGPU device. The WGSL validates with naga, and the WebGL2 path renders correctly. On the PC the face's diagnostic line should read `webgpu · rgba16float`. If the self-test fails, the face falls back to WebGL2 and logs why.
- **Output bit depth.** A float canvas only reaches 10-bit output if the desktop runs at 10-bit (usually with HDR or auto colour management on). Otherwise set `light.output_bits` to 8 so the dither matches.
- **Loopback and system volume.** Run the level check at 100 % and again at 50 % volume to see whether endpoint volume scales the captured level on this device (PLAN.md §6).
- **Unfocused rendering.** Background throttling is disabled in the window config, but confirm the face keeps its frame rate with another window focused.
