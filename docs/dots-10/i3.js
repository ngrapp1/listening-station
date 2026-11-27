// Round 10, board 3: finishes. The instrument's materials, each made of single pixels: brushed steel and engraving, foil and lume, letterpress on paper, holographic foil.
// Note: the page draws in standard dynamic range; HDR peak light (for glints and lume) is not available to a browser canvas, so judge relative brightness only.
const FIN_MASK = (G, I, W, H, P) => { const cx = W / 2 / P, cy = H / 2 / P, R = Math.floor(H * 0.47) / P, cols = G.c;
  for (let k = 0; k < 60; k++) { const a = k / 60 * 2 * Math.PI, big = k % 5 === 0; for (let q = 0; q < (big ? 6 : 3); q++) { const rr = R * 0.995 - q; G.a[Math.round(cy - Math.cos(a) * rr) * cols + Math.round(cx + Math.sin(a) * rr)] = 2; } }
  [["0", 0], ["15", 0.25], ["30", 0.5], ["45", 0.75]].forEach(([t, f]) => { const a = f * 2 * Math.PI, rr = R * 0.95, w = figW(t, 2); G.figs(t, Math.round(cx + Math.sin(a) * rr - w / 2), Math.round(cy - Math.cos(a) * rr - 7), 2, false); });
  const RL = R * 0.42, cap = Math.max(6, Math.round(RL * 0.09)); G.arc(michPat(I.title, cap, 1), cx, cy, RL * 0.8, 0, 1, false); G.arc(michPat(I.artist, Math.max(5, cap - 2), 1), cx, cy, RL * 0.8, Math.PI, 1, true);
  const t = fmt(I.elapsed), m = Math.max(2, Math.min(5, Math.floor(RL * 1.1 / figPat(t).w))); G.figs(t, Math.round(cx - figW(t, m) / 2), Math.round(cy - 7 * m / 2), m, false);
  const s1 = michPat(fmt(-I.remaining) + "   " + I.key, Math.max(4, cap - 3), 1); G.put(s1, Math.round(cx - s1.w / 2), Math.round(cy + 7 * m / 2 + 6), 1); };
const finExtra = (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, I = trackInfo(s, self, dt); self.la = (self.la || 0) + dt * 0.08 + band(s.bands, 0.08) * dt * 0.6;
  self.lume = (self.lume ?? 0.3) + (Math.min(1, s.level * 1.3) - (self.lume ?? 0.3)) * Math.min(1, dt / 12);
  return { P, palette: o.palette, la: self.la, lume: Math.max(0.12, self.lume), mrows: upMask(self, Math.floor(W / P), Math.floor(H / P), I, G => FIN_MASK(G, I, W, H, P), String(FONTREV)) }; };
