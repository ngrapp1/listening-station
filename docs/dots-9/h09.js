// Board: Foil label (round 7 keep), refined
{ const GROOVES = `float now = clamp(time / max(dur, 1.0), 0.0, 1.0), rn = R - now * R * 0.53;
      if (r < R && r > R * 0.47) { float h = facet(d, ang), u = (R - r) / (R * 0.53), m = 0.35 + 0.65 * loud(u); bool played = r >= rn, land = int(r) % 3 == 0;
        float w = width * (played ? 0.6 : 1.6), g1 = bow(phi, 0.9, w), g2 = bow(phi, -0.7, w * 0.6), k = played ? 1.0 : 0.5;
        if (!land && h < g1 * g1 * m * k) col = played ? INK : INK * 0.35; else if (!land && h < g2 * g2 * m * 0.8 * k) col = played ? AMBER : AMBER * 0.35; }`;
  const OPTS = [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]];
  // layer 1 (red): the foil, curved title and artist; layer 2 (green): matte print that does not turn
  const masks = (matte, deadwax) => (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt), R = Math.floor(H * 0.47), RL = R * 0.44, cx = W / 2 / P, cy = H / 2 / P, rc = RL / P;
    return { ang: spin(o, self, dt), P, mrows: upMask(self, cols, rows, I, G => { const aw = Math.floor(rc * 0.8 * 2.3); G.arc(textPat(I.title || "", aw), cx, cy, rc * 0.8, 0, 1, false); G.arc(textPat([I.artist, I.album].filter(Boolean).join(" · "), aw), cx, cy, rc * 0.8, Math.PI, 1, true);
      G.b = new Uint8Array(cols * rows); const T = new Grid(cols, rows); if (matte) { const t = figPat(fmt(I.elapsed)), m = Math.max(1, Math.min(4, Math.floor(rc / t.w))); T.put(t, Math.round(cx - t.w * m / 2), Math.round(cy - rc * 0.16 - 7 * m), m); const l = textPat(fmt(-I.remaining) + "  " + I.key); T.put(l, Math.round(cx - l.w / 2), Math.round(cy + rc * 0.14), 1); }
      else { const t = figPat(fmt(I.elapsed)), m = Math.max(1, Math.min(3, Math.floor(rc * 0.9 / t.w))); G.put(t, Math.round(cx - t.w * m / 2), Math.round(cy - rc * 0.16 - 7 * m), m); }
      if (deadwax) { const t = textPat([I.app, I.rate ? (I.rate / 1000).toFixed(1) + " KHZ" : "", I.bits ? I.bits + " BIT" : "", I.device].filter(Boolean).join("  ·  ")); T.arc(t, cx, cy, R * 0.455 / P + 3, Math.PI * 0.5, 1, false); }
      for (let i = 0; i < T.a.length; i++) if (T.a[i] === 2) G.b[i] = 2; }) }; };
  const SHOW = (paper, foil) => REC + `uniform float ang, width, P;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d), phi = atan(d.y, d.x); vec3 col = gnd; ivec2 cc = PX / int(P); float m2 = mk(cc) >= 0.0 && cc.y < int(mrows) ? texelFetch(img, cc, 0).g : 0.0;
      ` + GROOVES + `
      else if (r <= R * 0.47 && r > R * 0.44) { float g = bow(phi, 0.9, 0.3) + bow(phi, -0.7, 0.2); if (m2 > 0.5) col = g > 0.15 ? INK : INK * 0.22; }
      else if (r <= R * 0.44 && r > R * 0.025) { float ca = cos(ang), sa = sin(ang); vec2 rd = vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y); float v = mk(ivec2(floor((rd + res * 0.5) / P)));
        if (m2 > 0.5) col = gnd; else if (v > 0.6) { float g = bow(phi, 0.9, width) + bow(phi, -0.7, width * 0.6); col = hash(ivec2(floor(rd / 2.0))) < g * g * 1.2 ? ` + foil + ` : ` + foil + ` * 0.3; } else col = ` + paper + `; }
      if (length(d - vec2(rn, 0.0)) < 2.0) col = RED;
      o = vec4(col, 1.0); }`;
  const keep = DEMOS[2]; keep.name += " (as kept)";
  DEMOS.length = 0; DEMOS.push(keep,
    TS({ name: "Matte time", rule: "on or off, two inks at two levels", opts: OPTS,
      what: "Foil label with a hierarchy of finishes. One pixel is a dot of print or of paper. The decorative parts, the title round the top and the artist round the bottom, stay foil: they turn with the label and only flash white as they pass under the lamp. The information you need at a glance, the running time, the time left and the key, is printed in matte ink in the middle of the label, held still and always readable. Foil glints sparkle in 2 × 2 grains, coarser than the vinyl's, as stamped foil does.",
      try: ["From the chair the time is always readable; the title arrives as it turns into the light.", "Spin 0.03 for a slow, readable rotation.", "Highlight width 0.5 lights more of the foil at once."],
      spec: [["Foil", "Title and artist arcs; rotate with the record; white where a 2 × 2 grain's fixed value is below the highlight², else 30 %"], ["Matte", "Elapsed (large), remaining and key; pixels off, held still"], ["Paper", "Amber at 22 %"], ["Real", "Foil stamping with matte overprint"]] },
    { show: SHOW("AMBER * 0.22", "INK") }, masks(true, false)),
    TS({ name: "Coloured label", rule: "on or off, the cover's colours at two levels", opts: OPTS,
      what: "Foil label printed on paper in the cover's colour, with the dead wax engraved. One pixel is a dot of foil, paper or engraving. The label paper takes the cover's first colour at a low level, the foil glints in its lightest colour, and the running time is printed in the middle as matte print. In the smooth run-out between label and grooves, the technical facts are engraved (player, sample rate, bit depth, output) and show only where the lamp catches them, as on Label conventions.",
      try: ["Press C to reprint the label for another cover.", "Read the dead wax inside the highlight.", "Spin 0 holds the foil still."],
      spec: [["Paper", "Cover colour 1 at 35 %"], ["Foil", "Lightest cover colour, glint as Matte time"], ["Dead wax", "Engraved dots lit where the lamp's highlight falls, faint elsewhere"], ["Matte", "Elapsed and remaining, held still"]] },
    { show: SHOW("k1 * 0.35", "kl") }, masks(true, true)));
}
