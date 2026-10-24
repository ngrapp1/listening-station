// Renderer bake-off, Babylon.js on WebGPU (PLAN.md 1a): the shared scene (../scene.json),
// driven by the engine's stream like the Unreal driver, reporting the same stats and bursts.
import { WebGPUEngine } from "@babylonjs/core/Engines/webgpuEngine";
import "@babylonjs/core";   // the full core with its side effects (engine extensions); size does not matter for the bake-off
import { Scene } from "@babylonjs/core/scene";
import { Vector3, Matrix } from "@babylonjs/core/Maths/math.vector";
import { Color3, Color4 } from "@babylonjs/core/Maths/math.color";
import { FreeCamera } from "@babylonjs/core/Cameras/freeCamera";
import { Camera } from "@babylonjs/core/Cameras/camera";
import { PointLight } from "@babylonjs/core/Lights/pointLight";
import { ShadowGenerator } from "@babylonjs/core/Lights/Shadows/shadowGenerator";
import "@babylonjs/core/Lights/Shadows/shadowGeneratorSceneComponent";
import { TransformNode } from "@babylonjs/core/Meshes/transformNode";
import { Mesh } from "@babylonjs/core/Meshes/mesh";
import { MeshBuilder } from "@babylonjs/core/Meshes/meshBuilder";
import { VertexBuffer } from "@babylonjs/core/Buffers/buffer";
import { PBRMaterial } from "@babylonjs/core/Materials/PBR/pbrMaterial";
import { RawTexture } from "@babylonjs/core/Materials/Textures/rawTexture";
import { Texture } from "@babylonjs/core/Materials/Textures/texture";
import { ImageProcessingConfiguration } from "@babylonjs/core/Materials/imageProcessingConfiguration";
import { SSRRenderingPipeline } from "@babylonjs/core/PostProcesses/RenderPipeline/Pipelines/ssrRenderingPipeline";
import { SSAO2RenderingPipeline } from "@babylonjs/core/PostProcesses/RenderPipeline/Pipelines/ssao2RenderingPipeline";
import { TAARenderingPipeline } from "@babylonjs/core/PostProcesses/RenderPipeline/Pipelines/taaRenderingPipeline";
import "@babylonjs/core/Rendering/geometryBufferRendererSceneComponent";
import "@babylonjs/core/Rendering/prePassRendererSceneComponent";
import { GlowLayer } from "@babylonjs/core/Layers/glowLayer";
import { EngineInstrumentation } from "@babylonjs/core/Instrumentation/engineInstrumentation";
import { SceneLoader } from "@babylonjs/core/Loading/sceneLoader";
import "@babylonjs/loaders/glTF";

type Num3 = [number, number, number];
const W = 3840, H = 2160;

const S = await (await fetch("/bakeoff/scene.json")).json();
const canvas = document.getElementById("c") as HTMLCanvasElement;
const engine = new WebGPUEngine(canvas, { antialias: false, powerPreference: "high-performance" });
await engine.initAsync();
engine.setSize(W, H);                       // render at 4K whatever the window size
const scene = new Scene(engine);
scene.useRightHandedSystem = true;          // keep glTF's axes as-is (scene.json coordinates)
scene.clearColor = new Color4(0.12, 0.12, 0.12, 1);
scene.environmentIntensity = 0.0;
const ip = scene.imageProcessingConfiguration;
ip.toneMappingEnabled = true;
ip.toneMappingType = ImageProcessingConfiguration.TONEMAPPING_KHR_PBR_NEUTRAL;
ip.exposure = 1.0;

const v = (a: Num3) => new Vector3(a[0], a[1], a[2]);

// --- the radial anisotropy texture (direction circles the part's centre), sampled by our own UVs
function radialTexture(): RawTexture {
  const n = 512, d = new Uint8Array(n * n * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const u = x / (n - 1) * 2 - 1, w = y / (n - 1) * 2 - 1, r = Math.hypot(u, w) || 1;
    const i = (y * n + x) * 4;
    d[i] = Math.round((-w / r * 0.5 + 0.5) * 255); d[i + 1] = Math.round((u / r * 0.5 + 0.5) * 255); d[i + 2] = 255; d[i + 3] = 255;
  }
  return RawTexture.CreateRGBATexture(d, n, n, scene, false, false, Texture.BILINEAR_SAMPLINGMODE);
}
const radial = radialTexture();

function centredUVs(m: Mesh, radius: number) {
  const p = m.getVerticesData(VertexBuffer.PositionKind);
  if (!p) return;
  const uv = new Float32Array(p.length / 3 * 2);
  for (let i = 0; i < p.length / 3; i++) { uv[i * 2] = p[i * 3] / (2 * radius) + 0.5; uv[i * 2 + 1] = p[i * 3 + 2] / (2 * radius) + 0.5; }
  m.setVerticesData(VertexBuffer.UVKind, uv, false);
}

