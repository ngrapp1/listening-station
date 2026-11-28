// Shared by every pixel study: the true-black switch, inks, pixel fonts, and fx(), a small engine for studies drawn
// by a pixel shader (optionally with a state buffer that feeds back, for systems that grow or scroll).
// A study is { name, rule, init(canvas), frame(dt, sig, opts), resize?(), status?(), opts, what, try, spec }.

// ---- true black: with it on, every unlit pixel is exactly 0,0,0 and ghost dots are not drawn ----
let BLACK = true, GR = [0, 0, 0], GROUND = "#000000", GHOST = 0;
function setBlack(v) { BLACK = v; GR = v ? [0, 0, 0] : [11, 12, 15]; GROUND = v ? "#000000" : "#0b0c0f"; GHOST = v ? 0 : 1; }
const INK = [236, 232, 222], AMBER = [255, 158, 72], TEAL = [127, 245, 230], RED = [232, 64, 48];
const rgb = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const B8 = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
            3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];
const bayer = (x, y) => (B8[(y & 7) * 8 + (x & 7)] + 0.5) / 64;
const band = (arr, f) => { const x = Math.max(0, Math.min(arr.length - 1.001, f * (arr.length - 1))), i = Math.floor(x); return arr[i] + (arr[i + 1] - arr[i]) * (x - i); };
const mmss = t => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
const NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];

// ---- figures 4 x 7 (the Rewind dot figures) and a 3 x 5 micro face for text ----
const FONT = { "0": "6999996", "1": "2622227", "2": "691248F", "3": "E11611E", "4": "1359F11", "5": "F8E1196", "6": "688E996", "7": "F112444", "8": "6996996", "9": "6997116", ":": "0220220", " ": "0000000" };
const glyph = (ch, r, c) => (parseInt((FONT[ch] || FONT[" "])[r], 16) & (8 >> c)) !== 0;
const figBits = ch => { let v = 0; for (let r = 0; r < 7; r++) for (let c = 0; c < 4; c++) if (glyph(ch, r, c)) v |= 1 << (27 - (r * 4 + c)); return v; };
const figCodes = txt => new Int32Array([...txt.padStart(4, " ").slice(-4)].map(figBits));
const F3 = { A: "010101111101101", B: "110101110101110", C: "011100100100011", D: "110101101101110", E: "111100110100111", F: "111100110100100", G: "011100101101011", H: "101101111101101",
  I: "111010010010111", J: "001001001101010", K: "101101110101101", L: "100100100100111", M: "101111111101101", N: "110101101101101", O: "010101101101010", P: "110101110100100",
  Q: "010101101110011", R: "110101110101101", S: "011100010001110", T: "111010010010010", U: "101101101101111", V: "101101101101010", W: "101101111111101", X: "101101010101101",
  Y: "101101010010010", Z: "111001010100111", "0": "111101101101111", "1": "010110010010111", "2": "110001010100111", "3": "110001010001110", "4": "101101111001001",
  "5": "111100110001110", "6": "011100110101010", "7": "111001010010010", "8": "010101010101010", "9": "010101011001110", " ": "000000000000000", ":": "000010000010000",
  ".": "000000000000010", "-": "000000111000000", "/": "001001010100100", "#": "101111101111101", "+": "000010111010000", "%": "101001010100101" };
