// Renderer for the live 3D instrument (PLAN.md §3c, owner decision 5 October
// 2026): the Blender model (public/models/instrument.glb) drawn by three.js
// on WebGPU, orthographic and top down. It implements the same Renderer
// interface as the shader faces, so the main loop and the face's motion
// logic are unchanged: the face's dynamic inputs turn the platter, swing and
// lift the arm, and set the light level.

import * as THREE from "three/webgpu";
import { positionLocal, texture, uniform, vec2 } from "three/tsl";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import type { Params } from "../params";
import type { FrameInputs, Renderer } from "./renderer";
import { Screen, type ScreenInfo } from "./screen";

const MM = 0.001;

/// Arm geometry carried in the model (glTF extras on "arm_rot"): plinth
/// millimetres, origin at the front-left corner, y away from the viewer.
export interface ModelGeometry {
  /// ("pivot" itself does not survive three.js's glTF loader.)
  pivot_mm: [number, number];
  spindle_mm: [number, number];
  arm_length: number;
  record_r: number;
  groove_outer_r: number;
  groove_inner_r: number;
  null_r: number;
  rest_angle: number;
  cue_height: number;
  plinth: [number, number, number];
}

/// Put a directional light at a screen azimuth (0 = right, positive
/// clockwise on screen) and elevation, aimed at the plinth centre. Screen
/// down is three's +z.
function place(light: THREE.DirectionalLight, azimuthDeg: number, elevationDeg: number) {
  const az = THREE.MathUtils.degToRad(azimuthDeg);
  const el = THREE.MathUtils.degToRad(elevationDeg);
  light.position.set(Math.cos(el) * Math.cos(az), Math.sin(el), Math.cos(el) * Math.sin(az));
}