const ringMats: PBRMaterial[] = [];
function style(meshes: Mesh[]) {
  for (const m of meshes) {
    const mat = m.material as PBRMaterial | null;
    if (!mat) continue;
    const t = S.materials[mat.name];
    if (!t) continue;
    const pm = mat instanceof PBRMaterial ? mat : new PBRMaterial(mat.name, scene);
    pm.albedoColor = new Color3(t[0], t[1], t[2]);
    pm.metallic = t[3]; pm.roughness = t[4];
    if (Math.abs(t[5]) > 0.01) {
      centredUVs(m, 0.16);
      pm.anisotropy.isEnabled = true;
      pm.anisotropy.intensity = Math.abs(t[5]);
      pm.anisotropy.texture = radial;
    }
    if (t[6] > 0) {
      if (pm.albedoTexture) { pm.emissiveTexture = pm.albedoTexture; pm.emissiveColor = new Color3(1, 1, 1); pm.albedoColor = new Color3(0.02, 0.02, 0.02); }
      else pm.emissiveColor = new Color3(t[0], t[1], t[2]);
      pm.emissiveIntensity = t[6];
      ringMats.push(pm);
    }
    m.material = pm;
  }
}

async function load(file: string): Promise<Mesh[]> {
  const r = await SceneLoader.ImportMeshAsync("", "/", file, scene);
  return r.meshes as Mesh[];
}

const plate = await load(S.plate);
for (const m of plate) if (S.hide_prefixes.some((p: string) => m.name.startsWith(p))) m.setEnabled(false);
style(plate);
let platter!: TransformNode, arm!: TransformNode;
for (const p of S.parts) {
  const pivot = new TransformNode(p.file, scene);
  pivot.position = v(p.pivot);
  const ms = await load(p.file);
  for (const m of ms) if (!m.parent) m.parent = pivot;
  style(ms);
  if (p.spin) platter = pivot;
  if (p.arm) arm = pivot;
}
const ground = MeshBuilder.CreateGround("ground", { width: 3, height: 3 }, scene);
ground.position.y = -0.001;
const gm = new PBRMaterial("ground", scene); gm.albedoColor = new Color3(0.03, 0.03, 0.03); gm.metallic = 0; gm.roughness = 0.6; ground.material = gm;

// --- lights: the same layout
const L = S.lights;
const dir = (az: number, el: number) => { const a = az * Math.PI / 180, e = el * Math.PI / 180; return new Vector3(Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a)); };
const centre = v(S.record_centre);
const keys: PointLight[] = [];
const casters = scene.meshes.filter(m => m !== ground);
for (const az of L.keys.azimuth_deg) {
  const k = new PointLight("key", centre.add(dir(az, L.keys.elevation_deg).scale(L.keys.distance_m)), scene);
  k.diffuse = new Color3(...(L.keys.rgb as Num3)); k.specular = k.diffuse; k.intensity = 2.5; k.radius = L.keys.radius_m;
  const sg = new ShadowGenerator(2048, k);
  sg.usePercentageCloserFiltering = true; sg.filteringQuality = ShadowGenerator.QUALITY_HIGH;
  for (const c of casters) sg.addShadowCaster(c, false);
  keys.push(k);
}
const fill = new PointLight("fill", dir(L.fill.azimuth_deg, L.fill.elevation_deg).scale(L.fill.distance_m), scene);
fill.intensity = 5.5 * L.fill.share; fill.specular = new Color3(0, 0, 0); fill.radius = L.fill.size_m / 2;
const rings: PointLight[] = [];
for (let i = 0; i < L.ring.count / 4; i++) {
  const t = 2 * Math.PI * i / (L.ring.count / 4);
  const r = new PointLight("ring", v(L.ring.centre).add(new Vector3(Math.cos(t) * L.ring.radius_m, 0.004, Math.sin(t) * L.ring.radius_m)), scene);
  r.diffuse = new Color3(1, 0.6, 0.3); r.intensity = 0; r.range = 0.25;
  rings.push(r);
}
for (const m of scene.meshes) m.receiveShadows = true;

// --- cameras: the same views (horizontal field of view)
const cams: Record<string, FreeCamera> = {};
for (const [name, c] of Object.entries<any>(S.cameras)) {
  const cam = new FreeCamera(name, v(c.position), scene);
  cam.upVector = v(c.up);
  cam.setTarget(v(c.look_at));
  cam.fovMode = Camera.FOVMODE_HORIZONTAL_FIXED;
  cam.fov = c.fov_h_deg * Math.PI / 180;
  cam.minZ = 0.05; cam.maxZ = 50;
  cams[name] = cam;
}
scene.activeCamera = cams.top;

