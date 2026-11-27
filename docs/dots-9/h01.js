// Board: Annotated map (round 7 keep), refined
{ const HILLS = `float H(vec2 p) { vec2 uv = p / res.y; float a = res.x / res.y, h = 0.15 * uv.y;
      for (int i = 0; i < 8; i++) { float fi = float(i); vec2 c = vec2(a * (fi + 0.5) / 8.0 + 0.05 * sin(time * 0.07 + fi * 2.1), 0.5 + 0.28 * sin(time * 0.05 + fi * 1.3));
        vec2 d = uv - c; h += (0.15 + sband((fi + 0.5) / 8.0)) * exp(-dot(d, d) * 14.0); } return h; }`;
  const Hjs = (x, y, s, W, H) => { const uv = [x / H, y / H], a = W / H; let h = 0.15 * uv[1]; for (let i = 0; i < 8; i++) { const c = [a * (i + 0.5) / 8 + 0.05 * Math.sin(s.time * 0.07 + i * 2.1), 0.5 + 0.28 * Math.sin(s.time * 0.05 + i * 1.3)], d = [uv[0] - c[0], uv[1] - c[1]]; h += (0.15 + band(s.slow, (i + 0.5) / 8)) * Math.exp(-(d[0] * d[0] + d[1] * d[1]) * 14); } return h; };
  const BANDS = ["40", "80", "160", "320", "640", "1.3K", "2.5K", "5K"];
  const MAP = `uniform float levels, P;
    void main() { vec2 p = vec2(PX); float h = H(p), a = floor(h * levels), b = floor(H(p + vec2(1.0, 0.0)) * levels), c = floor(H(p + vec2(0.0, 1.0)) * levels); bool on = a != b || a != c;
      int idx = int(max(a, max(b, c))); vec3 col = on ? (IDX && idx % 5 == 0 ? kl : stop(int(clamp(h * 3.6 - 0.3, 0.0, 3.0)))) : gnd;
      ivec2 cc = PX / int(P); float v = mk(cc), g = texelFetch(img, ivec2(cc.x, cc.y), 0).g; if (g > 0.5 && cc.y < int(mrows)) col = gnd; if (v > 0.6) col = kl; else if (v > 0.1 && black < 0.5) col = kl * 0.075;
      o = vec4(col, 1.0); }`;
  const keep = DEMOS[1]; keep.name += " (as kept)";
  DEMOS.length = 0; DEMOS.push(keep,
    TS({ name: "Map furniture", rule: "on or off, the cover's colours",
      opts: [["levels", "Contour lines", 6, 60, 1, 22], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "Annotated map, finished like a survey sheet. One pixel is a point of a contour line or a dot of print. A neat line frames the map; along its bottom edge the frequency of each hill's column is printed as a scale (40 Hz to 5 kHz), as a map prints its grid values. In the top right, a compass rose of dots points north to the song's key: the letter at its tip is the key's root, and it turns only when the key estimate changes. The cartouche at bottom left keeps the title, artist and time; a line under it states the contour interval.",
      try: ["Read the scale along the bottom: each hill stands over its own frequency.", "Watch the compass on a key change: the letter at north changes.", "Print pitch 1 is cartographic small print; 3 reads across the room."],
      spec: [["Neat line", "A one-dot border two dots inside the screen edge"], ["Scale", "Rewind figures at each band group's base position, with a tick"], ["Compass", "8 rays of dots; N carries the key root in Doto"], ["Kept", "Hills, spot heights and cartouche as round 7"]] },
    { show: HILLS + MAP.replace("IDX", "false") },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt); self.tk = (self.tk || 0) + dt;
      return { P, mrows: upMask(self, cols, rows, I, G => { for (let i = 2; i < cols - 2; i++) { G.a[2 * cols + i] = 2; G.a[(rows - 3) * cols + i] = 2; } for (let j = 2; j < rows - 2; j++) { G.a[j * cols + 2] = 2; G.a[j * cols + cols - 3] = 2; }
          for (let i = 0; i < 8; i++) { const x = Math.round(W / H * (i + 0.5) / 8 * H / P), t = textPat(BANDS[i]); G.put(t, x - (t.w >> 1), rows - 18, 1); G.a[(rows - 4) * cols + x] = 2; G.a[(rows - 5) * cols + x] = 2; }
          for (let i = 0; i < 8; i++) { const [x, y] = [(W / H * (i + 0.5) / 8 + 0.05 * Math.sin(s.time * 0.07 + i * 2.1)) * H, (0.5 + 0.28 * Math.sin(s.time * 0.05 + i * 1.3)) * H], db = Math.round(20 * Math.log10(Math.max(1e-3, band(s.slow, (i + 0.5) / 8)))), t = textPat(String(db)); G.put(t, Math.round(x / P - t.w / 2), Math.round(y / P - 14), 1); }
          const cx = cols - 40, cy = 40, root = (I.key || "C").split(" ")[0]; for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, L = k % 2 ? 9 : 18; for (let r = 3; r < L; r++) G.a[Math.round(cy - Math.cos(a) * r) * cols + Math.round(cx + Math.sin(a) * r)] = 2; } const n = textPat(root); G.put(n, cx - (n.w >> 1), cy - 33, 1);
          layout(G, I, [[{ k: "title", m: 1 }], [{ k: "sub", m: 1 }], [{ k: "time", m: 2 }, { k: "left", m: 1, al: "r" }]], { x: 6, y: rows - 64, w: Math.floor(cols * 0.32), h: 40 }, 2);
          const ci = textPat("CONTOUR INTERVAL 1/" + o.levels); G.put(ci, 6, rows - 22 - 12, 1); }, String(Math.floor(self.tk * 4)) + o.levels) }; }),
    TS({ name: "Index contours", rule: "on or off, the cover's colours",
      opts: [["levels", "Contour lines", 10, 60, 5, 25], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "Annotated map with index contours, as topographic maps draw them. One pixel is a point of a contour or a dot of print. Every fifth contour is an index contour, drawn in the cover's lightest colour, and its value is printed on the line itself where it crosses the middle of the map, with the line broken around the figures, which is how surveyors label heights. The labels ride along as the hills rise and fall with the music, and the spot heights still sit on the summits.",
      try: ["Follow an index contour round a hill: the figure printed in its gap is its level.", "Contour lines 50 makes dense terrain with many index lines; 15 a few.", "Watch a loud passage: index labels slide outward as the hills grow."],
      spec: [["Index", "Every 5th contour, lightest cover colour"], ["Labels", "Found along the middle row of the map each 0.2 s; the index number in Rewind figures, with a gap cut in the line"], ["Gap", "Mask layer 2 clears the contour pixels under each label"], ["Real", "Index contours and contour labels on topographic maps"]] },
    { show: HILLS + MAP.replace("IDX", "true") },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt); self.tk = (self.tk || 0) + dt;
      return { P, mrows: upMask(self, cols, rows, I, G => { G.b = new Uint8Array(cols * rows); let prev = null; for (const yy of [0.32, 0.5, 0.68]) { prev = null; for (let x = 8; x < W - 8; x += 3) { const v = Math.floor(Hjs(x, H * yy, s, W, H) * o.levels); if (prev !== null && v !== prev && Math.max(v, prev) % 5 === 0) { const t = figPat(String(Math.max(v, prev))), cx = Math.round(x / P), cy = Math.round(H * yy / P);
              for (let j = -5; j <= 5; j++) for (let i = -t.w / 2 - 2; i <= t.w / 2 + 2; i++) { const X = Math.round(cx + i), Y = cy + j; if (X >= 0 && X < cols && Y >= 0 && Y < rows) G.b[Y * cols + X] = 2; } G.put(t, cx - (t.w >> 1), cy - 3, 1); x += 60; } prev = v; } } }, String(Math.floor(self.tk * 5)) + o.levels) }; }));
}