const f3 = ch => parseInt(F3[ch] || F3[" "], 2);                 // 15 bits, row by row, top-left first
const f3Codes = (txt, n) => { const a = new Int32Array(n); for (let i = 0; i < n; i++) a[i] = f3(txt[i % txt.length]); return a; };
const clean = s => (s || "").toUpperCase().replace(/\.[A-Z0-9]{2,4}$/, "").replace(/[^A-Z0-9 :.\-\/#+%]/g, " ").replace(/\s+/g, " ").trim() || "UNTITLED";
// text in the 3 x 5 face on a 2D canvas, each font pixel s x s device pixels; returns the width drawn
function text3(x, txt, x0, y0, s, col) { x.fillStyle = col; let cx = x0; for (const ch of txt) { const b = f3(ch); for (let r = 0; r < 5; r++) for (let c = 0; c < 3; c++) if (b >> (14 - (r * 3 + c)) & 1) x.fillRect(cx + c * s, y0 + r * s, s, s); cx += 4 * s; } return cx - x0; }
function drawFig(x, txt, x0, y0, p, col) {
  [...txt].forEach((ch, i) => { for (let r = 0; r < 7; r++) for (let c = 0; c < 4; c++) { const on = glyph(ch, r, c); if (!on && !GHOST) continue; x.fillStyle = on ? rgb(col) : rgb(col, 0.08); x.fillRect(x0 + (i * 5 + c) * p, y0 + r * p, Math.max(1, p - 1), Math.max(1, p - 1)); } });
}

// ---- shader studies ----
const PRELUDE = `#version 300 es
precision highp float; precision highp int;
uniform vec2 res, sres, imgres; uniform float time, dur, level, slow, flux, tick, black, init; uniform vec3 gnd;
uniform sampler2D spec, wave, song, prev, img;
out vec4 o;
#define G ivec2(gl_FragCoord.xy)
#define PX ivec2(int(gl_FragCoord.x), int(res.y) - 1 - int(gl_FragCoord.y))
const vec3 INK = vec3(236.0, 232.0, 222.0) / 255.0, AMBER = vec3(255.0, 158.0, 72.0) / 255.0, TEAL = vec3(127.0, 245.0, 230.0) / 255.0, RED = vec3(232.0, 64.0, 48.0) / 255.0;
float bayer(ivec2 p) { int v = 0; for (int i = 0; i < 3; i++) { int x = (p.x >> i) & 1, y = (p.y >> i) & 1; v |= (((x ^ y) << 1) | y) << (2 * (2 - i)); } return (float(v) + 0.5) / 64.0; }
float hash(ivec2 p) { uint h = uint(p.x) * 374761393u + uint(p.y) * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return float((h ^ (h >> 16)) & 0xffffu) / 65536.0; }
float band(float f) { return texture(spec, vec2(f, 0.25)).r; }      // one of 64 bands, 40 Hz - 16 kHz, now
float sband(float f) { return texture(spec, vec2(f, 0.75)).r; }     // the same, smoothed over 0.6 s
vec2 wav(int i) { return texelFetch(wave, ivec2(clamp(i, 0, 1023), 0), 0).rg; }
float loud(float u) { return texture(song, vec2(u, 0.5)).r; }       // the whole song's loudness, u = 0..1
vec4 old(ivec2 d) { ivec2 S = ivec2(sres); return texelFetch(prev, (G + d + S) % S, 0); }   // the state one step ago, wrapping at the edges
vec3 pic(ivec2 p) { float s = min(res.x / imgres.x, res.y / imgres.y); vec2 uv = (vec2(p) + 0.5 - (res - imgres * s) * 0.5) / (imgres * s);
  return (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) ? vec3(0.0) : texture(img, uv).rgb; }
float lum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
`;
const FIG = `uniform int figs[4];
bool fig(ivec2 p, ivec2 org, int C) { ivec2 q = p - org; if (q.x < 0 || q.y < 0) return false; ivec2 b = q / C; if (b.x >= 19 || b.y >= 7) return false;
  int ch = b.x / 5, c = b.x - ch * 5; if (c > 3) return false; return ((figs[ch] >> (27 - (b.y * 4 + c))) & 1) == 1; }
int figC() { return int(floor(min(res.x * 0.8 / 19.0, res.y * 0.6 / 7.0))); }
ivec2 figO(int C) { return ivec2((res - vec2(19.0, 7.0) * float(C)) * 0.5); }
`;
// A WebGL 2 context, or an error that says why the browser refused one (its own reason, when it gives it).
function getGL(canvas) {
  let why = ""; canvas.addEventListener("webglcontextcreationerror", e => { why = e.statusMessage || ""; }, { once: true });
  const gl = canvas.getContext("webgl2", { antialias: false, preserveDrawingBuffer: true, alpha: false });
  if (!gl) throw new Error("this browser refused to give the page WebGL 2, which this study is drawn with" + (why ? " (the browser says: " + why + ")" : "") + ". Restarting the browser usually clears it; otherwise open the board in Edge or Chrome");
  return gl;
}
function fx(canvas, def) {
  const gl = getGL(canvas);
  if (def.float && !gl.getExtension("EXT_color_buffer_float")) throw new Error("This graphics card cannot render to float textures");
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
  const vs = sh(gl.VERTEX_SHADER, "#version 300 es\nvoid main(){ vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(c * 4.0 - 1.0, 0, 1); }");
  const mk = src => { const p = gl.createProgram(); gl.attachShader(p, vs); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, PRELUDE + src)); gl.linkProgram(p); p.u = {}; return p; };
  const U = (p, n) => n in p.u ? p.u[n] : (p.u[n] = gl.getUniformLocation(p, n));
  const T = (unit, filter, wrap = gl.CLAMP_TO_EDGE) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap); return t; };
  const show = mk(def.show), sim = def.sim ? mk(def.sim) : null;
  const tSpec = T(0, gl.LINEAR), tWave = T(1, gl.NEAREST), tSong = T(2, gl.LINEAR);
  let tImg = T(4, gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  let tBack = null, pend = null;
  let iw = 1, ih = 1, songKey = "", sw = 0, sh_ = 0, A, B, fA, fB, tick = 0, first = 1;
  if (def.img) { const im = new Image(); im.onload = () => { gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, tImg); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im); iw = im.width; ih = im.height; this_.reset(); }; im.src = def.img; }
  const specBuf = new Uint8Array(64 * 2 * 4), waveBuf = new Float32Array(2048), songBuf = new Uint8Array(2048 * 4);
  // the old state, scaled about the centre into the new size (owner, 28 Nov: the groove reset on full screen, on resizing
  // and on opening the settings); an explicit reset() still clears
  let cp = null;
  const copyProg = () => cp || (cp = (() => { const q = gl.createProgram(); gl.attachShader(q, vs); gl.attachShader(q, sh(gl.FRAGMENT_SHADER, "#version 300 es\nprecision highp float; uniform highp sampler2D src; uniform vec2 s0, s1; out vec4 o;\nvoid main() { vec2 p = (gl_FragCoord.xy - s1 * 0.5) * (s0.y / s1.y) + s0 * 0.5; ivec2 q = ivec2(floor(p)); o = (q.x >= 0 && q.y >= 0 && q.x < int(s0.x) && q.y < int(s0.y)) ? texelFetch(src, q, 0) : vec4(0.0); }")); gl.linkProgram(q); return q; })());
  function alloc(c) {
    const pA = A, pB = B, pfA = fA, pfB = fB, w0 = sw, h0 = sh_;
    sw = Math.ceil(canvas.width / c); sh_ = Math.ceil(canvas.height / c);
    const one = () => { const t = T(3, gl.NEAREST); gl.texImage2D(gl.TEXTURE_2D, 0, def.float ? gl.RGBA16F : gl.RGBA8, sw, sh_, 0, gl.RGBA, def.float ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE, null);
      const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); return [t, f]; };
    [A, fA] = one(); [B, fB] = one(); first = 1; tick = 0; this_.cw = canvas.width; this_.ch = canvas.height; this_.cell = c;
    if (pA && w0 && h0) { const q = copyProg(); gl.useProgram(q); gl.bindFramebuffer(gl.FRAMEBUFFER, fA); gl.viewport(0, 0, sw, sh_);
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, pA); gl.uniform1i(gl.getUniformLocation(q, "src"), 3);
      gl.uniform2f(gl.getUniformLocation(q, "s0"), w0, h0); gl.uniform2f(gl.getUniformLocation(q, "s1"), sw, sh_); gl.drawArrays(gl.TRIANGLES, 0, 3); first = 0; }
    if (pA) { gl.deleteTexture(pA); gl.deleteTexture(pB); gl.deleteFramebuffer(pfA); gl.deleteFramebuffer(pfB); }
  }
  function set(p, s, o, extra) {
    gl.useProgram(p);
    gl.uniform2f(U(p, "res"), canvas.width, canvas.height); gl.uniform2f(U(p, "sres"), sw || 1, sh_ || 1); gl.uniform2f(U(p, "imgres"), iw, ih);
    gl.uniform1f(U(p, "time"), s.time); gl.uniform1f(U(p, "dur"), s.duration); gl.uniform1f(U(p, "level"), s.level); gl.uniform1f(U(p, "slow"), s.slowLevel); gl.uniform1f(U(p, "flux"), s.flux);
    gl.uniform1f(U(p, "tick"), tick); gl.uniform1f(U(p, "black"), BLACK ? 1 : 0); gl.uniform1f(U(p, "init"), first); gl.uniform3f(U(p, "gnd"), GR[0] / 255, GR[1] / 255, GR[2] / 255);
    ["spec", "wave", "song", "prev", "img"].forEach((n, i) => gl.uniform1i(U(p, n), i));
    for (const k in o) gl.uniform1f(U(p, k), o[k]);
    for (const k in extra || {}) { const v = extra[k], l = U(p, k);
      if (typeof v === "number") gl.uniform1f(l, v); else if (v instanceof Int32Array) gl.uniform1iv(l, v); else if (v instanceof Float32Array) gl.uniform1fv(l, v);
      else if (v.length === 2) gl.uniform2f(l, v[0], v[1]); else if (v.length === 3) gl.uniform3f(l, v[0], v[1], v[2]); else gl.uniform4f(l, v[0], v[1], v[2], v[3]); }
  }
  const this_ = { gl, steps: 0,
    reset() { sw = 0; },
    // a picture given row by row ({ w, h, band, rowsAt(row, n) }): built and uploaded one band a frame into a second
    // texture, which replaces the shown one only when complete (28 Nov: drawing the full-screen type mask at once stalled a
    // song change for up to 472 ms)
    setImg(cv) { if (cv && cv.rowsAt) { pend = { src: cv, row: 0 }; return; } gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, tImg); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv); iw = cv.width; ih = cv.height; },   // a picture drawn by the page (e.g. a type mask)
    draw(s, o, extra, steps = 1) {
      for (let i = 0; i < 64; i++) { specBuf[i * 4] = s.bands[i] * 255; specBuf[(64 + i) * 4] = s.slow[i] * 255; }
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tSpec); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 64, 2, 0, gl.RGBA, gl.UNSIGNED_BYTE, specBuf);
      for (let i = 0; i < 1024; i++) { waveBuf[2 * i] = s.L[i]; waveBuf[2 * i + 1] = s.R[i]; }
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tWave); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG32F, 1024, 1, 0, gl.RG, gl.FLOAT, waveBuf);
      const key = s.name + s.duration + (s.envRev || 0);
      if (key !== songKey) { songKey = key; for (let i = 0; i < 2048; i++) songBuf[i * 4] = s.loud((i + 0.5) / 2048 * s.duration) * 255;
        gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, tSong); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 2048, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, songBuf); }
      if (pend) { const P = pend.src;
        if (pend.row === 0 && (!tBack || tBack.w !== P.w || tBack.h !== P.h)) { if (tBack) gl.deleteTexture(tBack); tBack = T(5, gl.LINEAR); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, P.w, P.h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); tBack.w = P.w; tBack.h = P.h; }
        const n = Math.min(P.h - pend.row, P.band || 192); gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, tBack);
        gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, pend.row, P.w, n, gl.RGBA, gl.UNSIGNED_BYTE, P.rowsAt(pend.row, n)); pend.row += n;
        if (pend.row >= P.h) { const t = tImg; tImg = tBack; tBack = t; tBack.w = iw; tBack.h = ih; iw = P.w; ih = P.h; pend = null; } }
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, tImg);
      if (sim) {
        const c = typeof def.cell === "string" ? o[def.cell] : def.cell || 1;
        if (!sw || this_.cw !== canvas.width || this_.ch !== canvas.height || this_.cell !== c) alloc(c);
        for (let k = 0; k < steps; k++) {
          gl.bindFramebuffer(gl.FRAMEBUFFER, fB); gl.viewport(0, 0, sw, sh_); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, A);
          set(sim, s, o, extra); gl.drawArrays(gl.TRIANGLES, 0, 3); [A, B] = [B, A]; [fA, fB] = [fB, fA]; tick++; first = 0; this_.steps++;
        }
        gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, A);
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); set(show, s, o, extra); gl.drawArrays(gl.TRIANGLES, 0, 3);
    } };
  return this_;
}
// a study that is one shader: S("Name", rule, {show, sim?, cell?, float?, img?}, extra?(s, o, self) -> uniforms, steps?(dt, s, o, self) -> n)
function shaderStudy(def, extra, steps) {
  return { gl: true,
    init(c) { this.c = c; this.acc = 0; this.g = fx(c, def); },
    resize() { this.g && this.g.reset(); this.acc = 0; },
    frame(dt, s, o) { if (!this.keep && this.lastT !== undefined && s.time < this.lastT - 1) this.resize(); this.lastT = s.time;
      this.g.draw(s, o, extra ? extra(s, o, this, dt) : null, steps ? steps(dt, s, o, this) : 1); } };
}
// whole steps for a system that runs at `rate` steps a second
const stepper = rate => (dt, s, o, self) => { self.acc += dt * (typeof rate === "function" ? rate(o, s) : rate); const n = Math.min(64, Math.floor(self.acc)); self.acc -= n; return n; };

