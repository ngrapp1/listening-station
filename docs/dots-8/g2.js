// Round 8, board 2: liquid and surface. Water over type, mercury, raking light, an oil film.
const DEMOS = [
  IS({ name: "Water over type", rule: "one source pixel per pixel, never blended",
    opts: [["depth", "Water depth", 2, 40, 1, 14], ["glint", "Glints", 0, 1, 0.05, 0.5]],
    what: "One pixel is still one dot of the type, seen through moving water. The track's title and running time lie on the bottom of a tank; on every bass hit a ripple rings out from a point on the surface, and a slow swell moves with the level. Each pixel shows the floor at a point shifted by the slope of the water above it, so the letters wobble, stretch and snap back sharp as the rings pass, and where a crest faces the light a single pixel flashes white. In silence the water stills and the type reads plainly.",
    try: ["Watch a ring cross the figures: they bend and come back sharp.", "Water depth 40 makes the letters swim far; 3 just shivers them.", "Glints 0 shows only the refraction; 1 sparkles on every crest."],
    spec: [["Surface", "Sum of rings from the last 16 bass hits (speed 0.25 H/s, decaying) plus a swell set by the 0.6 s level"], ["Refraction", "Source = pixel + surface slope × depth, rounded to a whole pixel"], ["Glint", "Lit white where the slope faces the light by more than 1 − glints × 0.4 (fixed per-pixel threshold)"], ["Scene", "Title and time in large dots on a dark tiled floor"]] },
  `uniform float rip[64], depth, glint;
  float hgt(vec2 p) { float h = 0.0, Hh = res.y; for (int i = 0; i < 16; i++) { vec4 r = vec4(rip[i * 4], rip[i * 4 + 1], rip[i * 4 + 2], rip[i * 4 + 3]); if (r.w <= 0.0) continue;
      float d = length(p - r.xy) / Hh, front = r.z * 0.25; h += r.w * sin((d - front) * 90.0) * exp(-abs(d - front) * 12.0) * exp(-r.z * 0.7); }
    return h + 0.15 * slow * sin(p.x / Hh * 9.0 + time * 0.7) * sin(p.y / Hh * 7.0 - time * 0.5); }
  void main() { vec2 p = vec2(PX) + 0.5; float h = hgt(p); vec2 g = vec2(hgt(p + vec2(1.0, 0.0)) - h, hgt(p + vec2(0.0, 1.0)) - h) * res.y / 30.0;
    vec3 col = sType(ivec2(floor(p + g * depth))); if (dot(normalize(g + 1e-5), normalize(vec2(-1.0, -1.0))) * length(g) > (1.0 - glint * 0.4) * 0.6 && hash(PX) < 0.5) col = INK;
    o = vec4(col, 1.0); }`,
  (s, o, self, dt, W, H) => { self.rp = self.rp || []; if (hitG(self, s, dt)) { self.rp.push({ x: Math.random() * W, y: Math.random() * H, a: 0, A: 0.5 + bass(s) }); if (self.rp.length > 16) self.rp.shift(); }
    self.rp.forEach(r => r.a += dt); const f = new Float32Array(64); self.rp.forEach((r, i) => f.set([r.x, r.y, r.a, r.A], i * 4)); return { rip: f, depth: o.depth, glint: o.glint }; }),

  IS({ name: "Mercury", rule: "any level, never blended",
    opts: [["blobs", "Pools", 2, 7, 1, 5], ["size", "Pool size", 0.05, 0.25, 0.01, 0.13]],
    what: "One pixel is a point on the surface of liquid metal. Pools of mercury drift over the minute spiral and merge and split; each pool's size is one register of the music. A pixel inside a pool shows the spiral reflected and bent by the pool's curved surface, taken from one source pixel and turned to silver at that pixel's level, so the moving spiral slides across the domes of metal. Where the surface faces the lamp a pixel is white, where two pools pinch together the rim is a one-pixel dark seam.",
    try: ["Bass makes the first pool swell; a cymbal-heavy passage swells the last.", "Pools 2 is two big drops; 7 a scatter that keeps merging.", "Look for the spiral's glowing comet tail curving across a pool."],
    spec: [["Pools", "Metaballs: field = Σ size² / distance², pool where ≥ 1; centres drift slowly"], ["Size", "Pool k = size × (0.4 + 1.2 × band group k)"], ["Reflection", "Source = pixel + surface normal × 12 % of the height; silver = brightest channel of the source"], ["Shading", "Silver level = 8 % + a sky term from the surface angle + the reflected spiral; white only where the surface faces the lamp almost exactly; dark rim where the field is 1 to 1.04"]] },
  `uniform float bl[21], nb;
  float F(vec2 p) { float f = 0.0; for (int i = 0; i < 7; i++) { if (float(i) >= nb) break; vec2 c = vec2(bl[i * 3], bl[i * 3 + 1]); float r = bl[i * 3 + 2]; vec2 d = p - c; f += r * r / max(dot(d, d), 1.0); } return f; }
  void main() { vec2 p = vec2(PX) + 0.5; float f = F(p); vec3 col;
    if (f >= 1.0) { vec2 n = vec2(F(p + vec2(1.0, 0.0)) - f, F(p + vec2(0.0, 1.0)) - f); float ln = length(n); n = ln > 0.0 ? n / ln : vec2(0.0); float tilt = clamp(ln * res.y * 0.3, 0.0, 1.0);
      vec3 sc = sSpiral(ivec2(floor(p - n * tilt * res.y * 0.12))); float v = max(sc.r, max(sc.g, sc.b)); vec3 N = vec3(-n * tilt, sqrt(max(0.0, 1.0 - tilt * tilt))); float lam = max(0.0, dot(N, normalize(vec3(-0.6, -0.6, 1.0))));
      col = INK * min(1.0, 0.05 + 0.5 * lam * lam * lam + 0.9 * v); if (lam > 0.985) col = INK; if (f < 1.04) col = gnd; }
    else col = sSpiral(PX);
    o = vec4(col, 1.0); }`,
  (s, o, self, dt, W, H) => { const f = new Float32Array(21); for (let i = 0; i < 7; i++) { const e = band(s.slow, (i + 0.5) / 7); f.set([W * (0.5 + 0.32 * Math.sin(s.time * (0.07 + 0.013 * i) + i * 1.9)), H * (0.5 + 0.3 * Math.cos(s.time * (0.06 + 0.011 * i) + i * 2.7)), H * o.size * (0.4 + 1.2 * e)], i * 3); } return { bl: f, nb: o.blobs }; }),

  IS({ name: "Raking light", rule: "any level, never blended",
    opts: [["relief", "Relief height", 0.5, 4, 0.1, 1.6], ["sweep", "Lamp speed", 0, 1, 0.05, 0.3]],
    what: "One pixel is a facet of an embossed surface. The title and running time are pressed up out of a sheet of paper, and a single low lamp rakes across it: the faces of the raised letters that turn toward the lamp catch the light, the faces turned away fall into shadow, and the flat paper holds a dim even grain. Nothing is drawn as outline; the letters exist only as light and shadow on their edges, the way a blind-embossed sleeve reads. The lamp circles slowly and swings further with the bass, so the letters seem to turn under it.",
    try: ["Watch a digit change: its edges light up and fall dark in new places.", "Relief 4 makes deep stamping with long shadows; 0.6 a faint impression.", "Lamp speed 0 holds the light; the bass still nudges it."],
    spec: [["Height", "The type mask, raised; each pixel compares its height with the pixel 2 × relief toward the lamp"], ["Light", "Higher than that neighbour: white; lower: off; level: paper grain (amber, fixed per-pixel threshold)"], ["Lamp", "Direction turns at the lamp speed plus 0.6 rad × bass"], ["Real", "Blind embossing under raking light"]] },
  `uniform float rel, la;
  float hgt(vec2 p) { return mk2(ivec2(floor(p / P))) > 0.6 ? 1.0 : 0.0; }
  void main() { vec2 p = vec2(PX) + 0.5, L = vec2(cos(la), sin(la)); float h = hgt(p), dh = h - hgt(p - L * 2.0 * rel), dh2 = h - hgt(p + L * 2.0 * rel); vec3 col;
    if (dh > 0.5) col = INK; else if (dh2 > 0.5) col = gnd; else col = hash(PX) < 0.18 + 0.1 * h ? AMBER * (0.35 + 0.15 * h) : gnd;
    o = vec4(col, 1.0); }`,
  (s, o, self, dt) => { self.la = (self.la || 0) + dt * o.sweep; return { rel: o.relief, la: self.la + self.bs * 0.6 }; }),

  IS({ name: "Oil on vinyl", rule: "on or off, six interference colours",
    opts: [["film", "Film thickness", 0.5, 4, 0.1, 1.6], ["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06]],
    what: "One pixel is a facet of the record, under a thin film of oil. Where a facet catches the lamp, it no longer glints white: it shows the colour that the film's thickness at that point reflects, the way oil on water or the surface of a CD shows bands of magenta, blue, green and gold. The film's thickness swirls slowly with the vinyl and thickens with the music's level, and the colour also depends on the facet's angle to the light, so the bowtie highlight becomes a band of shifting interference colours. Every lit pixel is one of six pure colours.",
    try: ["Watch the colours travel through the highlight as the film swirls.", "Film thickness 4 gives tight, busy fringes; 0.6 broad slow bands.", "Spin 0: the film still flows, the facets stand still."],
    spec: [["Film", "Thickness = noise on the turning disc × film × (0.6 + level)"], ["Colour", "Phase = thickness + angle to the lamp; six steps: magenta, violet, blue, teal, green, gold"], ["Facets", "As Sequin record: fixed sensitivity, glints in two bowtie highlights"], ["Real", "Thin-film interference"]] },
  `uniform float film, ang2;
  vec3 tf(float x) { int i = int(fract(x) * 6.0); return i == 0 ? vec3(0.85, 0.2, 0.7) : i == 1 ? vec3(0.45, 0.25, 0.95) : i == 2 ? vec3(0.15, 0.45, 1.0) : i == 3 ? vec3(0.1, 0.85, 0.8) : i == 4 ? vec3(0.35, 0.9, 0.3) : vec3(1.0, 0.75, 0.2); }
  void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d), phi = atan(d.y, d.x); vec3 col = gnd;
    if (r < R && r > R * 0.4) { float ca = cos(ang2), sa = sin(ang2); vec2 rd = vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y); float h = hash(ivec2(floor(rd))); bool land = int(r) % 3 == 0;
      float m = 0.35 + 0.65 * loud((R - r) / (R * 0.6)), w = width * (0.6 + 0.9 * slow), g1 = bowS(phi, 0.9, w), g2 = bowS(phi, -0.7, w * 0.6), th = fbm(rd / R * 3.0 + time * 0.02) * film * (0.6 + level);
      if (!land && h < g1 * g1 * m) col = tf(th + phi * 0.3); else if (!land && h < g2 * g2 * m * 0.8) col = tf(th + phi * 0.3 + 0.5); }
    else if (r <= R * 0.38 && r > R * 0.035) col = mk(PX / int(P)) > 0.6 ? gnd : AMBER * 0.38;
    o = vec4(col, 1.0); }`,
  (s, o, self, dt) => { self.a2 = ((self.a2 || 0) + dt * o.spin * 3.4907) % 6.2831853; return { film: o.film, ang2: self.a2 }; }),
];
