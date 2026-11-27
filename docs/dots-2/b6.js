// Board 6, perception: what the eye does with pixels.
function d2xy(n, d) { let x = 0, y = 0, t = d; for (let s = 1; s < n; s *= 2) { const rx = 1 & (t >> 1), ry = 1 & (t ^ rx); if (ry === 0) { if (rx === 1) { x = s - 1 - x; y = s - 1 - y; } [x, y] = [y, x]; } x += s * rx; y += s * ry; t >>= 2; } return [x, y]; }
const DEMOS = [
  { name: "One pixel", rule: "on or off, one ink",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.tr = []; },
    resize() { this.tr = []; },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height; x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      if (s.time < (this.lastT || 0) - 1 || this.key !== s.name) this.tr = []; this.lastT = s.time; this.key = s.name;
      const px = Math.min(W - 1, Math.floor(s.time / s.duration * W)), py = Math.round(H * 0.9 - s.slowLevel * H * 0.8);
      if (s.playing) for (let i = this.tr.length; i <= px; i++) this.tr[i] = py;
      x.fillStyle = rgb(INK); this.lit = o.size * o.size;
      if (o.trail) for (let i = 0; i < px; i++) if (this.tr[i] !== undefined) { x.fillRect(i, this.tr[i], 1, 1); this.lit++; }
      x.fillRect(px - (o.size >> 1), py - (o.size >> 1), o.size, o.size); this.n = W * H; },
    status() { return (this.lit || 1).toLocaleString() + " of " + (this.n || 0).toLocaleString() + " pixels lit"; },
    opts: [["size", "Pixel size (px)", 1, 5, 1, 1], ["trail", "Leave a trail", 0, 1, 1, 0]],
    what: "The whole screen is off except one pixel. It moves from left to right across the length of the song and rises and falls with the loudness. That is the entire display: 1 pixel lit out of 8.3 million. On a mini-LED TV this is also the hardest possible test, because the backlight behind a single lit pixel is a zone hundreds of pixels wide. With the trail on, the pixel leaves its path behind and draws the song's loudness as a single hairline.",
    try: ["On the TV with true black on, in a dark room: can you find it from the chair? How big is the glow around it?", "Press M: the measurement should say all but one pixel are fully off.", "Turn the trail on and let a song play through: the line is the song, one pixel per 55 ms on a 4K screen."],
    spec: [["Across", "Song position; the full width is the full song"], ["Up", "The 0.6 s level"], ["Lit", "Exactly size × size pixels, plus the trail if on"]] },

  S({ name: "Phase secret", rule: "on or off, one ink",
    opts: [["pitch", "Dot pitch (px)", 2, 8, 2, 2], ["reveal", "Reveal (outside off)", 0, 1, 1, 0]],
    what: "A message that can only be read at the screen. The whole picture is an even field of dots, one lit pixel in every 2 × 2. Inside the shapes of the time figures the same field is shifted by one pixel. The share of lit pixels is identical everywhere, so from the chair it is a flat, even grey with nothing in it. Walk up and the figures appear as fine seams where the two grids meet.",
    try: ["On the TV: confirm that from the chair you cannot tell the time, then walk forward until you can.", "Switch on Reveal to see where the figures are; switch it off and they vanish into the field again.", "At pitch 4 or 6 the shift is larger and the seam is easier to find."],
    spec: [["Field", "One pixel lit per pitch × pitch cell, everywhere"], ["Inside the figures", "The same grid, shifted by half the pitch in both directions"], ["Why it hides", "Average brightness is the same inside and out; only the phase differs"]] },
  { show: FIG + `uniform float pitch, reveal;
    void main() { ivec2 p = PX; int C = figC(), P = int(pitch); bool A = fig(p, figO(C), C); ivec2 q = A ? p + P / 2 : p;
      bool on = q.x % P == 0 && q.y % P == 0; if (reveal > 0.5 && !A) on = false;
      o = vec4(on ? INK : gnd, 1.0); }` }, s => ({ figs: figCodes(mmss(s.time)) })),

  S({ name: "Quadtree", rule: "on or off, one ink",
    opts: [["depth", "How readily it splits", 3, 12, 0.5, 7], ["fine", "Smallest square: 2 to the power", 0, 4, 1, 2], ["fillm", "Draw: 0 outlines, 1 filled", 0, 1, 1, 0]],
    what: "The screen divides itself where the music is. It starts as squares 256 pixels wide. A square splits into four when the part of the spectrum under it is loud enough, and those split again, down to squares a few pixels across. Quiet regions stay as large empty panes; loud regions become fine mesh. From the chair the mesh reads as tone; at the screen every line is a one-pixel edge of a real square.",
    try: ["Watch a chorus: the mesh spreads outward from the bands that carry it.", "Smallest square at 0 lets it split down to single pixels, which is solid white where loud.", "Filled draws the squares as a checkerboard instead of outlines."],
    spec: [["Split test", "Band level under the square, strongest at mid-height, against a threshold that rises with depth"], ["Squares", "256, 128, 64 … down to the smallest allowed"], ["Stable", "Each square has a fixed small bias, so borders do not chatter"]] },
  { show: `uniform float depth, fine, fillm;
    void main() { ivec2 p = PX; int d = 0, s = 256, smin = 1 << int(fine); ivec2 b = p / s;
      for (d = 0; d < 9; d++) { s = 256 >> d; b = p / s; if (s <= smin) break;
        vec2 c = (vec2(b) + 0.5) * float(s) / res; float v = sband(clamp(c.x, 0.0, 1.0)) * (1.0 - abs(c.y - 0.5) * 1.3);
        if (v < (float(d) + 1.0) / (depth + 1.0) + (hash(b + ivec2(d * 131, d * 17)) - 0.5) * 0.18) break; }
      s = max(1, 256 >> d); b = p / s; ivec2 w = p - b * s;
      bool on = fillm > 0.5 ? ((b.x + b.y) & 1) == 0 : (w.x == 0 || w.y == 0);
      o = vec4(on ? INK : gnd, 1.0); }` }),

  S({ name: "Folded song", rule: "on or off, three inks",
    opts: [],
    status() { return "square of " + (this.side || 0) + " px: " + ((this.side || 0) ** 2).toLocaleString() + " pixels, one path"; },
    what: "The whole song as one line, folded until it fills a square. The line is a Hilbert curve: it visits every pixel of the square exactly once and never jumps, so moments that are close in time are always close in space. A verse becomes a patch, a chorus becomes a neighbouring patch, and the song becomes a map with regions instead of a strip. Each pixel is lit by how loud its moment is. What has been played is white and dense; what is to come is a faint teal lattice; red is now.",
    try: ["Find the song's sections as territories: the quiet intro is a dark corner.", "Watch the red mark: it never leaves the neighbourhood it is in until that neighbourhood is finished.", "Load a song and compare its map with another's."],
    spec: [["Curve", "Hilbert curve on the largest power-of-two square that fits (2048 on the TV: 4.2 million pixels)"], ["Tone", "Whole-song loudness as dot density"], ["Compare", "Whole-song spiral on the Round 1 board is the same data as a groove"]] },
  { show: `uniform vec2 nowp; uniform float side;
    void main() { ivec2 p = PX; int n = int(side); ivec2 q = p - (ivec2(res) - n) / 2; vec3 col = gnd;
      if (q.x >= 0 && q.y >= 0 && q.x < n && q.y < n) { int x = q.x, y = q.y, d = 0;
        for (int s = n / 2; s > 0; s /= 2) { int rx = (x & s) > 0 ? 1 : 0, ry = (y & s) > 0 ? 1 : 0; d += s * s * ((3 * rx) ^ ry);
          if (ry == 0) { if (rx == 1) { x = n - 1 - x; y = n - 1 - y; } int t = x; x = y; y = t; } }
        float u = (float(d) + 0.5) / float(n * n), v = loud(u);
        if (u < time / dur) { if (v > bayer(p)) col = INK; } else if (p.x % 2 == 0 && p.y % 2 == 0 && v > bayer(p / 2)) col = TEAL;
        if (abs(float(q.x) - nowp.x) < 2.0 && abs(float(q.y) - nowp.y) < 2.0) col = RED; }
      o = vec4(col, 1.0); }` },
    (s, o, self) => { let n = 1; while (n * 2 <= Math.min(self.c.width, self.c.height) * 0.98) n *= 2; self.side = n; return { side: n, nowp: d2xy(n, Math.min(n * n - 1, Math.floor(s.time / s.duration * n * n))) }; }),

  { name: "The same 65,536", rule: "on or off, one ink", gl: true,
    init(c) { this.c = c; const gl = this.gl = getGL(c);
      const sh = (t, src) => { const o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
      const p = this.p = gl.createProgram();
      gl.attachShader(p, sh(gl.VERTEX_SHADER, "#version 300 es\nin vec2 a; uniform vec2 res; void main(){ vec2 c = (a + 0.5) / res * 2.0 - 1.0; gl_Position = vec4(c.x, -c.y, 0, 1); gl_PointSize = 1.0; }"));
      gl.attachShader(p, sh(gl.FRAGMENT_SHADER, "#version 300 es\nprecision highp float; uniform vec3 ink; out vec4 o; void main(){ o = vec4(ink, 1); }")); gl.linkProgram(p);
      this.buf = gl.createBuffer(); this.resize(); },
    resize() { const W = this.c.width, H = this.c.height, N = 65536; if (this.W === W && this.H === H) return; this.W = W; this.H = H;
      const A = this.A = new Float32Array(N * 2), B = this.B = new Float32Array(N * 2), h = this.h = new Float32Array(N), bx = (W - 256) >> 1, by = (H - 256) >> 1;
      let pitch = Math.max(1, Math.floor(Math.sqrt(W * H / N))); while (pitch > 1 && Math.floor(W / pitch) * Math.floor(H / pitch) < N) pitch--;
      const cols = Math.floor(W / pitch), fx = (W - (cols - 1) * pitch) >> 1, fy = (H - (Math.ceil(N / cols) - 1) * pitch) >> 1;
      const perm = new Uint32Array(N); for (let i = 0; i < N; i++) perm[i] = i; let r = 12345; for (let i = N - 1; i > 0; i--) { r = (Math.imul(r, 1664525) + 1013904223) >>> 0; const j = r % (i + 1); [perm[i], perm[j]] = [perm[j], perm[i]]; }
      for (let i = 0; i < N; i++) { const j = perm[i], cx = j & 255, cy = j >> 8; A[2 * i] = bx + cx; A[2 * i + 1] = by + cy; h[i] = Math.max(Math.abs(cx - 127.5), Math.abs(cy - 127.5)) / 128;
        B[2 * i] = fx + (i % cols) * pitch; B[2 * i + 1] = fy + Math.floor(i / cols) * pitch; }
      this.pos = Float32Array.from(B); this.pitch = pitch; },
    frame(dt, s, o) { const gl = this.gl, W = this.W, H = this.H, N = 65536, pos = this.pos, A = this.A, B = this.B, h = this.h, lv = Math.min(1, s.slowLevel * o.gain), sp = o.speed; this.lv = lv;
      if (dt > 0) for (let i = 0; i < N; i++) { const t = h[i] < lv ? A : B, dx = t[2 * i] - pos[2 * i], dy = t[2 * i + 1] - pos[2 * i + 1]; pos[2 * i] += dx > sp ? sp : dx < -sp ? -sp : dx; pos[2 * i + 1] += dy > sp ? sp : dy < -sp ? -sp : dy; }
      gl.viewport(0, 0, W, H); gl.clearColor(GR[0] / 255, GR[1] / 255, GR[2] / 255, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.useProgram(this.p);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.buf); gl.bufferData(gl.ARRAY_BUFFER, pos, gl.DYNAMIC_DRAW); const a = gl.getAttribLocation(this.p, "a"); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
      gl.uniform2f(gl.getUniformLocation(this.p, "res"), W, H); gl.uniform3f(gl.getUniformLocation(this.p, "ink"), INK[0] / 255, INK[1] / 255, INK[2] / 255); gl.drawArrays(gl.POINTS, 0, N); },
    status() { return "65,536 pixels in play · block is " + Math.round((this.lv || 0) * 100) + " % formed · field pitch " + this.pitch + " px"; },
    opts: [["gain", "How easily the block forms", 0.5, 3, 0.1, 1.4], ["speed", "Pixels moved per frame", 1, 12, 1, 3]],
    what: "Nothing is ever created or destroyed. There are 65,536 lit pixels, the number in a 256 × 256 square, and there are always the same ones. In silence they are spread evenly over the whole screen as a faint field. As the music gets louder, pixels leave the field and travel to the centre, where they assemble into a solid square from the middle outward; at full level the field is empty and the square is complete. When the music drops they go home. Each pixel moves a whole number of pixels per frame.",
    try: ["Press M in a quiet passage and in a loud one: the lit count stays close to 65,536 (pixels that cross on the way briefly share a place).", "From the chair the same light is either a mist or a block: brightness is conserved, only its place changes.", "Up close, follow one pixel on its diagonal walk to the square."],
    spec: [["Count", "65,536 = 256 × 256"], ["Rule", "Each pixel belongs to one place in the square and one in the field; the level decides which it heads for"], ["Order", "Places near the square's centre are filled first"]] },

  S({ name: "Developing", rule: "on or off, one ink",
    opts: [["speedk", "Speed", 0.2, 30, 0.2, 1]],
    what: "A photograph that develops over the length of a song, the way a print comes up in a darkroom tray. The finished picture is the Caged deck in on-off dots. At the start the screen is black. Each moment, a few of the dots that belong to the picture appear, at random places, more of them when the music is loud, and once a dot is on it stays. A quiet song develops slowly; a loud one is done before the end. Listening is what exposes it.",
    try: ["Set the speed to 10 or more for a quick look, then to 1 and let a whole song do it.", "Press 0 to start again from black.", "Up close in the first seconds: single pixels arriving one at a time."],
    spec: [["Final picture", "The Cycles still, 8 × 8 ordered dither, one bit per pixel"], ["Chance per pixel per step", "0.06 % × speed × (0.05 + level), 60 steps a second"], ["At speed 1", "About 99 % developed after 3½ minutes at medium level"]] },
  { img: "deck.jpg", show: `void main() { o = vec4(texelFetch(prev, G, 0).r > 0.5 ? INK : gnd, 1.0); }`,
    sim: `uniform float speedk;
    void main() { float lit = init > 0.5 ? 0.0 : texelFetch(prev, G, 0).r; ivec2 p = ivec2(G.x, int(res.y) - 1 - G.y);
      if (lit < 0.5 && lum(pic(p)) > bayer(p) && hash(G + ivec2(int(tick) * 11, int(tick) * 3)) < speedk * 0.0006 * (0.05 + level)) lit = 1.0;
      o = vec4(lit); }` }, null, stepper(60)),
];