const S = (meta, def, extra, steps) => Object.assign(shaderStudy(def, extra, steps), meta);

// ---- checks, run from the console: await __test() ; await __go(index, steps) ----
window.__test = async (N = 600) => { const out = [];
  for (let i = 0; i < DEMOS.length; i++) { show(i); await new Promise(r => setTimeout(r, 300)); let e = "", ms = 0, m = null;
    try { const t0 = performance.now(); __step(N, 1 / 30); ms = (performance.now() - t0) / N; m = __measure(); } catch (x) { e = String(x.message).slice(0, 500); }
    let ex = ""; for (const end of [3, 4]) { (DEMOS[i].opts || []).forEach(a => opts[i][a[0]] = a[end]); try { __step(3, 1 / 30); } catch (x) { ex += (end === 3 ? " min:" : " max:") + String(x.message).slice(0, 160); } }
    (DEMOS[i].opts || []).forEach(a => opts[i][a[0]] = a[5]);
    out.push(DEMOS[i].name + " | " + (e || __err() || "ok") + " | " + (m ? (m.off / m.total * 100).toFixed(1) + "% off, " + m.values + " values" : "") + " | " + ms.toFixed(2) + "ms" + ex); }
  return out; };
window.__go = (i, n = 400) => { show(i); window.scrollTo(0, document.getElementById("stage").offsetTop - 6); return new Promise(r => setTimeout(() => { let e = "ok"; try { __step(n, 1 / 30); } catch (x) { e = x.message; } r(__err() || e); }, 300)); };
