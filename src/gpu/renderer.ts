// Renderer: one full-screen face shader into a 16-bit float target, then a
// present pass that encodes for the display and applies blue-noise dither
// (PLAN.md §3a). WebGPU first; WebGL2 when WebGPU is unavailable.
//
// Shaders are assembled from: generated parameter declarations (from the
// registry) + the Frame block + common helpers + the face's own source.

import { Params } from "../params";
import { blueNoise, BLUE_NOISE_SIZE } from "./bluenoise";
import commonWgslSrc from "./common.wgsl?raw";
import presentWgslSrc from "./present.wgsl?raw";
import commonGlslSrc from "./common.glsl?raw";
import presentGlslSrc from "./present.glsl?raw";

// Shared shader sources, replaceable at run time by hot reload.
const src = { commonWgsl: commonWgslSrc, presentWgsl: presentWgslSrc, commonGlsl: commonGlslSrc, presentGlsl: presentGlslSrc };
const live = new Set<Renderer>();

/// res.xy, time, frame, unit, pad×3, dyn[4] (vec4 each)
export const FRAME_FLOATS = 24;
const DYN_OFFSET = 8;

export interface FaceShaders {
  wgsl: string;
  glsl: string;
}

export interface FrameInputs {
  time: number;
  frame: number;
  unit: number;
  dyn: number[];
}

export interface Renderer {
  readonly kind: "webgpu" | "webgl2" | "three";
  /// Description of the output surface, e.g. "rgba16float" or "rgba8 (8-bit)".
  readonly output: string;
  setShaders(s: FaceShaders): string | null;
  /// Rebuild every program from current sources (hot reload of shared code).
  rebuild(): void;
  draw(f: FrameInputs): void;
  resize(w: number, h: number): void;
  /// Album artwork for faces that draw it in the shader (null: none).
  setArtwork(img: ImageBitmap | null): void;
  /// Polar prefix sums of the artwork (polar.worker.ts), for analytic
  /// rotational blur. Uploaded a band of rows per frame, then swapped in.
  setPolar(p: { data: Float32Array; rows: number; cols: number } | null): void;
  /// GPU milliseconds per frame measured since the last call (empty when the
  /// device cannot time passes).
  takeGpuTimes(): number[];
}

const WGSL_FRAME = `struct Frame {
  res: vec2f, time: f32, frame: f32, unit: f32, _p0: f32, _p1: f32, _p2: f32,
  dyn0: vec4f, dyn1: vec4f, dyn2: vec4f, dyn3: vec4f,
};
@group(0) @binding(0) var<uniform> P: Params;
@group(0) @binding(1) var<uniform> F: Frame;
`;

// Extra bindings every WGSL face may use. The static layer is what the face's
// optional fs_static entry point drew (redrawn only when parameters, size or
// artwork change); art is the album artwork, sampled as linear RGB.
const WGSL_FACE_BINDINGS = `@group(0) @binding(2) var static_layer: texture_2d<f32>;
@group(0) @binding(3) var art: texture_2d<f32>;
@group(0) @binding(4) var art_smp: sampler;
@group(0) @binding(5) var polar: texture_2d<f32>;
`;

/// Rows of the polar texture uploaded per frame (about 2 MB), so a track
/// change never costs a frame.
const POLAR_ROWS_PER_FRAME = 64;

const GLSL_HEAD = `#version 300 es
precision highp float;
precision highp int;
uniform vec2 u_res;
uniform float u_time;
uniform float u_frame;
uniform float u_unit;
uniform vec4 u_dyn[4];
`;

function packFrame(out: Float32Array, w: number, h: number, f: FrameInputs) {
  out[0] = w;
  out[1] = h;
  out[2] = f.time;
  out[3] = f.frame;
  out[4] = f.unit;
  for (let i = 0; i < 16; i++) out[DYN_OFFSET + i] = f.dyn[i] ?? 0;
}

// ------------------------------------------------------------------ WebGPU

function halfToFloat(h: number): number {
  const s = h & 0x8000 ? -1 : 1;
  const e = (h >> 10) & 0x1f;
  const m = h & 0x3ff;
  if (e === 0) return s * Math.pow(2, -14) * (m / 1024);
  if (e === 31) return m ? NaN : s * Infinity;
  return s * Math.pow(2, e - 15) * (1 + m / 1024);
}

