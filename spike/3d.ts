// Spike: the Blender model rendered live with three.js on WebGPU, top-down
// orthographic, at a true 3840×2160 internal resolution. Measures GPU time
// per frame with timestamp queries. Not part of the app.

import * as THREE from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const W = 3840;
const H = 2160;
const PLINTH_W = 0.64;

/// In the app (face "cover3d") main.ts passes a reporter; standalone, a page element shows the numbers.
export type Report = (r: { gpu_p50: number; gpu_max: number; fps: number; frames: number; meshes: number }) => void;
const report: Report | undefined = (window as unknown as { __spikeReport?: Report }).__spikeReport;
const stats = document.getElementById("stats") ?? document.body.appendChild(document.createElement("div"));
stats.style.cssText = "position:fixed;left:8px;top:8px;color:#888;font:24px monospace;white-space:pre";
const renderer = new THREE.WebGPURenderer({ antialias: true, trackTimestamp: true });
await renderer.init();
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.domElement.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh";
renderer.toneMapping = THREE.AgXToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0a0a0a);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;

// glTF is y-up: Blender's z (up) is +y, Blender's +y (away) is -z.
const half = (PLINTH_W * 1.12) / 2;
const camera = new THREE.OrthographicCamera(-half, half, (half * H) / W, (-half * H) / W, 0.01, 5);
camera.position.set(0, 1.2, 0);
camera.up.set(0, 0, -1);
camera.lookAt(0, 0, 0);

const key = new THREE.DirectionalLight(0xffffff, 2.2);
key.position.set(-0.45, 0.9, -0.55);
key.castShadow = true;
key.shadow.mapSize.set(4096, 4096);
const s = 0.45;
Object.assign(key.shadow.camera, { left: -s, right: s, top: s, bottom: -s, near: 0.1, far: 3 });
key.shadow.radius = 6;
key.shadow.bias = -0.0002;
scene.add(key);

const gltf = await new GLTFLoader().loadAsync("/models/instrument.glb");
gltf.scene.traverse((o) => {
  if ((o as THREE.Mesh).isMesh) {
    o.castShadow = true;
    o.receiveShadow = true;
  }
});
scene.add(gltf.scene);
const meshes = (() => {
  let n = 0;
  gltf.scene.traverse((o) => (n += (o as THREE.Mesh).isMesh ? 1 : 0));
  return n;
})();

const gpu: number[] = [];
let frames = 0;
let last = performance.now();
const intervals: number[] = [];
function loop() {
  const now = performance.now();
  intervals.push(now - last);
  last = now;
  renderer.render(scene, camera);
  renderer.resolveTimestampsAsync(THREE.TimestampQuery.RENDER).then(() => {
    const t = renderer.info.render.timestamp;
    if (t > 0) gpu.push(t);
  });
  frames++;
  if (frames % 144 === 0) {
    const iv = [...intervals].sort((a, b) => a - b);
    const fps = 1000 / iv[Math.floor(iv.length / 2)];
    intervals.length = 0;
    const sorted = [...gpu].sort((a, b) => a - b);
    const p50 = sorted[Math.floor(sorted.length / 2)];
    const max = sorted[sorted.length - 1];
    (window as unknown as { __spike: unknown }).__spike = { meshes, frames, gpu_p50_ms: p50, gpu_max_ms: max, calls: renderer.info.render.drawCalls, triangles: renderer.info.render.triangles };
    stats.textContent = `${meshes} meshes · ${W}×${H} · GPU p50 ${p50?.toFixed(2)} ms · max ${max?.toFixed(2)} ms · ${renderer.info.render.drawCalls} draws · ${renderer.info.render.triangles} tris`;
    report?.({ gpu_p50: p50 ?? 0, gpu_max: max ?? 0, fps, frames, meshes });
    gpu.length = 0;
  }
  requestAnimationFrame(loop);
}
loop();
