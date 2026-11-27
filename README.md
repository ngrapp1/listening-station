# Listening Station

A full-screen hi-fi display for the 50" TCL mini-LED TV: a top-down record-player instrument driven by whatever the PC plays. Tauri 2 app, Rust engine plus a WebView2 face. The specification is [PLAN.md](PLAN.md); [CLAUDE.md](CLAUDE.md) says how the work is done. The style references are in [references/](references/).

**Status:** Beta 0.3.0 (27 November 2026): Station shows the Lathe, the Instrument kept on 26 November, from its reader folder (`readers/lathe`), driven by the engine's shared signals, with the evening kept on disk; every milestone check passes on the TV at 4K (120 fps). See [docs/milestone-instrument.md](docs/milestone-instrument.md).

## Layout

```
listening-station/
  PLAN.md, CLAUDE.md        specification and working rules
  references/               style reference images (PLAN.md §3c)
  registry/params.toml      every tunable value, declared once (PLAN.md §3b)
  src-tauri/                Rust: engine (capture, metadata, DSP, capture/replay),
                            parameter store, presets, HTTP/WebSocket server, app shell
  src/                      the face: renderer (WebGPU, WebGL2 fallback), shaders, faces/
  panel/index.html          tuning panel, served by the app, built from the registry
  scripts/                  toolchain check, Phase 0 checks, literal lint
  docs/                     phase reports and evidence
```

## On the PC

The working copy belongs in a plain local folder such as `C:\dev\listening-station`, not in Google Drive: see "Where this lives" below.

PowerShell blocks scripts by default, and `npm` is one. Allow local scripts once for your user account (no admin rights needed):

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

If you would rather not change the policy, use `npm.cmd` and `npx.cmd` in place of `npm` and `npx` below.

```powershell
git clone https://github.com/ngrapp1/listening-station C:\dev\listening-station
cd C:\dev\listening-station
npm install
powershell -ExecutionPolicy Bypass -File scripts\check-toolchain.ps1   # Rust (MSVC), build tools, Node, WebView2, Tauri CLI
npm run tauri dev        # development: hot reload of shaders and CSS
npm run tauri build      # release: src-tauri\target\release\listening-station.exe (+ per-user installer)
```

Before the first run: in Spotify, turn volume normalisation off and set the volume to 100 %. Set the Windows output device to 44.1 kHz / 24-bit. On the TV, use game mode with motion smoothing off.

The release build starts on demand; with `system.autostart` on it registers itself to start with Windows (per-user Run key, no prompt). It opens borderless full screen on the largest monitor. `system.monitor` and `system.autostart` change that. A dev build never registers itself.

## Tuning

- **Panel:** http://127.0.0.1:47800/ on the PC. To use it from a tablet, turn on *System → Panel on local network*. The panel then shows a LAN address with a pairing token, which is also printed on the face. Transport commands stay on 127.0.0.1.
- **Presets:** named per scope (global and each face), stored as JSON in `%APPDATA%\com.listeningstation.app\presets\`. They are safe to hand-edit. You can mark one as the default and assign A/B slots.
- **Captures:** *Record capture* stores 60 s of raw audio plus metadata and artwork. *Replay capture* loops it, so you can tune with no music playing. Three synthetic test signals are created on first run. The three musical references the plan asks for are recorded on the owner's PC as `ref-dense-blinding-lights`, `ref-dynamic-bach-prelude` and `ref-quiet-spiegel`.
- **Reference frames:** press `S` on the face or use the panel button. This saves a PNG with the full look embedded; *Restore look from frame* brings it back.
- **Hot reload:** under `npm run tauri dev`, edits to `.wgsl`, `.glsl` and `.css` apply without restarting or losing state. Edits to `registry/params.toml` do not: the engine embeds the registry, so restart `npm run tauri dev` after adding or changing parameters, or the face reports a missing struct member.
- **No hard-coded visuals:** `npm run lint` fails on numbers in shader or CSS source that should be registry parameters.

## Checks

`node scripts/phase0-all.mjs` runs every Phase 0 check unattended. It builds the release app if needed, restarts it for the persistence check, captures the TV, and writes `docs/evidence/phase0-windows.log`. Have Spotify open with a playlist queued. The individual steps:

```powershell
node scripts/phase0-check.mjs tuning           # presets, A/B time, one-frame apply, capture/replay, LAN token
node scripts/phase0-check.mjs persist-set      # then restart the app, then:
node scripts/phase0-check.mjs persist-verify
node scripts/phase0-check.mjs level            # plays 1 kHz at -18 dBFS and reads it back from loopback
node scripts/phase0-check.mjs skip             # with Spotify playing: time from "next" to new metadata
cd src-tauri; cargo test                       # DSP, registry, presets, capture format
```

## Development without Windows

`ls-tool headless` runs the engine and server without a window. `npm run dev` then serves the face at http://127.0.0.1:1420 for an ordinary browser.

```
cd src-tauri && LS_SOURCE=synthetic cargo run --bin ls-tool -- headless ./ls-data
npm run dev
```

Environment variables:

| Variable | Effect |
|---|---|
| `LS_SOURCE` | Startup source: `live`, `synthetic`, or `replay:<file.lscap>` |
| `LS_PORT` | Server port (default 47800; the LAN panel uses the next port) |
| `LS_DATA_DIR` | Data folder (default is the app data folder) |
| `LS_WINDOWED` | Skip full-screen placement |

`?renderer=webgl2` on the face URL forces the fallback renderer. The `system.renderer` parameter does the same from the panel.

## Where this lives

The source belongs in git, with a local working copy outside any synced folder:

- A Rust `target\` folder grows to several GB and tens of thousands of files, and `node_modules` adds more. Google Drive would sync all of it continuously, and its file locks can break a running `cargo build`.
- Git is the history and the backup. Drive adds nothing for source code.
- What is worth keeping outside git is the tuning work: presets, captures and reference frames in `%APPDATA%\com.listeningstation.app`. Point `LS_DATA_DIR` at a Drive folder if you want those synced.
