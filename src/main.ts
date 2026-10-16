// The face window. Boots from the engine, renders the active face every
// display frame, applies parameter changes on the next frame and reports
// back (apply latency, frame statistics).

import "@fontsource-variable/inter";
import "./style.css";
import { createRenderer, type FaceShaders, type Renderer } from "./gpu/renderer";
import { Params, REF_HEIGHT_PX } from "./params";
import { FrameStats } from "./stats";
import { makeTransport } from "./transport";
import type { Face } from "./faces/face";
import type { MediaState } from "./types";
import { DebugFace } from "./faces/debug/debug";
import { InstrumentFace } from "./faces/instrument/instrument";
import { ThreeRenderer } from "./gpu/three-renderer";
// Shader sources are imported here only, so a shader edit hot-reloads in place
// instead of reloading the page through the face modules.
import debugWgsl from "./faces/debug/debug.wgsl?raw";
import debugGlsl from "./faces/debug/debug.glsl?raw";
import instrumentWgsl from "./faces/instrument/instrument.wgsl?raw";

import { POLAR_COLS, POLAR_ROWS } from "./gpu/polar";

const STATS_PERIOD_MS = 1000;

const shaders = {
  debug: { wgsl: debugWgsl, glsl: debugGlsl } as FaceShaders,
  instrument: { wgsl: instrumentWgsl, glsl: "" } as FaceShaders,
};
const shadersFor = (f: Face) => (f.name === "debug" ? shaders.debug : shaders.instrument);

function makeFace(name: string, host: HTMLElement, params: Params): Face {
  return name === "debug" ? new DebugFace(host, params) : new InstrumentFace(name, host, params);
}

/// Decode the engine's base64 artwork for the GPU.
async function artworkBitmap(m: MediaState): Promise<ImageBitmap | null> {
  if (!m.artwork) return null;
  const bytes = Uint8Array.from(atob(m.artwork.b64), (c) => c.charCodeAt(0));
  return createImageBitmap(new Blob([bytes], { type: m.artwork.mime }));
}

const percentile = (xs: number[], p: number) => {
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.min(s.length - 1, Math.floor((p / 100) * s.length))];
};

