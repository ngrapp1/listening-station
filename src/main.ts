// The face window. Boots from the engine, renders the active face every
// display frame, applies parameter changes on the next frame and reports
// back (apply latency, frame statistics).

import "@fontsource-variable/inter";
import "./style.css";
import { createRenderer, type Renderer } from "./gpu/renderer";
import { Params, REF_HEIGHT_PX } from "./params";
import { FrameStats } from "./stats";
import { makeTransport } from "./transport";
import { DebugFace } from "./faces/debug/debug";
import debugWgsl from "./faces/debug/debug.wgsl?raw";
import debugGlsl from "./faces/debug/debug.glsl?raw";

const STATS_PERIOD_MS = 1000;

async function main() {
  const transport = makeTransport();
  const boot = await transport.boot();
  const params = new Params(boot.registry, boot.values);
  const host = document.getElementById("face")!;
  let canvas = document.getElementById("gl") as HTMLCanvasElement;
  const errBox = document.getElementById("error")!;
  // `?renderer=` overrides the registry setting (diagnostics).
  const prefer = new URLSearchParams(location.search).get("renderer") ?? String(rendererChoice(boot.values));

  const face = new DebugFace(host, params);
  let renderer: Renderer;
  try {
    renderer = await createRenderer(canvas, params, face.name, { wgsl: debugWgsl, glsl: debugGlsl }, prefer);
  } catch (e) {
    errBox.textContent = String(e);
    throw e;
  }
  canvas = document.getElementById("gl") as HTMLCanvasElement;

  const applyCss = () => params.applyCss(document.documentElement, window.innerHeight);
  applyCss();
  face.onMedia(boot.media);
  face.onState(boot.state);

  // A parameter change is acknowledged after the first frame drawn with it.
  let frameNo = 0;
  let pendingAck: { seq: number; frame: number } | null = null;

  transport.onEvent((ev) => {
    switch (ev.type) {
      case "frame":
        face.onFrame(ev);
        break;
      case "media":
        face.onMedia(ev.media);
        break;
      case "params":
        // The renderer is chosen at start-up: switching it restarts the face.
        if ("system.renderer" in ev.values && ev.values["system.renderer"] !== params.values["system.renderer"]) location.reload();
        params.set(ev.values);
        applyCss();
        pendingAck = { seq: ev.seq, frame: frameNo };
        break;
      case "state":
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

  // Reference frame: a key saves a full-resolution screenshot with the look embedded.
  window.addEventListener("keydown", (e) => {
    if (e.key === "s" || e.key === "S") transport.cmd({ cmd: "screenshot" }).catch((err) => console.warn(err));
  });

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
      face.diagText = `${renderer.kind} · ${renderer.output} · ${canvas.width}×${canvas.height} · ${(1000 / (p50 || 1)).toFixed(1)} fps · p99.9 ${p999.toFixed(2)} ms · dropped ${stats.dropped}`;
      transport
        .cmd({ cmd: "stats", fps: 1000 / (p50 || 1), p50, p999, dropped: stats.dropped, frames: stats.frames, renderer: renderer.kind, output: renderer.output, width: canvas.width, height: canvas.height })
        .catch(() => {});
    }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);

  // Hot reload of the face's shaders keeps all face state.
  if (import.meta.hot) {
    let wgsl = debugWgsl;
    let glsl = debugGlsl;
    import.meta.hot.accept(["./faces/debug/debug.wgsl?raw", "./faces/debug/debug.glsl?raw"], ([w, g]) => {
      if (w) wgsl = w.default;
      if (g) glsl = g.default;
      const err = renderer.setShaders({ wgsl, glsl });
      errBox.textContent = err ?? "";
    });
  }
}

function rendererChoice(values: Record<string, unknown>) {
  return values["system.renderer"] ?? "auto";
}

main();
