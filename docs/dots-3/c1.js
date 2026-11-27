// Round 3, board 1: the kept studies, coloured by the cover.
const DEMOS = [
  CS({ name: "Marbled pressing", rule: "on or off, the cover's colours",
    opts: [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22], ["marble", "Marbling scale", 1, 12, 0.5, 4]],
    what: "Sequin record, pressed in coloured wax. The record is a marbled pressing in the cover's three main colours, and the marbling is fixed in the wax, so it turns with the record. You only see it where the light falls: the wide highlight shows the wax colour under it, the narrow one is the lamp itself in the cover's lightest colour. The label is the cover reduced to its own four colours.",
    try: ["Press C to change the cover and watch the same record become a different pressing.", "Spin at 0: a still record. Raise it slowly: the marbling passes through the highlight like a real splatter pressing.", "Marbling 1 is two or three big swirls; 12 is a fine speckle."],
    spec: [["Wax", "Fixed noise on the turning record chooses one of the three main cover colours per facet"], ["Facet", "A fixed hash of the pixel's place on the record, as in round 2"], ["Label", "Each pixel is the cover colour closest in hue to the cover at that place"], ["Built on", "Sequin record (kept)"]] },
  { show: `uniform float ang, width, marble;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d); vec3 col = gnd;
      if (r < R && r > R * 0.36) {
        float ca = cos(ang), sa = sin(ang); vec2 rd = vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y); ivec2 q = ivec2(floor(rd));
        float h = hash(q), phi = atan(d.y, d.x), u = (R - r) / (R * 0.64);
        bool land = int(r) % 3 == 0; float w = width * (0.4 + 0.9 * slow), m = 0.35 + 0.65 * loud(u);
        float g1 = max(0.0, 1.0 - abs(sin(phi - 0.9)) / w), g2 = max(0.0, 1.0 - abs(sin(phi + 0.7)) / (w * 0.6));
        float mb = fbm(rd / R * marble + 11.0); vec3 wax = mb < 0.44 ? k1 : mb < 0.56 ? k2 : k3;
        if (!land && h < g1 * g1 * m) col = wax; else if (!land && h < g2 * g2 * m * 0.8) col = kl;
      } else if (r <= R * 0.34 && r > 5.0) { if (bayer(PX) < 0.25 + 0.3 * slow) col = near(cov(d / (R * 0.68) + 0.5)); }
      o = vec4(col, 1.0); }` }, (s, o, self, dt) => { self.ang = ((self.ang || 0) + dt * o.spin * 3.4907) % 6.2831853; return { ang: self.ang }; }),

  CS({ name: "Tinted relief", rule: "on or off, the cover's colours",
    opts: [["levels", "Contour lines", 6, 60, 1, 22], ["fill", "Tint between lines", 0, 0.6, 0.01, 0.1]],
    what: "Contour map with a mapmaker's height tints. The eight hills of the spectrum are drawn as contour lines, and each line takes its colour from its height: the cover's darkest colour in the valleys, its lightest on the summits. Between the lines a thin, fixed scatter of pixels in the same tint shades the slopes, the way printed maps tint land by altitude.",
    try: ["A loud passage pushes a hill up through the colours; watch its summit change tint.", "Tint between lines at 0 is pure line work. At 0.4 the hills become soft coloured bodies.", "Change the cover (C): the same terrain in a different atlas."],
    spec: [["Height tint", "Four steps, the cover's colours sorted from dark to light"], ["Fill", "A fixed per-pixel threshold, so the shading never shimmers"], ["Built on", "Contour map (kept)"]] },
  { show: `uniform float levels, fill;
    float H(vec2 p) { vec2 uv = p / res.y; float a = res.x / res.y, h = 0.15 * uv.y;
      for (int i = 0; i < 8; i++) { float fi = float(i); vec2 c = vec2(a * (fi + 0.5) / 8.0 + 0.05 * sin(time * 0.07 + fi * 2.1), 0.5 + 0.28 * sin(time * 0.05 + fi * 1.3));
        vec2 d = uv - c; h += (0.15 + sband((fi + 0.5) / 8.0)) * exp(-dot(d, d) * 14.0); }
      return h; }
    void main() { vec2 p = vec2(PX); float h = H(p), a = floor(h * levels), b = floor(H(p + vec2(1.0, 0.0)) * levels), c = floor(H(p + vec2(0.0, 1.0)) * levels);
      bool on = a != b || a != c; vec3 t = stop(int(clamp(h * 3.6 - 0.3, 0.0, 3.0)));
      o = vec4(on || hash(PX) < fill * clamp(h, 0.0, 1.0) ? t : gnd, 1.0); }` }),

  CS({ name: "Coloured shadows", rule: "any level, never blended",
    opts: [["pitch", "Pin spacing (px)", 14, 48, 1, 26], ["glow", "Lamp light", 0.1, 1.2, 0.05, 0.7]],
    what: "Pin shadows under three lamps, one in each of the cover's main colours, circling at different speeds. Where all three reach the plate their light adds up. Every pin casts three shadows, and each shadow is missing only one lamp, so it shows the sum of the other two. This is what really happens under coloured lights: the shadows are where the colour is. Pin height follows the spectrum, so loud bands throw long coloured shadows.",
    try: ["Find a pin with three shadows of three different colours, and the darker patch where two shadows cross.", "Change the cover: the lamps change, and so does the colour of the plate where they overlap.", "Lamp light down to 0.2 for a night version."],
    spec: [["Lamps", "Three, in the cover's three main colours, on slow separate orbits"], ["Shadow", "A 1-pixel line away from each lamp; that lamp's light is removed there, nothing else"], ["Level", "The plate has a level per pixel; neighbouring pixels are never averaged"], ["Built on", "Pin shadows (kept)"]] },
  { show: `uniform float pitch, glow;
    void main() { vec2 p = vec2(PX) + 0.5; float P = pitch; vec3 col = vec3(0.0); ivec2 cell = ivec2(floor(p / P)); bool head = false;
      for (int L = 0; L < 3; L++) { float fl = float(L);
        vec2 lamp = res * vec2(0.5 + 0.38 * sin(time * (0.13 - 0.03 * fl) + fl * 2.1), 0.5 + 0.34 * cos(time * (0.1 + 0.02 * fl) + fl * 1.7));
        float dl = length(p - lamp) / res.y; bool sh = false;
        for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { vec2 pin = floor((vec2(cell + ivec2(i, j)) + 0.5) * P) + 0.5;
          float hgt = sband(clamp(pin.x / res.x, 0.0, 1.0)); vec2 dir = normalize(pin - lamp + 0.001);
          float len = min(1.9 * P, hgt * P * 2.2 * (0.4 + length(pin - lamp) / res.y)); vec2 v = p - pin; float t = clamp(dot(v, dir), 0.0, len);
          if (len > 0.5 && length(v - dir * t) < 0.5) sh = true; if (ivec2(p) == ivec2(pin)) head = true; }
        if (!sh) col += (L == 0 ? k1 : L == 1 ? k2 : k3) * glow * (0.05 + 0.5 * exp(-dl * dl * 3.0)); }
      o = vec4(head ? kl : min(col, vec3(1.0)), 1.0); }` }),

  CS({ name: "Mineral frost", rule: "on or off, the cover's colours",
    opts: [["rate", "Growth", 0.02, 1, 0.01, 0.35], ["turn", "Wander and fork", 0, 1, 0.01, 0.12], ["branch", "Side shoots", 0, 0.05, 0.0005, 0.002], CELL],
    what: "Frost that keeps a record of the song's dynamics in colour. The crystal grows from one pixel, only from its tips, exactly as in round 2. New here: each pixel keeps the colour of the moment it froze. Growth during quiet music is in the cover's darkest colour, growth during loud music in its lightest, so the finished crystal is banded like agate, and you can read the song's loud and quiet stretches outward from the centre. The newest growth glows in the lightest colour for a few seconds.",
    try: ["Let it run through a verse and a chorus, then look for the band where the chorus began.", "Press 0 to restart the song and the crystal.", "On a new track the crystal starts again in the new cover's colours."],
    spec: [["Colour", "Loudness (0.6 s average) when the pixel froze, in four steps"], ["Rule", "Round 2's frost: tips carry on, veer by 45°, or fork; a tip that meets a branch stops"], ["Never melts", "A frozen pixel keeps its place and its colour"], ["Built on", "Frost (kept)"]] },
  { cell: "cell", show: `uniform float cell; void main() { vec4 c = texelFetch(prev, G / int(cell), 0); o = vec4(c.r > 0.5 ? (c.g > 0.02 ? kl : stop(int(c.a * 3.999))) : gnd, 1.0); }`, sim: FROST }, () => ({ disc: 0, prog: 1 }), stepper(60)),

  CS({ name: "Pigment", rule: "on or off, the cover's colours",
    opts: [["dens", "Density", 0.2, 3, 0.1, 1.3]],
    what: "Dust spectrum, where a pixel's colour says how loud it has to be before that pixel joins. Every pixel has a fixed threshold, as before. Pixels with low thresholds, which light first, are the cover's darkest colour; pixels that only light at the peaks are its lightest. So a quiet band is a small, deep-coloured cloud, and a loud one grows a pale, sparkling crown. Nothing changes colour, ever: pixels only join and leave.",
    try: ["Up close, pick one pixel: it always has the same colour and always joins at the same loudness.", "From the chair the cloud's heart is dark and saturated and its loud edges are light.", "Density 3 is nearly solid colour; 0.3 is a few sparks."],
    spec: [["Colour", "Set by the pixel's own threshold, in four steps; fixed for good"], ["Columns", "64 log bands, 40 Hz to 16 kHz"], ["Horizon", "One line in the cover's lightest colour"], ["Built on", "Dust spectrum (kept)"]] },
  { show: `uniform float dens;
    void main() { vec2 uv = (vec2(PX) + 0.5) / res; float y = abs(uv.y - 0.5) * 2.0, e = sband(uv.x), n = band(uv.x), h = hash(PX);
      float d = pow(e, 1.5) * exp(-y * 3.5 / (0.15 + n)) * dens;
      o = vec4(h < d ? (y < 0.012 ? kl : stop(int(min(3.0, h * 5.0)))) : gnd, 1.0); }` }),

  CS({ name: "Dyed spiral", rule: "on or off, the cover's colours",
    opts: [["pitch", "Groove spacing (px)", 3, 12, 1, 5], ["dye", "Dye: 0 loudness, 1 cover", 0, 1, 1, 1]],
    what: "Whole-song spiral, dyed. The song is one groove from the outer edge to the label, and the groove is as thick as the music was loud. With the dye set to cover, each stretch of groove takes the cover's colour at that place, so the cover's colours surface slowly through the record as the song plays, drawn by the song's own loudness. With the dye set to loudness, quiet grooves are the dark colour and loud ones the light. The groove still to come is a faint dotted line.",
    try: ["Leave it for a whole song. It is a clock you do not have to read: the coloured part is what you have heard.", "Switch the dye between 1 and 0.", "Groove spacing 3 is a dense disc; 10 to 12 is a few wide rings."],
    spec: [["Groove", "One spiral; thickness in whole pixels from the loudness at that moment"], ["Cover dye", "The cover reduced to 8 × 8 colours, then to the nearest of its four palette colours"], ["Live audio", "The loudness of the part still to come is not known, so it is drawn only as the dotted line"], ["Built on", "Whole-song spiral (kept)"]] },
  { show: `uniform float pitch, dye;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d), R0 = floor(res.y * 0.46), R1 = floor(res.y * 0.12); vec3 col = gnd;
      if (r < R0 + pitch && r > R1 - pitch) { float a = fract(atan(d.x, -d.y) / 6.2831853), turns = (R0 - R1) / pitch;
        float s = (R0 - r) / pitch - a, n = floor(s + 0.5), off = abs(s - n) * pitch, u = (n + a) / turns, now = time / max(dur, 1.0);
        if (u >= 0.0 && u <= 1.0) { float l = loud(u);
          if (u <= now) { if (off < 0.5 + l * (pitch - 2.0) * 0.5) col = now - u < 0.002 ? kl : dye > 0.5 ? near(cov(d / (2.0 * R0) + 0.5)) : pick(l, bayer(PX)); }
          else if (off < 0.5 && hash(PX) < 0.14) col = q0; } }
      o = vec4(col, 1.0); }` }),
];
