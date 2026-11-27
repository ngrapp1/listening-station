// Round 8, board 3: space. Lenticular, the record in perspective, two-layer parallax.
const DEMOS = [
  IS({ name: "Lenticular", rule: "one source pixel per lens, never blended",
    opts: [["lens", "Lens width (px)", 2, 12, 1, 4], ["tilt", "Tilt swing", 0, 1, 0.05, 0.7]],
    what: "One pixel is one strip under a lenticular lens, and the screen holds two pictures at once. As on a lenticular postcard, the screen is covered with vertical lenses; under each lens, alternate strips belong to two different pictures, the record and the track's title and time. The lens shows you only one strip at a time, magnified across its whole width, and which strip depends on the viewing angle. Here the angle sways slowly and leans with the bass, so the screen tips between the record and the readout, and at the crossing both show in alternate lenses, as the cheap postcards do.",
    try: ["Watch the flip: a bass hit can tip it from the record to the title.", "Lens width 2 keeps detail; 12 makes the coarse ribs of a real postcard.", "Tilt swing 0 holds one view; the bass alone still nudges it."],
    spec: [["Lens", "Width N pixels; every pixel under it shows the source column lens start + view"], ["Views", "N views; the first half show the record, the second half the title and time"], ["Angle", "View = (sin of slow time × swing + bass × 0.6), mapped across the N views"], ["Real", "Lenticular printing"]] },
  `uniform float N, view;
  void main() { ivec2 p = PX; int Ni = int(N), x0 = (p.x / Ni) * Ni, v = clamp(int(floor(view + float(p.x / Ni % 2) * 0.5 * fract(view))), 0, Ni - 1); ivec2 q = ivec2(x0 + v, p.y);
    vec3 col = v < Ni / 2 ? sRecord(q) : sType(q); if (p.x - x0 == Ni - 1 && Ni > 3) col *= 0.0; o = vec4(col, 1.0); }`,
  (s, o, self) => { const N = o.lens, t = Math.sin(s.time * 0.25) * o.tilt + self.bs * 0.6; return { N, view: Math.max(0, Math.min(N - 0.001, (t * 0.5 + 0.5) * N)) }; }),

  IS({ name: "Record in perspective", rule: "on or off, two inks",
    opts: [["tilt", "Viewing angle (°)", 20, 75, 1, 58], ["sway", "Camera sway", 0, 1, 0.05, 0.4]],
    what: "One pixel is still one facet of the vinyl, but the record is seen from the side, lying on its platter. Every screen pixel is traced back to the point of the tilted disc it looks at, so the facets and the printed label are foreshortened into an ellipse, closer parts larger than far ones, without any pixel being drawn larger or blended. Below the near edge, the record's thickness and the platter rim show as a few rows of pixels. The highlight moves as the camera sways, because a glint depends on where you stand.",
    try: ["Viewing angle 75 is almost edge-on: the label print becomes a narrow band you can still read.", "Viewing angle 25 is nearly top-down, as the other studies.", "Camera sway 1 rocks the view with the music."],
    spec: [["Projection", "Disc x = screen x × scale, disc y = screen y ÷ cos(angle) × scale, scale = 1 + y × sin(angle) × 0.35 / height (nearer = larger)"], ["Facets", "Looked up on the disc, so they foreshorten exactly as the grooves do"], ["Rim", "Thickness 1.2 % of the height × sin(angle), dim ink"], ["Glint", "The bowtie highlight's angle shifts with the camera"]] },
  `uniform float tl, sw;
  void main() { vec2 sp = vec2(PX) + 0.5 - res * vec2(0.5, 0.55); float t = tl, sc = 1.0 + sp.y * sin(t) * 0.35 / res.y; vec2 d = vec2(sp.x * sc, sp.y / cos(t) * sc); vec3 col = sRecordAt(d, PX, sw);
    float R = floor(res.y * 0.47); vec2 d2 = vec2(sp.x * sc, (sp.y - res.y * 0.012 * sin(t) * 2.0) / cos(t) * sc); if (length(d) >= R && length(d2) < R && sp.y > 0.0) col = INK * 0.22;
    o = vec4(col, 1.0); }`,
  (s, o, self) => ({ tl: (o.tilt + 6 * o.sway * Math.sin(s.time * 0.13) + 3 * self.bs) * Math.PI / 180, sw: o.sway * 0.4 * Math.sin(s.time * 0.13) })),

  IS({ name: "Parallax", rule: "any level, never blended",
    opts: [["depth", "Depth", 0, 1, 0.05, 0.5], ["pitch", "Hole pitch (px at 1080)", 3, 14, 1, 6]],
    what: "One pixel is a hole in a plate held in front of the minute spiral, with a drift of dust between them. As your viewpoint sways, the three layers slide against each other by different whole numbers of pixels: the plate most, the dust less, the spiral least. Nothing is scaled or blurred, yet the screen gains depth, because the eye reads the different speeds as distance. The sway is slow and leans with the bass, like someone shifting in their chair.",
    try: ["Depth 1 makes the plate float well in front; 0 flattens the layers together.", "Hole pitch 3 is a fine screen in front; 12 a perforated sheet you look through.", "Watch the dust: it moves at its own speed between the two."],
    spec: [["Layers", "Plate shifts by 2.4 × sway, dust by 1.4 ×, spiral by 1 × (whole pixels)"], ["Sway", "Circle of 2 % of the height × depth over 25 s, plus the bass"], ["Plate", "Square holes, 1 px (2 × 2 from pitch 6), only the spiral and dust through them"], ["Dust", "A sparse fixed field of single motes, dim"]] },
  `uniform vec2 sw; uniform float Pp;
  void main() { ivec2 p = PX, a = ivec2(floor(sw * 2.4)), b = ivec2(floor(sw * 1.4)), c = ivec2(floor(sw)); int Pi = int(Pp), sz = Pi >= 6 ? 2 : 1; ivec2 q = (p + a + 8192 * Pi) % Pi; vec3 col = gnd;
    if (q.x < sz && q.y < sz) { col = sSpiral(p + c); if (hash((p + b) / 3) < 0.004) col = max(col, INK * 0.5); }
    o = vec4(col, 1.0); }`,
  (s, o, self, dt, W, H) => { const r = H * 0.02 * o.depth * 3; return { Pp: px1080(self.c, o.pitch), sw: [Math.sin(s.time * 0.25) * r + self.bs * r, Math.cos(s.time * 0.21) * r * 0.6] }; }),
];
