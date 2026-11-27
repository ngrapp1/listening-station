// Board 4, systems and growth: pixels follow rules over time; the music sets the rule, the seed or the temperature.
const SHOW1 = `uniform float cell; void main() { int c = int(cell); bool a = texelFetch(prev, G / c, 0).r > 0.5; bool gap = c > 2 && (G.x % c == c - 1 || G.y % c == c - 1); o = vec4(a && !gap ? INK : gnd, 1.0); }`;
const CELL = ["cell", "Cell size (px)", 1, 6, 1, 1];
const DEMOS = [
  S({ name: "Life, fed by the spectrum", keep: true, rule: "on or off, one ink",
    opts: [["rate", "Generations a second", 1, 60, 1, 12], ["seed", "Feeding", 0, 1, 0.01, 0.25], CELL],
    what: "Conway's Game of Life with every cell a pixel. A feeding line drifts slowly up and down the screen: wherever a frequency is sounding, new cells are born under it, low notes on the left and high on the right. Everything after that is the rule alone: gliders leave, blocks and blinkers settle, colonies die. Loud music keeps the world busy; in silence it runs down to still lifes.",
    try: ["Pause the music (Space freezes the world too), then play: watch what one chord does over ten seconds.", "Feeding at 0: the world lives on what it has and slowly empties.", "Generations at 2 a second lets you follow single gliders; cell size 3 or 4 makes each cell visible from the chair."],
    spec: [["Rule", "B3/S23, the edges wrap around"], ["Feeding", "Cells born on one row, which sweeps the screen about once a minute, with a chance equal to that band's level"], ["World", "One cell per device pixel at cell size 1: 8.3 million cells on the TV"]] },
  { cell: "cell", show: SHOW1, sim: `uniform float seed;
    void main() { ivec2 S = ivec2(sres); int n = 0;
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (i != 0 || j != 0) n += old(ivec2(i, j)).r > 0.5 ? 1 : 0;
      bool a = old(ivec2(0)).r > 0.5, b = a ? (n == 2 || n == 3) : n == 3;
      if (G.y == S.y / 2 + int(float(S.y) * 0.42 * sin(time * 0.12)) && hash(ivec2(G.x, int(tick))) < band(float(G.x) / sres.x) * seed) b = true;
      if (init > 0.5) b = false;
      o = vec4(b ? 1.0 : 0.0); }` }, null, stepper(o => o.rate)),

  S({ name: "Frost", rule: "on or off, two inks",
    opts: [["rate", "Growth", 0.02, 1, 0.01, 0.35], ["turn", "Wander and fork", 0, 1, 0.01, 0.12], ["branch", "Side shoots", 0, 0.05, 0.0005, 0.002], CELL],
    what: "The song grows a crystal. It starts as one pixel in the centre. It grows only from its tips, as lines one pixel thick: a tip usually carries straight on, sometimes veers by 45° or splits in two, and rarely a side shoot starts from an older branch. A tip that runs into another branch stops. It grows faster when the music is louder, and each direction around the centre belongs to a part of the spectrum, so the arms reach furthest toward the frequencies the song used most. New growth is amber for a few seconds. Every song leaves a different crystal.",
    try: ["Watch a quiet passage: growth almost stops. A chorus makes the tips race.", "Press 0 to restart the song and the crystal.", "Wander and fork at 0 gives eight straight spokes; at 1 a dense thicket."],
    spec: [["Rule", "A dark pixel touching exactly one frozen pixel freezes if it lies straight ahead of that tip, or (less often) 45° to either side; chance set by loudness"], ["Direction", "Angle around the centre = frequency, bass to treble once around"], ["Never melts", "A frozen pixel stays; the crystal is the record of the song so far"]] },
  { cell: "cell", show: `uniform float cell; void main() { vec4 c = texelFetch(prev, G / int(cell), 0); o = vec4(c.r > 0.5 ? (c.g > 0.02 ? AMBER : INK) : gnd, 1.0); }`,
    sim: `uniform float rate, branch, turn;
    int dirOf(ivec2 d) { return d == ivec2(1, 0) ? 0 : d == ivec2(1, 1) ? 1 : d == ivec2(0, 1) ? 2 : d == ivec2(-1, 1) ? 3 : d == ivec2(-1, 0) ? 4 : d == ivec2(-1, -1) ? 5 : d == ivec2(0, -1) ? 6 : 7; }
    void main() { vec4 c = old(ivec2(0)); bool lit = c.r > 0.5; float fresh = max(0.0, c.g - 1.0 / 255.0), dir = c.b;
      if (init > 0.5) { lit = G == ivec2(sres) / 2; fresh = lit ? 1.0 : 0.0; dir = 0.0; }
      else if (!lit) { int n4 = 0, n8 = 0, k = 0; float pb = 0.0;
        for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { if (i == 0 && j == 0) continue; vec4 q = old(ivec2(i, j)); if (q.r > 0.5) { n8++; if (i == 0 || j == 0) n4++; k = dirOf(ivec2(-i, -j)); pb = q.b; } }
        float pr = 0.0;
        if (n8 == 1) { int pd = int(pb * 16.0 + 0.5) - 1, df = min((k - pd + 8) % 8, (pd - k + 8) % 8); pr = pd < 0 ? 1.0 : df == 0 ? 1.0 : df == 1 ? turn : 0.0; }
        else if (n4 == 1 && n8 == 2) pr = branch;
        float e = band(fract(atan(float(G.y) - sres.y * 0.5, float(G.x) - sres.x * 0.5) / 6.2831853 + 0.5));
        if (hash(G + ivec2(int(tick) * 7, int(tick) * 13)) < pr * rate * (0.02 + level) * (0.5 + e)) { lit = true; fresh = 1.0; dir = (float(k) + 1.0) / 16.0; } }
      o = vec4(lit ? 1.0 : 0.0, fresh, dir, 1.0); }` }, null, stepper(60)),

  S({ name: "Loom", keep: true, rule: "on or off, one ink",
    opts: [["rate", "Rows a second", 5, 120, 1, 30], ["noise", "Stray threads", 0, 0.01, 0.0005, 0.001], CELL],
    status() { return "weaving rule " + (this.rule ?? 0); },
    what: "A loom that weaves one row of pixels at a time. Each new row is made from the row before by one of the 256 simplest possible rules (each pixel looks only at itself and its two neighbours). The music picks the rule: the spectrum is cut into four parts, and which of them are louder than their own recent average selects one of sixteen rules known to weave lively cloth (30, 90, 110 and others). So when the harmony changes, the pattern of the cloth changes, and the finished cloth is a record of the song's chords.",
    try: ["Watch the status line: the rule number changes with the chords, and a band of new pattern starts.", "Rule 90 weaves nested triangles, 30 weaves chaos, 110 weaves gliders on a textured ground.", "Stray threads at 0 gives the pure rule; a little noise keeps the cloth from repeating."],
    spec: [["Rule", "An elementary cellular automaton; one of 16 lively rules, chosen by four spectrum bits"], ["Cloth", "Newest row at the bottom; at 30 rows a second a 4K screen holds 72 seconds"], ["Stray threads", "A rare random flip that keeps a blank cloth from staying blank"]] },
  { cell: "cell", show: SHOW1, sim: `uniform int rule; uniform float noise;
    void main() { ivec2 S = ivec2(sres); float v;
      if (G.y > 0) v = texelFetch(prev, G - ivec2(0, 1), 0).r;
      else { int l = texelFetch(prev, ivec2((G.x - 1 + S.x) % S.x, 0), 0).r > 0.5 ? 1 : 0, c = texelFetch(prev, ivec2(G.x, 0), 0).r > 0.5 ? 1 : 0, r = texelFetch(prev, ivec2((G.x + 1) % S.x, 0), 0).r > 0.5 ? 1 : 0;
        v = float((rule >> (l * 4 + c * 2 + r)) & 1);
        if (hash(ivec2(G.x, int(tick))) < noise) v = 1.0 - v;
        if (init > 0.5) v = G.x == S.x / 2 ? 1.0 : 0.0; }
      o = vec4(v); }` },
    (s, o, self, dt) => { self.m = self.m || new Float32Array(4); let k = 0; for (let b = 0; b < 4; b++) { let g = 0; for (let i = 0; i < 16; i++) g += s.slow[b * 16 + i] / 16; self.m[b] += (g - self.m[b]) * Math.min(1, dt / 12); if (g > self.m[b]) k |= 1 << b; }
      const r = [30, 90, 110, 54, 60, 150, 22, 126, 73, 45, 105, 62, 182, 18, 146, 26][k]; self.rule = r; return { rule: new Int32Array([r]) }; },
    stepper(o => o.rate)),

  S({ name: "Coral", keep: true, rule: "on or off, one ink",
    opts: [["rate", "Steps a second", 60, 1200, 20, 480], ["feedk", "Music's pull", 0, 1.5, 0.05, 0.8], ["cell", "Cell size (px)", 1, 4, 1, 1]],
    what: "Two imaginary chemicals react and spread, the classic recipe behind spots on a leopard and ridges on coral. One feeds on the other; the picture lights each pixel where the second chemical is concentrated. The music changes how fast the food arrives, separately for bass on the left through treble on the right, so the same world grows spots in one place, mazes in another and dies back elsewhere as the song moves.",
    try: ["Give it a minute: patterns need time to form, then keep slowly changing with the music.", "Music's pull at 0 gives a fixed recipe; at 1.5 loud bands push their region into dense mazes.", "Cell size 2 or 3 makes the forms large enough to read from the chair."],
    spec: [["Model", "Gray-Scott reaction-diffusion, computed in half-float"], ["Shown", "A pixel is lit where the second chemical is above 0.18: one bit per pixel"], ["Across the screen", "Left to right also varies the removal rate, so different pattern types sit side by side"]] },
  { cell: "cell", float: true, show: `uniform float cell; void main() { o = vec4(texelFetch(prev, G / int(cell), 0).g > 0.18 ? INK : gnd, 1.0); }`,
    sim: `uniform float feedk;
    void main() { vec2 c = old(ivec2(0)).rg;
      if (init > 0.5) { bool sd = hash(G / 12) > 0.985; o = vec4(sd ? 0.5 : 1.0, sd ? 0.25 : 0.0, 0.0, 1.0); return; }
      vec2 lap = -c + 0.2 * (old(ivec2(1, 0)).rg + old(ivec2(-1, 0)).rg + old(ivec2(0, 1)).rg + old(ivec2(0, -1)).rg)
                    + 0.05 * (old(ivec2(1, 1)).rg + old(ivec2(-1, 1)).rg + old(ivec2(1, -1)).rg + old(ivec2(-1, -1)).rg);
      float x = float(G.x) / sres.x, F = mix(0.026, 0.058, clamp(sband(0.1 + 0.8 * x) * feedk + 0.25, 0.0, 1.0)), K = mix(0.059, 0.064, x), uvv = c.r * c.g * c.g;
      vec2 n = c + vec2(lap.r - uvv + F * (1.0 - c.r), 0.5 * lap.g + uvv - (F + K) * c.g);
      if (hash(G + ivec2(int(tick))) < 0.000002) n = vec2(0.5, 0.25);
      o = vec4(clamp(n, 0.0, 1.0), 0.0, 1.0); }` }, null, stepper(o => o.rate)),

  { name: "Ants", rule: "on or off, three inks",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.resize(); },
    resize() { const W = this.c.width, H = this.c.height, x = this.x; x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      if (this.g && this.W === W && this.H === H) { const im = x.getImageData(0, 0, W, H), d = im.data, ink = [null, AMBER, INK, TEAL]; for (let k = 0; k < W * H; k++) if (this.g[k]) d.set(ink[this.g[k]], k * 4); x.putImageData(im, 0, 0); return; }
      this.W = W; this.H = H; this.g = new Uint8Array(W * H); this.steps = 0;
      this.ants = Array.from({ length: 64 }, (_, i) => ({ x: Math.floor((i + 0.5) / 64 * W), y: H >> 1, d: i & 3, a: 0 })); },
    frame(dt, s, o) { if (dt <= 0) return;
      const x = this.x, W = this.W, H = this.H, g = this.g, inks = [rgb(AMBER), rgb(INK), rgb(TEAL)], DX = [0, 1, 0, -1], DY = [-1, 0, 1, 0];
      this.ants.forEach((a, i) => { a.a += s.bands[i] * o.speed * dt * 60; let n = Math.floor(a.a); a.a -= n; this.steps += n; const ink = i < 21 ? 1 : i < 43 ? 2 : 3;
        while (n-- > 0) { const k = a.y * W + a.x;
          if (g[k]) { a.d = (a.d + 3) & 3; g[k] = 0; x.fillStyle = GROUND; } else { a.d = (a.d + 1) & 3; g[k] = ink; x.fillStyle = inks[ink - 1]; }
          x.fillRect(a.x, a.y, 1, 1); a.x = (a.x + DX[a.d] + W) % W; a.y = (a.y + DY[a.d] + H) % H; } }); },
    status() { return (this.steps || 0).toLocaleString() + " steps walked"; },
    opts: [["speed", "Steps per frame at full level", 1, 400, 1, 60]],
    what: "Sixty-four ants, one for each band of the spectrum, standing in a row from bass (amber) through the middle (white) to treble (teal). Each follows the famous two-line rule: on a dark pixel turn right, light it and step forward; on a lit pixel turn left, switch it off and step forward. An ant walks faster the louder its band is. For a long time each makes a tangled nest; then, without anything changing, it starts building a straight diagonal road. The roads cross and the ants rewrite each other's work.",
    try: ["Give it a few minutes: the roads only appear after about 10,000 steps per ant.", "Bass ants in a bass-heavy song get there first.", "Up close, a road is a repeating 104-step pattern."],
    spec: [["Rule", "Langton's ant; the edges wrap around"], ["Speed", "Steps per frame = band level × the setting"], ["World", "One cell per device pixel; kept when you switch true black"]] },

  S({ name: "Domains", keep: true, rule: "on or off, one ink",
    opts: [["rate", "Sweeps a second", 2, 120, 1, 24], ["tmax", "Heat at full level", 1, 6, 0.1, 3.2], CELL],
    what: "The music is a temperature. Every pixel is a tiny magnet that wants to match its four neighbours, and heat makes it disobey. In a quiet passage the field cools: lit and dark pixels gather into ever larger islands with smooth coastlines. When the music gets loud the field heats past its melting point and the islands dissolve into grain. Then it cools and the continents form again, differently.",
    try: ["Pause on a loud passage and on a quiet one and compare the two textures.", "Heat at full level below 2.3 never melts: the islands only ever grow.", "This one is half lit on average, so it is the brightest study here; it also shimmers when hot, by design."],
    spec: [["Model", "The Ising model, checkerboard Metropolis updates; melting point 2.27"], ["Temperature", "0.6 in silence up to the setting at full level, following the 0.6 s level"], ["Honest note", "Hot means fast random flipping, which is flicker; the sweep rate sets how calm it is"]] },
  { cell: "cell", show: SHOW1, sim: `uniform float tmax;
    void main() { float s = old(ivec2(0)).r > 0.5 ? 1.0 : -1.0;
      if (init > 0.5) { o = vec4(hash(G) > 0.5 ? 1.0 : 0.0); return; }
      if (((G.x + G.y + int(tick)) & 1) == 0) {
        float nb = (old(ivec2(1, 0)).r > 0.5 ? 1.0 : -1.0) + (old(ivec2(-1, 0)).r > 0.5 ? 1.0 : -1.0) + (old(ivec2(0, 1)).r > 0.5 ? 1.0 : -1.0) + (old(ivec2(0, -1)).r > 0.5 ? 1.0 : -1.0);
        float dE = 2.0 * s * nb, T = mix(0.6, tmax, slow);
        if (dE <= 0.0 || hash(G + ivec2(int(tick) * 3, int(tick) * 5)) < exp(-dE / T)) s = -s; }
      o = vec4(s > 0.0 ? 1.0 : 0.0); }` }, null, stepper(o => o.rate)),
];