// --- the engine's best features
const glow = new GlowLayer("glow", scene); glow.intensity = 0.25;
const ssr = new SSRRenderingPipeline("ssr", scene, [cams.top, cams.hero]); ssr.strength = 0.6; ssr.reflectivityThreshold = 0.05;
new SSAO2RenderingPipeline("ssao", scene, 0.5, [cams.top, cams.hero]);
const taa = new TAARenderingPipeline("taa", scene, [cams.top, cams.hero]); taa.samples = 8;
addEventListener("keydown", e => {
  if (e.key === "v") scene.activeCamera = scene.activeCamera === cams.top ? cams.hero : cams.top;
  if (e.key === "f") (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
});

// --- the engine stream: motion, light state, bursts; stats back
let playing = false, position = 0, duration = 0, angle = 0, armDeg = S.arm_deg.rest, burstId = -1, burstLeft = 0, burstIndex = 0;
const frames: Uint8Array[] = [];
const ws = new WebSocket(`ws://127.0.0.1:47800/ws?frames=1`);
function media(m: any) { duration = m?.available ? (m.duration_s ?? 0) : 0; }
function params(vals: any, first: boolean) {
  if ("light.state" in vals) {
    const night = vals["light.state"] === "night";
    for (const k of keys) k.setEnabled(!night);
    fill.setEnabled(!night);
    for (const r of rings) r.intensity = night ? 0.6 : 0;
    for (const m of ringMats) m.emissiveIntensity = night ? 4 : 1;
  }
  if ("system.capture_burst" in vals) {
    const b = vals["system.capture_burst"];
    if (first) burstId = b; else if (b !== burstId) { burstId = b; burstLeft = S.measure.burst_frames; burstIndex = 0; }
  }
}
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.type === "hello") { media(m.bootstrap.media); params(m.bootstrap.values, true); }
  else if (m.type === "frame") { playing = m.playing; position = m.position_s; }
  else if (m.type === "media") media(m.media);
  else if (m.type === "params") params(m.values, false);
};

const inst = new EngineInstrumentation(engine); inst.captureGPUFrameTime = true;
let frameMs: number[] = [], gpuMs: number[] = [], count = 0, last = performance.now(), statT = 0;
const pct = (a: number[], p: number) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.min(s.length - 1, Math.floor(s.length * p))] : 0; };

async function sendBurst() {
  for (let i = 0; i < frames.length; i++) {
    const c = new OffscreenCanvas(W, H), g = c.getContext("2d")!;
    const px = new Uint8ClampedArray(frames[i].buffer);
    for (let k = 0; k < px.length; k += 4) { const b = px[k]; px[k] = px[k + 2]; px[k + 2] = b; }   // the swap chain reads back BGRA
    g.putImageData(new ImageData(px, W, H), 0, 0);
    const blob = await c.convertToBlob({ type: "image/png" });
    const b64 = await new Promise<string>(res => { const r = new FileReader(); r.onload = () => res((r.result as string).split(",")[1]); r.readAsDataURL(blob); });
    ws.send(JSON.stringify({ cmd: "frame_png", name: `bake_babylon_${String(i).padStart(2, "0")}`, png: b64 }));
  }
  frames.length = 0;
}

engine.runRenderLoop(() => {
  const now = performance.now(), dt = (now - last) / 1000; last = now;
  if (playing) angle += dt * 2 * Math.PI * S.rpm / 60;
  platter.rotation.y = -angle;
  let want = S.arm_deg.rest;
  if (duration > 0 && (playing || position > 0)) want = S.arm_deg.start + (S.arm_deg.end - S.arm_deg.start) * Math.min(1, Math.max(0, position / duration));
  armDeg += (want - armDeg) * (1 - Math.exp(-dt * 3));
  arm.rotation.y = armDeg * Math.PI / 180;
  scene.render();
  if (burstLeft > 0) {
    burstLeft--;
    engine.readPixels(0, 0, W, H).then(p => { frames.push(new Uint8Array((p as ArrayBufferView).buffer)); if (frames.length === S.measure.burst_frames) sendBurst(); });
  }
  count++; frameMs.push(dt * 1000); gpuMs.push(inst.gpuFrameTimeCounter.lastSecAverage * 1e-6); statT += dt;
  if (statT >= 1 && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ cmd: "stats", fps: frameMs.length / statT, p50: pct(frameMs, 0.5), p999: pct(frameMs, 0.999), frames: count, dropped: 0,
      renderer: "babylon-webgpu", output: "native 100%", width: engine.getRenderWidth(), height: engine.getRenderHeight(),
      gpu_p50: pct(gpuMs, 0.5), gpu_max: pct(gpuMs, 1) }));
    frameMs = []; gpuMs = []; statT = 0;
  }
});
