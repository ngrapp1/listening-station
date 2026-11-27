// Six demos of dots placed on whole device pixels. Each: { name, init(canvas, sig, opts), frame(dt, sig), resize() }.
// Every coordinate is an integer device pixel and every dot an integer size, so nothing is resampled or anti-aliased.
const INK = [236, 232, 222], AMBER = [255, 158, 72], TEAL = [127, 245, 230], RED = [232, 64, 48], GROUND = "#0b0c0f";
const rgb = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const B8 = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
            3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];
const bayer = (x, y) => (B8[(y & 7) * 8 + (x & 7)] + 0.5) / 64;
const band = (arr, f) => { const x = Math.max(0, Math.min(arr.length - 1.001, f * (arr.length - 1))), i = Math.floor(x); return arr[i] + (arr[i + 1] - arr[i]) * (x - i); };
const FONT = { "0": "6999996", "1": "2622227", "2": "691248F", "3": "E11611E", "4": "1359F11", "5": "F8E1196", "6": "688E996", "7": "F112444", "8": "6996996", "9": "6997116", ":": "0220220", " ": "0000000" };
const glyph = (ch, r, c) => (parseInt((FONT[ch] || FONT[" "])[r], 16) & (8 >> c)) !== 0;
const mmss = t => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");

function glProgram(canvas, frag) {
  const gl = canvas.getContext("webgl2", { antialias: false, preserveDrawingBuffer: true });
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
  const p = gl.createProgram();
  gl.attachShader(p, sh(gl.VERTEX_SHADER, "#version 300 es\nvoid main(){ vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(c * 4.0 - 1.0, 0, 1); }"));
  gl.attachShader(p, sh(gl.FRAGMENT_SHADER, "#version 300 es\nprecision highp float;\n" + frag)); gl.linkProgram(p);
  const u = n => gl.getUniformLocation(p, n);
  return { gl, draw(set) { gl.viewport(0, 0, canvas.width, canvas.height); gl.useProgram(p); set(gl, u); gl.drawArrays(gl.TRIANGLES, 0, 3); } };
}

