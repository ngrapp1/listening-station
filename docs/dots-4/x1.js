// Round 4, board 1: Consume. The cover is material, and the song does something irreversible to it. Each new track brings a fresh cover.
const MODES = [[1, 2], [1, 3], [2, 3], [1, 4], [3, 4], [2, 5], [1, 5], [3, 5], [4, 5], [2, 7], [3, 7], [5, 6], [4, 7], [5, 7], [6, 7], [5, 8]];
const RPS = `vec3 sp(int s) { return s == 0 ? k1 : s == 1 ? k2 : s == 2 ? k3 : s == 3 ? kl : gnd; }`;
const DEMOS = [
  XS({ name: "Burn", rule: "on or off, the cover's own pixels",
    opts: [["spread", "Spread", 0.001, 0.03, 0.0005, 0.005], ["spark", "Sparks on hits", 0, 1, 0.05, 0.5], ["ember", "Ember time (s)", 0.3, 4, 0.1, 1.2]],
    what: "The cover burns while the song plays. Hits in the music drop sparks onto it; each spark becomes a fire front that eats through the picture one pixel at a time, faster when the music is loud. Burning pixels glow in the cover's lightest colour, cool through its main colour, and leave true black. A few grains of ash remain. By the end of a loud track the cover is gone; a quiet one leaves islands of picture. The next track brings a new cover to burn.",
    try: ["Leave it for a whole track. What is left is a map of where the song hit hardest.", "Spread is close to a tipping point: at 0.0065 a song burns nearly all of it, at 0.005 about half (measured on the generated track), at 0.003 only the sparks' surroundings.", "Sparks 0 means nothing burns until you raise it: then the next hit lights it."],
    spec: [["Fuel", "Every cover pixel at its own size, drawn at a whole-number scale"], ["Spread", "An intact pixel catches with a chance per step for each burning neighbour, times (0.3 + 1.4 × loudness)"], ["Sparks", "Random intact pixels catch during the half-second after a hit"], ["Irreversible", "Ash never returns until the track changes or you press 0"]] },
  { sim: `uniform float spread, spark, ember, hit;
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = cvG(G); return; } float a = c.a;
      if (a > 0.999) { int n = 0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { float b = old(ivec2(i, j)).a; if (b > 0.002 && b < 0.999) n++; }
        float r = roll(G), p = 1.0 - pow(1.0 - spread * (0.3 + 1.4 * level), float(n));
        if (r < p || r < spark * hit * 0.0000012) a = 0.996; }
      else if (a > 0.0) a = max(0.0, a - 1.0 / (ember * 30.0));
      o = vec4(c.rgb, a); }`,
    show: `void main() { ivec2 g = G / int(cs); vec4 c = texelFetch(prev, g, 0); vec3 col = gnd;
      if (c.a > 0.999) col = c.rgb; else if (c.a > 0.0) col = c.a > 0.7 ? kl : c.a > 0.35 ? k1 : q0; else if (c.rgb != vec3(0.0) && hash(g) < 0.03) col = q0;
      o = vec4(col, 1.0); }` }, (s, o, self, dt) => ({ hit: hitEnv(s, self, dt, 0.4) }), stepper(30)),

  XS({ name: "Melt", rule: "on or off, the cover's own pixels",
    opts: [["rate", "Melting speed", 0.05, 1, 0.05, 0.6], ["edge", "How far it melts", 0.3, 1.2, 0.05, 1.1]],
    what: "The cover melts into its own light. Within each column, brighter pixels float up past darker ones, one swap at a time, the way glitch artists sort pixels, but slowly and physically. Only pixels brighter than a threshold may move, and the threshold falls as the song plays: the highlights run first, then the middle tones, and by the end of the track every column is sorted from dark at the bottom to light at the top. Columns move faster where their part of the spectrum is loud. Not one pixel is added or removed: it is the same cover, rearranged.",
    try: ["Watch the first minute: only the brightest parts of the cover drip upward.", "Press M at the start and at the end: the number of distinct colours is the same.", "How far it melts 0.5 stops halfway: the cover is never fully lost."],
    spec: [["Swap", "Vertical neighbours swap when the lower one is brighter, by a little more than one step"], ["Threshold", "1 − progress through the song × how far it melts"], ["Columns", "Swap chance × (0.25 + 1.5 × that column's band)"], ["Conserved", "Every pixel of the cover is still on screen at the end"]] },
  { sim: `uniform float rate, edge, prog;
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = cvG(G); return; }
      bool first; ivec2 d = mate(1, int(tick) & 1, first), g2 = G + d; if (!inside(g2)) { o = c; return; }
      vec4 m = old(d), lo = first ? c : m, hi = first ? m : c; float thr = 1.0 - prog * edge;
      float x = (float(G.x) - (sres.x - imgres.x) * 0.5) / imgres.x;
      bool sw = lo.a > 0.5 && hi.a > 0.5 && lum(lo.rgb) > lum(hi.rgb) + 0.004 && min(lum(lo.rgb), lum(hi.rgb)) > thr && roll(first ? G : g2) < rate * (0.25 + 1.5 * sband(clamp(x, 0.0, 1.0)));
      o = sw ? m : c; }`,
    show: `void main() { vec4 c = texelFetch(prev, G / int(cs), 0); o = vec4(c.a > 0.5 ? c.rgb : gnd, 1.0); }` }, s => ({ prog: prog(s) }), stepper(60)),

  XS({ name: "Avalanche", rule: "on or off, the cover's own pixels",
    opts: [["rate", "Looseness", 0.01, 1, 0.01, 0.15]],
    what: "The cover is a wall of sand, and the bass shakes it down. Every cover pixel is a grain, stuck in place. A grain with open space below it can come loose, and the chance is driven by the bass and by hits. Loose grains fall straight down or slide off diagonally, so the picture crumbles from the bottom and sides and piles up on the floor of the screen at its natural slope, keeping its colours, which now lie in strata. The heap at the end of the track is that song's own ruin of the cover.",
    try: ["A track with a heavy kick brings the wall down in slabs; an ambient one barely sheds a grain.", "Looseness 1 is a sandcastle in a wave; 0.03 is erosion over a whole album side.", "Look at the heap closely: the cover's colours are sorted into layers by when they fell."],
    spec: [["Grain", "One cover pixel; stuck, loose, or gone"], ["Loosening", "A stuck grain with empty space below or diagonally below comes loose with chance × (0.01 + bass + hit)"], ["Falling", "Loose grains swap with empty space below; pairings alternate straight down and the two diagonals"], ["Floor", "The bottom of the screen; grains never leave"]] },
  { sim: `uniform float rate, hit;
    bool empty(ivec2 d) { return inside(G + d) && old(d).a < 0.25; }
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = cvG(G); return; }
      int ph = int(tick) % 6, k = ph < 2 ? 1 : ph < 4 ? 2 : 3; bool first; ivec2 d = mate(k, ph & 1, first), g2 = G + d;
      if (inside(g2)) { vec4 m = old(d), lo = first ? c : m, hi = first ? m : c; if (hi.a > 0.25 && hi.a < 0.75 && lo.a < 0.25) { o = m; return; } }
      if (c.a > 0.75 && (empty(ivec2(0, -1)) || empty(ivec2(1, -1)) || empty(ivec2(-1, -1))) && roll(G) < rate * (0.01 + 0.6 * sband(0.04) * sband(0.04) + 0.5 * hit)) c.a = 0.5;
      o = c; }`,
    show: `void main() { vec4 c = texelFetch(prev, G / int(cs), 0); o = vec4(c.a > 0.25 ? c.rgb : gnd, 1.0); }` }, (s, o, self, dt) => ({ hit: hitEnv(s, self, dt, 0.3) }), stepper(60)),

  XS({ name: "Chladni", rule: "on or off, the cover's own pixels",
    opts: [["rate", "Drift", 0.05, 1, 0.05, 0.6], ["shake", "Bounce at the loud spots", 0, 1, 0.05, 0.35], ["dens", "Cover poured on", 0.1, 1, 0.05, 0.45]],
    status() { return "plate mode " + (this.mode || [1, 2]).join(" × "); },
    what: "The screen is a metal plate with the cover poured onto it as coloured sand, and the song makes the plate ring. As on a real Chladni plate, grains are thrown off the parts that vibrate and collect on the still lines, the nodes. The pattern of nodes is chosen by the strongest pitch in the music, so when the song changes key or register, the sand gets up and reorganises into a new figure. The cover's colours survive as the sand's colours, scrambled into the lines.",
    try: ["Wait for a change of chord or a bass drop: the figure dissolves and a new one forms.", "Bounce 0: grains only slide toward the lines, so figures are clean. At 1 the loud spots boil.", "Cover poured on 1 starts with the cover whole; it is then torn apart into lines."],
    spec: [["Plate", "Square plate, free edges: |cos(nπx)cos(mπy) − cos(mπx)cos(nπy)| over the whole screen"], ["Mode", "(n, m) chosen from 16 pairs by the loudest band; it must hold for 1.5 s before the plate changes"], ["Grain", "A cover pixel; it swaps with an empty neighbour that vibrates less"], ["Conserved", "Grains are never made or lost"]] },
  { sim: `uniform vec2 mode; uniform float rate, shake, dens;
    float A(ivec2 g) { vec2 u = (vec2(g) + 0.5) / sres; float n = mode.x, m = mode.y, P = 3.14159265; return abs(cos(n * P * u.x) * cos(m * P * u.y) - cos(m * P * u.x) * cos(n * P * u.y)) * 0.5; }
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { vec4 v = cvG(G); o = hash(G) < dens ? v : vec4(0.0); return; }
      int ph = int(tick) % 4; bool first; ivec2 d = mate(ph >> 1, ph & 1, first), g2 = G + d; if (!inside(g2)) { o = c; return; }
      vec4 m = old(d); if ((c.a > 0.5) == (m.a > 0.5)) { o = c; return; }
      ivec2 gs = c.a > 0.5 ? G : g2, ge = c.a > 0.5 ? g2 : G; float r = roll(first ? G : g2), ag = A(gs), ae = A(ge), act = rate * (0.15 + level);
      bool sw = (ae < ag && r < act * min(1.0, ag * 6.0)) || r < shake * ag * act * 0.5;
      o = sw ? m : c; }`,
    show: `void main() { vec4 c = texelFetch(prev, G / int(cs), 0); o = vec4(c.a > 0.5 ? c.rgb : gnd, 1.0); }` },
  (s, o, self, dt) => { let b = 2; for (let i = 2; i < 60; i++) if (s.slow[i] > s.slow[b]) b = i; const want = Math.floor((b - 2) / 58 * MODES.length);
    if (want !== self.want) { self.want = want; self.hold = 0; } self.hold = (self.hold || 0) + dt; if (self.hold > 1.5 || !self.mode) self.mode = MODES[self.want];
    return { mode: self.mode }; }, stepper(120)),

  XS({ name: "Turf war", rule: "on or off, five states",
    opts: [["thr", "Neighbours to be eaten", 1, 4, 1, 2], ["gens", "Generations a second", 2, 60, 1, 14], ["mut", "Treble mutations", 0, 1, 0.05, 0.3], ["cell", "Cell size (px)", 1, 6, 1, 3]],
    what: "The cover's colours go to war. The picture is reduced to five states: its three main colours, its lightest, and true black. Each state is eaten by the next in a circle (first colour by second, second by third, third by the lightest, the lightest by black, black by the first), whenever enough neighbours of the next state surround it. Starting from the cover, the borders between its colour areas become fronts, the fronts curl into rotating spirals, and within a minute the cover is an endless, self-sustaining battle in its own colours. Louder music runs it faster; treble seeds new fronts.",
    try: ["Watch the first ten seconds: the cover's own shapes are where the spirals are born.", "Neighbours 1 makes waves that sweep everything; 3 or 4 freezes most of it into a still mosaic with a few live fronts.", "Generations 2 is slow weather; 60 boils."],
    spec: [["Rule", "Cyclic cellular automaton, 5 states, 8 neighbours: a cell takes the next state when at least N neighbours hold it"], ["Seed", "Each cell starts as the state nearest to the cover's colour at that place (the cover cropped to fill the screen)"], ["Speed", "Generations × (0.3 + 1.5 × loudness)"], ["Black", "One of the five states, so a fifth of the war is fully off pixels"]] },
  { cell: "cell", sim: RPS + `uniform float thr, mut;
    int st(ivec2 d) { return int(old(d).r * 4.0 + 0.5); }
    void main() { if (init > 0.5) { vec2 n = imgres; float sc = max(sres.x / n.x, sres.y / n.y); ivec2 q = clamp(ivec2(floor((vec2(G) + 0.5 - (sres - n * sc) * 0.5) / sc)), ivec2(0), ivec2(n) - 1);
        vec3 c = texelFetch(img, ivec2(q.x, int(n.y) - 1 - q.y), 0).rgb; int b = 4; float bd = dot(c, c) * 1.2; for (int i = 0; i < 4; i++) { vec3 e = c - sp(i); if (dot(e, e) < bd) { bd = dot(e, e); b = i; } }
        o = vec4(float(b) / 4.0, 0.0, 0.0, 1.0); return; }
      int s = st(ivec2(0)), nx = (s + 1) % 5, n = 0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if ((i != 0 || j != 0) && st(ivec2(i, j)) == nx) n++;
      if (float(n) >= thr || roll(G) < mut * band(0.85) * 0.0004) s = nx;
      o = vec4(float(s) / 4.0, 0.0, 0.0, 1.0); }`,
    show: RPS + `uniform float cell; void main() { o = vec4(sp(int(texelFetch(prev, G / int(cell), 0).r * 4.0 + 0.5)), 1.0); }` }, null, stepper((o, s) => o.gens * (0.3 + 1.5 * s.slowLevel))),

  { name: "Palimpsest", rule: "on or off, each past cover's own pixels",
    opts: [["keep", "Covers remembered", 2, 12, 1, 8], ["share", "Room left for the past", 0.05, 0.6, 0.05, 0.25]],
    status() { return (this.hist ? this.hist.length : 0) + " covers remembered"; },
    what: "The screen remembers the evening. Every cover you play is laid on top of the ones before it, pixel by pixel: as a track plays, its cover takes over more and more pixels, but some always go to the covers underneath, half of what is left to the one before, half of that to the one before that, and so on. Each pixel is wholly one cover or off, never a mix. After a night of listening the screen is a sediment of everything you heard, with the current record on top. It is kept in this browser between visits.",
    try: ["Play a few tracks from different albums and come back to it: the old covers show through as grain.", "Press C to cycle the test covers and watch them stack.", "Room for the past 0.6 keeps the history strong; 0.05 lets the current cover almost cover it."],
    spec: [["Layers", "Up to 12 covers, newest first, kept at 256 × 256 in this browser's storage"], ["Newest", "Takes a pixel when that pixel's fixed number is below progress through the song × (1 − room for the past)"], ["Older", "Each older cover takes half of what remains, by its own fixed numbers"], ["Scale", "Drawn at a whole-number scale; unlit pixels are fully off"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.tmp = Object.assign(document.createElement("canvas"), { width: 256, height: 256 }); this.layers = []; this.acc = 1;
      let h = []; try { h = JSON.parse(localStorage.getItem("ls-palimpsest") || "[]"); } catch (e) {}
      const key = COVER.name + COVER.full.length + COVER.full.slice(-48), im = new Image();
      im.onload = () => { if (!h.length || h[0].key !== key) { const t = Object.assign(document.createElement("canvas"), { width: 256, height: 256 }); t.getContext("2d").drawImage(im, 0, 0, 256, 256); h.unshift({ key, url: t.toDataURL() }); h = h.slice(0, 12); try { localStorage.setItem("ls-palimpsest", JSON.stringify(h)); } catch (e) {} }
        this.hist = h; h.forEach((l, i) => { const li = new Image(); li.onload = () => { const t = Object.assign(document.createElement("canvas"), { width: 256, height: 256 }), tx = t.getContext("2d"); tx.drawImage(li, 0, 0); this.layers[i] = tx.getImageData(0, 0, 256, 256).data; }; li.src = l.url; }); };
      im.src = COVER.full;
      let r = 99; this.rnd = Array.from({ length: 12 }, () => Float32Array.from({ length: 65536 }, () => (r = (r * 16807) % 2147483647) / 2147483647)); this.resize(); },
    resize() { this.x.fillStyle = GROUND; this.x.fillRect(0, 0, this.c.width, this.c.height); },
    frame(dt, s, o) { this.acc += dt; if (this.acc < 0.25 && dt > 0) return; this.acc = 0; if (!this.layers[0]) return;
      const tx = this.tmp.getContext("2d"), out = tx.createImageData(256, 256), d = out.data, n = Math.min(o.keep, this.layers.length), newest = Math.max(0.03, prog(s) * (1 - o.share));
      for (let p = 0; p < 65536; p++) { let L = -1; if (this.rnd[0][p] < newest) L = 0; else for (let k = 1; k < n; k++) if (this.layers[k] && this.rnd[k][p] < 0.5) { L = k; break; }
        const j = p * 4; if (L < 0) { d[j] = GR[0]; d[j + 1] = GR[1]; d[j + 2] = GR[2]; } else { const sl = this.layers[L]; d[j] = sl[j]; d[j + 1] = sl[j + 1]; d[j + 2] = sl[j + 2]; } d[j + 3] = 255; }
      tx.putImageData(out, 0, 0); const W = this.c.width, H = this.c.height, K = Math.max(1, Math.floor(H * 0.92 / 256)), x = this.x;
      x.imageSmoothingEnabled = false; x.fillStyle = GROUND; x.fillRect(0, 0, W, H); x.drawImage(this.tmp, Math.floor((W - 256 * K) / 2), Math.floor((H - 256 * K) / 2), 256 * K, 256 * K); } },
];
