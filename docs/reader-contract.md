# The reader contract

How a reader (a face: the Lathe, later the Turntable and others) plugs into Station. PLAN.md §1a item 6; built in milestone step 4 (26 November 2026). The Lathe (`readers/lathe/`) is the first reader on it.

## A reader is a folder

```
readers/<id>/
  manifest.toml   what the reader is and uses (below)
  params.toml     its settings: [[group]] and [[param]] tables, registry format (registry/params.toml explains the fields)
  index.html      its page (the manifest's `entry`), plus any files it loads
```

Adding a reader adds a folder. Nothing in the engine is edited:
- The build (`src-tauri/build.rs`) merges every `readers/*/params.toml` into the registry Station embeds. So a reader's settings appear in Station's panel, persist, take part in presets, and are read and written like any other parameter. A rebuild is needed after changing them.
- Station lists readers from their manifests at run time (`GET /api/readers`) and serves their files at `/readers/<id>/<file>` (`src-tauri/src/readers.rs`). `LS_READERS_DIR` points it at another folder.

## The manifest

```toml
id = "lathe"                 # folder name, also the prefix of its parameter ids (lathe.*)
name = "Lathe"
kind = "device"              # "medium" (a real carrier: record, tape) or "device" (invented)
entry = "index.html"         # opened full screen as /readers/<id>/<entry>?face
signals = [...]              # the shared signals it reads (below)
metadata = [...]             # title, artist, album, artwork
state = ["evening"]          # engine-kept state it reads across tracks
modes = ["now playing"]      # its screen modes
controls = { K = "..." }     # its keys (letters only, never function keys)
lights = ["lit"]             # light states it supports
budget = { fps_min = 60, fps_target = 120, frame_ms_p99 = 16.7 }   # its quality-gate budget
```

## What a reader gets from Station

All on `http://127.0.0.1:47800`; a reader must not compute these itself.

| Endpoint | What | Rate |
|---|---|---|
| `ws /signals` | Shared signals, one JSON frame per 1/120 s of audio: `time`, `duration`, `playing`, `active`, `peak_db`; 64 `bands` and `slow` bands (40 Hz to 16 kHz, 0..1), `level`, `slow_level`, `chroma` (12), `key_pc`, `flux`, `corr`; per track `key`, `chord`, `bpm`, `db`, `corr_s`; metadata `name`, `title`, `artist`, `album`, `app`, `rate`. Source: `src-tauri/src/engine/signals.rs`. | 120 Hz |
| `GET /art` | The current cover artwork (image bytes). | on demand |
| `ws /ws` | `hello` with the bootstrap (registry and every parameter value), then `params` messages whenever values change. A reader follows its own `<id>.*` values from here. | on change |
| `POST /api/cmd` | `{"cmd":"set","id":"<id>.<name>","value":...}` writes one of its settings (keys on the face use this). | on demand |
| `GET /api/evening` | The evening (below). | on demand |
| `ws /signals` (same socket) | Surface Dial events, `{"type":"dial","event":"rotate"\|"press"\|"release"\|"click","degrees","angle","pressed"}`. | on use |
| `POST /api/cmd` `{"cmd":"dial_capture","on":true}` | The reader holds the Dial (its settings are open): a click goes to it instead of play and pause. | on change |

### Guarantees

- **Same numbers for every reader.** The signals are computed once in the engine. They are a line-for-line port of the round-10 page analysis: `node scripts/signals-parity.mjs` compares the two frame by frame.
- **Repeatable.** Frames step in whole hops of audio, never by wall clock or block size. A replayed capture gives exactly the live frames: `node scripts/signals-replay-check.mjs`.
- **A track is its name.** Per-track state (key, tempo, the evening's record) restarts when the name changes or the same name plays again from the start. A changing length (browser streams) does not count.

## State across tracks: the evening

The engine keeps the listening session in `%APPDATA%\com.listeningstation.app\evening.json` (`src-tauri/src/engine/evening.rs`), from live audio only.

- **Survives restarts.** It continues after Station restarts.
- **New evenings.** A gap of more than `engine.evening_gap_h` hours without sound (3 by default) starts a new evening; the previous one is kept as `evening-<start>.json`.
- **One record per track** (40 at most), in order:

  | Field | What |
  |---|---|
  | `title`, `artist`, `album` | from the player |
  | `key`, `bpm` | per track, from the shared signals |
  | `start` | unix ms |
  | `dur` | the track's length |
  | `lv`, `cn` | level and spectral centroid every half second of song time; a part not heard is 0 |

- **Skipped:** tracks the player has not named.

## Not yet in the contract (later steps or later milestones)

- **Reader switching.** Switching readers (`reader next`, the dial, cross-fades) and loading more than one reader.
- **Visual editor.** The owner's visual editor.
- **Screen modes and quality gates.** Screen modes beyond each reader's own, and automated quality gates per reader (step 6 measures the Lathe by hand).
- **Installed builds.** An installed build serving `readers/` from the app's resources (step 7).
- **Cover palette.** The palette is still computed by the reader from `/art`.
