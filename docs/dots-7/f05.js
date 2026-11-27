// Board: Pool floor (round 3, Atmosphere board)
{ const CAUS = `float caus(vec2 uv, float t, float scale) { vec2 p = mod(uv * 6.2831853 / scale, 6.2831853) - 250.0, i = p; float c = 1.0, inten = 0.005;
      for (int n = 0; n < 4; n++) { float tt = t * (1.0 - 3.5 / float(n + 1)); i = p + vec2(cos(tt - i.x) + sin(tt + i.y), sin(tt - i.y) + cos(tt + i.x)); c += 1.0 / length(vec2(p.x / (sin(i.x + tt) / inten), p.y / (cos(i.y + tt) / inten))); }
      c = 1.17 - pow(c / 4.0, 1.4); return pow(abs(c), 8.0); }`;
  swap(DEMOS[2],
    TS({ name: "Three waters", rule: "on or off, the cover's colours",
      opts: [["scale", "Ripple size", 0.6, 4, 0.1, 1.8], ["gain", "Light", 0.2, 3, 0.1, 1.3]],
      what: "One pixel is a point of light on the pool floor, and there are three suns. The net of light a rippling surface throws is drawn three times over, in the cover's three main colours, and each net moves and brightens with its own register: the bass net is large and slow, the treble net fine and fast. A pixel takes the colour of whichever net is brightest there, so the floor is a woven pattern of three colours of light that shifts with the balance of the music. In silence the water stills and the floor goes dark.",
      try: ["Bass-heavy music: the floor is mostly the first colour, in broad slow ropes. Add cymbals: fine fast lines of the third colour run through it.", "Ripple size 0.8 is a fine mesh; 4 a few bright ropes.", "Press C for other covers' water."],
      spec: [["Nets", "Three caustic patterns, scales 1.6×, 1×, 0.6×"], ["Motion", "Each net's time advances at 0.2 + 1.6 × its register's level"], ["Light", "Each net × (0.2 + 1.4 × its register); a pixel is lit by the strongest if above its fixed threshold"], ["Change", "One net for the whole sound → one per register, each in a cover colour"]] },
    { show: CAUS + `uniform float scale, gain, ta, tb, tc;
      void main() { vec2 uv = (vec2(PX) + 0.5) / res.y; float a = caus(uv, ta, scale * 1.6) * (0.2 + 1.4 * sband(0.1)), b = caus(uv + 3.1, tb, scale) * (0.2 + 1.4 * sband(0.45)), c = caus(uv + 7.3, tc, scale * 0.6) * (0.2 + 1.4 * sband(0.85));
        float m = max(a, max(b, c)) * gain; vec3 col = m == a * gain ? k1 : m == b * gain ? k2 : k3; o = vec4(hash(PX) < m ? col : gnd, 1.0); }` },
    (s, o, self, dt) => { self.ta = (self.ta || 0) + dt * (0.2 + 1.6 * band(s.slow, 0.1)) * 0.6; self.tb = (self.tb || 0) + dt * (0.2 + 1.6 * band(s.slow, 0.45)) * 0.6; self.tc = (self.tc || 0) + dt * (0.2 + 1.6 * band(s.slow, 0.85)) * 0.6; return { ta: self.ta, tb: self.tb, tc: self.tc, mrows: 0 }; }),
    TS({ name: "Depth markings", rule: "on or off, the cover's colours",
      opts: [["scale", "Ripple size", 0.6, 4, 0.1, 1.6], ["tile", "Tile size (px at 1080)", 3, 12, 1, 6], ["gain", "Light", 0.2, 3, 0.1, 1.2]],
      what: "One pixel is part of a tile on the floor of a pool, and the track is set into the floor in tiles, the way pools mark their depth in mosaic. Every tile is a square of pixels with a dark grout line round it; most tiles are the pool's pale colour, and the tiles that spell the title, the running time and the time left are in the cover's darkest colour, as depth markings are. The light net from the water's surface plays over all of it: tiles light up pixel by pixel where the caustics fall, so the type is always there but read through moving water.",
      try: ["Watch a bright rope of light cross the time: the figures flash up as it passes.", "Tile size 4 is a fine mosaic; 10 to 12 big swimming-pool tiles.", "In silence the water stills, and the markings sit in a dim, steady light."],
      spec: [["Tile", "Size × size device pixels with a one-pixel grout line that is always off"], ["Type", "One Doto or Rewind dot per tile: title, elapsed (large), remaining; a lane line across the bottom"], ["Light", "Each tile pixel is lit if the caustic there × gain is above its fixed threshold, plus a dim floor for the markings"], ["Real", "Pool depth markings in mosaic tile"]] },
    { show: CAUS + `uniform float scale, gain, t2, T;
      void main() { int Ti = int(T); ivec2 c = PX / Ti, q = PX - c * Ti; vec3 col = gnd;
        if (q.x < Ti - 1 && q.y < Ti - 1) { float v = mk(c), m = caus((vec2(PX) + 0.5) / res.y, t2, scale) * gain * (0.3 + 0.9 * slow); bool mark = v > 0.6;
          if (hash(PX) < m) col = mark ? q0 : kl; else if (mark && bayer(PX) < 0.5) col = q0 * 0.6; else if (!mark && bayer(PX) < 0.08) col = k2 * 0.5; }
        o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { self.t2 = (self.t2 || 0) + dt * (0.35 + 1.3 * s.slowLevel) * 0.6; const T = px1080(self.c, o.tile), W = self.c.width, H = self.c.height, cols = Math.floor(W / T), rows = Math.floor(H / T), I = trackInfo(s, self, dt);
      return { t2: self.t2, T, mrows: upMask(self, cols, rows, I, G => { layout(G, I, [[{ k: "title", m: 1 }], [{ k: "time", m: 3 }, { k: "left", m: 1, al: "r" }]], { x: 4, y: 4, w: cols - 8, h: rows - 12 }, 4); for (let i = 0; i < cols; i++) { G.a[(rows - 5) * cols + i] = 2; G.a[(rows - 4) * cols + i] = 2; } }) }; }));
}
