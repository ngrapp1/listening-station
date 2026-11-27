// Round 10, board 5: phenomena, in the owner's words: holography, celestial, magnetic, procedural, ethereal.
const PH_OPTS = [["pp", "Print pitch (px at 1080)", 1, 3, 1, 1], COVOPT];
const DEMOS = [
  TS({ name: "Hologram", rule: "on or off, seven spectral colours", opts: [["pitch", "Print pitch (px at 1080)", 1, 4, 1, 3], COVOPT],
    what: "One pixel is a point of a diffraction grating, as in a hologram on a banknote or a record sleeve. The whole screen is a grating that bends the lamp's light into one colour per pixel; inside the title and the running time the grating is cut at a different angle. As the lamp swings with the bass, the ground and the letters pass through the spectrum at different moments: sometimes the title is green on red, sometimes violet on nothing, sometimes it vanishes into the ground. You read it by its colour, not by light against dark.",
    try: ["Watch for the moment the title disappears: ground and letters share a colour.", "A bass hit swings the lamp and re-colours everything at once.", "Print pitch 4 makes big, bold holographic type."],
    spec: [["Colour", "Wavelength ∝ |sin(lamp angle − grating angle)| + a slow ripple across the screen; seven colours; off outside the visible band"], ["Grating", "Ground 0 rad; letters 0.9 rad"], ["Lamp", "0.08 rad/s plus the bass"], ["Real", "Embossed holograms and diffraction foil"]] },
  { show: INKS + `uniform float P, la;
    void main() { vec2 uv = (vec2(PX) + 0.5) / res.y; float v = mk(PX / int(P)), th = v > 0.6 ? 0.9 : 0.0, x = abs(sin(la - th + uv.x * 0.6 + 0.25 * sin(uv.y * 5.0 + time * 0.1))) * 1.2 - 0.15; int k = int(floor(x * 7.0 / 0.95)); vec3 col = gnd;
      vec3 spec[7] = vec3[7](vec3(1.0, 0.15, 0.1), vec3(1.0, 0.55, 0.0), vec3(1.0, 0.95, 0.1), vec3(0.2, 1.0, 0.3), vec3(0.1, 0.85, 1.0), vec3(0.2, 0.3, 1.0), vec3(0.6, 0.2, 1.0));
      if (k >= 0 && k < 7 && hash(PX) < (v > 0.6 ? 0.95 : 0.55) * (0.5 + 0.5 * slow)) col = spec[k];
      o = vec4(col, 1.0); }` },
  (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, I = trackInfo(s, self, dt); self.la = (self.la || 0) + dt * 0.08 + band(s.bands, 0.08) * dt * 0.8;
    return { P, la: self.la, palette: o.palette, mrows: upMask(self, Math.floor(W / P), Math.floor(H / P), I, G => { const cols = G.c, rows = G.r, t = michPat(I.title, Math.floor(rows * 0.09), 2); G.put(t, Math.round(cols / 2 - t.w / 2), Math.round(rows * 0.3), 1); const f = fmt(I.elapsed), m = Math.max(2, Math.floor(rows * 0.035)); G.figs(f, Math.round(cols / 2 - figW(f, m) / 2), Math.round(rows * 0.5), m, false); }, String(FONTREV)) }; }),

  { name: "Star chart", rule: "on or off, the cover's colours or round 2's inks", opts: PH_OPTS,
    what: "One pixel is part of a star. The song's sound is a night sky: 64 faint stars at fixed places, one for each band of the spectrum, each as bright as its band (one to three pixels across, like stellar magnitudes); and twelve brighter stars round the ecliptic, one per note, named in Michroma. The chord sounding now is drawn as a constellation, dotted lines joining its three note-stars. The sky turns once per track, so the constellations rise and set over the length of the song.",
    try: ["Watch a chord change: the constellation re-forms.", "Bass-heavy passages light the stars on one side of the sky.", "Colours 1: stars in the cover's colours."],
    spec: [["Band stars", "Fixed positions (hash), magnitude 1 to 3 px from the band level"], ["Note stars", "12 on an ecliptic circle, 4 to 6 px, named"], ["Constellation", "Dotted lines between the current chord's three note-stars"], ["Sky", "One rotation per track"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); }, resize() {},
    frame(dt, s, o) { const x = this.x, W = this.c.width, H = this.c.height, I = trackInfo(s, this, dt), PP = px1080(this.c, o.pp), cx = W / 2, cy = H / 2, rot = 2 * Math.PI * (s.time / Math.max(1, s.duration)), mx = Math.max(0.05, ...s.chroma);
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const dot = (X, Y, r, ink) => { x.fillStyle = ink; for (let b = -r; b <= r; b++) for (let a = -r; a <= r; a++) if (a * a + b * b <= r * r + 0.5) x.fillRect(Math.round(X) + a, Math.round(Y) + b, 1, 1); };
      for (let k = 0; k < 64; k++) { const a = hsh(k, 7) * 2 * Math.PI + rot, rr = H * (0.08 + 0.42 * hsh(k, 13)), e = s.bands[k]; if (e > 0.12) dot(cx + Math.sin(a) * rr * 1.5, cy - Math.cos(a) * rr, e > 0.7 ? 2 : e > 0.4 ? 1 : 0, inkRGB(o, "kl")); }
      const pos = n => { const a = n / 12 * 2 * Math.PI + rot; return [cx + Math.sin(a) * H * 0.62, cy - Math.cos(a) * H * 0.4]; };
      for (let n = 0; n < 12; n++) { const [X, Y] = pos(n); dot(X, Y, 1 + Math.round(3 * s.chroma[n] / mx), inkRGB(o, "k1")); const P = michPat(NOTE[n], 6, 1); x.fillStyle = inkRGB(o, "k2"); putPat(x, P, Math.round(X + 8), Math.round(Y + 6), PP); }
      const r = ROOTN(I.chord); if (r >= 0) { const tri = [r, (r + (I.chord.includes("MINOR") ? 3 : 4)) % 12, (r + 7) % 12].map(pos); x.fillStyle = inkRGB(o, "kl"); for (let i = 0; i < 3; i++) { const [A, B] = [tri[i], tri[(i + 1) % 3]], L = Math.hypot(B[0] - A[0], B[1] - A[1]); for (let t = 8; t < L - 8; t += 5) x.fillRect(Math.round(A[0] + (B[0] - A[0]) * t / L), Math.round(A[1] + (B[1] - A[1]) * t / L), 1, 1); } }
      const T = michPat(I.chord + "   ·   " + I.title, 7, 1); x.fillStyle = inkRGB(o, "k2"); putPat(x, T, 30 * PP, H - 24 * PP, PP); } },

  TS({ name: "Iron filings", rule: "on or off, the cover's colours or round 2's inks", opts: [["F", "Filing length (px at 1080)", 4, 16, 1, 8], ["dens", "Filings", 0.1, 1, 0.05, 0.5], COVOPT],
    what: "One pixel is part of an iron filing. As in the school experiment of filings sprinkled on paper over magnets, short dashes of iron lie along the field lines between magnetic poles. Here there are six poles, two per register, placed left, centre and right: each pole's strength is its register's level, so the bass magnets draw the filings into great loops on the left while cymbals pull tight whorls on the right. Filings are denser where the field is strong, and settle into new patterns as the music shifts its weight.",
    try: ["A bass drop makes the left loops swell across the screen.", "Filing length 4 is fine iron dust; 14 makes long needles.", "In silence the field weakens and the filings thin to a few near the poles."],
    spec: [["Field", "Sum of six point poles (N above, S below, per register), strength = that register's 0.6 s level"], ["Filing", "A dash through the centre of each cell, along the field direction, one pixel wide"], ["Density", "A cell has a filing when its fixed number is below filings × smoothstep(1, 14, field strength), so filings gather near strong poles"], ["Real", "Iron filings over bar magnets"]] },
  { show: INKS + `uniform float F, dens;
    vec2 B(vec2 p) { vec2 f = vec2(0.0); for (int i = 0; i < 3; i++) { float s = i == 0 ? sband(0.1) : i == 1 ? sband(0.45) : sband(0.85); vec2 n = res * vec2(0.22 + 0.28 * float(i), 0.32), sp = res * vec2(0.22 + 0.28 * float(i), 0.68);
      vec2 a = p - n, b = p - sp; f += s * (a / pow(dot(a, a) + 400.0, 1.5) - b / pow(dot(b, b) + 400.0, 1.5)); } return f * res.y * res.y; }
    void main() { int Fi = int(F); ivec2 c = PX / Fi; vec2 ctr = (vec2(c) + 0.5) * F, p = vec2(PX) + 0.5; vec2 b = B(ctr); float m = length(b); vec3 col = gnd;
      if (hash(c) < dens * smoothstep(1.0, 14.0, m)) { vec2 dir = b / max(m, 1e-6), q = p - ctr; float along = dot(q, dir), across = abs(q.x * dir.y - q.y * dir.x); if (abs(along) < F * 0.42 && across < 0.55) col = m > 10.0 ? inkA() : inkB(); }
      o = vec4(col, 1.0); }` },
  (s, o, self) => ({ F: px1080(self.c, o.F), dens: o.dens, palette: o.palette, mrows: 0 })),

  { name: "Growth", rule: "on or off, the cover's colours or round 2's inks", opts: PH_OPTS.concat([["seg", "Segment length (px at 1080)", 3, 20, 1, 8]]),
    what: "One pixel is part of a branch that grows from what came before. A plant grows from the bottom of the screen, one segment on every beat, as long as the beat was loud. Each segment turns by the harmonic step the music just took (a fifth turns a little, a tritone a lot), and when the music returns to a chord it has used before, the plant repeats the turn it made then, so repeated progressions grow repeated shapes. At each new section the plant puts out a new branch from an older node. By the end of a song it is a drawing of the song's form.",
    try: ["A song with a repeating chorus grows the same shape twice on different branches.", "Segment length 18 for a big, sparse plant; 4 for a dense bush.", "Press 0 to start a new plant."],
    spec: [["Segment", "On a bass hit; length = segment × (0.4 + loudness); one pixel wide, newest segments in the second ink"], ["Turn", "Root step in fifths × 12°; a chord seen before reuses the turn it had then"], ["Branch", "On a section change (as Instrument, reading itself), from a random earlier node, ±40°"], ["Kept", "The whole plant for the song; tips marked"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.reset(); }, resize() { this.reset(); },
    reset() { this.segs = []; this.tips = []; this.mem = {}; this.lr = -1; this.cs = new Float32Array(12); this.cl = new Float32Array(12); this.since = 0; },
    frame(dt, s, o) { const x = this.x, W = this.c.width, H = this.c.height, I = trackInfo(s, this, dt), sg = px1080(this.c, o.seg); if (s.time < (this.lt || 0) - 1) this.reset(); this.lt = s.time;
      if (!this.tips.length) this.tips.push({ x: W / 2, y: H - 10, a: 0 });
      for (let k = 0; k < 12; k++) { this.cs[k] += (s.chroma[k] - this.cs[k]) * Math.min(1, dt / 3); this.cl[k] += (s.chroma[k] - this.cl[k]) * Math.min(1, dt / 16); } this.since += dt;
      const sim = this.cs.reduce((a, v, k) => a + v * this.cl[k], 0) / (Math.hypot(...this.cs) * Math.hypot(...this.cl) + 1e-6);
      if (sim < 0.86 && this.since > 10 && this.segs.length) { this.since = 0; const n = this.segs[Math.floor(Math.random() * this.segs.length)]; this.tips.push({ x: n[2], y: n[3], a: n[4] + (Math.random() < 0.5 ? -0.7 : 0.7) }); if (this.tips.length > 8) this.tips.shift(); }
      if (bassHit(this, s, dt)) { const r = ROOTN(I.chord), key = I.chord; let turn = 0; if (this.mem[key] !== undefined) turn = this.mem[key]; else if (r >= 0 && this.lr >= 0) { let st = ((r - this.lr) * 7 % 12 + 12) % 12; if (st > 6) st -= 12; turn = st * 0.21; this.mem[key] = turn; } if (r >= 0) this.lr = r;
        for (const t of this.tips) { const L = sg * (0.4 + s.level), na = t.a + turn * (this.tips.indexOf(t) % 2 ? -1 : 1), nx = t.x + Math.sin(na) * L, ny = t.y - Math.cos(na) * L; if (nx < 4 || nx > W - 4 || ny < 4 || ny > H - 4) { t.a += 0.6; continue; } this.segs.push([t.x, t.y, nx, ny, na, s.time]); t.x = nx; t.y = ny; t.a = na; } }
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); for (const [a, b, c, d, , t0] of this.segs) { x.fillStyle = s.time - t0 < 2 ? inkRGB(o, "k1") : inkRGB(o, "kl"); const L = Math.hypot(c - a, d - b); for (let t = 0; t <= L; t++) x.fillRect(Math.round(a + (c - a) * t / L), Math.round(b + (d - b) * t / L), 1, 1); }
      x.fillStyle = inkRGB(o, "k2"); for (const t of this.tips) x.fillRect(Math.round(t.x) - 1, Math.round(t.y) - 1, 3, 3); } },

  TS({ name: "Aurora", rule: "on or off, the cover's colours or round 2's inks", opts: [["glow", "Brightness", 0.1, 1, 0.05, 0.45], ["sway", "Sway", 0, 1, 0.05, 0.5], COVOPT],
    what: "One pixel is a point of light in an aurora. Across the screen hang curtains of single sparse dots, one column of curtain per part of the spectrum, bass on the left; each curtain reaches as high as its band is loud, densest at its lower edge and thinning to nothing above, the way auroral curtains fade upward. The curtains sway slowly sideways as if in a high wind. It is the quietest study on the boards: most of the screen is fully off, and it is meant to be seen from the corner of the eye.",
    try: ["Press M: with true black on, nearly all of the screen is fully off.", "Brightness 0.2 for a barely-there glow; 1 for a full display.", "Colours 1 tints the curtains from the cover."],
    spec: [["Curtain", "Column x → band (log, 40 Hz to 16 kHz); lower edge at 72 % of the height ± a slow wave; height = band level × 55 % of the height"], ["Dots", "A pixel is lit when its fixed number is below brightness × (1 − height above the lower edge)² × 0.25"], ["Colour", "Lower edge second ink, upper part third ink"], ["Sway", "Columns displaced by slow noise, ± 4 % of the width"]] },
  { show: INKS + `uniform float glow, sway;
    void main() { vec2 uv = (vec2(PX) + 0.5) / res; float x = clamp(uv.x + sway * 0.04 * (fbm(vec2(uv.y * 3.0, time * 0.05)) - 0.5) * 2.0, 0.0, 1.0), e = sband(x), base = 0.72 + 0.05 * sin(x * 9.0 + time * 0.13), top = base - e * 0.55, f = (base - uv.y) / max(base - top, 0.001); vec3 col = gnd;
      if (uv.y < base + 0.01 && f >= 0.0 && f <= 1.0 && hash(PX) < glow * (1.0 - f) * (1.0 - f) * 0.25) col = f < 0.25 ? inkB() : inkC();
      o = vec4(col, 1.0); }` },
  (s, o) => ({ glow: o.glow, sway: o.sway, palette: o.palette, mrows: 0 })),
];
