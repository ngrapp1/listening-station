// Board: Spectrogram terrain (round 7 keep), refined
{ const SIM = `void main() { if (init > 0.5) { o = vec4(0.0); return; } o = G.y == 0 ? vec4(band((float(G.x) + 0.5) / sres.x), 0.0, 0.0, 1.0) : old(ivec2(0, -1)); }`;
  const HH = `uniform float levels, cell, P;
    float Hh(vec2 p) { vec2 q = p / cell - 0.5; ivec2 i = ivec2(floor(q)); vec2 f = fract(q); ivec2 S = ivec2(sres) - 1;
      float a = texelFetch(prev, clamp(i, ivec2(0), S), 0).r, b = texelFetch(prev, clamp(i + ivec2(1, 0), ivec2(0), S), 0).r, c = texelFetch(prev, clamp(i + ivec2(0, 1), ivec2(0), S), 0).r, d = texelFetch(prev, clamp(i + ivec2(1, 1), ivec2(0), S), 0).r;
      return mix(mix(a, b, f.x), mix(c, d, f.x), f.y); }
    vec3 printed(vec3 col) { float v = mk(PX / int(P)); return v > 0.6 ? kl : v > 0.1 && black < 0.5 ? kl * 0.075 : col; }`;
  const steps = (dt, s, o, self) => { self.acc += dt * Math.floor(self.c.height / o.cell) / o.hist; const n = Math.min(8, Math.floor(self.acc)); self.acc -= n; return n; };
  const FREQ = [["40", 0], ["160", 0.2312], ["640", 0.4624], ["2.5K", 0.6936], ["10K", 0.9248]];
  const keep = DEMOS[2]; keep.name += " (as kept)";
  const OPTS = [["levels", "Contour lines", 4, 40, 1, 14], ["hist", "Seconds shown", 5, 60, 1, 20], ["cell", "Survey grid (px)", 4, 16, 1, 8], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]];
  DEMOS.length = 0; DEMOS.push(keep,
    TS({ name: "Annotated terrain", rule: "on or off, the cover's colours", opts: OPTS,
      what: "Spectrogram terrain with its axes printed, so the landscape can be read as the music it is. One pixel is a point of a contour or a dot of print. Along the bottom, frequencies are printed at their places, 40 Hz to 10 kHz; up the left side, time is marked in seconds before now; every fifth contour is an index line in the cover's lightest colour. The title and the running time sit in a box at the top left. You can point at a ridge and say: that is the bass line, eight seconds ago.",
      try: ["Find the kick drum: short ridges across the far left, spaced by the beat.", "Seconds shown 60: the time marks spread to -10, -20, -30 s.", "Print pitch 3 for reading from the chair."],
      spec: [["Axes", "Frequency labels at their log positions; time ticks every 5 s (every 10 s from 30 s shown)"], ["Index", "Every 5th contour in the lightest cover colour"], ["Box", "Title, elapsed, remaining"], ["Kept", "Survey grid, scrolling history and tints as round 7"]] },
    { cell: "cell", sim: SIM, show: HH + `void main() { vec2 p = vec2(G) + 0.5; float h = Hh(p), a = floor(h * levels), b = floor(Hh(p + vec2(1.0, 0.0)) * levels), c = floor(Hh(p + vec2(0.0, 1.0)) * levels);
      int idx = int(max(a, max(b, c))); o = vec4(printed(a != b || a != c ? (idx % 5 == 0 ? kl : stop(int(clamp(h * 3.6 - 0.2, 0.0, 3.0)))) : gnd), 1.0); }` },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt), step = o.hist > 30 ? 10 : 5;
      return { P, mrows: upMask(self, cols, rows, I, G => { FREQ.forEach(([t, f]) => { const p = textPat(t + (f === 0 ? " HZ" : "")); G.put(p, Math.max(2, Math.round(f * cols)), rows - 14, 1); });
          for (let sec = step; sec < o.hist; sec += step) { const y = Math.round(rows - sec / o.hist * rows), p = textPat("-" + sec + " S"); G.put(p, 3, y - 5, 1); for (let i = 0; i < 4; i++) G.a[y * cols + i] = 2; }
          layout(G, I, [[{ k: "title", m: 1 }], [{ k: "time", m: 2 }, { k: "left", m: 1, al: "r" }]], { x: 40, y: 4, w: Math.floor(cols * 0.3), h: 30 }, 2); }, String(o.hist)) }; }, steps),
    TS({ name: "Hachures", rule: "on or off, the cover's colours", opts: OPTS.slice(1).concat([["spacing", "Stroke spacing (px)", 3, 10, 1, 4]]),
      what: "Spectrogram terrain drawn the way maps were drawn before contours: in hachures, short strokes laid down the slope, thick and close where the ground is steep, absent on the flats. One pixel is part of a stroke. A sudden loud event is a steep cliff of dense strokes, a sustained tone a ridge with strokes running off both sides, silence a blank plain. The strokes are tinted by height in the cover's colours, and the axes are printed as on Annotated terrain.",
      try: ["Compare with the contour versions: the same music reads as engraving.", "Stroke spacing 3 makes dense dark slopes; 8 an open, airy texture.", "A drum hit appears as a short horizontal cliff."],
      spec: [["Stroke", "Pixels on lines along the slope direction, spacing set by the slider, dashes as long as the slope is steep"], ["Steepness", "Gradient of the interpolated height field; flats below 0.6 % per pixel are empty"], ["Tint", "Four steps by height"], ["Real", "Lehmann hachures, 18th-19th century relief mapping"]] },
    { cell: "cell", sim: SIM, show: HH + `uniform float spacing;
      void main() { vec2 p = vec2(G) + 0.5; float h = Hh(p); vec2 g = vec2(Hh(p + vec2(1.0, 0.0)) - Hh(p - vec2(1.0, 0.0)), Hh(p + vec2(0.0, 1.0)) - Hh(p - vec2(0.0, 1.0))) * 0.5; float st = length(g) * 160.0; vec3 col = gnd;
        if (st > 1.0) { vec2 dir = g / length(g), pp = vec2(-dir.y, dir.x); float across = mod(dot(p, pp), spacing), along = mod(dot(p, dir), spacing * 2.0); if (across < 1.0 && along < min(spacing * 2.0, st * 0.5)) col = stop(int(clamp(h * 3.6 - 0.2, 0.0, 3.0))); }
        o = vec4(printed(col), 1.0); }` },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt), step = o.hist > 30 ? 10 : 5;
      return { P, spacing: o.spacing, levels: 14, mrows: upMask(self, cols, rows, I, G => { FREQ.forEach(([t, f]) => { const p = textPat(t + (f === 0 ? " HZ" : "")); G.put(p, Math.max(2, Math.round(f * cols)), rows - 14, 1); });
          for (let sec = step; sec < o.hist; sec += step) { const y = Math.round(rows - sec / o.hist * rows), p = textPat("-" + sec + " S"); G.put(p, 3, y - 5, 1); }
          layout(G, I, [[{ k: "title", m: 1 }], [{ k: "time", m: 2 }]], { x: 40, y: 4, w: Math.floor(cols * 0.3), h: 30 }, 2); }, String(o.hist)) }; }, steps));
}
