# Ambient light from the webcam: scope

**Status:** scoped, not built. Requested by the owner on 5 October 2026.

## What it does

The webcam measures how bright the room is, and roughly its colour. The display follows at the slow time scale of PLAN.md §3. In a dark room the instrument sits low and Night-like. With a lamp or daylight it rises, so it never looks like a hole in a bright room or a glare source in a dark one.

## Hardware on this PC (checked 5 October 2026)

- Webcam: **Dell WB7022** (UVC). It reports exposure and gain, and should allow manual exposure. This needs confirming with the camera before building.
- **No ambient light sensor.** Windows `LightSensor.GetDefault()` returns none, so the camera is the only source.

## Design

**Capture in the engine (Rust), not the web view.**
- `getUserMedia` in WebView2 raises a permission prompt, which breaks "always ready, no prompts".
- Native capture through Media Foundation keeps the camera out of the page and lets the engine fix the exposure.
- The reading is published like the other analysis data.

**Measure light, not picture brightness.**
- Webcams expose automatically, so the mean pixel value says little about the room.
- The engine locks exposure and gain (manual mode).
- Where the camera refuses manual mode, it reads the exposure time and gain it chose and divides them out.
- Result: one relative illuminance number, plus a white-point estimate (mean chromaticity of the brightest, unsaturated pixels).

**Calibrate with two captures, not lux.**
- From the panel the owner presses *This is dark* (room as dark as it gets, TV on) and *This is bright*. Readings are normalised to 0–1 between them.
- That replaces absolute photometry.
- It also absorbs the camera's position and the room.

**The TV lights the room (feedback).**
- The camera sees light the TV itself emits. Brighter output → higher reading → brighter output.
- Two guards:
  1. A calibration step measures the camera's response to the face's own average luminance (which the renderer knows exactly) and subtracts it.
  2. The loop gain from reading to output is kept below 1, with a long time constant, so the loop cannot run away.
- A check proves it (below).

**Slow and calm.**
- Ambient changes are smoothed over a minute or more (registry parameter).
- They count against the stimulation budget's luminance rate-of-change cap (PLAN.md §3d).
- Switching a lamp on raises the display over many seconds; nothing reacts to someone walking past.

**What ambient drives (registry curves, all off by default until tuned):**
- ground luminance, body luminance, emissive peak, type luminance;
- the Night/Lit light state, with hysteresis so it never flips back and forth;
- optionally, a faint shift of the instrument's white point toward the room's (in OKLab).

**Privacy.**
- Frames are reduced to a few numbers in memory and discarded immediately.
- Nothing is written to disk, logged or sent anywhere, and the reading is not exposed on the LAN panel.
- A capture-off switch closes the camera entirely.
- A test asserts that the capture path never touches the file system.

**Sampling (owner: the LED may be on only while a reading is taken).**
- The engine opens the camera, sets manual exposure, lets it settle, reads a few frames at the lowest resolution, and closes it again.
- The activity LED is lit for that second or two only.
- Readings are spaced by a registry interval (default about a minute). This is plenty for a reading smoothed over minutes.
- A large change, such as a lamp switched on, is picked up at the next reading.

## Acceptance checks (when built)

- A lamp switched on: the reading rises and settles within the configured time constant. No visible step on the TV.
- 10 minutes with steady room light: the ambient-driven output varies by less than one dither LSB (no oscillation from the TV's own light).
- Capture adds no dropped frames over a 10-minute soak.
- The camera is released after every reading: the activity LED is off between readings (owner observes; the engine logs open and close times).
- With the capture switch off, the camera is never opened.
- No image data reaches disk (file-system test on the capture path).

## Owner decisions (5 October 2026)

1. **Camera position:** on the TV, facing the chair. It sees the room as the TV lights it, so the feedback guard is required.
2. **Influence:** brightness, the Night/Lit state and a faint white-point shift toward the room's colour.
3. **LED:** on only while a reading is taken, then the camera closes (see Sampling).
4. **When:** Phase 4b, after control and idle dimming.

## Where it fits

After Phase 1 milestone 4 (Night and Lit exist to be driven) and alongside Phase 4 (idle dimming already touches the same luminance controls). Recommended: build it as Phase 4b, after control and dimming.

## Rough size

- Engine capture, exposure lock and calibration: the largest part.
- Feedback compensation and the smoothing model.
- Panel controls: the two calibration buttons, capture on/off and a live reading.
- Registry curves and their use in the faces.
- About the size of Phase 0's metadata and capture work together.