const FIN_OPTS = [["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2], COVOPT];
const FIN = body => INKS + `uniform float P, la, lume;
  void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d), phi = atan(d.y, d.x); vec3 col = gnd; float h = hash(PX), v = mk(PX / int(P)), vr = mk((PX + ivec2(1, 1)) / int(P));
    ` + body + `
    o = vec4(col, 1.0); }`;
const DEMOS = [
  TS({ name: "Brushed steel, engraved", rule: "any level, never blended", opts: FIN_OPTS,
    what: "One pixel is a point of brushed steel. The disc is turned steel: fine concentric brushing makes the light gather in a single bright radial streak that points at the lamp, as on a watch case or a turned aluminium platter, and the streak swings slowly round with the bass. The legends are engraved into it, not printed: an engraved letter is dark, with a bright edge on the side away from the light, where the cut wall catches it. Every level is a single pixel's own; nothing is blurred.",
    try: ["Watch the streak cross the engraved title: the letters' cut edges flash.", "Colours 1 tints the steel with the cover's lightest colour.", "Up close: the brushing is a fixed grain of single pixels on every ring."],
    spec: [["Steel", "Level = 0.05 + 0.75 × exp(−(angle to lamp)² × 14) × ring grain (fixed per radius)"], ["Engraving", "Inside a letter: off; on the pixel next to it toward the lamp: bright edge"], ["Lamp", "Turns 0.08 rad/s plus the bass"], ["Real", "Turned and brushed metal, watch-case engraving"]] },
  { show: FIN(`if (r < R) { float da = mod(phi - la + 3.14159, 6.28318) - 3.14159, g = 0.6 + 0.4 * hash(ivec2(int(r), 3)); col = inkA() * (0.05 + 0.75 * exp(-da * da * 14.0) * g) * (0.7 + 0.3 * hash(ivec2(int(r * 3.0), int(phi * 40.0))));
      if (v > 0.6) col = gnd; else if (vr > 0.6) col = inkA() * 0.95; }`) }, finExtra),
  TS({ name: "Foil and lume", rule: "any level, never blended", opts: FIN_OPTS,
    what: "One pixel is a grain of foil or of luminous paint. The label's print is foil-stamped, glinting white only where the moving lamp's highlight passes; the bezel's markers and figures are painted with lume, which charges from the music, glowing brighter after loud passages and fading slowly in quiet ones, as on a diver's watch in the dark. The disc itself is dark, so these two finishes carry the whole face.",
    try: ["Play a loud chorus, then pause: the lume glows on, fading over a minute.", "Watch the foil title: letters flash as the lamp crosses them.", "Colours 1: foil in the cover's lightest colour."],
    spec: [["Foil", "A print pixel is bright when its fixed value is below the highlight², else 25 %"], ["Lume", "Colour (140, 255, 200) × charge; charge follows loudness over 12 s, never below 12 %"], ["Disc", "Off; label paper at a low level"], ["Real", "Foil stamping; strontium-aluminate lume"]] },
  { show: FIN(`float RL = R * 0.42; if (r > R * 0.9 && r < R && v > 0.6) col = vec3(0.55, 1.0, 0.78) * lume;
      if (r < RL) { col = paper() * 0.6; if (v > 0.6) { float g = max(0.0, 1.0 - abs(sin(phi - la)) / 0.25); col = h < g * g * 1.3 ? inkA() : inkA() * 0.25; } }`) }, finExtra),
  TS({ name: "Letterpress", rule: "any level, never blended", opts: FIN_OPTS,
    what: "One pixel is a fibre of paper or a dot of ink pressed into it. The label is cotton paper: a warm, even ground with a fixed scatter of brighter and darker fibres. The type is letterpress: ink sits solid and dark in each letter, and because metal type bites into soft paper, every letter has a one-pixel bright rim on its lower right where the paper is pushed up, catching the light. It is the most quiet of the finishes, closest to a printed record label.",
    try: ["Look at the rims round the figures: the bite of the press, one pixel wide.", "Colours 1 takes the paper and ink from the cover.", "Print pitch 3 makes the type big enough to read across the room."],
    spec: [["Paper", "Paper colour × (0.85 + 0.3 × fixed per-pixel fibre value), with 3 % darker fibres"], ["Ink", "Off inside the letters"], ["Bite", "The pixel below-right of a letter edge is lit 40 % brighter"], ["Real", "Letterpress on cotton paper"]] },
  { show: FIN(`float RL = R * 0.42; if (r > R * 0.9 && r < R && v > 0.6) col = inkA() * 0.5;
      if (r < RL) { col = paper() * (0.85 + 0.3 * h) * (h < 0.03 ? 0.6 : 1.0); float vb = mk((PX - ivec2(1, 1)) / int(P)); if (v > 0.6) col = gnd; else if (vb > 0.6) col = min(vec3(1.0), paper() * 1.4 + 0.04); }`) }, finExtra),
  TS({ name: "Holographic foil", rule: "on or off, seven spectral colours", opts: FIN_OPTS,
    what: "One pixel is a point on a diffraction surface, like the face of a CD. The disc's surface diffracts the lamp's light into the spectrum: each pixel shows the one colour its angle to the light sends toward you, so the disc wears rainbow fans that pivot as the lamp swings with the bass. The printed legends are cut into the surface at a different angle, so they show in a different colour from the ground around them and change colour as the light moves. Every lit pixel is one of seven pure spectral colours.",
    try: ["Watch a rainbow fan sweep across the label: the title changes colour against its ground.", "Bass pushes the lamp; the fans pivot.", "With true black on, the dark parts of the fans are fully off."],
    spec: [["Spectrum", "Wavelength ∝ |sin(angle to lamp − surface angle)| × ring spacing; seven colours, red to violet; outside the visible band the pixel is off"], ["Surface angle", "Radial for the disc; turned 0.6 rad for engraved legends"], ["Lamp", "As Brushed steel"], ["Real", "Compact-disc and holographic-foil diffraction"]] },
  { show: FIN(`if (r < R) { float th = v > 0.6 ? 0.6 : 0.0, x = abs(sin(phi - la - th)) * (1.15 + 0.35 * sin(r / R * 9.0)), w = x - 0.15; int k = int(floor(w * 7.0 / 0.9));
      vec3 spec[7] = vec3[7](vec3(1.0, 0.15, 0.1), vec3(1.0, 0.55, 0.0), vec3(1.0, 0.95, 0.1), vec3(0.2, 1.0, 0.3), vec3(0.1, 0.85, 1.0), vec3(0.2, 0.3, 1.0), vec3(0.6, 0.2, 1.0));
      if (k >= 0 && k < 7 && h < 0.55 + 0.4 * slow) col = spec[k] * (v > 0.6 ? 1.0 : 0.75); }`) }, finExtra),
];
