// Renderer for the live 3D instrument (PLAN.md §3c, owner decision 5 October
// 2026): the Blender model (public/models/instrument.glb) drawn by three.js
// on WebGPU, orthographic and top down. It implements the same Renderer
// interface as the shader faces, so the main loop and the face's motion
// logic are unchanged: the face's dynamic inputs turn the platter, swing and
// lift the arm, and set the light level.

import * as THREE from "three/webgpu";
import { cos, mix, pass, positionLocal, sin, texture, uniform, uv, vec2, vec4 } from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { EXRLoader } from "three/addons/loaders/EXRLoader.js";
import type { Params } from "../params";
import type { FrameInputs, Renderer } from "./renderer";
import { Screen, type ScreenInfo } from "./screen";

const MM = 0.001;
const colorUniform = () => uniform(new THREE.Color(0, 0, 0));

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

/// Merge the meshes under `root` that move with it into one mesh per material
/// (and attribute layout), in root's own frame: hundreds of small parts
/// (screws, strobe dots, knurls, perforations, engraving) become a few draws.
/// Meshes under a nested pivot in `pivots`, or named in `keep`, stay as they are.
function mergeRigid(root: THREE.Object3D, pivots: Set<THREE.Object3D>, keep: Set<string>) {
  root.updateMatrixWorld(true);
  const inv = root.matrixWorld.clone().invert();
  const groups = new Map<string, { mat: THREE.Material; geos: THREE.BufferGeometry[]; shadow: boolean }>();
  const merged: THREE.Mesh[] = [];
  const visit = (o: THREE.Object3D) => {
    if (o !== root && pivots.has(o)) return;
    const m = o as THREE.Mesh;
    if (m.isMesh && !keep.has(m.name) && !Array.isArray(m.material) && m.visible) {
      const g = m.geometry.index ? m.geometry.clone() : m.geometry.clone().setIndex([...Array(m.geometry.attributes.position.count).keys()]);
      g.applyMatrix4(inv.clone().multiply(m.matrixWorld));
      for (const k of Object.keys(g.attributes)) if (!["position", "normal", "uv"].includes(k)) g.deleteAttribute(k);
      g.morphAttributes = {};
      const key = `${m.material.uuid}|${m.castShadow}|${Object.keys(g.attributes).sort().join()}`;
      const e = groups.get(key) ?? { mat: m.material, geos: [], shadow: m.castShadow };
      e.geos.push(g);
      groups.set(key, e);
      merged.push(m);
    }
    o.children.forEach(visit);
  };
  visit(root);
  merged.forEach((m) => m.removeFromParent());
  for (const { mat, geos, shadow } of groups.values()) {
    const mesh = new THREE.Mesh(mergeGeometries(geos), mat);
    // Keep the parts' own shadow casting (the bake turns it off for all but
    // the arm; a platter shadow redrawn once a second flickered at its edge).
    mesh.castShadow = shadow;
    mesh.receiveShadow = true;
    root.add(mesh);
  }
  return { before: merged.length, after: groups.size };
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
  /// The Plate: the frosted ring and the level gel take the album's colour.
  private ringMat = new THREE.MeshStandardMaterial({ roughness: 0.5 });
  private gelMat = new THREE.MeshStandardMaterial({ roughness: 0.15 });
  private gelBody?: THREE.Object3D;
  private gelCap?: THREE.Object3D;
  private gelCore = 0;
  /// The artwork's dominant hue in degrees, or null when it has no colour.
  private albumHue: number | null = null;
  private album = new THREE.Color();
  private dayWhite = new THREE.Color(1, 1, 1);
  private tmp = new THREE.Color();
  /// The key's shadow is redrawn only when what casts or lights it changes
  /// (the arm swings or lifts, the light moves); the platter turning does not
  /// change its own shadow. Drawing it every frame cost a third of all frames.
  private shadowKey: number[] = [];
  /// The baked plinth (design/plate_bake.py): Lit and Night, and the ring's
  /// own light (white, at bake strength) tinted live with the ring's colour.
  private bakeLevel = uniform(1);
  private bakeRing = uniform(new THREE.Color(0, 0, 0));
  private bakeGain = uniform(1);
  private bakeRingStrength = 0;
  /// Glow layers of the bake (screen bands, gel segments), each a white
  /// emitter at bake strength; weighted live by what each glow is doing.
  private screenW: ReturnType<typeof colorUniform>[] = [];
  private gelW: ReturnType<typeof colorUniform>[] = [];
  /// Live lights at the glows, for the moving parts (the bake lights the rest).
  private ringLights: THREE.PointLight[] = [];
  private screenLight = new THREE.PointLight(0xffffff, 0, 0, 2);
  private gelLight = new THREE.PointLight(0xffffff, 0, 0, 2);
  private glowGeom = { ringArea: 0, screenArea: 0, gelArea: 0 };
  /// Motion blur on the label: the artwork averaged along the arc it turns
  /// through during the exposure (face: angular speed x frame time x shutter).
  private blurAngle = uniform(0);
  private blurTaps = 0;
  /// Bloom on what glows (ring, screen, gel), mostly at night.
  private post?: THREE.PostProcessing;
  private bloomNode?: ReturnType<typeof bloom>;
  /// Reflections: the Blender studio's dark surround and one large soft
  /// light in the key's direction, rebuilt when those parameters change.
  private pmrem?: THREE.PMREMGenerator;
  private envKey = "";
  private catcher?: THREE.Mesh<THREE.BufferGeometry, THREE.ShadowNodeMaterial>;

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
    R.shadowMap.type = THREE.VSMShadowMap;
    this.scene.background = new THREE.Color(0x0a0a0a);
    this.pmrem = new THREE.PMREMGenerator(R);
    this.updateEnv();
    const scenePass = pass(this.scene, this.camera);
    const color = scenePass.getTextureNode();
    this.bloomNode = bloom(color);
    this.post = new THREE.PostProcessing(R);
    this.post.outputNode = color.add(this.bloomNode);

    // Lit: one large key with soft shadows. Night: a low rim light.
    this.key.castShadow = true;
    this.key.shadow.mapSize.set(4096, 4096);
    const s = 0.45;
    Object.assign(this.key.shadow.camera, { left: -s, right: s, top: s, bottom: -s, near: 0.1, far: 3 });
    this.key.shadow.radius = 6;
    this.key.shadow.bias = -0.0002;
    this.key.shadow.autoUpdate = false;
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

    // The Plate's ring (frosted, self-lit; its emitter is only for Blender)
    // and the gel rig (the body's x scale is the fill; the right cap rides at
    // fill x core length).
    const ring = gltf.scene.getObjectByName("light_ring") as THREE.Mesh | undefined;
    if (ring) {
      ring.material = this.ringMat;
      gltf.scene.getObjectByName("ring_emitter")!.visible = false;
    }
    const gel = gltf.scene.getObjectByName("gel_level");
    if (gel) {
      this.gelCore = (gel.userData.core_mm ?? 0) * MM;
      this.gelBody = gel.getObjectByName("gel_body");
      this.gelCap = gel.getObjectByName("gel_cap_r");
      gel.traverse((o) => {
        if ((o as THREE.Mesh).isMesh) (o as THREE.Mesh).material = this.gelMat;
      });
    }
    this.setArtwork(null);
    await this.loadBake(gltf.scene, gel);

    // Fewer draws: each rigid group (the plinth, the turning platter, the
    // swinging arm) merged by material; driven parts kept apart.
    const pivots = new Set<THREE.Object3D>([this.platter, this.arm, gel].filter((o): o is THREE.Object3D => !!o));
    const keep = new Set(["label", "display_glass", "light_ring", "ring_emitter", "capsule"]);
    const counts = [gltf.scene, this.platter, this.arm].map((r) => mergeRigid(r, pivots, keep));
    console.info("merged meshes", counts);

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

  /// The fixed parts come from the bake when there is one: they are removed
  /// from the scene and the bake is drawn beneath the live parts, which from
  /// straight above all sit over the fixed parts under them. The fixed parts'
  /// shadows are in the bake, so only the arm casts live, onto a catcher at
  /// the plinth's top.
  private async loadBake(root: THREE.Object3D, gel?: THREE.Object3D) {
    const res = await fetch("/models/plate_bake/bake.json").catch(() => null);
    if (!res?.ok) return;
    const info = await res.json();
    const loader = new EXRLoader().setDataType(THREE.HalfFloatType);
    const [lit, night, ring] = await Promise.all(["lit", "night", "ring"].map((n) => loader.loadAsync(`/models/plate_bake/${n}.exr`)));
    this.bakeRingStrength = info.ring_strength;

    const live = new Set(["label", "display_glass", "light_ring", "ring_emitter", "dial", "dial_mark", "dial_skirt", "play", "speed_33", "speed_45"]);
    const moving = new Set([this.platter, this.arm, gel].filter((o): o is THREE.Object3D => !!o));
    const under = (o: THREE.Object3D | null, set: Set<THREE.Object3D>): boolean => !!o && (set.has(o) || under(o.parent, set));
    const fixed: THREE.Object3D[] = [];
    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const isLive = under(m, moving) || live.has(m.name) || m.name.startsWith("knurl") || (!Array.isArray(m.material) && m.material.name === "capsule_glass");
      if (!isLive) fixed.push(m);
      else m.castShadow = under(m, new Set([this.arm]));
    });
    fixed.forEach((o) => o.removeFromParent());

    const layers = async (prefix: string, n: number) => Promise.all([...Array(n).keys()].map((i) => loader.loadAsync(`/models/plate_bake/${prefix}_${i}.exr`)));
    const screens = info.screen_bands ? await layers("screen", info.screen_bands) : [];
    const gels = info.gel_segments ? await layers("gel", info.gel_segments) : [];
    this.screenW = screens.map(colorUniform);
    this.gelW = gels.map(colorUniform);
    let glow = texture(ring, uv()).mul(this.bakeRing);
    screens.forEach((t, i) => (glow = glow.add(texture(t, uv()).mul(this.screenW[i]))));
    gels.forEach((t, i) => (glow = glow.add(texture(t, uv()).mul(this.gelW[i]))));
    const mat = new THREE.MeshBasicNodeMaterial();
    mat.colorNode = mix(texture(night, uv()), texture(lit, uv()), this.bakeLevel).add(glow).mul(this.bakeGain);
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(info.width_mm * MM, info.height_mm * MM).rotateX(-Math.PI / 2), mat);
    plate.name = "bake";
    root.add(plate);

    const [w, d, h] = this.geometry.plinth;
    this.catcher = new THREE.Mesh(new THREE.PlaneGeometry(w * MM, d * MM).rotateX(-Math.PI / 2), new THREE.ShadowNodeMaterial());
    this.catcher.position.y = h * MM;
    this.catcher.receiveShadow = true;
    root.add(this.catcher);
    console.info("bake: removed", fixed.length, "fixed meshes");
    this.placeGlowLights(root, gel);
  }

  /// Live lights where the glows are, for the moving parts: eight around the
  /// ring, one over the screen, one over the gel. Each is a point source of
  /// the glow's radiance x its emitting area (a Lambertian emitter's normal
  /// intensity); their colour and level follow the glows every frame.
  private placeGlowLights(root: THREE.Object3D, gel?: THREE.Object3D) {
    const box = (name: string) => {
      const o = root.getObjectByName(name);
      return o ? new THREE.Box3().setFromObject(o) : null;
    };
    const ringBox = box("light_ring");
    if (ringBox) {
      const c = ringBox.getCenter(new THREE.Vector3());
      const rOut = (ringBox.max.x - ringBox.min.x) / 2;
      const ringW = rOut - (this.platter ? new THREE.Box3().setFromObject(this.platter).max.x - c.x : rOut * 0.95);
      const r = rOut - ringW / 2;
      this.glowGeom.ringArea = 2 * Math.PI * r * Math.max(ringW, 0) / 8;
      for (let i = 0; i < 8; i++) {
        const l = new THREE.PointLight(0xffffff, 0, 0, 2);
        l.position.set(c.x + r * Math.cos((i * Math.PI) / 4), ringBox.max.y, c.z + r * Math.sin((i * Math.PI) / 4));
        this.ringLights.push(l);
        root.add(l);
      }
    }
    const screenBox = box("display_glass");
    if (screenBox) {
      const sz = screenBox.getSize(new THREE.Vector3());
      this.glowGeom.screenArea = sz.x * sz.z;
      this.screenLight.position.copy(screenBox.getCenter(new THREE.Vector3())).setY(screenBox.max.y + 0.002);
      root.add(this.screenLight);
    }
    if (gel) {
      const gb = new THREE.Box3().setFromObject(gel);
      this.gelLight.position.set(gel.position.x + this.gelCore / 2, gb.max.y, gel.position.z);
      this.glowGeom.gelArea = this.gelCore * (gb.max.z - gb.min.z);
      root.add(this.gelLight);
    }
  }

  /// The reflection environment: a dark surround and a disc of light at the
  /// key's azimuth and elevation, its angular size and brightness from the
  /// registry (the Blender studio: one large disc area light, dark world).
  private updateEnv() {
    const P = this.params;
    const ids = ["light.azimuth_deg", "light.elevation_deg", "light.env_disk_deg", "light.env_disk_strength", "light.env_surround"];
    const key = ids.map((id) => P.num(id)).join();
    if (key === this.envKey || !this.pmrem) return;
    this.envKey = key;
    const env = new THREE.Scene();
    env.background = new THREE.Color().setScalar(P.num("light.env_surround"));
    const dist = 10;
    const disc = new THREE.Mesh(
      new THREE.CircleGeometry(dist * Math.tan(THREE.MathUtils.degToRad(P.num("light.env_disk_deg"))), 64),
      new THREE.MeshBasicMaterial({ color: new THREE.Color().setScalar(P.num("light.env_disk_strength")), side: THREE.DoubleSide }),
    );
    const l = new THREE.Object3D();
    place(l as THREE.DirectionalLight, P.num("light.azimuth_deg"), P.num("light.elevation_deg"));
    disc.position.copy(l.position).multiplyScalar(dist);
    disc.lookAt(0, 0, 0);
    env.add(disc);
    const old = this.scene.environment;
    this.scene.environment = this.pmrem.fromScene(env, 0).texture;
    old?.dispose();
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

  /// The artwork's dominant hue: a chroma-weighted circular mean over a small
  /// copy, ignoring near-grey pixels; null when too little colour remains.
  private dominantHue(img: ImageBitmap): number | null {
    const n = 32;
    const c = new OffscreenCanvas(n, n).getContext("2d")!;
    c.drawImage(img, 0, 0, n, n);
    const px = c.getImageData(0, 0, n, n).data;
    const minChroma = this.params.num("palette.min_chroma");
    let x = 0;
    let y = 0;
    let w = 0;
    for (let i = 0; i < px.length; i += 4) {
      const col = this.tmp.setRGB(px[i] / 255, px[i + 1] / 255, px[i + 2] / 255, THREE.SRGBColorSpace);
      const hsl = col.getHSL({ h: 0, s: 0, l: 0 }, THREE.SRGBColorSpace);
      const chroma = (1 - Math.abs(2 * hsl.l - 1)) * hsl.s;
      if (chroma < minChroma) continue;
      x += chroma * Math.cos(2 * Math.PI * hsl.h);
      y += chroma * Math.sin(2 * Math.PI * hsl.h);
      w += chroma;
    }
    if (w < minChroma * n) return null;
    return ((Math.atan2(y, x) / (2 * Math.PI)) * 360 + 360) % 360;
  }

  setArtwork(img: ImageBitmap | null) {
    this.albumHue = img ? this.dominantHue(img) : null;
    this.artTex?.dispose();
    this.artTex = img ? new THREE.Texture(img) : null;
    if (this.artTex) {
      this.artTex.colorSpace = THREE.SRGBColorSpace;
      this.artTex.flipY = false;
      this.artTex.needsUpdate = true;
      this.buildLabel();
    } else {
      this.labelMat.colorNode = null;
      this.labelMat.color.setRGB(0.5, 0.5, 0.5);
    }
    this.labelMat.needsUpdate = true;
  }

  private buildLabel() {
    if (!this.artTex) return;
    const d = 2 * this.labelRadius();
    const p = vec2(positionLocal.x.div(d), positionLocal.z.div(d));
    const n = Math.max(1, Math.round(this.params.num("motion.blur_samples")));
    let sum = vec4(0) as ReturnType<ReturnType<typeof vec4>["add"]>;
    for (let i = 0; i < n; i++) {
      const a = this.blurAngle.mul((i + 0.5) / n - 0.5);
      const c = cos(a);
      const s = sin(a);
      sum = sum.add(texture(this.artTex, vec2(p.x.mul(c).sub(p.y.mul(s)), p.x.mul(s).add(p.y.mul(c))).add(0.5)));
    }
    this.labelMat.colorNode = sum.div(n);
    this.labelMat.needsUpdate = true;
    this.blurTaps = n;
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
    const [theta = 0, blur = 0, , , armAngle = 0, lift = 0, , , level = 0, meter = 0] = f.dyn;
    this.platter.rotation.y = -theta;
    this.blurAngle.value = blur;
    if (this.artTex && Math.round(this.params.num("motion.blur_samples")) !== this.blurTaps) this.buildLabel();
    this.arm.rotation.y = -armAngle;
    this.arm.position.y = this.armY + lift * (this.geometry.cue_height ?? 0) * MM;
    const P = this.params;
    place(this.key, P.num("light.azimuth_deg"), P.num("light.elevation_deg"));
    place(this.rim, P.num("light.night_rim_azimuth_deg"), P.num("light.night_rim_elevation_deg"));
    this.key.intensity = level * P.num("light.intensity") * P.num("light.key_strength");
    this.scene.environmentIntensity = THREE.MathUtils.lerp(P.num("light.env_night"), P.num("light.env_lit"), level);
    this.rim.intensity = (1 - level) * P.num("light.rim_strength");
    this.updateEnv();
    this.key.shadow.radius = P.num("light.arm_shadow_soft");
    if (this.bloomNode) {
      this.bloomNode.strength.value = THREE.MathUtils.lerp(P.num("light.bloom_night"), P.num("light.bloom_day"), level);
      this.bloomNode.radius.value = P.num("light.bloom_radius");
      this.bloomNode.threshold.value = P.num("light.bloom_threshold");
    }
    const tol = THREE.MathUtils.degToRad(P.num("light.shadow_update_deg"));
    const sk = [armAngle, lift, this.key.intensity, P.num("light.azimuth_deg"), P.num("light.elevation_deg")];
    // Angles to the tolerance; the light's other inputs to a thousandth (the
    // light level eases toward its target forever in ever smaller steps).
    if (tol === 0 || sk.some((v, i) => !(Math.abs(v - (this.shadowKey[i] ?? NaN)) <= (i < 2 ? tol : 1e-3 * Math.max(1, Math.abs(v)))))) {
      this.key.shadow.needsUpdate = true;
      this.shadowKey = sk;
    }

    // Album colour at fixed saturation and lightness, so every album gives a
    // ring of the same presence. The ring is frosted white by day (with an
    // optional tint) and the album colour at night; the gel is always the
    // album colour, filled to the meter.
    const peak = P.num("light.emissive_peak");
    const hue = this.albumHue ?? P.num("palette.fallback_hue_deg");
    this.album.setHSL(hue / 360, P.num("palette.ring_saturation"), P.num("palette.ring_lightness"), THREE.SRGBColorSpace);
    const day = this.tmp.copy(this.dayWhite).lerp(this.album, P.num("instrument.ring_day_tint"));
    this.ringMat.color.setScalar(P.num("instrument.ring_frost_albedo"));
    this.ringMat.emissive.copy(this.album).lerp(day, level);
    this.ringMat.emissiveIntensity = Math.min(peak, THREE.MathUtils.lerp(P.num("instrument.ring_night_strength"), P.num("instrument.ring_day_strength"), level));
    this.bakeLevel.value = level;
    this.bakeGain.value = P.num("light.bake_gain");
    if (this.bakeRingStrength) this.bakeRing.value.copy(this.ringMat.emissive).multiplyScalar(this.ringMat.emissiveIntensity / this.bakeRingStrength);
    if (this.catcher) this.catcher.material.opacity = P.num("light.arm_shadow_opacity");
    // Glows on the fixed parts (bake layers) and on the moving parts (lights).
    const bakeGlow = P.num("light.bake_emitter_gain") / (this.bakeRingStrength || 1);
    const liveGlow = P.num("light.live_emitter_gain");
    const screenL = this.screen ? Math.min(P.num("display.luma"), peak) : 0;
    const bands = this.screen && this.screenW.length ? this.screen.bandLight(this.screenW.length) : [];
    this.screenW.forEach((u, i) => u.value.setScalar(screenL * (bands[i] ?? 0) * bakeGlow));
    const fill = Math.max(0, Math.min(1, meter));
    const gelL = this.gelMat.emissiveIntensity;
    this.gelW.forEach((u, j) => u.value.copy(this.album).multiplyScalar(gelL * Math.max(0, Math.min(1, fill * this.gelW.length - j)) * bakeGlow));
    const ringL = this.ringMat.emissiveIntensity;
    this.ringLights.forEach((l) => {
      l.color.copy(this.ringMat.emissive);
      l.intensity = ringL * this.glowGeom.ringArea * liveGlow;
    });
    const screenAll = bands.length ? bands.reduce((a, b) => a + b, 0) / bands.length : 0;
    this.screenLight.intensity = screenL * screenAll * this.glowGeom.screenArea * liveGlow;
    this.gelLight.color.copy(this.album);
    this.gelLight.intensity = gelL * fill * this.glowGeom.gelArea * liveGlow;
    this.gelMat.color.copy(this.album);
    this.gelMat.emissive.copy(this.album);
    this.gelMat.emissiveIntensity = Math.min(peak, THREE.MathUtils.lerp(P.num("instrument.gel_night_strength"), P.num("instrument.gel_day_strength"), level));
    if (this.gelBody && this.gelCap) {
      const fill = Math.max(1e-3, meter);
      this.gelBody.scale.x = fill;
      this.gelCap.position.x = this.gelCore * fill;
    }
    if (this.screen && this.screenTex && this.screenSource) {
      const now = performance.now();
      const dt = this.lastDraw ? (now - this.lastDraw) / 1000 : 0;
      this.lastDraw = now;
      if (this.screen.draw(this.screenSource(), dt)) this.screenTex.needsUpdate = true;
      this.screenLevel.value = Math.min(P.num("display.luma"), P.num("light.emissive_peak"));
    }
    if (this.post) this.post.render();
    else this.renderer.render(this.scene, this.camera);
    this.renderer.resolveTimestampsAsync(THREE.TimestampQuery.RENDER).then(() => {
      const t = this.renderer.info.render.timestamp;
      if (t > 0) this.gpu.push(t);
    });
  }
}
