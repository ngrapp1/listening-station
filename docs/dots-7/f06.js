// Board: Ripple tank (round 3, Hybrids board)
{ const SIM = `uniform float damp, sL, sR, walls;
    void main() { if (init > 0.5) { o = vec4(0.0); return; } vec4 c = old(ivec2(0)); float u = c.r;
      if (walls > 0.5 && mk(ivec2(G.x, int(sres.y) - 1 - G.y)) > 0.6) { o = vec4(0.0, 0.0, 1.0, 1.0); return; }
      float lap = old(ivec2(1, 0)).r + old(ivec2(-1, 0)).r + old(ivec2(0, 1)).r + old(ivec2(0, -1)).r - 4.0 * u, nu = u + (u - c.g) * damp + 0.24 * lap;
      vec2 p = vec2(G) + 0.5; float e = min(min(p.x, sres.x - p.x), min(p.y, sres.y - p.y)); nu *= 0.93 + 0.07 * smoothstep(0.0, 48.0, e);
      if (length(p - sres * vec2(0.3, 0.5)) < 2.5) nu += sL; if (length(p - sres * vec2(0.7, 0.5)) < 2.5) nu += sR;
      o = vec4(nu, u, 0.0, 1.0); }`;
  const SHOW = `uniform float cell, levels;
    void main() { ivec2 g = G / int(cell); vec4 s0 = texelFetch(prev, g, 0); float a = floor(s0.r * levels + 0.5), b = floor(texelFetch(prev, g + ivec2(1, 0), 0).r * levels + 0.5), c = floor(texelFetch(prev, g + ivec2(0, 1), 0).r * levels + 0.5);
      vec3 col = s0.b > 0.5 ? (bayer(G) < 0.35 ? kl : gnd) : a != b || a != c ? pick(abs(a) / 5.0, hash(g)) : gnd; o = vec4(col, 1.0); }`;
  const rms = a => { let s = 0; for (let i = 0; i < a.length; i += 4) s += a[i] * a[i]; return Math.sqrt(s / (a.length / 4)); };
  const OPTS = [["levels", "Line sensitivity", 2, 60, 1, 8], ["damp", "Calm-down", 0.98, 0.9995, 0.0005, 0.996], ["cell", "Cell size (px)", 1, 4, 1, 2]];
  swap(DEMOS[0],
    TS({ name: "Pitched ripples", rule: "on or off, the cover's colours", opts: OPTS,
      status() { return "dominant note " + NOTES[this.note || 0] + " → " + (this.hz || 0).toFixed(2) + " ripples a second"; },
      what: "One pixel is a point of a contour line on the water, and the ripples are tuned to the music. As before, the left channel drives one source and the right the other; now the rate at which they ripple follows the note that is sounding, spread over an octave of slow, visible frequencies: a C ripples slowest and longest, a B fastest and shortest. So when the harmony moves, the wavelength of the whole tank changes and the interference pattern re-forms; a held note settles into a steady standing pattern; a key change re-tunes the water.",
      try: ["Play something with clear chord changes: the pattern re-forms at each change.", "Compare a drone (one fixed pattern) with a melody (constantly re-tuning).", "Line sensitivity 4 shows only crests; 30 every ripple."],
      spec: [["Rate", "2 × 2^(note / 12) ripples a second, note = strongest of the 12, held 0.3 s"], ["Strength", "Each source = that channel's RMS"], ["Surface", "Wave equation, 240 steps a second, absorbing rim"], ["Change", "Fixed ripple rate → the music's own pitch class"]] },
    { cell: "cell", float: true, sim: SIM, show: SHOW },
    (s, o, self, dt) => { let n = 0; for (let k = 1; k < 12; k++) if (s.chroma[k] > s.chroma[n]) n = k; self.hold = self.note === n ? 0 : (self.hold || 0) + dt; if (self.note === undefined || self.hold > 0.3) { self.note = n; self.hold = 0; }
      self.hz = 2 * Math.pow(2, self.note / 12); self.ph = ((self.ph || 0) + dt * self.hz * 6.2831853) % 6.2831853; const w = Math.sin(self.ph) * 0.9; return { sL: w * rms(s.L), sR: w * rms(s.R), walls: 0, mrows: 0 }; }, stepper(240)),
    TS({ name: "Type in the tank", rule: "on or off, the cover's colours", opts: OPTS.concat([["pitch", "Wall pitch (cells)", 1, 4, 1, 2]]),
      what: "One pixel is a point of a contour line on the water, and the track's title and running time stand in the tank as walls. Every dot of the Doto letters and the Rewind figures is a small post that the water cannot pass. The two stereo sources ripple as before, and the waves break around the letters, slip through the gaps between dots, and leave calm water in their lee, so the type is read both as solid posts and as the disturbance it causes. When the seconds change, a few posts move and the pattern behind them changes.",
      try: ["Look behind each letter (away from the sources): a calm shadow in the waves.", "Wall pitch 1 makes the posts touch into solid letters; 3 makes porous ones that the water leaks through.", "Pause the music: the water settles, and only the posts remain."],
      spec: [["Walls", "Every lit dot of the title and elapsed time is a cell held at zero height"], ["Sources", "As kept: left and right channels, 4 ripples a second"], ["Posts", "Drawn in the cover's lightest colour, 35 % ordered dither"], ["Precedent", "Ripple tanks with slits and barriers, the school demonstration of diffraction"]] },
    { cell: "cell", float: true, sim: SIM, show: SHOW },
    (s, o, self, dt) => { self.ph = ((self.ph || 0) + dt * 4 * 6.2831853) % 6.2831853; const w = Math.sin(self.ph) * 0.9, c = o.cell, cols = Math.ceil(self.c.width / c), rows = Math.ceil(self.c.height / c), I = trackInfo(s, self, dt), m = o.pitch;
      const mr = upMask(self, cols, rows, I, G => layout(G, I, [[{ k: "title", m }], [{ k: "time", m: m * 2 }]], { x: Math.floor(cols * 0.38), y: Math.floor(rows * 0.2), w: Math.floor(cols * 0.24), h: Math.floor(rows * 0.6) }, 6));
      return { sL: w * rms(s.L), sR: w * rms(s.R), walls: 1, mrows: mr }; }, stepper(240)));
}
