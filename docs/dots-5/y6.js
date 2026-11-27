// Round 5, board 6: new objects, same principle. Each is a real thing built of discrete parts, and one part is one pixel's job.
const FLIP = [232, 214, 52];   // the yellow of flip-disc signs
const DEMOS = [
  S({ name: "Flip-disc board", rule: "on or off, one ink",
    opts: [["D", "Disc size (px)", 6, 32, 1, 14], ["speed", "Flip speed", 0.05, 0.5, 0.01, 0.14], ["eager", "Eagerness", 0.05, 1, 0.05, 0.3]],
    what: "One pixel is one disc of a flip-disc sign, the electromagnetic displays of bus fronts and station boards: each disc is black on one side and yellow on the other and can only show one of the two. The board shows the spectrum as bars, bass on the left. When a disc must change, it flips, and for a moment you see it edge-on as a thin sliver, so the music moves across the board as ripples of turning discs. The discs are slow and a little reluctant, as real ones are, so the board is always slightly behind, and the turning is what you watch.",
    try: ["Watch a drum hit: a column of discs flips up and then flips back down.", "Flip speed 0.05 is lazy and mechanical; 0.5 is nearly instant.", "Disc size 32 is a station board seen from close; 6 a fine mosaic."],
    spec: [["Disc", "A circle in a square cell; black side fully off, coloured side flip-disc yellow"], ["Flip", "The disc narrows to an edge (cos of the flip angle) and opens showing the other side"], ["Target", "Bar height = that column's 0.6 s band level"], ["Eagerness", "Chance per step that a disc that should flip starts to"]] },
  { cell: "D", sim: `uniform float speed, eager;
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; }
      float want = (float(G.y) + 0.5) / sres.y < sband((float(G.x) + 0.5) / sres.x) * 1.15 ? 1.0 : 0.0, sd = c.r, fl = c.g;
      if (fl > 0.0) { fl = max(0.0, fl - speed); if (fl == 0.0) sd = c.b; o = vec4(sd, fl, c.b, 1.0); return; }
      if (want != sd && hash(ivec2(int(hash(G) * 65536.0), int(tick))) < eager) { o = vec4(sd, 1.0, want, 1.0); return; }
      o = vec4(sd, 0.0, sd, 1.0); }`,
    show: `uniform float D;
    void main() { int Di = int(D); ivec2 cell = G / Di, q = G - cell * Di; vec4 c = texelFetch(prev, cell, 0); vec2 v = (vec2(q) + 0.5) / D * 2.0 - 1.0; float rr = (D - 1.5) / D;
      float w = c.g > 0.0 ? abs(cos(c.g * 3.14159265)) : 1.0, shown = c.g > 0.5 ? c.r : c.g > 0.0 ? c.b : c.r; vec3 col = gnd;
      if (v.x * v.x / max(w * w, 0.004) + v.y * v.y < rr * rr) col = w < 0.25 ? INK * 0.45 : shown > 0.5 ? vec3(232.0, 214.0, 52.0) / 255.0 : gnd;
      o = vec4(col, 1.0); }` }, null, stepper(60)),

  { name: "Hourglass", rule: "on or off, three levels of one ink",
    opts: [["grain", "Grain size (px)", 2, 8, 1, 3]],
    status() { return this.N ? this.N.toLocaleString() + " grains, " + (this.per || 0).toFixed(2) + " s of song each" : ""; },
    what: "One pixel is one grain of sand, and one grain is a slice of the song. The track is poured into an hourglass: every grain stands for the same short stretch of music, and a grain falls through the neck when its stretch has played. Each grain keeps the loudness of its own stretch as its brightness, so the falling stream flickers with the music and the heap in the lower bulb builds up in layers: quiet intro at the bottom, the loud chorus as a bright stratum, the fade-out on top. When the top bulb is empty, the song is over.",
    try: ["Look at the heap after a song with a big dynamic range: you can read its structure in the strata.", "Grain size 2 makes fine sand; 8 makes beads you can count.", "In live mode the grains still in the top bulb are dim and unknown until they fall."],
    spec: [["Grain", "One cell; song stretch = song length / number of grains that fit"], ["Brightness", "Three levels by the loudness of its stretch; unknown stretches at the lowest"], ["Order", "Drains from the centre of the top surface, piles as a cone at 45° below"], ["Real", "An egg timer, with the song as the sand"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.geo = null; },
    resize() { this.geo = null; },
    build(o) { const W = this.c.width, H = this.c.height, g = o.grain, cx = W >> 1, cy = H >> 1, hb = Math.floor(H * 0.44 / g), wb = Math.floor(H * 0.26 / g), top = [], bot = [];
      for (let j = 1; j <= hb; j++) { const t = j / hb, w = Math.round(wb * (0.05 + 0.95 * Math.sin(Math.min(1, t * 1.25) * Math.PI / 2)) * (t > 0.85 ? Math.sqrt(Math.max(0, 1 - ((t - 0.85) / 0.15) ** 2)) : 1));
        for (let i = -w; i <= w; i++) { top.push([i, j]); bot.push([i, j]); } }
      bot.sort((a, b) => (hb - a[1]) * 0 + (a[1] + Math.abs(a[0]) * 0.55) - (b[1] + Math.abs(b[0]) * 0.55));
      const N = Math.floor(Math.min(top.length, bot.length) * 0.85);
      const fill = top.slice().sort((a, b) => (a[1] + Math.abs(a[0]) * 0.1) - (b[1] + Math.abs(b[0]) * 0.1)).slice(0, N);
      fill.sort((a, b) => (b[1] - Math.abs(b[0]) * 0.55) - (a[1] - Math.abs(a[0]) * 0.55));
      this.geo = { g, cx, cy, hb, wb, top: fill, bot, N }; this.N = N; this.g = g; this.black = BLACK; },
    frame(dt, s, o) { if (!this.geo || this.g !== o.grain || this.black !== BLACK) { this.build(o); this.drawn = -1; } const G = this.geo, x = this.x, W = this.c.width, H = this.c.height, g = G.g, N = G.N;
      this.per = s.duration / N; const played = Math.min(N, Math.floor(s.time / s.duration * N)), key = s.name + s.duration + s.source;
      const lv = j => { if (j >= played && s.source === "live") return 0.3; const v = s.loud((j + 0.5) * this.per); return v > 0.66 ? 1 : v > 0.33 ? 0.62 : 0.3; };
      const at = (cell, up) => [G.cx + cell[0] * g - (g >> 1), up ? G.cy - cell[1] * g : G.cy + (G.hb - cell[1]) * g], sz = g - (g > 2 ? 1 : 0);
      if (!this.base) this.base = document.createElement("canvas"); const b = this.base.getContext("2d");
      if (this.drawn < 0 || this.key !== key || played < this.drawn) { this.key = key; this.base.width = W; this.base.height = H; b.fillStyle = GROUND; b.fillRect(0, 0, W, H);
        for (let j = played; j < N; j++) { const [px, py] = at(G.top[j], true); b.fillStyle = rgb(INK, lv(j)); b.fillRect(px, py, sz, sz); }
        for (let j = 0; j < played; j++) { const [px, py] = at(G.bot[j], false); b.fillStyle = rgb(INK, lv(j)); b.fillRect(px, py, sz, sz); }
        b.fillStyle = rgb(INK, 0.22); for (let j = 1; j <= G.hb; j += 2) { const t = j / G.hb, w = (G.wb * (0.05 + 0.95 * Math.sin(Math.min(1, t * 1.25) * Math.PI / 2)) * (t > 0.85 ? Math.sqrt(Math.max(0, 1 - ((t - 0.85) / 0.15) ** 2)) : 1) + 1.5) * g;
          for (const sy of [-1, 1]) { b.fillRect(Math.round(G.cx - w), G.cy + sy * j * g, 1, 1); b.fillRect(Math.round(G.cx + w), G.cy + sy * j * g, 1, 1); } }
        this.drawn = played; }
      for (; this.drawn < played; this.drawn++) { const j = this.drawn, [tx, ty] = at(G.top[j], true), [bx, by] = at(G.bot[j], false); b.fillStyle = GROUND; b.fillRect(tx, ty, sz, sz); b.fillStyle = rgb(INK, lv(j)); b.fillRect(bx, by, sz, sz); }
      x.drawImage(this.base, 0, 0);
      if (played < N && s.playing) { x.fillStyle = rgb(INK, lv(played)); const yb = G.cy + (G.hb - G.bot[Math.min(played, N - 1)][1]) * g; for (let y = G.cy; y < yb; y += 2 * g) if (hsh(y, Math.floor(s.time * 30)) < 0.7) x.fillRect(G.cx - (g >> 1), y, sz, sz); } } },

  { name: "Piano roll", rule: "on or off, one ink, plus amber",
    opts: [["speed", "Paper speed (px a frame)", 1, 6, 1, 2], ["thr", "Punch threshold", 0.04, 0.4, 0.01, 0.1]],
    what: "One pixel is part of a hole in a player-piano roll, and the light is behind the paper. The roll moves up the screen; at the bottom is the tracker bar, where the music punches the paper: 64 positions across, bass on the left, and a slot is punched for as long as a note holds there. Long notes become long slots, a trill a row of short ones, a chord a horizontal cluster. On the left margin, as on real rolls, a separate row of perforations marks the beat. What scrolls up is a readable score of the song you just heard, made only of holes.",
    try: ["A piano or guitar part reads best: you can follow a melody as a climbing chain of slots.", "Paper speed 1 packs a minute onto the screen; 6 spreads a few bars.", "Threshold 0.04 punches everything; 0.25 only strong attacks."],
    spec: [["Positions", "64 log bands, 40 Hz to 16 kHz, each a 50 % wide slot in its column"], ["Note", "Starts on a jump above its level 0.1 s ago by the threshold, holds while above 85 % of that level"], ["Beat row", "Amber perforations on bass hits"], ["Real", "Player-piano and orchestrion rolls: the score as holes in paper, read by light or air"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.resize(); },
    resize() { this.x.fillStyle = GROUND; this.x.fillRect(0, 0, this.c.width, this.c.height); },
    frame(dt, s, o) { if (!dt) return; const x = this.x, W = this.c.width, H = this.c.height, n = o.speed, h = holds(s, this, 64, o.thr), m = Math.round(W * 0.08), cw = Math.floor((W - 2 * m) / 64), hw = Math.max(1, cw >> 1);
      x.drawImage(this.c, 0, -n); x.fillStyle = GROUND; x.fillRect(0, H - n, W, n); x.fillStyle = rgb(INK);
      for (let k = 0; k < 64; k++) if (h[k]) x.fillRect(m + k * cw, H - n, hw, n);
      const j = bass(s) - (this.bp || 0); this.bp = bass(s) * 0.15 + (this.bp || 0) * 0.85; this.cool = (this.cool || 0) - dt;
      if (j > 0.12 && this.cool <= 0) { this.cool = 0.15; this.beat = 4; } if (this.beat > 0) { this.beat -= n; x.fillStyle = rgb(AMBER); x.fillRect(Math.round(m * 0.4), H - n, hw, n); } } },

  S({ name: "Pinscreen", rule: "any level, never blended",
    opts: [["pitch", "Pin pitch (px)", 3, 12, 1, 5], ["fall", "Pins sinking back", 0.001, 0.05, 0.001, 0.006]],
    what: "One pixel is the head of a pin in a pin-art toy: thousands of steel pins in a frame, pushed forward by whatever is pressed against the back. Here the spectrum presses from behind as eight moving hills; a pin rises at once when pushed and then sinks back slowly, so the screen keeps an impression of the last few seconds of sound, the way the toy keeps the impression of a hand. Light rakes in from the left: a pin head is brighter the further forward it stands, and goes dark when a taller neighbour shades it.",
    try: ["A loud passage leaves a relief that slowly settles after it has gone.", "Pins sinking back 0.001 keeps impressions for a long time; 0.05 follows the music closely.", "Pitch 3 is fine steel pins; 10 is a coarse bed of nails."],
    spec: [["Pin", "One head per cell, 1 px (2 × 2 px from pitch 6)"], ["Push", "Height = max(itself, the hills); else sinks by the slider each step"], ["Hills", "Eight Gaussian hills, height = that band group's level, drifting slowly"], ["Light", "Level 0.1 + 0.9 × height; dark when the pin to the left is taller by 0.08"]] },
  { cell: "pitch", sim: `uniform float fall;
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; } vec2 uv = (vec2(G) + 0.5) / sres; float a = sres.x / sres.y, h = 0.0;
      for (int i = 0; i < 8; i++) { float fi = float(i); vec2 cc = vec2((fi + 0.5) / 8.0 + 0.06 * sin(time * 0.07 + fi * 2.1), 0.5 + 0.3 * sin(time * 0.05 + fi * 1.3)), dd = (uv - cc) * vec2(a, 1.0); h += band((fi + 0.5) / 8.0) * exp(-dot(dd, dd) * 18.0); }
      h = clamp(h, 0.0, 1.0); o = vec4(h > c.r ? h : max(0.0, c.r - fall), 0.0, 0.0, 1.0); }`,
    show: `uniform float pitch;
    void main() { int P = int(pitch); ivec2 cell = G / P, q = G - cell * P; int s = P >= 6 ? 2 : 1, m = (P - s) / 2; vec3 col = gnd;
      if (q.x >= m && q.x < m + s && q.y >= m && q.y < m + s) { float p = texelFetch(prev, cell, 0).r, pl = texelFetch(prev, max(cell - ivec2(1, 0), ivec2(0)), 0).r; col = pl > p + 0.08 ? INK * 0.04 : INK * (0.1 + 0.9 * p); }
      o = vec4(col, 1.0); }` }, null, stepper(60)),
];
