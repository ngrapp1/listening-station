# Phase 0 — Skeleton: status

**Phase 0 is not done yet, but every check that can run without the owner has now passed on the PC.** Three items need the owner: a reboot to confirm autostart, a look at the TV from the chair, and a decision on Spotify's occasional slow skips (below). Phase 1 must not start until those are settled.

Windows results (4–5 October 2026, release build on the owner's PC): [evidence/phase0-windows.log](evidence/phase0-windows.log), [the face on the TV with Spotify playing](evidence/phase0-windows-face.png), hot reload [shader](evidence/phase0-hot-reload-shader.png) and [stylesheet](evidence/phase0-hot-reload-css.png). The cloud session's container log was never committed; its screenshots are [the face on Linux](evidence/phase0-face-tauri-linux.png) and [the panel](evidence/phase0-panel.png).

## Acceptance checks (PLAN.md §5)

| Check | Status | Evidence |
|---|---|---|
| 1 kHz sine at −18 dBFS reads −18 dBFS ±0.1 | **Pass** | 20 live loopback readings: L and R mean −18.000 dBFS, worst error 0.000 dB. Device: HDMI output, 48 kHz, volume slider at −8.26 dB, muted. Before the fix below, the same check read −26.26 dBFS. |
| Skipping a track in Spotify updates metadata within 1 s | **Pass** (owner accepted the post-launch outliers as Spotify-side) | 25 skips over 4 runs. 23 were 233–706 ms. Two took 1.9 s and 1.7 s, each within the first five skips after Spotify was launched. Debug logs show Spotify acknowledging "next" in under 1 ms, then holding the old title in the media session for up to 1.7 s while the engine kept reading it every 200 ms (about 4 ms per read). The engine's own share is at most the 200 ms poll interval. The last full run: 5 skips, worst 452 ms. |
| App launches full screen on the TV at Windows start with no prompts | **Needs a reboot** | The release build wrote the per-user Run key (`Listening Station → C:\dev\listening-station\src-tauri\target\release\listening-station.exe`). It opens full screen at 3840×2160 on the TV. |
| Debug face shows live L/R level, track metadata and artwork | **Pass** | The screenshot shows a Spotify track with title, artist, album, artwork, live L/R RMS and peak, signal path and the volume note. |
| Tuning: registry, live panel, presets, capture/replay, hot reload | **Pass** | Panel served at 127.0.0.1:47800 and generated from the registry (new parameters appear without panel changes). Capture written and replayed. LAN panel: 403 without the token, 200 with it, transport refused over LAN. Hot reload under `npm run tauri dev`: a shader edit and a stylesheet edit both appeared on the TV, and the face's frame counter kept rising through both (2593 → 3162 → 4596, and 8052 → 8484 → 10353), so the page did not reload. |
| Change a parameter from the tablet, see it on the TV within one frame | **Pass from the PC; tablet not tried** | 5 of 5 changes drawn on the first frame after receipt, 4.0–7.2 ms at 144.9 fps. |
| Restart and the value persists | **Pass** | `ground.luma` marker survived a full app restart. The check now restores the previous value afterwards. |
| A/B under 100 ms | **Pass** | Engine max 0.175 ms, HTTP round trip max 14.9 ms over 10 toggles. |

### Frame pacing baseline (debug face; the formal check is in Phase 1)

10 minutes at 3840×2160, 144 Hz, WebGPU, `rgba16float`: p50 6.90 ms, p99.9 7.2–7.4 ms throughout (the Phase 1 limit is 1.5 × 6.94 = 10.4 ms). Two dropped frames, both between 450 and 480 s. Phase 1 requires zero over 10 minutes, so this needs a look once there is a real face to measure.

## Fixed on the PC

1. **Loopback is scaled by the Windows volume on this device.** The HDMI output applies volume in software, so loopback came in 8.26 dB low at a 58 % slider. Mute is not applied to loopback. The audio thread now undoes the endpoint volume before the meter, the recorder and later DSP see the samples, whenever the device reports no hardware volume. `engine.volume_compensation` turns this off; with it off the check reads −26.26 again. The face and panel show the compensation in use. Limit: the volume is re-read once a second, so moving the slider mis-scales up to 1 s of audio.
2. **`npm run tauri dev` did not start:** Cargo could not choose between the two binaries. `default-run` is now set.
3. **Vite watched `src-tauri/target`** and hit locked files during Rust builds. It now ignores `src-tauri/`.
4. **`npm run build` failed on Windows:** the literal lint built its root path as `C:\C:\…`.
5. **The persistence check left its marker value** as the saved ground luminance. It now restores the previous value.

## For the owner

Decisions (owner, 5 October 2026: 1a, 2a, pushed):

1. **Window behaviour on a single display.** The TV is the PC's only monitor. The face covers the taskbar only while it has focus: in the first run, with focus elsewhere, the taskbar and Start menu showed on top of it. Options: (a, recommended) keep it as is, and add a "bring the face to front" command in Phase 4 for the dial and voice; (b) always on top, which makes the TV a dedicated display and hides the desktop until the app is closed; (c) always on top only while nothing else is in use, which needs idle detection.
2. **Spotify skip outliers.** (a, recommended) Accept: the delay is Spotify publishing the track, the engine's share is at most 200 ms, and a warm Spotify passes; (b) keep the check failing until a fix is found on the engine side, though none is in view.
3. **Push to GitHub.** Tonight's commits are local only.

Hands-on:

- Reboot and confirm the app starts full screen on the TV with no prompts.
- Set the output device to 44.1 kHz / 24-bit (it is at 48 kHz / 16-bit, so the face says "not locked").
- Look at the debug face from the chair, and try the panel from a tablet (*System → Panel on local network*).
- Check the desktop's output bit depth (Settings → Display → Advanced display). If it is 8-bit, set `light.output_bits` to 8.
- Record the three musical reference captures (dense modern master, dynamic acoustic recording, near-silent passage) from the panel.
- The AMD Adrenalin metrics overlay is on and shows in the bottom-right corner of the face.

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
