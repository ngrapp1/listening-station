// Round 8, board 1: glass. A lens, fluted glass, a marble, drops on the screen.
const DEMOS = [
  IS({ name: "Lens", rule: "one source pixel per channel, never blended",
    opts: [["size", "Lens size", 0.08, 0.35, 0.01, 0.18], ["disp", "Colour fringe", 0, 0.04, 0.002, 0.012]],
    what: "One pixel is still one pixel of the record, but under the lens it is a different one. A thick round lens drifts slowly over the Sequin record and its printed label, and everything under it is magnified the way glass magnifies: strongest at the centre, compressing toward the edge. Each screen pixel shows exactly one pixel of the record behind, so the facets and the print swell up crisp, never blurred; at the rim the three colours are taken from three slightly different places, splitting white glints into red, green and blue fringes as real glass does. The lens swells with the bass.",
    try: ["Watch the label print pass under the lens: the letters swell and stay sharp.", "Colour fringe 0.04 makes a cheap magnifier; 0 a perfect one.", "Up close at the rim: single pixels of pure red, green and blue where white was."],
    spec: [["Mapping", "Source = centre + offset × (0.5 + 0.5 × (r / R)²): 2× at the centre, 1× at the rim"], ["Fringe", "Red from offset × (1 + fringe), blue from × (1 − fringe), green unshifted"], ["Edge", "A one-pixel dark rim and a highlight arc at upper left"], ["Size", "Radius = size × screen height × (1 + 0.6 × bass)"]] },
  `uniform vec2 lc; uniform float lr, disp;
  void main() { ivec2 p = PX; vec2 d = vec2(p) + 0.5 - lc; float r = length(d) / lr; vec3 col;
    if (r < 1.0) { float k = 0.5 + 0.5 * r * r; col = vec3(sRecord(ivec2(floor(lc + d * k * (1.0 + disp)))).r, sRecord(ivec2(floor(lc + d * k))).g, sRecord(ivec2(floor(lc + d * k * (1.0 - disp)))).b);
      if (length(d) > lr - 1.0) col = gnd; else if (abs(length(d) - lr * 0.9) < 0.6 && d.x < -lr * 0.2 && d.y < -lr * 0.2) col = INK; }
    else col = sRecord(p);
    o = vec4(col, 1.0); }`,
  (s, o, self, dt, W, H) => ({ lc: [W * (0.5 + 0.22 * Math.sin(s.time * 0.11)), H * (0.5 + 0.2 * Math.cos(s.time * 0.08))], lr: H * o.size * (1 + 0.6 * self.bs), disp: o.disp })),

  IS({ name: "Fluted glass", rule: "one source pixel per pixel, never blended",
    opts: [["flute", "Flute width (px at 1080)", 6, 60, 1, 18], ["power", "Glass power", 0.5, 4, 0.1, 2.2]],
    what: "One pixel is still one pixel of the minute spiral, seen through reeded glass. The screen is covered by vertical flutes; each flute is a half-cylinder that shows a squeezed copy of a wider strip of what lies behind it, so the spiral breaks into a sequence of narrow, slightly offset slices, exactly as a room breaks up behind a fluted shower door. The glass power breathes with the music, so loud passages fracture the spiral further, quiet ones let it come together. A one-pixel dark line marks each flute's edge, and a faint highlight runs down each flute's crest.",
    try: ["Glass power 0.5 is nearly clear glass; 4 turns the spiral into vertical slivers.", "Flute width 60 makes big ribs you can count; 8 a fine reeding.", "Look at the needle: its comet tail repeats across several flutes."],
    spec: [["Flute", "Each column within a flute maps to the flute centre + offset × (power + level)"], ["Edges", "One dark column per flute; a highlight column at one third"], ["Scene", "Minute spiral, one turn per minute"], ["Real", "Reeded (fluted) glass"]] },
  `uniform float F, pw;
  void main() { ivec2 p = PX; int Fi = int(F), f0 = (p.x / Fi) * Fi, k = p.x - f0; float u = (float(k) + 0.5) / F - 0.5, c = float(f0) + F * 0.5;
    vec3 col = sSpiral(ivec2(floor(c + u * F * pw + 0.5 * F * sin(float(f0) * 0.013)), p.y));
    if (k == 0) col = gnd; else if (k == Fi / 3 && hash(p) < 0.5) col = max(col, INK * 0.2);
    o = vec4(col, 1.0); }`,
  (s, o, self) => ({ F: px1080(self.c, o.flute), pw: o.power + s.slowLevel * 1.2 })),

  IS({ name: "Marble", rule: "one source pixel per pixel, never blended",
    opts: [["size", "Marble size", 0.04, 0.2, 0.005, 0.1], ["roll", "Rolling speed", 0, 1, 0.05, 0.4]],
    what: "One pixel is still one pixel of the record, seen through a glass marble rolling over it. As in a real marble, everything behind it appears inside it upside down and drawn in from a wide angle, so the record's label and its print, the grooves and the glints are all there in miniature, inverted, and they slide the opposite way as the marble moves. A single pixel of specular highlight sits at upper left, the edge is a one-pixel dark line, and below the marble its shadow removes two thirds of the pixels behind it.",
    try: ["Let the marble roll over the label: the title appears inside it upside down.", "Marble size 0.2 is a crystal ball; 0.05 a bead.", "Rolling speed 0 parks it; the glints inside still move with the music."],
    spec: [["Inside", "Source = centre − direction × size × 2.6 × (1 + 0.6 × (1 − √(1 − r²))): inverted wide-angle view"], ["Highlight", "One small disc at (−0.38, −0.42) of the radius"], ["Shadow", "An ellipse below right where only a third of the pixels behind are lit (fixed per pixel)"], ["Scene", "Record and printed label"]] },
  `uniform vec2 mc; uniform float mr;
  void main() { ivec2 p = PX; vec2 d = vec2(p) + 0.5 - mc; float r = length(d) / mr; vec3 col;
    if (r < 1.0) { float z = sqrt(1.0 - r * r); vec2 n = d / mr; col = sRecord(ivec2(floor(mc - n * mr * 2.6 * (1.0 + 0.6 * (1.0 - z)))));
      if (length(n - vec2(-0.38, -0.42)) < 0.07) col = INK; if (r > 1.0 - 1.0 / mr) col = gnd; }
    else { vec2 sd = vec2(p) + 0.5 - (mc + vec2(mr * 0.35, mr * 1.05)); col = (sd.x * sd.x) / (mr * mr * 0.8) + (sd.y * sd.y) / (mr * mr * 0.07) < 1.0 && hash(p) > 0.33 ? gnd : sRecord(p); }
    o = vec4(col, 1.0); }`,
  (s, o, self, dt, W, H) => { self.rt = (self.rt || 0) + dt * o.roll; return { mc: [W * (0.5 + 0.17 * Math.sin(self.rt * 0.7)), H * (0.5 + 0.17 * Math.sin(self.rt * 1.1 + 1))], mr: H * o.size }; }),

  IS({ name: "Droplets", rule: "one source pixel per pixel, never blended",
    opts: [["size", "Drop size", 0.01, 0.06, 0.002, 0.03], ["dry", "Drying time (s)", 2, 20, 1, 8]],
    what: "One pixel is still one pixel of the record, seen through drops of water on the screen. A drop lands on every bass hit, somewhere on the glass; each drop is a tiny lens, so inside it the record shows magnified and upside down, as the world does in a raindrop on a window. Drops slide slowly down, shrink as they dry and vanish. Each has a one-pixel dark rim along its lower right and a single-pixel highlight at its upper left. On a busy track the glass fills with lenses; in a quiet passage it dries clear.",
    try: ["A track with a strong kick: watch the glass fill, then let a quiet passage dry it.", "Drop size 0.06 makes big lenses with readable upside-down print inside.", "Drying 20 s keeps a crowd of drops on the glass."],
    spec: [["Drop", "Inside: source = centre − offset × 1.5 (inverted, magnified 1.5×)"], ["Life", "Lands on a bass hit, slides down 1 % of the height a second, shrinks to nothing over the drying time; at most 24"], ["Edge", "One dark pixel ring on the lower right half, one highlight pixel cluster upper left"], ["Scene", "Record and printed label"]] },
  `uniform float drops[96];
  void main() { ivec2 p = PX; vec3 col = sRecord(p);
    for (int i = 0; i < 24; i++) { vec4 q = vec4(drops[i * 4], drops[i * 4 + 1], drops[i * 4 + 2], drops[i * 4 + 3]); if (q.z < 1.0) continue; vec2 d = vec2(p) + 0.5 - q.xy; float r = length(d);
      if (r < q.z) { col = sRecord(ivec2(floor(q.xy - d * 1.5))); if (r > q.z - 1.0 && d.x + d.y > 0.0) col = gnd; if (length(d + q.z * 0.45) < max(0.8, q.z * 0.12)) col = INK; } }
    o = vec4(col, 1.0); }`,
  (s, o, self, dt, W, H) => { self.dr = self.dr || []; if (hitG(self, s, dt) && self.dr.length < 24) self.dr.push({ x: Math.random() * W, y: Math.random() * H * 0.9, r: H * o.size * (0.5 + Math.random()), a: 0 });
    self.dr.forEach(d => { d.a += dt; d.y += dt * H * 0.01; }); self.dr = self.dr.filter(d => d.a < o.dry && d.y < H); const f = new Float32Array(96); self.dr.forEach((d, i) => { f.set([d.x, d.y, d.r * (1 - d.a / o.dry), 1], i * 4); });
    return { drops: f }; }),
];
