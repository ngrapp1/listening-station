// Round 5, board 2: the Phosphor scope, deeper. One pixel is one grain of phosphor on the face of a tube.
const DEMOS = [
  { name: "P7 afterglow", rule: "any level, never blended (the dots fade)",
    opts: [["glow", "Afterglow (s)", 0.2, 4, 0.1, 1.6], ["gain", "Gain", 0.5, 4, 0.1, 2.6]],
    what: "One pixel is a grain of P7, the two-layer phosphor of old radar and long-persistence scopes. Struck by the beam, a grain flashes blue-white for an instant; the second layer then glows amber and fades over a second or two. So every sample of the stereo trace is a blue-white spark at the head of an amber comet, and the figure you see is the music of the last moment written in fading amber, with the present always on top in white.",
    try: ["Watch a sustained chord: it builds a dense amber cloud; a drum hit is a brief white flare.", "Afterglow 4 s turns a whole phrase into one glowing figure; 0.2 s is nearly the bare beam.", "Up close the white grains are the newest 1,024 samples, exactly."],
    spec: [["Flash", "The two newest frames of samples, blue-white"], ["Afterglow", "Amber, level (1 − age / afterglow)^1.5"], ["Trace", "Mid up, side across, as the Phosphor scope"], ["Real", "P7: blue-white fluorescence, yellow-green to amber phosphorescence, long decay"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.hist = []; },
    frame(dt, s, o) { const g = geo(this.c), x = this.x;
      if (dt > 0) { this.hist.unshift(msPts(s, g.cx, g.cy, g.R, o.gain)); this.hist.length = Math.min(this.hist.length, Math.round(o.glow * 60)); }
      x.fillStyle = GROUND; x.fillRect(0, 0, g.W, g.H); graticule(x, g.cx, g.cy, g.R); const n = this.hist.length;
      for (let a = n - 1; a >= 0; a--) { const p = this.hist[a], st = a > 40 ? 8 : a > 18 ? 4 : a > 6 ? 2 : 1; x.fillStyle = a < 2 ? rgb(WHITE7) : rgb(AMBER, Math.pow(1 - a / n, 1.5) * 0.9); for (let k = 0; k < p.length; k += 2 * st) x.fillRect(p[k], p[k + 1], 1, 1); } } },

  { name: "Burn-in", rule: "any level, never blended",
    opts: [["k", "Grains wear out after (hits)", 5, 400, 5, 60], ["gain", "Gain", 0.5, 4, 0.1, 2.6]],
    status() { return (this.hits || 0).toLocaleString() + " beam hits so far"; },
    what: "One pixel is a grain that wears out. Every time the beam strikes a grain, it counts, and a grain struck many times is burned in: it keeps a permanent faint glow, as the face of an old oscilloscope or arcade monitor keeps the ghost of what it showed most. Over a song, and then over an evening, the tube accumulates a ghost of the stereo image: the centre line where mono content lived, the wide wings of reverb, the lopsided lobe of a hard-panned guitar. The live trace runs bright on top of its own history.",
    try: ["Play a few different albums and compare the ghosts they leave.", "Grains wear out after 5 hits shows the burn almost at once; 400 needs a long evening.", "Press 0 (Replay) to fit a new tube."],
    spec: [["Count", "One counter per device pixel, +1 per sample that lands on it"], ["Glow", "Teal at (1 − e^(−count / k)) × 45 % level, a fixed curve, so the ghost only ever grows"], ["Live", "The last four frames at full teal"], ["Real", "Phosphor burn: the grains' efficiency drops where the beam dwelt"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.burn = document.createElement("canvas"); this.hist = []; this.resize(); },
    resize() { const W = this.c.width, H = this.c.height; this.burn.width = W; this.burn.height = H; this.dose = new Uint16Array(W * H); const b = this.burn.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.hits = 0; this.black = BLACK;
      this.inks = Array.from({ length: 65 }, (_, i) => rgb(TEAL.map((v, j) => Math.round(GR[j] + (v - GR[j]) * 0.45 * i / 64)))); },
    frame(dt, s, o) { const g = geo(this.c), x = this.x, b = this.burn.getContext("2d"); if (this.black !== BLACK) this.resize();
      if (dt > 0) { const p = msPts(s, g.cx, g.cy, g.R, o.gain); this.hist.unshift(p); this.hist.length = Math.min(this.hist.length, 4);
        for (let k = 0; k < p.length; k += 2) { const X = p[k], Y = p[k + 1]; if (X < 0 || Y < 0 || X >= g.W || Y >= g.H) continue; const i = Y * g.W + X, d = Math.min(65535, this.dose[i] + 1); this.dose[i] = d; this.hits++;
          b.fillStyle = this.inks[Math.round(64 * (1 - Math.exp(-d / o.k)))]; b.fillRect(X, Y, 1, 1); } }
      x.drawImage(this.burn, 0, 0); graticule(x, g.cx, g.cy, g.R); x.fillStyle = rgb(TEAL);
      for (const p of this.hist) for (let k = 0; k < p.length; k += 2) x.fillRect(p[k], p[k + 1], 1, 1); } },

  { name: "Delay portrait", rule: "any level, never blended (the dots fade)",
    opts: [["tau", "Delay (samples)", 1, 240, 1, 18], ["gain", "Gain", 0.5, 5, 0.1, 2.4], ["persist", "Persistence (frames)", 1, 40, 1, 14]],
    what: "One pixel is a grain, and the beam draws the sound against itself a moment earlier: across is the signal now, up is the signal a few samples ago. Physicists use this to see the shape of a vibration. A pure tone draws a clean ellipse; a rich note draws a knot of loops that repeats, so a held chord is a tangle that holds still; a drum or noise is a shapeless cloud. The figure changes with every note, and the moments the music is most tonal are the moments the tube draws its most precise lines.",
    try: ["A solo voice or flute gives near-perfect loops; distorted guitar gives a dense braid.", "Delay changes which notes look cleanest: try 8, 18, 60.", "At 0.2× each dot is one sample."],
    spec: [["Across", "(L + R) / 2 at sample n"], ["Up", "(L + R) / 2 at sample n − delay"], ["Grains", "One per sample, newest 1,024, fading over the persistence"], ["Real", "Delay-coordinate phase portrait, as used to study oscillators"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.hist = []; },
    frame(dt, s, o) { const g = geo(this.c), x = this.x, T = Math.round(o.tau);
      if (dt > 0) { const p = new Int32Array(2048); for (let k = 0; k < 1024; k++) { const a = (s.L[k] + s.R[k]) * 0.5, b = k >= T ? (s.L[k - T] + s.R[k - T]) * 0.5 : a; p[2 * k] = g.cx + Math.round(a * g.R * o.gain); p[2 * k + 1] = g.cy - Math.round(b * g.R * o.gain); }
        this.hist.unshift(p); this.hist.length = Math.min(this.hist.length, Math.round(o.persist)); }
      x.fillStyle = GROUND; x.fillRect(0, 0, g.W, g.H); graticule(x, g.cx, g.cy, g.R); const n = this.hist.length;
      for (let a = n - 1; a >= 0; a--) { x.fillStyle = rgb(TEAL, Math.pow(1 - a / n, 2)); const p = this.hist[a]; for (let k = T * 2; k < p.length; k += 2) x.fillRect(p[k], p[k + 1], 1, 1); } } },

  S({ name: "Radar", rule: "any level, never blended",
    opts: [["period", "One sweep (s)", 1, 12, 0.5, 4], ["glow", "Afterglow (sweeps)", 0.05, 1, 0.05, 0.4], ["gain", "Gain", 0.5, 3, 0.1, 1.4]],
    what: "One pixel is a grain on a radar screen. The beam sweeps around like a plan-position indicator; along the beam, distance from the centre is frequency, bass near the middle and treble at the rim. As the beam passes a grain it lights it if that frequency is loud at that instant, and the grain then fades in amber until the beam comes round again. So the screen shows the last few seconds of the spectrum laid around a clock face, written fresh by the sweep and fading behind it, exactly as echoes do on a real radar.",
    try: ["A steady drone paints a solid ring; a beat paints spokes at the moments of the hits.", "Sweep 1 s turns quickly and shows rhythm; 12 s shows a whole phrase per turn.", "With true black on, the screen between echoes is fully off."],
    spec: [["Write", "As the sweep passes a pixel: value = band at its radius × gain"], ["Show", "Lit if value × e^(−angle behind the sweep / afterglow) is above the pixel's fixed threshold"], ["Colour", "Blue-white within 1 % of a turn behind the sweep, then amber at the faded level"], ["Real", "P7 phosphor on a PPI radar display"]] },
  { sim: `uniform float Sa, Sp, gain;
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; }
      vec2 d = vec2(G) + 0.5 - sres * 0.5; float a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853; float R = sres.y * 0.46, r = length(d);
      bool pass = Sp <= Sa ? (a > Sp && a <= Sa) : (a > Sp || a <= Sa);
      o = pass && r < R ? vec4(clamp(band(r / R) * gain, 0.0, 1.0), 0.0, 0.0, 1.0) : c; }`,
    show: `uniform float Sa, glow;
    void main() { vec2 d = vec2(G) + 0.5 - res * 0.5; float R = res.y * 0.46, r = length(d); vec3 col = gnd;
      if (r < R) { float a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853; float behind = fract((Sa - a) / 6.2831853), dec = exp(-behind / glow), v = texelFetch(prev, G, 0).r;
        if (hash(G) < v * dec) col = behind < 0.01 ? vec3(0.82, 0.88, 1.0) : AMBER * (0.3 + 0.7 * dec);
        else if (abs(r - floor(r / (R / 4.0) + 0.5) * (R / 4.0)) < 0.5 && hash(G + ivec2(3, 1)) < 0.3) col = INK * 0.22; }
      o = vec4(col, 1.0); }` }, (s, o, self) => { const Sa = 2 * Math.PI * ((s.time / o.period) % 1), Sp = self.Sa === undefined ? Sa : self.Sa; self.Sa = Sa; return { Sa, Sp }; }),
];