async function main() {
  const transport = makeTransport();
  const boot = await transport.boot();
  const params = new Params(boot.registry, boot.values);
  const host = document.getElementById("face")!;
  let canvas = document.getElementById("gl") as HTMLCanvasElement;
  const errBox = document.getElementById("error")!;
  // `?renderer=` overrides the registry setting (diagnostics).
  const prefer = new URLSearchParams(location.search).get("renderer") ?? String(rendererChoice(boot.values));

  let face = makeFace(boot.face, host, params);
  let renderer: Renderer;
  try {
    if (face.name === "cover3d") {
      // The live 3D instrument: the model drawn by three.js (PLAN.md §3c).
      const r = await ThreeRenderer.create(canvas, params);
      (face as InstrumentFace).setModelGeometry(r.geometry);
      r.setScreenSource(() => (face as InstrumentFace).screenInfo());
      renderer = r;
    } else {
      renderer = await createRenderer(canvas, params, face.name, shadersFor(face), prefer);
    }
  } catch (e) {
    if (!face.webgpuOnly) {
      errBox.textContent = String(e);
      throw e;
    }
    // Instrument faces need WebGPU (no GLSL twin): show the debug face and
    // say why. A fresh canvas, since the failed attempt may hold a context.
    console.warn(`${face.name} face could not start:`, e);
    face.dispose();
    face = new DebugFace(host, params);
    const used = document.getElementById("gl") as HTMLCanvasElement;
    canvas = used.cloneNode() as HTMLCanvasElement;
    used.replaceWith(canvas);
    renderer = await createRenderer(canvas, params, face.name, shadersFor(face), prefer);
    errBox.textContent = `The ${boot.face} face could not start; showing the debug face.
${e}`;
  }
  canvas = document.getElementById("gl") as HTMLCanvasElement;

  const applyCss = () => params.applyCss(document.documentElement, window.innerHeight);
  applyCss();

  // Polar prefix sums for the instrument's label blur, built off the main thread.
  const polarWorker = face.webgpuOnly ? new Worker(new URL("./gpu/polar.worker.ts", import.meta.url), { type: "module" }) : null;
  let artHash = -1;
  let polarId = 0;
  if (polarWorker) {
    polarWorker.onmessage = (e: MessageEvent<{ id: number; data: Float32Array }>) => {
      if (e.data.id === polarId) renderer.setPolar({ data: e.data.data, rows: POLAR_ROWS, cols: POLAR_COLS + 1 });
    };
  }
  const onMedia = (m: MediaState) => {
    face.onMedia(m);
    const h = m.artwork?.hash ?? 0;
    if (h === artHash) return;
    artHash = h;
    artworkBitmap(m)
      .then(async (img) => {
        if (h !== artHash) return;
        renderer.setArtwork(img);
        const id = ++polarId;
        if (!polarWorker) return;
        if (!img) return renderer.setPolar(null);
        const copy = await createImageBitmap(img);
        polarWorker.postMessage({ id, img: copy }, [copy]);
      })
      .catch((e) => console.warn("artwork decode failed", e));
  };
  onMedia(boot.media);
  face.onState(boot.state);

  // A reference frame requested from the face (the screen could not be read):
  // encoded right after the next draw, while the canvas still holds it.
  let captureName: string | null = null;
  const sendCapture = (name: string) =>
    canvas.toBlob(async (blob) => {
      if (!blob) return console.warn("frame capture failed");
      const bytes = new Uint8Array(await blob.arrayBuffer());
      let bin = "";
      for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
      transport.cmd({ cmd: "frame_png", name, png: btoa(bin) }).catch((e) => console.warn("frame_png", e));
    }, "image/png");

  // A parameter change is acknowledged after the first frame drawn with it.
  let frameNo = 0;
  let pendingAck: { seq: number; frame: number } | null = null;

  transport.onEvent((ev) => {
    switch (ev.type) {
      case "frame":
        face.onFrame(ev);
        break;
      case "media":
        onMedia(ev.media);
        break;
      case "params":
        // The renderer is chosen at start-up: switching it restarts the face.
        if ("system.renderer" in ev.values && ev.values["system.renderer"] !== params.values["system.renderer"]) location.reload();
        params.set(ev.values);
        applyCss();
        pendingAck = { seq: ev.seq, frame: frameNo };
        break;
      case "capture":
        captureName = ev.name;
        break;
      case "state":
        // Another face selected: start it fresh.
        if (ev.state.face !== boot.face) location.reload();
        face.onState(ev.state);
        break;
    }
  });

  const resize = () => {
    const dpr = window.devicePixelRatio || 1;
    renderer.resize(Math.round(window.innerWidth * dpr), Math.round(window.innerHeight * dpr));
    applyCss();
  };
  window.addEventListener("resize", resize);
  resize();

  // Keys on the face: S saves a reference frame (full resolution, look
  // embedded); L switches Lit and Night; F or F11 (or a double-click) enters
  // or leaves full screen; Esc leaves it.
  const fullscreen = async (want?: boolean) => {
    if (transport.kind === "tauri") {
      const { getCurrentWindow } = await import("@tauri-apps/api/window");
      const w = getCurrentWindow();
      await w.setFullscreen(want ?? !(await w.isFullscreen()));
    } else if (want ?? !document.fullscreenElement) await document.documentElement.requestFullscreen();
    else if (document.fullscreenElement) await document.exitFullscreen();
  };
  const warn = (err: unknown) => console.warn(err);
  window.addEventListener("keydown", (e) => {
    const k = e.key.toLowerCase();
    if (k === "s") transport.cmd({ cmd: "screenshot" }).catch(warn);
    else if (k === "l") transport.cmd({ cmd: "set", id: "light.state", value: params.values["light.state"] === "lit" ? "night" : "lit" }).catch(warn);
    else if (k === "f" || e.key === "F11") {
      e.preventDefault();
      fullscreen().catch(warn);
    } else if (e.key === "Escape") fullscreen(false).catch(warn);
  });
  window.addEventListener("dblclick", () => fullscreen().catch(warn));

  const stats = new FrameStats();
  let last = performance.now();
  let lastStats = last;
  const t0 = last;

  const loop = (now: number) => {
    const dt = Math.max(0, (now - last) / 1000);
    last = now;
    stats.tick(now);
    const dyn = face.tick(dt);
    face.layout(window.innerWidth, window.innerHeight);
    // Wrap time on a multiple of the ground period to keep shader precision.
    const wrap = params.num("ground.variation_period_s") * 64;
    renderer.draw({ time: ((now - t0) / 1000) % wrap, frame: frameNo, unit: canvas.height / REF_HEIGHT_PX, dyn });
    if (captureName) {
      sendCapture(captureName);
      captureName = null;
    }
    if (pendingAck) {
      const { seq, frame } = pendingAck;
      pendingAck = null;
      transport.cmd({ cmd: "ack", seq, frames: frameNo - frame + 1 }).catch(() => {});
    }
    frameNo++;
    if (now - lastStats >= STATS_PERIOD_MS) {
      lastStats = now;
      const p50 = stats.percentile(50);
      const p999 = stats.percentile(99.9);
      const gpu = renderer.takeGpuTimes();
      const gpuP50 = gpu.length ? percentile(gpu, 50) : null;
      const gpuMax = gpu.length ? Math.max(...gpu) : null;
      const gpuText = gpuP50 != null ? ` · gpu ${gpuP50.toFixed(2)} ms (max ${gpuMax!.toFixed(2)})` : "";
      face.diagText = `${renderer.kind} · ${renderer.output} · ${canvas.width}×${canvas.height} · ${(1000 / (p50 || 1)).toFixed(1)} fps · p99.9 ${p999.toFixed(2)} ms · dropped ${stats.dropped}${gpuText}`;
      transport
        .cmd({ cmd: "stats", fps: 1000 / (p50 || 1), p50, p999, dropped: stats.dropped, frames: stats.frames, renderer: renderer.kind, output: renderer.output, width: canvas.width, height: canvas.height, gpu_p50: gpuP50, gpu_max: gpuMax, face: face.report?.() })
        .catch(() => {});
    }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);

  // Hot reload of the face's shaders keeps all face state.
  if (import.meta.hot) {
    import.meta.hot.accept(["./faces/debug/debug.wgsl?raw", "./faces/debug/debug.glsl?raw", "./faces/instrument/instrument.wgsl?raw"], ([dw, dg, iw]) => {
      if (dw) shaders.debug.wgsl = dw.default;
      if (dg) shaders.debug.glsl = dg.default;
      if (iw) shaders.instrument.wgsl = iw.default;
      errBox.textContent = renderer.setShaders(shadersFor(face)) ?? "";
    });
  }
}

function rendererChoice(values: Record<string, unknown>) {
  return values["system.renderer"] ?? "auto";
}

main();
