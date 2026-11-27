// Round 5, board 3: the Pinhole plate, deeper. One pixel is one hole in a plate, letting the light behind it through.
const HOLE = `bool hole(ivec2 p, float pitch, float size, float hex) { int P = int(pitch); int row = p.y / P; int off = hex > 0.5 && row % 2 == 1 ? P / 2 : 0; ivec2 q = ivec2((p.x - off + 8192 * P) % P, p.y % P); return q.x < int(size) && q.y < int(size); }`;
const DEMOS = [
  S({ name: "Drilled by the song", rule: "any level, never blended",
    opts: [["pitch", "Hole pitch (px)", 2, 12, 1, 4], ["size", "Hole size (px)", 1, 3, 1, 1], ["rate", "Drilling", 0.05, 2, 0.05, 0.4]],
    what: "One pixel is a hole the song drilled. The plate starts solid: nothing shows. As the music plays, holes are drilled one at a time, low notes on the left of the plate, high notes on the right, more where that part of the spectrum is loud. A new hole flashes white as the drill breaks through; after that it simply shows the coloured light moving behind the plate. Holes are never filled in, so the plate becomes a permanent record of where the song spent its energy, and the light can only be seen through what the song has made.",
    try: ["Start a track and watch the bass side open first on most music.", "Drilling 2 opens the plate within a minute; 0.1 takes a whole album.", "Press 0 for a fresh plate."],
    spec: [["Drill", "Each step an undrilled hole site opens with chance ∝ drilling × band³ × (0.3 + loudness); band = its column"], ["Hole", "Square, size × size device pixels, on a pitch grid"], ["Light", "Round 1's three lamps, amber, teal and white, behind the plate"], ["Built on", "Pinhole plate and the permanence of Frost"]] },
  { cell: "pitch", sim: `uniform float rate;
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; }
      if (c.r < 0.5) { float e = band((float(G.x) + 0.5) / sres.x); if (hash(ivec2(int(hash(G) * 65536.0), int(tick))) < rate * 0.004 * e * e * e * (0.3 + level)) c = vec4(1.0, 1.0, 0.0, 1.0); }
      else c.g = max(0.0, c.g - 0.04); o = c; }`,
    show: LAMPS + `uniform float pitch, size;
    void main() { int P = int(pitch); ivec2 c = G / P, q = G - c * P; vec4 st = texelFetch(prev, c, 0); vec3 col = gnd;
      if (st.r > 0.5 && q.x < int(size) && q.y < int(size)) col = st.g > 0.5 ? INK : max(tone(lamps((vec2(G) + 0.5) / res.y)), vec3(0.05));
      o = vec4(col, 1.0); }` }, s => lmh(s), stepper(30)),

  S({ name: "Deep holes", rule: "any level, never blended",
    opts: [["pitch", "Hole pitch (px)", 2, 12, 1, 4], ["depth", "Hole depth", 0, 0.6, 0.01, 0.18], ["hex", "Staggered rows", 0, 1, 1, 1]],
    what: "One pixel is a hole drilled at its own angle. The plate is thick, and every hole is a little tunnel pointing in its own fixed direction, so each one sees a different spot of the light behind: the one its tunnel points at. At depth 0 this is the original Pinhole plate. As the depth rises, neighbouring holes look at places further apart, and the smooth pools of light shatter into a field of glints, each hole lit or dark on its own, while the lamps still move with the music. It is how light comes through a honeycomb louvre, or a cut-glass panel.",
    try: ["Slide depth from 0 to 0.6 slowly: the picture goes from soft pools to sparkle.", "Walk toward the screen: from the chair the colours still read as pools of light.", "Nothing here flickers by itself: a hole changes only when the light at its target changes."],
    spec: [["Aim", "A fixed random direction and tilt per hole"], ["Hole sees", "The lamp light at its own position + aim × depth × screen height"], ["Hole", "One device pixel on a pitch grid"], ["Built on", "Pinhole plate"]] },
  { show: LAMPS + HOLE + `uniform float pitch, depth, hex;
    void main() { ivec2 p = PX; vec3 col = gnd;
      if (hole(p, pitch, 1.0, hex)) { ivec2 c = p / int(pitch); float an = hash(c) * 6.2831853, tl = hash(c + ivec2(7, 3)); vec2 uv = (vec2(p) + 0.5 + vec2(cos(an), sin(an)) * tl * depth * res.y) / res.y;
        col = max(tone(lamps(uv)), vec3(0.04)); }
      o = vec4(col, 1.0); }` }, s => lmh(s)),

  S({ name: "Gels", rule: "on or off per primary, any level",
    opts: [["pitch", "Hole pitch (px)", 2, 12, 1, 3], ["size", "Hole size (px)", 1, 3, 1, 1]],
    what: "One pixel is a hole with a coloured filter in it. Every hole has its own gel, pure red, pure green or pure blue, chosen at random and fixed for good. Behind the plate are three lamps: red for the bass, green for the mids, blue for the highs. Each hole passes only its own primary, so up close the plate is a scatter of pure red, green and blue points; from the chair they mix into every colour, and the colour of the light is the balance of the music. This is how a colour screen works, done as a plate with filters.",
    try: ["From the chair: a bass-heavy passage glows warm, cymbals push it toward violet.", "Up close no hole is ever anything but one pure primary.", "Pitch 2 is a dense colour field; 6 to 12 a scatter of coloured stars."],
    spec: [["Gel", "Red, green or blue per hole, a fixed random choice"], ["Lamps", "Red ← 40 to 250 Hz, green ← 250 Hz to 2 kHz, blue ← 2 to 16 kHz, each a moving pool"], ["Level", "The hole shows its primary at the level of that lamp's light at its place"], ["Built on", "Pinhole plate"]] },
  { show: HOLE + `uniform float pitch, size, lo, mi, hi;
    float blob(vec2 p, vec2 c, float r) { vec2 d = (p - c) / r; return exp(-dot(d, d)); }
    void main() { ivec2 p = PX; vec3 col = gnd;
      if (hole(p, pitch, size, 0.0)) { ivec2 c = p / int(pitch); int g = int(hash(c) * 3.0); vec2 uv = (vec2(p) + 0.5) / res.y; float a = res.x / res.y, t = time * 0.3;
        float v = g == 0 ? blob(uv, vec2(a * (0.3 + 0.1 * sin(t * 0.8)), 0.55 + 0.12 * sin(t * 0.6)), 0.38) * (0.2 + 1.6 * lo)
                : g == 1 ? blob(uv, vec2(a * (0.55 + 0.1 * cos(t * 0.7)), 0.45 + 0.1 * cos(t)), 0.34) * (0.15 + 1.6 * mi)
                : blob(uv, vec2(a * (0.72 + 0.1 * sin(t * 0.5 + 1.0)), 0.5 + 0.15 * sin(t * 0.9)), 0.3) * (0.1 + 1.8 * hi);
        v = 1.0 - exp(-v * (1.0 + 1.6 * slow)); col = (g == 0 ? vec3(1.0, 0.0, 0.0) : g == 1 ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, 1.0)) * v; }
      o = vec4(col, 1.0); }` }, s => lmh(s)),

  S({ name: "Grille", rule: "any level, never blended",
    opts: [["pitch", "Hole pitch (px)", 3, 12, 1, 5], ["size", "Hole size (px)", 1, 3, 1, 2], ["throw", "Cone travel", 0, 2, 0.05, 1]],
    what: "One pixel is a hole in a speaker grille, and the light comes from the speaker itself. Behind a staggered grille sits a cone lit from inside, its glow the size of the cone's movement: the bass pushes it out and the glow swells, quiet passages let it settle. The dust cap at the centre is brightest. You are watching the woofer work through the grille, as you would in a dark room with a lit speaker, only the movement is measured from the bass rather than imagined.",
    try: ["Find a track with a strong kick: the glow pumps with it.", "Cone travel 0 holds the light still; 2 exaggerates the excursion.", "Hole pitch 3 is a fine mesh; 10 a perforated steel grille."],
    spec: [["Cone", "Glow radius 12 % of the height + 12 % × travel × the 50 to 150 Hz level, smoothed over 30 ms"], ["Dust cap", "A brighter centre, 6 % of the height"], ["Grille", "Staggered rows of square holes"], ["Built on", "Pinhole plate"]] },
  { show: HOLE + `uniform float pitch, size, exc, throw_;
    void main() { ivec2 p = PX; vec3 col = gnd;
      if (hole(p, pitch, size, 1.0)) { float r = length(vec2(p) + 0.5 - res * 0.5) / res.y, e = exc * throw_;
        float v = r < 0.44 ? (0.06 + 0.9 * exp(-pow(r / (0.12 + 0.12 * e), 2.0)) + 0.6 * exp(-pow(r / 0.06, 2.0)) * (0.5 + e)) * (0.4 + 0.8 * e) : 0.0;
        col = 1.0 - exp(-AMBER * v * 2.2); if (abs(r - 0.44) < 0.006) col = INK * 0.18; }
      o = vec4(col, 1.0); }` }, (s, o, self, dt) => { self.e = (self.e || 0) + (bass(s) - (self.e || 0)) * Math.min(1, dt / 0.03); return { exc: self.e, throw_: o.throw }; }),
];