class GpuRenderer implements Renderer {
  readonly kind = "webgpu" as const;
  output = "";
  private ctx: GPUCanvasContext;
  private format: GPUTextureFormat = "bgra8unorm";
  private paramBuf: GPUBuffer;
  private frameBuf: GPUBuffer;
  private paramData: Float32Array;
  private frameData = new Float32Array(FRAME_FLOATS);
  private faceLayout: GPUBindGroupLayout;
  private presentLayout: GPUBindGroupLayout;
  private facePipe?: GPURenderPipeline;
  private presentPipe!: GPURenderPipeline;
  private scene?: GPUTexture;
  private noise: GPUTexture;
  private faceBind?: GPUBindGroup;
  private staticBind!: GPUBindGroup;
  private presentBind?: GPUBindGroup;
  private staticPipe?: GPURenderPipeline;
  private staticTex?: GPUTexture;
  private staticDirty = true;
  private dummy: GPUTexture;
  private artTex: GPUTexture;
  private artSmp: GPUSampler;
  private polarTex: GPUTexture;
  private polarNext?: { tex: GPUTexture; data: Float32Array; rows: number; cols: number; done: number };
  private timing?: { set: GPUQuerySet; resolve: GPUBuffer; free: GPUBuffer[]; ms: number[] };
  private paramVersion = -1;
  private w = 1;
  private h = 1;

