// Board: Label (round 6, Readout board)
{ const GROOVES = `float now = clamp(time / max(dur, 1.0), 0.0, 1.0), rn = R - now * R * 0.53;
      if (r < R && r > R * 0.47) { float h = facet(d, ang), u = (R - r) / (R * 0.53), m = 0.35 + 0.65 * loud(u); bool played = r >= rn, land = int(r) % 3 == 0;
        float w = width * (played ? 0.6 : 1.6), g1 = bow(phi, 0.9, w), g2 = bow(phi, -0.7, w * 0.6), k = played ? 1.0 : 0.5;
        if (!land && h < g1 * g1 * m * k) col = played ? INK : INK * 0.35; else if (!land && h < g2 * g2 * m * 0.8 * k) col = played ? AMBER : AMBER * 0.35; }`;
  const OPTS = [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]];
  const MASK = (deadwax) => (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt), R = Math.floor(H * 0.47), RL = R * 0.44;
    return { ang: spin(o, self, dt), P, mrows: upMask(self, cols, rows, I, G => { labelText(G, I, W / 2 / P, H / 2 / P, RL / P);
      if (deadwax) { const t = textPat([I.app, I.rate ? (I.rate / 1000).toFixed(1) + " KHZ" : "", I.bits ? I.bits + " BIT" : "", I.device, "SIDE A"].filter(Boolean).join("  ·  ")), rr = R * 0.455 / P; G.arc(t, W / 2 / P, H / 2 / P, rr + 3, Math.PI * 0.5, 1, false); } }) }; };
  swap(DEMOS[3],
    TS({ name: "Label conventions", rule: "any level, never blended", opts: OPTS,
      what: "One pixel is a dot of print, and the label is set the way record labels are. The title follows the top of the label in an arc, the artist and album follow the bottom arc the other way up, as on a real label; the running time sits large above the spindle and the time left, tempo, key and chord small below it. Between the label and the grooves, in the smooth run-out, the technical facts are engraved the way pressing plants scratch matrix numbers into the dead wax: player, sample rate, bit depth and output. Engraving shows only where the lamp catches it.",
      try: ["Read the curved title from the chair; then walk up and read the dead-wax engraving inside the highlight.", "Print pitch 1 is real label small print; 3 to 4 is bold.", "Spin 0 holds the grooves still; the label stays still either way."],
      spec: [["Arcs", "Title clockwise round the top, letter tops outward; artist · album round the bottom, tops inward; one dot per print cell"], ["Centre", "Elapsed (largest figures that fit), remaining · tempo, key · chord"], ["Dead wax", "A ring between label and grooves; engraved dots lit where the lamp's highlight falls, faint elsewhere"], ["Real", "Label typography and dead-wax matrix engravings"]] },
    { show: REC + `uniform float ang, width, P;
      void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d), phi = atan(d.y, d.x); vec3 col = gnd; float v = mk(PX / int(P));
        ` + GROOVES + `
        else if (r <= R * 0.47 && r > R * 0.44) { float g = bow(phi, 0.9, 0.3) + bow(phi, -0.7, 0.2); if (v > 0.6) col = g > 0.15 ? INK : INK * 0.22; }
        else if (r <= R * 0.44 && r > R * 0.025) { if (v < 0.6) col = AMBER * (0.3 + 0.08 * slow); }
        if (length(d - vec2(rn, 0.0)) < 2.0) col = RED;
        o = vec4(col, 1.0); }` }, MASK(true)),
    TS({ name: "Foil label", rule: "on or off, two inks at two levels",
      opts: OPTS,
      what: "One pixel is a dot of foil on a turning label. Here the label turns with the record, as a real one does, and its print is foil-stamped: the letters are made of tiny reflective facets, so they are dim like the paper until the lamp's highlight sweeps across them, and then they flash white, a few letters at a time. At slow spin you read the title, the artist and the time as they pass through the light, the way you catch a label's gold print on a turntable; the paper itself is a dim even amber.",
      try: ["Spin 0.03: words come into the light one after another as the label turns.", "Spin 0 with the label at rest: the parts under the highlight glint, the rest is dim print.", "Highlight width 0.6 lights most of the label at once."],
      spec: [["Foil", "A print dot is white when its own fixed facet value is below the lamp highlight² at its current angle; otherwise 30 % white"], ["Turning", "Print is sampled from the label rotated by the record's angle, nearest cell"], ["Paper", "Amber at 22 %"], ["Real", "Foil-stamped record labels"]] },
    { show: REC + `uniform float ang, width, P;
      void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d), phi = atan(d.y, d.x); vec3 col = gnd;
        ` + GROOVES + `
        else if (r <= R * 0.44 && r > R * 0.025) { float ca = cos(ang), sa = sin(ang); vec2 rd = vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y); float v = mk(ivec2(floor((rd + res * 0.5) / P)));
          if (v > 0.6) { float g = bow(phi, 0.9, width) + bow(phi, -0.7, width * 0.6); col = hash(ivec2(floor(rd))) < g * g * 1.2 ? INK : INK * 0.3; } else col = AMBER * 0.22; }
        if (length(d - vec2(rn, 0.0)) < 2.0) col = RED;
        o = vec4(col, 1.0); }` }, MASK(false)));
}