const DEMOS = [
  // 1 ---------------------------------------------------------------------------------------------------------
  { name: "Pinhole plate", gl: true,
    init(c) { this.c = c; this.g = glProgram(c, `
      uniform vec2 res; uniform float t, pitch, size, hex, low, mid, high, level; out vec4 o;
      float blob(vec2 p, vec2 c, float r) { vec2 d = (p - c) / r; return exp(-dot(d, d)); }
      void main() {
        vec2 px = floor(gl_FragCoord.xy), uv = (px + 0.5) / res.y;
        float row = floor(px.y / pitch), off = hex * mod(row, 2.0) * floor(pitch / 2.0);
        vec2 cell = mod(vec2(px.x - off, px.y), pitch);
        bool hole = cell.x < size && cell.y < size;
        float a = res.x / res.y;
        vec3 light = vec3(1.0, 0.62, 0.28) * blob(uv, vec2(a * (0.32 + 0.08 * sin(t * 0.05)), 0.45 + 0.1 * sin(t * 0.04)), 0.32) * (0.25 + 1.4 * low)
                   + vec3(0.5, 0.96, 0.9) * blob(uv, vec2(a * (0.68 + 0.07 * cos(t * 0.045)), 0.58 + 0.08 * cos(t * 0.06)), 0.26) * (0.15 + 1.3 * mid)
                   + vec3(1.0) * blob(uv, vec2(a * (0.5 + 0.2 * sin(t * 0.03 + 1.0)), 0.3), 0.18) * 0.9 * high;
        vec3 plate = vec3(0.035, 0.037, 0.042) * (0.8 + 0.4 * uv.y) + light * 0.015;
        vec3 hl = 1.0 - exp(-light * (0.8 + 1.8 * level) * 1.4);
        o = vec4(hole ? max(hl, vec3(0.05)) : plate, 1.0);
      }`); },
    frame(dt, s, o) { const lo = band(s.slow, .1), mi = band(s.slow, .45), hi = band(s.slow, .85);
      this.g.draw((gl, u) => { gl.uniform2f(u("res"), this.c.width, this.c.height); gl.uniform1f(u("t"), s.time * 6); gl.uniform1f(u("pitch"), o.pitch); gl.uniform1f(u("size"), o.size);
        gl.uniform1f(u("hex"), o.hex); gl.uniform1f(u("low"), lo); gl.uniform1f(u("mid"), mi); gl.uniform1f(u("high"), hi); gl.uniform1f(u("level"), s.slowLevel); }); },
    opts: [["pitch", "Hole pitch (px)", 2, 12, 1, 4], ["size", "Hole size (px)", 1, 3, 1, 1], ["hex", "Staggered rows", 0, 1, 1, 1]],
    what: "A dark perforated plate with a hole on every few device pixels. Soft coloured light moves slowly behind it, driven by the bass, mids and highs. From the chair the plate reads as a glowing gradient. Walk up and it is an exact field of single-pixel holes, which can't shimmer because the holes never move.",
    try: ["Press <b>F</b> on the TV, then walk from the chair to the screen.", "Set hole pitch to 2: the plate almost disappears. At 8 to 12 it becomes a speaker grille.", "Staggered rows on and off: a hex pattern against a square one.", "Hold <b>Z</b> or move over the stage to see the loupe at 12×."],
    spec: [["Kept idea", "Pinhole Plate (idea board 1, A1: \"Keep, push further\")"], ["Per pixel", "One shader: hole or plate, decided from the integer pixel position"], ["Light time scale", "0.6 s smoothing (PLAN.md §3.1)"]] },

  // 2 ---------------------------------------------------------------------------------------------------------
  { name: "Phosphor scope",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.hist = []; },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height, cx = Math.round(W / 2), cy = Math.round(H * 0.47), R = Math.round(H * 0.38);
      const pts = new Int32Array(1024 * 2);
      for (let k = 0; k < 1024; k++) { const m = (s.L[k] + s.R[k]) * 0.7071, d = (s.L[k] - s.R[k]) * 0.7071;
        pts[2 * k] = cx + Math.round(d * R * o.gain); pts[2 * k + 1] = cy - Math.round(m * R * o.gain); }
      this.hist.unshift(pts); this.hist.length = Math.min(this.hist.length, Math.round(o.persist));
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      for (let a = 0; a < 720; a++) { const t = a / 720 * Math.PI * 2; x.fillStyle = rgb(INK, a % 30 ? 0.18 : 0.6); x.fillRect(cx + Math.round(Math.cos(t) * R), cy + Math.round(Math.sin(t) * R), 1, 1); }
      for (let i = -R; i <= R; i += 4) { x.fillStyle = rgb(INK, 0.15); x.fillRect(cx + Math.round(i * 0.7071), cy - Math.round(i * 0.7071), 1, 1); x.fillRect(cx + Math.round(i * 0.7071), cy + Math.round(i * 0.7071), 1, 1); }
      this.hist.forEach((p, age) => { x.fillStyle = rgb(TEAL, Math.pow(1 - age / this.hist.length, 2)); for (let k = 0; k < p.length; k += 2) x.fillRect(p[k], p[k + 1], o.dot, o.dot); });
      let lr = 0, ll = 0, rr = 0; for (let k = 0; k < 1024; k++) { lr += s.L[k] * s.R[k]; ll += s.L[k] * s.L[k]; rr += s.R[k] * s.R[k]; }
      this.corr = (this.corr || 0) + ((ll * rr > 1e-12 ? lr / Math.sqrt(ll * rr) : 0) - (this.corr || 0)) * (1 - Math.exp(-dt / 0.3));
      const by = cy + R + Math.round(H * 0.05), bw = R * 2, bx = cx - R;
      for (let i = 0; i <= bw; i += 3) { const v = i / bw * 2 - 1, on = Math.abs(v - this.corr) < 0.02; x.fillStyle = on ? rgb(RED) : rgb(INK, i % 30 ? 0.2 : 0.6); x.fillRect(bx + i, by, on ? 2 : 1, on ? 6 : 2); }
    },
    opts: [["persist", "Persistence (frames)", 1, 60, 1, 24], ["gain", "Gain", 0.5, 4, 0.1, 2.6], ["dot", "Dot size (px)", 1, 3, 1, 1]],
    what: "A stereo goniometer like a hardware vectorscope, drawn as single-pixel dots that fade like phosphor. Mono collapses to a vertical line; wide stereo blooms sideways; out-of-phase content leans horizontal. Under it, a correlation scale from −1 to +1 with a red dot for now.",
    try: ["Drop a song with a wide mix, then a mono recording.", "Persistence 1 shows a single instant. 60 shows a second of history as a soft cloud.", "0.2×: each dot is one sample, placed exactly."],
    spec: [["Dots a frame", "1,024 samples × up to 60 frames of history"], ["Fade", "Redrawn from history each frame, so no ghost residue in the 8-bit buffer"], ["Correlation", "Pearson over the window, 0.3 s smoothing"]] },

  // 3 ---------------------------------------------------------------------------------------------------------
  { name: "Spectrogram tape",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.acc = 0; this.col = 0; this.x.fillStyle = GROUND; this.x.fillRect(0, 0, c.width, c.height); },
    resize() { this.x.fillStyle = GROUND; this.x.fillRect(0, 0, this.c.width, this.c.height); },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height;
      this.acc += dt * s.speed * o.rate;
      const top = Math.round(H * 0.06), bot = Math.round(H * 0.86), h = bot - top;
      while (this.acc >= 1) {
        this.acc -= 1; this.col++;
        x.drawImage(this.c, -1, 0);
        const img = x.createImageData(1, H), d = img.data;
        for (let y = 0; y < H; y++) { d[y * 4] = 11; d[y * 4 + 1] = 12; d[y * 4 + 2] = 15; d[y * 4 + 3] = 255; }
        for (let y = top; y < bot; y++) {
          const f = 1 - (y - top) / h, v = Math.pow(band(s.bands, f), o.contrast);
          if (v > bayer(this.col, y)) { const c = f < 0.33 ? AMBER : f < 0.7 ? INK : TEAL; d.set([c[0], c[1], c[2]], y * 4); }
        }
        const sec = Math.floor(s.time), mark = sec % 10 === 0 && sec !== this.lastMark;
        if (mark) { this.lastMark = sec; for (let y = top; y < bot; y += 6) d.set(INK.map(v => v * 0.45), y * 4); this.label = { sec, x: W - 1 }; }
        const lv = Math.round(s.level * Math.min(24, (H - bot) * 0.25));
        for (let y = H - 4; y > H - 4 - lv; y -= 2) d.set(AMBER.map(v => v * 0.6), y * 4);
        x.putImageData(img, W - 1, 0);
        if (this.label) { const L = this.label, p = 2; L.x = W - 1;
          this.label = null; drawFig(x, mmss(L.sec), W - 1 - 5 * 4 * p, bot + 6, p, INK); }
      }
    },
    opts: [["rate", "Columns a second", 5, 60, 1, 20], ["contrast", "Contrast", 0.5, 3, 0.1, 1.4]],
    what: "Time as a long paper tape. Each new column is one device pixel wide and enters on the right. Brightness becomes dot density through an 8 × 8 ordered dither, so the picture is pure 1-bit dots. At 20 columns a second, a 4K screen holds about 3 minutes 12 seconds of the song: from the chair you see the song's whole shape, and up close the individual onsets.",
    try: ["Let a full chorus pass, then step back: the song's sections are visible as blocks.", "Columns a second at 5: about 13 minutes on a 4K screen, a whole side of an LP.", "Low notes are amber, mids off-white, highs teal; the short amber dots along the bottom are the level."],
    spec: [["History on 3840 px", "192 s at 20 columns a second; 768 s at 5"], ["Rows", "Every device pixel row, mapped to 64 log bands 40 Hz–16 kHz"], ["Ruler", "A dotted column and time figures every 10 s"]] },

  // 4 ---------------------------------------------------------------------------------------------------------
  { name: "Dithered light", gl: true,
    init(c) { this.c = c; this.g = glProgram(c, `
      uniform vec2 res, img; uniform sampler2D tex; uniform float t, cell, level, warm, mode; out vec4 o;
      uniform float bay[64];
      void main() {
        vec2 px = floor(gl_FragCoord.xy); px.y = res.y - 1.0 - px.y;
        vec2 blk = floor(px / cell), inb = px - blk * cell;
        float s = min(res.x / img.x, res.y / img.y); vec2 sz = img * s, o0 = (res - sz) * 0.5;
        vec2 uv = ((blk + 0.5) * cell - o0) / sz;
        float lum = 0.0;
        if (all(greaterThanEqual(uv, vec2(0))) && all(lessThanEqual(uv, vec2(1)))) { vec3 c = texture(tex, uv).rgb; lum = dot(c, vec3(0.2126, 0.7152, 0.0722)); }
        vec2 lp = vec2(0.5 + 0.28 * sin(t * 0.035), 0.42 + 0.16 * cos(t * 0.027)) * res;
        float d = length(px - lp) / res.y, pool = exp(-d * d * 5.0);
        float v = lum * (mode > 0.5 ? (0.3 + 1.1 * pool * (0.5 + 0.7 * level)) : 1.0);
        int bi = int(mod(blk.y, 8.0)) * 8 + int(mod(blk.x, 8.0));
        bool on = v > (bay[bi] + 0.5) / 64.0 && inb.x < 1.0 && inb.y < 1.0;
        vec3 ink = mix(vec3(0.93, 0.91, 0.87), vec3(1.0, 0.72, 0.45), warm * pool);
        o = vec4(on ? ink : vec3(0.043, 0.047, 0.059), 1.0);
      }`);
      const gl = this.g.gl, im = new Image(); this.ready = false;
      im.onload = () => { this.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        this.iw = im.width; this.ih = im.height; this.ready = true; };
      im.src = "deck.jpg"; },
    frame(dt, s, o) { if (!this.ready) return;
      this.g.draw((gl, u) => { gl.uniform2f(u("res"), this.c.width, this.c.height); gl.uniform2f(u("img"), this.iw, this.ih); gl.uniform1f(u("t"), s.time * 6);
        gl.uniform1f(u("cell"), o.cell); gl.uniform1f(u("level"), s.slowLevel); gl.uniform1f(u("warm"), o.warm); gl.uniform1f(u("mode"), o.lamp); gl.uniform1fv(u("bay"), B8);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.uniform1i(u("tex"), 0); }); },
    opts: [["cell", "Dot cell (px)", 1, 4, 1, 1], ["lamp", "Moving lamp", 0, 1, 1, 1], ["warm", "Warm light", 0, 1, 0.05, 0.6]],
    what: "A photographic picture (the Caged deck's Cycles still) drawn with nothing but 1-pixel dots that are either on or off, like a newspaper halftone at the screen's finest grain. A soft lamp pool drifts over it, its strength following the music. From the chair: a photograph in moving light. Walk up: no grey at all, only dots.",
    try: ["Dot cell 1 is the finest the TV can show. At 3 and 4 the dots open up into a visible screen.", "Turn the moving lamp off to see the plain 1-bit picture.", "Use the loupe (Z) on an edge: every dot is a single, whole pixel."],
    spec: [["Dither", "8 × 8 ordered (Bayer) threshold per dot cell"], ["Dot", "One device pixel at the corner of each cell"], ["Grey levels", "65 per cell, from dot density alone"]] },

  // 5 ---------------------------------------------------------------------------------------------------------
  { name: "Dots of dots", gl: true,
    init(c) { this.c = c; this.g = glProgram(c, `
      uniform vec2 res; uniform float C, p, mode, level; uniform int code[4], sec[2], font[84]; uniform float e[19]; uniform float bay[64]; out vec4 o;
      bool glyph(int ch, int r, int c) { return ((font[ch * 7 + r] >> (3 - c)) & 1) == 1; }
      void main() {
        vec2 px = floor(gl_FragCoord.xy); px.y = res.y - 1.0 - px.y;
        float cols = 19.0; vec2 org = floor(vec2((res.x - cols * C) * 0.5, res.y * 0.16));
        vec2 rel = px - org, bc = floor(rel / C), ins = rel - bc * C, mc = floor(ins / p);
        bool dot = mod(ins.x, p) == 0.0 && mod(ins.y, p) == 0.0;
        float n = floor(C / p);
        vec3 ground = vec3(0.043, 0.047, 0.059), teal = vec3(0.5, 0.96, 0.9), ink = vec3(0.93, 0.91, 0.87), amber = vec3(1.0, 0.62, 0.28);
        vec3 col = ground;
        if (rel.x >= 0.0 && bc.x < cols && dot && mc.x < n - 1.0 && mc.y < n - 1.0) {
          int bx = int(bc.x), by = int(bc.y), ch = bx / 5, cc = bx - ch * 5;
          if (by >= 0 && by < 7 && cc < 4) {
            if (!glyph(code[ch], by, cc)) { if (mc == vec2(floor(n / 2.0))) col = ink * 0.12; }
            else if (mode < 0.5) { int bi = int(mod(px.y, 8.0)) * 8 + int(mod(px.x, 8.0)); col = (0.25 + 0.75 * e[bx]) > (bay[bi] + 0.5) / 64.0 ? teal : teal * 0.08; }
            else { int k = int(mc.x - floor((n - 1.0 - 9.0) / 2.0)), fy = int(mc.y - floor((n - 1.0 - 7.0) / 2.0));
              bool on = fy >= 0 && fy < 7 && k >= 0 && k < 9 && k != 4 && glyph(sec[k < 4 ? 0 : 1], fy, k < 4 ? k : k - 5);
              col = on ? teal : teal * 0.3; }
          } else if (by == 8 && mc.y < 2.0) col = bc.x < level * cols ? amber : ink * 0.1;
        }
        o = vec4(col, 1.0);
      }`); this.font = []; ["0","1","2","3","4","5","6","7","8","9",":"," "].forEach(ch => [...FONT[ch]].forEach(h => this.font.push(parseInt(h, 16)))); },
    frame(dt, s, o) {
      const txt = mmss(s.time).padStart(4, " ").slice(-4), idx = ch => ch === ":" ? 10 : ch === " " ? 11 : +ch, sc = String(Math.floor(s.time % 60)).padStart(2, "0");
      const W = this.c.width, H = this.c.height, C = Math.max(12, Math.floor(Math.min(W * 0.78 / 19, H * 0.55 / 9)));
      const e = Array.from({ length: 19 }, (_, i) => band(s.slow, i / 18));
      this.g.draw((gl, u) => { gl.uniform2f(u("res"), W, H); gl.uniform1f(u("C"), C); gl.uniform1f(u("p"), o.micro); gl.uniform1f(u("mode"), o.inner); gl.uniform1f(u("level"), s.slowLevel);
        gl.uniform1iv(u("code"), [...txt].map(idx)); gl.uniform1iv(u("sec"), [+sc[0], +sc[1]]); gl.uniform1iv(u("font"), this.font); gl.uniform1fv(u("e"), e); gl.uniform1fv(u("bay"), B8); }); },
    opts: [["micro", "Micro pitch (px)", 2, 4, 1, 2], ["inner", "Inside each dot: 0 texture, 1 seconds", 0, 1, 1, 1]],
    what: "Two scales from one grid. From the chair you read the time in big dot figures. Walk up and each big dot is itself a cell of single-pixel micro-dots. With the setting at 1, every lit big dot carries the seconds again in tiny figures; at 0 its micro-dots are a slowly shifting texture from that column's part of the spectrum. Unlit big dots keep one ghost pixel.",
    try: ["Set inside to 1, walk up to the TV and read the tiny seconds inside the big ones.", "Micro pitch 2 against 4: dense glow against a visible mesh.", "The amber line underneath is the level, drawn the same way."],
    spec: [["Scales", "Chair: 4 × 7 figures; walk-up: 1-pixel micro-dots (PLAN.md §3a)"], ["Type", "The Rewind 5 × 7 dot figures"], ["Ghosts", "Unlit dots keep a single 12 % pixel"], ["Drawn by", "One pixel shader: each pixel works out its big dot, micro dot and figure"]] },

  // 6 ---------------------------------------------------------------------------------------------------------
  { name: "Whole-song spiral",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.build(); },
    resize() { this.build(); },
    build() {
      const W = this.c.width, H = this.c.height, cx = Math.round(W / 2), cy = Math.round(H / 2), R0 = Math.round(H * 0.46), R1 = Math.round(H * 0.12);
      const pitch = this.pitch || 3, turns = (R0 - R1) / pitch, pts = [];
      let th = 0; const total = turns * 2 * Math.PI;
      while (th < total) { const r = R0 - (R0 - R1) * th / total, x = cx + Math.round(Math.sin(th) * r), y = cy - Math.round(Math.cos(th) * r);
        const l = pts[pts.length - 1]; if (!l || l[0] !== x || l[1] !== y) pts.push([x, y, th / total]); th += pitch / r; }
      this.pts = pts; this.drawn = 0; this.cx = cx; this.cy = cy; this.R0 = R0; this.R1 = R1;
      this.base = Object.assign(document.createElement("canvas"), { width: W, height: H }); const b = this.base.getContext("2d");
      b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.dur = 0;
    },
    frame(dt, s, o) {
      if (o.pitch !== this.pitch || s.duration !== this.dur || s.time < this.lastT - 1) { this.pitch = o.pitch; this.build(); this.dur = s.duration; }
      this.lastT = s.time;
      const b = this.base.getContext("2d"), P = this.pts, f = s.time / s.duration;
      if (!this.drawn) { for (const [x, y, u] of P) { const v = s.loud(u * s.duration); b.fillStyle = v > bayer(x, y) ? rgb(INK, 0.22) : rgb(INK, 0.05); b.fillRect(x, y, 1, 1); } this.drawn = 1; this.played = 0; }
      while (this.played < P.length && P[this.played][2] <= f) { const [x, y, u] = P[this.played]; const v = s.loud(u * s.duration);
        b.fillStyle = GROUND; b.fillRect(x, y, 1, 1); if (v > bayer(x, y)) { b.fillStyle = rgb(u < 0.5 ? AMBER : INK); b.fillRect(x, y, 1, 1); } this.played++; }
      const x = this.x; x.drawImage(this.base, 0, 0);
      const now = P[Math.max(0, this.played - 1)]; if (now) { x.fillStyle = rgb(RED); x.fillRect(now[0] - 1, now[1] - 1, 3, 3); }
      drawFig(x, mmss(s.time), this.cx - 19 * 2, this.cy - 7, 2, INK);
    },
    opts: [["pitch", "Groove pitch (px)", 2, 8, 1, 3]],
    what: "The whole song laid out as a record's groove: a spiral of single-pixel dots from the outside in, each dot one moment, lit by how loud the song is there (as dot density). The part already played lights up as it passes; red marks now. With a dropped song, the spiral is the real song's loudness, read in full the moment it loads.",
    try: ["Drop a song: its quiet intro, choruses and breaks appear as bands before it plays.", "Groove pitch 2 is the densest a 4K screen allows; at 6–8 the grooves separate.", "0 restarts: watch the played part wind inward."],
    spec: [["Dots", "One per groove-pitch of arc, each on a whole pixel"], ["Song map", "Loudness every 50 ms (whole file, decoded once)"], ["Motion", "None: the map is still, only the played part and the red dot change"]] },
];

function drawFig(x, txt, x0, y0, p, col) {
  [...txt].forEach((ch, i) => { for (let r = 0; r < 7; r++) for (let c = 0; c < 4; c++) { x.fillStyle = glyph(ch, r, c) ? rgb(col, 0.85) : rgb(col, 0.08); x.fillRect(x0 + (i * 5 + c) * p, y0 + r * p, p - 1 || 1, p - 1 || 1); } });
}