export class ThreeRenderer implements Renderer {
  readonly kind = "three" as const;
  readonly output = "three.js WebGPU";
  geometry!: ModelGeometry;
  private renderer: THREE.WebGPURenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 5);
  private key = new THREE.DirectionalLight(0xffffff, 1);
  private rim = new THREE.DirectionalLight(0xffffff, 1);
  private platter!: THREE.Object3D;
  private arm!: THREE.Object3D;
  private armY = 0;
  private labelMat = new THREE.MeshStandardNodeMaterial({ roughness: 0.6 });
  private artTex: THREE.Texture | null = null;
  private gpu: number[] = [];
  private screen?: Screen;
  private screenTex?: THREE.CanvasTexture;
  private screenSource?: () => ScreenInfo;
  private screenLevel = uniform(0);
  private lastDraw = 0;

  private constructor(
    canvas: HTMLCanvasElement,
    private params: Params,
  ) {
    this.renderer = new THREE.WebGPURenderer({ canvas, antialias: true, trackTimestamp: true });
  }

  static async create(canvas: HTMLCanvasElement, params: Params): Promise<ThreeRenderer> {
    const r = new ThreeRenderer(canvas, params);
    await r.init();
    return r;
  }

  private async init() {
    const R = this.renderer;
    await R.init();
    R.setPixelRatio(1);
    R.toneMapping = THREE.AgXToneMapping;
    R.shadowMap.enabled = true;
    this.scene.background = new THREE.Color(0x0a0a0a);
    const pmrem = new THREE.PMREMGenerator(R);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

    // Lit: one large key with soft shadows. Night: a low rim light.
    this.key.castShadow = true;
    this.key.shadow.mapSize.set(4096, 4096);
    const s = 0.45;
    Object.assign(this.key.shadow.camera, { left: -s, right: s, top: s, bottom: -s, near: 0.1, far: 3 });
    this.key.shadow.radius = 6;
    this.key.shadow.bias = -0.0002;
    this.scene.add(this.key, this.rim);

    const gltf = await new GLTFLoader().loadAsync("/models/instrument.glb");
    gltf.scene.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) o.castShadow = o.receiveShadow = true;
    });
    this.scene.add(gltf.scene);
    this.platter = gltf.scene.getObjectByName("platter_rot")!;
    this.arm = gltf.scene.getObjectByName("arm_rot")!;
    this.armY = this.arm.position.y;
    this.geometry = this.arm.userData as ModelGeometry;

    // The label shows the artwork, mapped in the label's own (turning) frame:
    // three's -z is the model's +y (up on screen), so image top is at -z.
    const label = gltf.scene.getObjectByName("label") as THREE.Mesh;
    label.material = this.labelMat;
    this.setArtwork(null);

    // The screen: the display glass shows a canvas as emission, mapped over
    // the glass's footprint (three's -z is up on screen).
    const glass = gltf.scene.getObjectByName("display_glass") as THREE.Mesh;
    glass.geometry.computeBoundingBox();
    const b = glass.geometry.boundingBox!;
    this.screen = new Screen((b.max.x - b.min.x) / MM, (b.max.z - b.min.z) / MM, this.params);
    this.screenTex = new THREE.CanvasTexture(this.screen.canvas);
    this.screenTex.colorSpace = THREE.SRGBColorSpace;
    this.screenTex.flipY = false;
    const uv = vec2(positionLocal.x.sub(b.min.x).div(b.max.x - b.min.x), positionLocal.z.sub(b.min.z).div(b.max.z - b.min.z));
    // Self-lit: the environment must not grey out the black (a controlled
    // glass reflection comes with the materials pass).
    const screenMat = new THREE.MeshBasicNodeMaterial();
    screenMat.colorNode = texture(this.screenTex, uv).rgb.mul(this.screenLevel);
    glass.material = screenMat;
  }

  /// Where the screen's content comes from (the face).
  setScreenSource(fn: () => ScreenInfo) {
    this.screenSource = fn;
  }

  setShaders(): string | null {
    return null;
  }

  rebuild() {}

  setPolar() {}

  setArtwork(img: ImageBitmap | null) {
    this.artTex?.dispose();
    this.artTex = img ? new THREE.Texture(img) : null;
    if (this.artTex) {
      this.artTex.colorSpace = THREE.SRGBColorSpace;
      this.artTex.flipY = false;
      this.artTex.needsUpdate = true;
      const d = 2 * this.labelRadius();
      const uv = vec2(positionLocal.x.div(d).add(0.5), positionLocal.z.div(d).add(0.5));
      this.labelMat.colorNode = texture(this.artTex, uv);
    } else {
      this.labelMat.colorNode = null;
      this.labelMat.color.setRGB(0.5, 0.5, 0.5);
    }
    this.labelMat.needsUpdate = true;
  }

  private labelRadius() {
    const label = this.scene.getObjectByName("label") as THREE.Mesh;
    label.geometry.computeBoundingBox();
    const b = label.geometry.boundingBox!;
    return (b.max.x - b.min.x) / 2;
  }

  takeGpuTimes(): number[] {
    const g = this.gpu;
    this.gpu = [];
    return g;
  }

  /// Fit the plinth to `instrument.height` of the screen height, centred.
  resize(w: number, h: number) {
    this.renderer.setSize(w, h, false);
    const depth = (this.geometry?.plinth?.[1] ?? 384) * MM;
    const halfH = depth / 2 / this.params.num("instrument.height");
    const halfW = (halfH * w) / h;
    Object.assign(this.camera, { left: -halfW, right: halfW, top: halfH, bottom: -halfH });
    this.camera.position.set(0, 1.2, 0);
    this.camera.up.set(0, 0, -1);
    this.camera.lookAt(0, 0, 0);
    this.camera.updateProjectionMatrix();
  }

  /// dyn: [label angle, blur, pitch, 0, arm angle (screen, clockwise), lift,
  /// headshell offset, progress, light level, ...]. The model's angles are
  /// counter-clockwise seen from above, hence the sign flips.
  draw(f: FrameInputs) {
    const [theta = 0, , , , armAngle = 0, lift = 0, , , level = 0] = f.dyn;
    this.platter.rotation.y = -theta;
    this.arm.rotation.y = -armAngle;
    this.arm.position.y = this.armY + lift * (this.geometry.cue_height ?? 0) * MM;
    const P = this.params;
    place(this.key, P.num("light.azimuth_deg"), P.num("light.elevation_deg"));
    place(this.rim, P.num("light.night_rim_azimuth_deg"), P.num("light.night_rim_elevation_deg"));
    this.key.intensity = level * P.num("light.intensity") * P.num("light.key_strength");
    this.scene.environmentIntensity = THREE.MathUtils.lerp(P.num("light.env_night"), P.num("light.env_lit"), level);
    this.rim.intensity = (1 - level) * P.num("light.rim_strength");
    if (this.screen && this.screenTex && this.screenSource) {
      const now = performance.now();
      const dt = this.lastDraw ? (now - this.lastDraw) / 1000 : 0;
      this.lastDraw = now;
      this.screen.draw(this.screenSource(), dt);
      this.screenTex.needsUpdate = true;
      this.screenLevel.value = Math.min(P.num("display.luma"), P.num("light.emissive_peak"));
    }
    this.renderer.render(this.scene, this.camera);
    this.renderer.resolveTimestampsAsync(THREE.TimestampQuery.RENDER).then(() => {
      const t = this.renderer.info.render.timestamp;
      if (t > 0) this.gpu.push(t);
    });
  }
}