  constructor(
    private device: GPUDevice,
    private canvas: HTMLCanvasElement,
    private params: Params,
    private face: string,
  ) {
    this.ctx = canvas.getContext("webgpu") as GPUCanvasContext;
    // A float canvas lets WebView2 hand the compositor more than 8 bits.
    for (const format of ["rgba16float", navigator.gpu.getPreferredCanvasFormat()] as GPUTextureFormat[]) {
      try {
        this.ctx.configure({ device, format, alphaMode: "opaque", colorSpace: "srgb", toneMapping: { mode: "standard" } });
        this.format = format;
        break;
      } catch (e) {
        console.warn("canvas format", format, "rejected", e);
      }
    }
    this.output = this.format;
    const n = params.shaderParams(face).length;
    this.paramData = new Float32Array(Math.max(4, Math.ceil(n / 4) * 4));
    this.paramBuf = device.createBuffer({ size: this.paramData.byteLength, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    this.frameBuf = device.createBuffer({ size: FRAME_FLOATS * 4, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const ub = (binding: number): GPUBindGroupLayoutEntry => ({ binding, visibility: GPUShaderStage.FRAGMENT | GPUShaderStage.VERTEX, buffer: { type: "uniform" } });
    const tex = (binding: number): GPUBindGroupLayoutEntry => ({ binding, visibility: GPUShaderStage.FRAGMENT, texture: { sampleType: "unfilterable-float" } });
    this.faceLayout = device.createBindGroupLayout({
      entries: [
        ub(0),
        ub(1),
        tex(2),
        { binding: 3, visibility: GPUShaderStage.FRAGMENT, texture: { sampleType: "float" } },
        { binding: 4, visibility: GPUShaderStage.FRAGMENT, sampler: { type: "filtering" } },
        tex(5),
      ],
    });
    this.presentLayout = device.createBindGroupLayout({ entries: [ub(0), ub(1), tex(2), tex(3)] });
    this.dummy = device.createTexture({ size: [1, 1], format: "rgba16float", usage: GPUTextureUsage.TEXTURE_BINDING });
    this.artTex = this.makeArt(null);
    this.artSmp = device.createSampler({ magFilter: "linear", minFilter: "linear" });
    this.polarTex = device.createTexture({ size: [2, 1], format: "rgba32float", usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST });
    this.staticBind = this.makeFaceBind(this.dummy);
    if (device.features.has("timestamp-query")) {
      this.timing = {
        set: device.createQuerySet({ type: "timestamp", count: 2 }),
        resolve: device.createBuffer({ size: 16, usage: GPUBufferUsage.QUERY_RESOLVE | GPUBufferUsage.COPY_SRC }),
        free: [0, 1, 2].map(() => device.createBuffer({ size: 16, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ })),
        ms: [],
      };
    }
    const bn = blueNoise();
    this.noise = device.createTexture({ size: [BLUE_NOISE_SIZE, BLUE_NOISE_SIZE], format: "r32float", usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST });
    device.queue.writeTexture({ texture: this.noise }, bn, { bytesPerRow: BLUE_NOISE_SIZE * 4 }, [BLUE_NOISE_SIZE, BLUE_NOISE_SIZE]);
  }

  private last?: FaceShaders;

  /// Artwork texture; without artwork, one mid-grey texel.
  private makeArt(img: ImageBitmap | null): GPUTexture {
    const t = this.device.createTexture({
      size: img ? [img.width, img.height] : [1, 1],
      format: "rgba8unorm-srgb",
      usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST | GPUTextureUsage.RENDER_ATTACHMENT,
    });
    if (img) this.device.queue.copyExternalImageToTexture({ source: img }, { texture: t }, [img.width, img.height]);
    else this.device.queue.writeTexture({ texture: t }, new Uint8Array([128, 128, 128, 255]), {}, [1, 1]);
    return t;
  }

  private makeFaceBind(staticTex: GPUTexture): GPUBindGroup {
    return this.device.createBindGroup({
      layout: this.faceLayout,
      entries: [
        { binding: 0, resource: { buffer: this.paramBuf } },
        { binding: 1, resource: { buffer: this.frameBuf } },
        { binding: 2, resource: staticTex.createView() },
        { binding: 3, resource: this.artTex.createView() },
        { binding: 4, resource: this.artSmp },
        { binding: 5, resource: this.polarTex.createView() },
      ],
    });
  }

  private rebind() {
    if (this.staticTex) this.faceBind = this.makeFaceBind(this.staticTex);
    this.staticBind = this.makeFaceBind(this.dummy);
    this.staticDirty = true;
  }

  private prelude() {
    return this.params.wgslStruct(this.face) + WGSL_FRAME + src.commonWgsl;
  }

  private async compile(code: string, layout: GPUBindGroupLayout, format: GPUTextureFormat, entryPoint = "fs"): Promise<GPURenderPipeline> {
    this.device.pushErrorScope("validation");
    const module = this.device.createShaderModule({ code });
    const info = await module.getCompilationInfo();
    const errs = info.messages.filter((m) => m.type === "error");
    const pipe = this.device.createRenderPipeline({
      layout: this.device.createPipelineLayout({ bindGroupLayouts: [layout] }),
      vertex: { module, entryPoint: "vs" },
      fragment: { module, entryPoint, targets: [{ format }] },
      primitive: { topology: "triangle-list" },
    });
    const err = await this.device.popErrorScope();
    if (errs.length) throw new Error(errs.map((m) => `${m.lineNum}:${m.linePos} ${m.message}`).join("\n"));
    if (err) throw new Error(err.message);
    return pipe;
  }

  async init(shaders: FaceShaders) {
    this.presentPipe = await this.compile(this.prelude() + src.presentWgsl, this.presentLayout, this.format);
    const e = await this.setShadersAsync(shaders);
    if (e) throw new Error(e);
  }

  /// Render one frame off screen and read back a pixel of the scene. Throws if
  /// the GPU path does not produce finite values, so the caller can fall back.
  async selfTest(f: FrameInputs): Promise<number[]> {
    // Validation errors do not throw in WebGPU; collect them explicitly.
    this.device.pushErrorScope("validation");
    this.resize(this.canvas.width || 64, this.canvas.height || 64);
    this.draw(f);
    const buf = this.device.createBuffer({ size: 256, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
    const enc = this.device.createCommandEncoder();
    const x = Math.floor(this.w / 4);
    const y = Math.floor(this.h / 2);
    enc.copyTextureToBuffer({ texture: this.scene!, origin: [x, y] }, { buffer: buf, bytesPerRow: 256 }, [1, 1]);
    this.device.queue.submit([enc.finish()]);
    const err = await this.device.popErrorScope();
    if (err) throw new Error(`WebGPU self-test: ${err.message}`);
    await buf.mapAsync(GPUMapMode.READ);
    const half = new Uint16Array(buf.getMappedRange().slice(0, 8));
    buf.unmap();
    const px = Array.from(half, halfToFloat);
    if (!px.every(Number.isFinite)) throw new Error(`WebGPU self-test produced ${px}`);
    return px;
  }

  async setShadersAsync(s: FaceShaders): Promise<string | null> {
    this.last = s;
    try {
      const code = this.prelude() + WGSL_FACE_BINDINGS + s.wgsl;
      this.facePipe = await this.compile(code, this.faceLayout, "rgba16float");
      this.staticPipe = /\bfn\s+fs_static\b/.test(s.wgsl) ? await this.compile(code, this.faceLayout, "rgba16float", "fs_static") : undefined;
      this.staticDirty = true;
      return null;
    } catch (e) {
      return String(e);
    }
  }

  setShaders(s: FaceShaders): string | null {
    // Compilation is async in WebGPU; errors are reported via the console and
    // the previous pipeline stays in place.
    this.setShadersAsync(s).then((e) => e && console.error("shader error\n" + e));
    return null;
  }

  rebuild() {
    this.compile(this.prelude() + src.presentWgsl, this.presentLayout, this.format)
      .then((p) => (this.presentPipe = p))
      .catch((e) => console.error("present shader error\n" + e));
    if (this.last) this.setShaders(this.last);
  }

  resize(w: number, h: number) {
    if (w === this.w && h === this.h && this.scene) return;
    this.w = Math.max(1, w);
    this.h = Math.max(1, h);
    this.canvas.width = this.w;
    this.canvas.height = this.h;
    this.scene?.destroy();
    this.scene = this.device.createTexture({ size: [this.w, this.h], format: "rgba16float", usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_SRC });
    this.staticTex?.destroy();
    this.staticTex = this.device.createTexture({ size: [this.w, this.h], format: "rgba16float", usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING });
    this.rebind();
    this.presentBind = this.device.createBindGroup({
      layout: this.presentLayout,
      entries: [
        { binding: 0, resource: { buffer: this.paramBuf } },
        { binding: 1, resource: { buffer: this.frameBuf } },
        { binding: 2, resource: this.scene.createView() },
        { binding: 3, resource: this.noise.createView() },
      ],
    });
  }

  setArtwork(img: ImageBitmap | null) {
    const old = this.artTex;
    this.artTex = this.makeArt(img);
    this.rebind();
    old.destroy();
  }

  setPolar(p: { data: Float32Array; rows: number; cols: number } | null) {
    this.polarNext?.tex.destroy();
    this.polarNext = undefined;
    if (!p) return;
    const tex = this.device.createTexture({ size: [p.cols, p.rows], format: "rgba32float", usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST });
    this.polarNext = { tex, ...p, done: 0 };
  }

  private uploadPolarBand() {
    const n = this.polarNext;
    if (!n) return;
    const rows = Math.min(POLAR_ROWS_PER_FRAME, n.rows - n.done);
    const rowFloats = n.cols * 4;
    const band = n.data.subarray(n.done * rowFloats, (n.done + rows) * rowFloats);
    this.device.queue.writeTexture({ texture: n.tex, origin: [0, n.done] }, band, { bytesPerRow: rowFloats * 4 }, [n.cols, rows]);
    n.done += rows;
    if (n.done < n.rows) return;
    const old = this.polarTex;
    this.polarTex = n.tex;
    this.polarNext = undefined;
    this.rebind();
    old.destroy();
  }

  takeGpuTimes(): number[] {
    const t = this.timing;
    if (!t) return [];
    const ms = t.ms;
    t.ms = [];
    return ms;
  }

  draw(f: FrameInputs) {
    if (!this.facePipe || !this.scene || !this.presentBind || !this.faceBind) return;
    if (this.paramVersion !== this.params.version) {
      this.params.pack(this.face, this.paramData);
      this.device.queue.writeBuffer(this.paramBuf, 0, this.paramData);
      this.paramVersion = this.params.version;
      this.staticDirty = true;
    }
    packFrame(this.frameData, this.w, this.h, f);
    this.device.queue.writeBuffer(this.frameBuf, 0, this.frameData);
    this.uploadPolarBand();
    const enc = this.device.createCommandEncoder();
    const t = this.timing;
    const pass = (view: GPUTextureView, pipe: GPURenderPipeline, bind: GPUBindGroup, timestampWrites?: GPURenderPassTimestampWrites) => {
      const p = enc.beginRenderPass({ colorAttachments: [{ view, loadOp: "clear", storeOp: "store", clearValue: [0, 0, 0, 1] }], timestampWrites });
      p.setPipeline(pipe);
      p.setBindGroup(0, bind);
      p.draw(3);
      p.end();
    };
    // The static layer is redrawn only after a change, outside the timed passes.
    if (this.staticPipe && this.staticTex && this.staticDirty) {
      pass(this.staticTex.createView(), this.staticPipe, this.staticBind);
      this.staticDirty = false;
    }
    pass(this.scene.createView(), this.facePipe, this.faceBind, t && { querySet: t.set, beginningOfPassWriteIndex: 0 });
    pass(this.ctx.getCurrentTexture().createView(), this.presentPipe, this.presentBind, t && { querySet: t.set, endOfPassWriteIndex: 1 });
    const rb = t?.free.pop();
    if (t && rb) {
      enc.resolveQuerySet(t.set, 0, 2, t.resolve, 0);
      enc.copyBufferToBuffer(t.resolve, 0, rb, 0, 16);
    }
    this.device.queue.submit([enc.finish()]);
    if (t && rb) {
      rb.mapAsync(GPUMapMode.READ).then(() => {
        const [a, b] = new BigUint64Array(rb.getMappedRange());
        rb.unmap();
        if (b > a) t.ms.push(Number(b - a) / 1e6);
        t.free.push(rb);
      });
    }
  }
}

// ------------------------------------------------------------------ WebGL2

class GlRenderer implements Renderer {
  readonly kind = "webgl2" as const;
  output = "";
  private gl: WebGL2RenderingContext;
  private faceProg?: WebGLProgram;
  private presentProg!: WebGLProgram;
  private fbo: WebGLFramebuffer;
  private sceneTex: WebGLTexture;
  private noiseTex: WebGLTexture;
  private sceneFormat: number;
  private outFloat = false;
  private locs = new Map<WebGLProgram, Map<string, WebGLUniformLocation | null>>();
  private w = 1;
  private h = 1;

  constructor(
    private canvas: HTMLCanvasElement,
    private params: Params,
    private face: string,
  ) {
    // alpha is required for a float drawing buffer; the face always writes alpha 1.
    const gl = canvas.getContext("webgl2", { antialias: false, alpha: true, depth: false, premultipliedAlpha: false });
    if (!gl) throw new Error("neither WebGPU nor WebGL2 is available");
    this.gl = gl;
    const floatOk = !!gl.getExtension("EXT_color_buffer_float");
    this.sceneFormat = floatOk ? gl.RGBA16F : gl.RGBA8;
    // Ask for a float drawing buffer where supported (more than 8 bits out).
    const dbs = (gl as unknown as { drawingBufferStorage?: (f: number, w: number, h: number) => void }).drawingBufferStorage;
    let outFloat = false;
    if (dbs && floatOk) {
      try {
        dbs.call(gl, gl.RGBA16F, canvas.width, canvas.height);
        outFloat = gl.getError() === gl.NO_ERROR;
      } catch {
        outFloat = false;
      }
    }
    this.outFloat = outFloat;
    this.output = `${outFloat ? "rgba16f" : "rgba8"} out, ${floatOk ? "rgba16f" : "rgba8"} scene`;
    this.fbo = gl.createFramebuffer()!;
    this.sceneTex = gl.createTexture()!;
    this.noiseTex = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, this.noiseTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, BLUE_NOISE_SIZE, BLUE_NOISE_SIZE, 0, gl.RED, gl.FLOAT, blueNoise());
    for (const t of [this.noiseTex]) {
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    }
    this.presentProg = this.link(src.presentGlsl);
  }

  private last?: FaceShaders;

  rebuild() {
    try {
      this.presentProg = this.link(src.presentGlsl);
    } catch (e) {
      console.error("present shader error\n" + e);
    }
    if (this.last) this.setShaders(this.last);
  }

  private vs = `#version 300 es
void main() {
  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)) * 2.0 - 1.0;
  gl_Position = vec4(p, 0.0, 1.0);
}`;

  private link(body: string): WebGLProgram {
    const gl = this.gl;
    const code = GLSL_HEAD + this.params.glslUniforms(this.face) + src.commonGlsl + body;
    const mk = (type: number, s: string) => {
      const sh = gl.createShader(type)!;
      gl.shaderSource(sh, s);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh) ?? "compile failed");
      return sh;
    };
    const p = gl.createProgram()!;
    gl.attachShader(p, mk(gl.VERTEX_SHADER, this.vs));
    gl.attachShader(p, mk(gl.FRAGMENT_SHADER, code));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) ?? "link failed");
    return p;
  }

  setShaders(s: FaceShaders): string | null {
    this.last = s;
    try {
      this.faceProg = this.link(s.glsl);
      return null;
    } catch (e) {
      return String(e);
    }
  }

  resize(w: number, h: number) {
    const gl = this.gl;
    this.w = Math.max(1, w);
    this.h = Math.max(1, h);
    this.canvas.width = this.w;
    this.canvas.height = this.h;
    if (this.outFloat) (gl as unknown as { drawingBufferStorage: (f: number, w: number, h: number) => void }).drawingBufferStorage(gl.RGBA16F, this.w, this.h);
    gl.bindTexture(gl.TEXTURE_2D, this.sceneTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, this.sceneFormat, this.w, this.h, 0, gl.RGBA, this.sceneFormat === gl.RGBA16F ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.sceneTex, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  private uniforms(p: WebGLProgram, f: FrameInputs) {
    const gl = this.gl;
    let cache = this.locs.get(p);
    if (!cache) this.locs.set(p, (cache = new Map()));
    const loc = (n: string) => {
      if (!cache.has(n)) cache.set(n, gl.getUniformLocation(p, n));
      return cache.get(n)!;
    };
    gl.uniform2f(loc("u_res"), this.w, this.h);
    gl.uniform1f(loc("u_time"), f.time);
    gl.uniform1f(loc("u_frame"), f.frame);
    gl.uniform1f(loc("u_unit"), f.unit);
    const dyn = new Float32Array(16);
    f.dyn.forEach((v, i) => (dyn[i] = v));
    gl.uniform4fv(loc("u_dyn"), dyn);
    for (const d of this.params.shaderParams(this.face)) {
      const l = loc(`p_${d.id.replace(/\./g, "_")}`);
      if (l) gl.uniform1f(l, this.params.num(d.id));
    }
  }

  setArtwork() {}

  setPolar() {}

  takeGpuTimes(): number[] {
    return [];
  }

  draw(f: FrameInputs) {
    const gl = this.gl;
    if (!this.faceProg) return;
    gl.viewport(0, 0, this.w, this.h);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo);
    gl.useProgram(this.faceProg);
    this.uniforms(this.faceProg, f);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.useProgram(this.presentProg);
    this.uniforms(this.presentProg, f);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.sceneTex);
    gl.uniform1i(gl.getUniformLocation(this.presentProg, "u_scene"), 0);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, this.noiseTex);
    gl.uniform1i(gl.getUniformLocation(this.presentProg, "u_noise"), 1);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}

/// May replace `canvas` in the DOM: a canvas that has had a WebGPU context
/// cannot later hand out a WebGL2 one.
export async function createRenderer(canvas: HTMLCanvasElement, params: Params, face: string, shaders: FaceShaders, prefer?: string): Promise<Renderer> {
  if (prefer !== "webgl2" && "gpu" in navigator) {
    try {
      const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
      if (adapter) {
        // Pass timing for the frame-time check (PLAN.md §5 Phase 1), where offered.
        const device = await adapter.requestDevice({ requiredFeatures: adapter.features.has("timestamp-query") ? ["timestamp-query"] : [] });
        const r = new GpuRenderer(device, canvas, params, face);
        await r.init(shaders);
        const px = await r.selfTest({ time: 0, frame: 0, unit: 1, dyn: [] });
        console.info("WebGPU self-test: scene pixel (linear)", px.map((v) => v.toFixed(5)).join(" "));
        live.add(r);
        return r;
      }
    } catch (e) {
      console.warn("WebGPU unavailable, falling back to WebGL2:", e);
      const fresh = canvas.cloneNode() as HTMLCanvasElement;
      canvas.replaceWith(fresh);
      canvas = fresh;
    }
  }
  const r = new GlRenderer(canvas, params, face);
  const err = r.setShaders(shaders);
  if (err) throw new Error(err);
  live.add(r);
  return r;
}

// Hot reload of the shared shader code: swap the source and rebuild in place;
// face state (meter bodies, media, params) is untouched.
if (import.meta.hot) {
  import.meta.hot.accept(["./common.wgsl?raw", "./present.wgsl?raw", "./common.glsl?raw", "./present.glsl?raw"], ([cw, pw, cg, pg]) => {
    if (cw) src.commonWgsl = cw.default;
    if (pw) src.presentWgsl = pw.default;
    if (cg) src.commonGlsl = cg.default;
    if (pg) src.presentGlsl = pg.default;
    live.forEach((r) => r.rebuild());
  });
}
