// Round 5, board 4: the Sequin record, deeper. One pixel is one facet of the vinyl, catching a lamp or not.
const DISC = `vec3 disc(vec2 d, out float r, out float R, out float phi) { R = floor(res.y * 0.47); r = length(d); phi = atan(d.y, d.x); return gnd; }`;
const DEMOS = [
  S({ name: "Twelve lamps", rule: "on or off, two inks",
    opts: [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.03, 0.6, 0.01, 0.16]],
    status(s) { return "strongest note so far: " + NOTES[s.key]; },
    what: "One pixel is a facet, and there are twelve lamps around the record, one for each note, C at the top and going clockwise. A lamp is as bright as its note is strong right now, and every facet glints toward whichever lamp lights it best. So the record's highlights are the harmony: a C major chord is three bright patches at C, E and G, and as the chords change the light moves around the disc while the facets turn underneath it. White and amber alternate around the circle so neighbouring notes can be told apart.",
    try: ["On the generated track the chords change every 8 seconds: watch the highlights jump.", "Spin 0 holds the vinyl still so only the light moves.", "Highlight width 0.05 gives sharp sparks pointing at each lamp; 0.5 floods the disc."],
    spec: [["Lamps", "12, one per note, brightness = that note's share of the strongest note"], ["Facet", "Fixed random sensitivity on the turning disc; lit if below lamp² × loudness ring"], ["Notes", "64 bands folded into 12 (bands wider than a semitone, so neighbours leak)"], ["Built on", "Sequin record and Key wheel"]] },
  { show: REC + `uniform float ang, width, chroma[12];
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d); vec3 col = gnd;
      if (r < R && r > R * 0.36) { float h = facet(d, ang), phi = atan(d.y, d.x), m = 0.35 + 0.65 * loud((R - r) / (R * 0.64)); float best = 0.0; int bk = 0;
        for (int k = 0; k < 12; k++) { float g = side(phi, -1.5707963 + float(k) * 0.5235988, width); g = g * g * chroma[k]; if (g > best) { best = g; bk = k; } }
        if (int(r) % 3 != 0 && h < best * m) col = bk % 2 == 0 ? INK : AMBER; }
      else if (r <= R * 0.34 && r > 5.0) { if (bayer(PX) < 0.2 + 0.25 * slow) col = AMBER; }
      o = vec4(col, 1.0); }` }, (s, o, self, dt) => { const m = Math.max(0.05, ...s.chroma); self.ch = self.ch || new Float32Array(12); for (let k = 0; k < 12; k++) self.ch[k] = s.chroma[k] / m; return { ang: spin(o, self, dt), chroma: self.ch }; }),

  S({ name: "Worn grooves", rule: "on or off, two inks at two levels, plus red",
    opts: [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22]],
    what: "One pixel is a facet, and the needle changes it. Grooves the needle has already played are polished: their facets catch the two lamps sharply and brightly. Grooves still to come are new, matte vinyl: their highlight is broad and dim. So the side of the record shows how far the song has got by the way it shines, with a red stylus point at the boundary, exactly as a well-played record looks under a lamp. Loud passages hold more facets, as in Sequin record.",
    try: ["Watch the polished band grow inward over the song.", "Spin 0 and look closely at the boundary: sharp glints outside, soft dim scatter inside.", "Highlight width 0.08 makes the polished part a pair of narrow white blades."],
    spec: [["Played", "Width × 0.6, full level"], ["Unplayed", "Width × 1.6, level 35 %, half the density"], ["Stylus", "Red, fixed at the right of the disc, at the radius of now"], ["Built on", "Sequin record and Whole-song spiral"]] },
  { show: REC + `uniform float ang, width;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d); vec3 col = gnd;
      float now = clamp(time / max(dur, 1.0), 0.0, 1.0), rn = R - now * R * 0.64;
      if (r < R && r > R * 0.36) { float h = facet(d, ang), phi = atan(d.y, d.x), u = (R - r) / (R * 0.64), m = 0.35 + 0.65 * loud(u); bool played = r >= rn, land = int(r) % 3 == 0;
        float w = width * (played ? 0.6 : 1.6), g1 = bow(phi, 0.9, w), g2 = bow(phi, -0.7, w * 0.6), k = played ? 1.0 : 0.5;
        if (!land && h < g1 * g1 * m * k) col = played ? INK : INK * 0.35; else if (!land && h < g2 * g2 * m * 0.8 * k) col = played ? AMBER : AMBER * 0.35; }
      else if (r <= R * 0.34 && r > 5.0) { if (bayer(PX) < 0.2 + 0.25 * slow) col = AMBER; }
      if (length(d - vec2(rn, 0.0)) < 2.0) col = RED;
      o = vec4(col, 1.0); }` }, (s, o, self, dt) => ({ ang: spin(o, self, dt) })),

  S({ name: "Dust", rule: "on or off, two inks at two levels",
    opts: [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22], ["settle", "Dust settling", 0, 1, 0.05, 0.3]],
    status() { return "dust: " + Math.round((this.dust || 0) * 100) + " %"; },
    what: "One pixel is a facet or a speck of dust. Dust lies on the record and turns with it. Under a raking light a speck catches the lamp far more readily than the vinyl does, so dust shows as bright single points even outside the highlights, and blazes inside them. Dust settles slowly as the record plays, and every sharp click or crackle in the treble (a real surface noise, a hi-hat, a snare) drops another speck. The longer you listen, the dustier and more alive the surface becomes.",
    try: ["A crackly old recording dusts the record fast; a clean electronic track slowly.", "Dust settling 0 leaves only the click-dropped specks.", "Press 0 to clean the record."],
    spec: [["Speck", "A fixed point on the turning disc, present once the dust level passes its own threshold"], ["Settling", "+0.4 % a second × settling, and +1.5 % per treble click"], ["Click", "8 to 16 kHz jumps 0.15 above its 0.6 s average"], ["Speck light", "40 % level everywhere, full in a highlight"]] },
  { show: REC + `uniform float ang, width, dust;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d); vec3 col = gnd;
      if (r < R && r > R * 0.36) { float h = facet(d, ang), phi = atan(d.y, d.x), m = 0.35 + 0.65 * loud((R - r) / (R * 0.64)); bool land = int(r) % 3 == 0;
        float w = width * (0.4 + 0.9 * slow), g1 = bow(phi, 0.9, w), g2 = bow(phi, -0.7, w * 0.6);
        float ca = cos(ang), sa = sin(ang); ivec2 q = ivec2(floor(vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y)));
        if (hash(q + ivec2(4093, 977)) < dust * 0.004) col = g1 + g2 > 0.05 ? INK : INK * 0.4;
        else if (!land && h < g1 * g1 * m) col = INK; else if (!land && h < g2 * g2 * m * 0.8) col = AMBER; }
      else if (r <= R * 0.34 && r > 5.0) { if (bayer(PX) < 0.2 + 0.25 * slow) col = AMBER; }
      o = vec4(col, 1.0); }` }, (s, o, self, dt) => { if (s.time < (self.lt || 0) - 1) self.dust = 0; self.lt = s.time; let j = 0; for (let k = 50; k < 62; k++) j += (s.bands[k] - s.slow[k]) / 12;
    self.cool = (self.cool || 0) - dt; let d = (self.dust || 0) + dt * 0.004 * o.settle; if (j > 0.15 && self.cool <= 0) { d += 0.015; self.cool = 0.1; } self.dust = Math.min(1, d); return { ang: spin(o, self, dt), dust: self.dust }; }),

  { name: "Groove microscope", rule: "on or off, two inks at two levels",
    opts: [["speed", "Scroll (px a frame)", 1, 12, 1, 4], ["amp", "Modulation", 0.2, 3, 0.1, 1.2], ["wall", "Wall width (px)", 2, 24, 1, 10]],
    what: "One pixel is a facet on the wall of a single groove, seen through a microscope. As in a real stereo record, the groove's walls carry the sound: the left channel is cut into one wall and the right into the other, so the groove swings sideways with the difference and changes depth with the sum. It scrolls past as the record turns. A lamp above catches the facets of the upper wall where it rises, a lamp below catches the lower wall where it falls, so the actual waveform shows up as glints along both walls, like the electron-microscope photographs of grooves.",
    try: ["A bass note makes long, slow swings; a cymbal fills the walls with fine serration.", "Scroll 12 stretches time out; 1 compresses a lot of sound into the screen.", "A mono passage moves both walls together; a wide one pulls them apart."],
    spec: [["Column", "One sample of the newest 1,024 per scrolled pixel column"], ["Groove", "Centre = (L − R) / 2 × modulation; half-width = base + (L + R) / 4 × modulation"], ["Glint", "Upper wall lit where it rises, lower wall where it falls; density falls off across the wall"], ["Real", "45/45 stereo cutting, as in every stereo LP since 1958"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.resize(); this.col = 0; },
    resize() { this.x.fillStyle = GROUND; this.x.fillRect(0, 0, this.c.width, this.c.height); this.pt = this.pb = null; },
    frame(dt, s, o) { if (!dt) return; const x = this.x, W = this.c.width, H = this.c.height, n = o.speed, cy = H / 2, A = H * 0.16 * o.amp, w0 = H * 0.1, wl = Math.round(o.wall * H / 1080);
      x.drawImage(this.c, -n, 0); x.fillStyle = GROUND; x.fillRect(W - n, 0, n, H);
      for (let i = 0; i < n; i++) { const k = Math.min(1023, Math.floor((i + 1) / n * 1023)), L = s.L[k], R = s.R[k], yc = cy + (L - R) * 0.5 * A, hw = w0 + (L + R) * 0.25 * A;
        const top = Math.round(yc - hw), bot = Math.round(yc + hw), pt = this.pt ?? top, pb = this.pb ?? bot, X = W - n + i, col = this.col++;
        for (let y = 0; y < H; y++) { let c = null;
          if (y < top - wl || y > bot + wl) { if (hsh(col, y) < 0.012) c = rgb(INK, 0.22); }
          else if (y <= top) { const f = (top - y) / wl; if (top < pt && hsh(col, y) < 1 - f) c = rgb(INK); else if (hsh(col, y) < 0.08 * (1 - f)) c = rgb(INK, 0.3); }
          else if (y >= bot) { const f = (y - bot) / wl; if (bot > pb && hsh(col, y) < 1 - f) c = rgb(AMBER); else if (hsh(col, y) < 0.08 * (1 - f)) c = rgb(AMBER, 0.3); }
          if (c) { x.fillStyle = c; x.fillRect(X, y, 1, 1); } }
        this.pt = top; this.pb = bot; } } },
];
