// Board: Tinted relief (round 3, Colour board)
{ const HILLS = `float H(vec2 p) { vec2 uv = p / res.y; float a = res.x / res.y, h = 0.15 * uv.y;
      for (int i = 0; i < 8; i++) { float fi = float(i); vec2 c = vec2(a * (fi + 0.5) / 8.0 + 0.05 * sin(time * 0.07 + fi * 2.1), 0.5 + 0.28 * sin(time * 0.05 + fi * 1.3));
        vec2 d = uv - c; h += (0.15 + sband((fi + 0.5) / 8.0)) * exp(-dot(d, d) * 14.0); } return h; }`;
  const hillAt = (i, s, W, H) => { const a = W / H; return [(a * (i + 0.5) / 8 + 0.05 * Math.sin(s.time * 0.07 + i * 2.1)) * H, (0.5 + 0.28 * Math.sin(s.time * 0.05 + i * 1.3)) * H]; };
  const BANDS = ["40", "80", "160", "320", "640", "1.3K", "2.5K", "5K"];
  swap(DEMOS[1],
    TS({ name: "Annotated map", rule: "on or off, the cover's colours",
      opts: [["levels", "Contour lines", 6, 60, 1, 22], ["fill", "Tint between lines", 0, 0.6, 0.01, 0.1], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "One pixel is a point of a contour line, and the map is printed with a surveyor's annotations. Each of the eight hills is one register of the spectrum, and at its summit a spot height is printed, as on a real map: that register's level in decibels, with its frequency below it. The spot heights travel with the hills as they drift. In the corner a map cartouche gives the sheet title (the track), the surveyor (the artist), the date (the elapsed time) and the scale (time left). Everything is printed in the same dots as the contours.",
      try: ["Read the spot heights: the tallest hill is the loudest register, in dB.", "Contour lines 60 for a dense survey; 8 for a few calm loops.", "Print pitch 1 is cartographic small print; 3 is legible across the room."],
      spec: [["Spot height", "Rounded level of that hill's band in dB, and its centre frequency in Hz"], ["Cartouche", "Bottom left: title, artist, elapsed, remaining"], ["Print", "Doto letters, Rewind figures, mask redrawn ten times a second as the hills move"], ["Terrain", "As kept: eight Gaussian hills, height = band group level"]] },
    { show: HILLS + `uniform float levels, fill, P;
      void main() { vec2 p = vec2(PX); float h = H(p), a = floor(h * levels), b = floor(H(p + vec2(1.0, 0.0)) * levels), c = floor(H(p + vec2(0.0, 1.0)) * levels);
        bool on = a != b || a != c; vec3 t = stop(int(clamp(h * 3.6 - 0.3, 0.0, 3.0))), col = on || hash(PX) < fill * clamp(h, 0.0, 1.0) ? t : gnd;
        float v = mk(PX / int(P)); if (v > 0.6) col = kl; else if (v > 0.1 && black < 0.5) col = kl * 0.075; if (mk(PX / int(P) + ivec2(0, 0)) > 0.6) col = kl;
        o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt); self.tk = (self.tk || 0) + dt;
      const mr = upMask(self, cols, rows, I, G => { for (let i = 0; i < 8; i++) { const [x, y] = hillAt(i, s, W, H), db = Math.round(20 * Math.log10(Math.max(1e-3, band(s.slow, (i + 0.5) / 8))) ), t1 = textPat(String(db)), t2 = textPat(BANDS[i] + " HZ");
          G.put(t1, Math.round(x / P - t1.w / 2), Math.round(y / P - 16), 1); G.put(t2, Math.round(x / P - t2.w / 2), Math.round(y / P - 4), 1); G.a[Math.round(y / P) * cols + Math.round(x / P)] = 2; }
        layout(G, I, [[{ k: "title", m: 1 }], [{ k: "sub", m: 1 }], [{ k: "time", m: 2 }, { k: "left", m: 1, al: "r" }]], { x: 4, y: rows - 46, w: Math.floor(cols * 0.32), h: 42 }, 2);
        for (let i = 2; i < Math.floor(cols * 0.34); i++) { G.a[(rows - 49) * cols + i] = 2; } }, String(Math.floor(self.tk * 10)));
      return { P, mrows: mr }; }),
    TS({ name: "Spectrogram terrain", rule: "on or off, the cover's colours",
      opts: [["levels", "Contour lines", 4, 40, 1, 14], ["hist", "Seconds shown", 5, 60, 1, 20], ["cell", "Survey grid (px)", 4, 16, 1, 8]],
      what: "One pixel is a point of a contour line, and the terrain is the music itself. Across the map runs frequency, bass on the left, treble on the right; up the map runs time, now at the bottom and the last twenty seconds above it; the height of the ground is how loud that frequency was at that moment. Drawn as contours and tinted by height in the cover's colours, the song becomes a landscape that flows up the screen: a held chord is a ridge running uphill, a drum hit a sharp line across the map, a breakdown a plain.",
      try: ["A track with a long build: watch a range of mountains form and climb away.", "Seconds shown 5 is a close-up; 60 a whole verse and chorus as one landscape.", "Survey grid 4 gives fine detail; 16 broad, smooth terrain."],
      spec: [["Survey", "A grid of cells; each step the rows move up one cell and the bottom row takes the 64 current bands"], ["Height", "Interpolated between grid cells, so contour lines are continuous and one pixel thick"], ["Tint", "Four steps by height, the cover's colours dark to light"], ["Change", "Real spectrum history instead of eight moving hills"]] },
    { cell: "cell", sim: `void main() { if (init > 0.5) { o = vec4(0.0); return; } o = G.y == 0 ? vec4(band((float(G.x) + 0.5) / sres.x), 0.0, 0.0, 1.0) : old(ivec2(0, -1)); }`,
      show: `uniform float levels, cell;
      float Hh(vec2 p) { vec2 q = p / cell - 0.5; ivec2 i = ivec2(floor(q)); vec2 f = fract(q); ivec2 S = ivec2(sres) - 1;
        float a = texelFetch(prev, clamp(i, ivec2(0), S), 0).r, b = texelFetch(prev, clamp(i + ivec2(1, 0), ivec2(0), S), 0).r, c = texelFetch(prev, clamp(i + ivec2(0, 1), ivec2(0), S), 0).r, d = texelFetch(prev, clamp(i + ivec2(1, 1), ivec2(0), S), 0).r;
        return mix(mix(a, b, f.x), mix(c, d, f.x), f.y); }
      void main() { vec2 p = vec2(G) + 0.5; float h = Hh(p), a = floor(h * levels), b = floor(Hh(p + vec2(1.0, 0.0)) * levels), c = floor(Hh(p + vec2(0.0, 1.0)) * levels);
        o = vec4(a != b || a != c ? stop(int(clamp(h * 3.6 - 0.2, 0.0, 3.0))) : gnd, 1.0); }` },
    (s, o, self) => { const r = Math.floor(self.c.height / o.cell); return { mrows: 0 }; }, (dt, s, o, self) => { self.acc += dt * Math.floor(self.c.height / o.cell) / o.hist; const n = Math.min(8, Math.floor(self.acc)); self.acc -= n; return n; }));
}
