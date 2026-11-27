// Board: Music box disc (kept twice), refined
{ const DISC = `uniform float H0, H1, notes[24];
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; }
      vec2 d = vec2(G) + 0.5 - sres * 0.5; float r = length(d), R = sres.y * 0.44, R1 = R * 0.34, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853;
      bool pass = H0 <= H1 ? (a > H0 && a <= H1) : (a > H0 || a <= H1);
      if (pass) { float tr = (r - R1) / (R - R1) * 24.0; int k = int(floor(tr)); float f = fract(tr); o = vec4(k >= 0 && k < 24 && f > 0.28 && f < 0.72 && notes[min(k, 23)] > 0.5 ? 1.0 : 0.0, 0.0, 0.0, 1.0); } else o = c; }`;
  const ext = (s, o, self, dt) => { const H1 = 2 * Math.PI * ((s.time / o.rev) % 1), H0 = self.H === undefined ? H1 : self.H; self.H = H1; const P = px1080(self.c, o.pitch), W = self.c.width, Hh = self.c.height, I = trackInfo(s, self, dt), R = Hh * 0.44;
    return { H0, H1, notes: holds(s, self, 24, o.thr), P, mrows: upMask(self, Math.floor(W / P), Math.floor(Hh / P), I, G => labelText(G, I, W / 2 / P, Hh / 2 / P, R * 0.3 / P)) }; };
  const OPTS = [["rev", "Seconds a turn", 4, 30, 1, 12], ["thr", "Punch threshold", 0.04, 0.4, 0.01, 0.1], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]];
  const keep = DEMOS[1]; keep.name += " (as kept)";
  DEMOS.length = 0; DEMOS.push(keep,
    TS({ name: "Plucked comb", rule: "on or off, one ink, plus amber",
      opts: OPTS, what: "Music box disc with a real comb and a paper label. One pixel is part of a punched slot, a comb tooth or a dot of print. Along the head line sits the comb, one tooth per track; a tooth lights up white while a slot is passing under it, so you see exactly which notes the box is playing now, while the disc behind shows what it played over the last turn. The centre carries a paper label printed with the title, artist, time and key, the paper lit at an even level and the print left dark.",
      try: ["Watch the comb: it flickers into chords as the slots pass.", "Seconds a turn 4 makes the comb busy; 30 slows the disc to a crawl.", "Read the label from the chair."],
      spec: [["Comb", "24 teeth, 3 px long, on the head line at each track's centre; white while that track's note holds, else dim amber"], ["Label", "Radius 30 % of the disc: curved title and artist, time above the spindle, key below; paper amber 35 %, print off"], ["Slots", "As kept: 24 tracks, punched while a note holds"], ["Real", "Polyphon and Symphonion discs, comb and star wheels"]] },
    { sim: DISC, show: `uniform float H1, P, notes[24];
      void main() { vec2 d = vec2(G) + 0.5 - res * 0.5; float r = length(d), R = res.y * 0.44, R1 = R * 0.34, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853; vec3 col = gnd;
        if (r < R) { if (r > R1 && texelFetch(prev, G, 0).r > 0.5) col = INK * (0.55 + 0.45 * slow); float da = abs(a - H1); da = min(da, 6.2831853 - da);
          float tr = (r - R1) / (R - R1) * 24.0; int k = int(floor(tr)); if (r > R1 && da * r < 1.6 && fract(tr) > 0.35 && fract(tr) < 0.65) col = notes[min(k, 23)] > 0.5 ? INK : AMBER * 0.4;
          if (abs(r - R) < 0.6 && hash(G) < 0.4) col = INK * 0.25; }
        if (r < R * 0.3 && r > 3.0) col = mk(PX / int(P)) > 0.6 ? gnd : AMBER * 0.35;
        o = vec4(col, 1.0); }` }, ext),
    TS({ name: "Steel disc", rule: "any level, never blended",
      opts: OPTS, what: "Music box disc made as a real steel disc and lit from below in the cover's colours. One pixel is part of a slot, a drive hole, or a dot on the steel. The disc carries a ring of drive holes round its rim, as Polyphon discs do, and a fine turned finish of faint concentric lines. The slots are lit by lamps below: low tracks by the cover's first colour, middle tracks by the second, high tracks by the third, each brighter when its register is loud. The label is printed in the centre as on Plucked comb.",
      try: ["See the colour of the score change as the music moves between registers.", "Look at the rim: the drive holes stay put while the slots are re-punched.", "Press C: other covers' lamps."],
      spec: [["Drive holes", "Every 7.5°, 2 × 4 px, at 97 % of the radius, always lit dimly"], ["Finish", "Faint lit pixels on every 3rd ring, 4 % of them"], ["Slots", "Lit in cover colour 1, 2 or 3 by track third, level 0.4 + 0.8 × that register"], ["Label", "As Plucked comb"]] },
    { sim: DISC, show: `uniform float H1, P;
      void main() { vec2 d = vec2(G) + 0.5 - res * 0.5; float r = length(d), R = res.y * 0.44, R1 = R * 0.34, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853; vec3 col = gnd;
        if (r < R) { if (int(r) % 3 == 0 && hash(G) < 0.04) col = INK * 0.07; float tr = (r - R1) / (R - R1); int third = int(clamp(tr * 3.0, 0.0, 2.0));
          if (r > R1 && texelFetch(prev, G, 0).r > 0.5) col = (third == 0 ? k1 : third == 1 ? k2 : k3) * min(1.0, 0.4 + 0.8 * (third == 0 ? sband(0.1) : third == 1 ? sband(0.45) : sband(0.85)));
          float ah = mod(a, 0.1309) - 0.0654; if (abs(r - R * 0.97) < 2.0 && abs(ah * r) < 1.0) col = kl * 0.4;
          float da = abs(a - H1); da = min(da, 6.2831853 - da); if (da * r < 0.6 && r > R1 && int(r) % 2 == 0) col = kl * 0.6; }
        if (r < R * 0.3 && r > 3.0) col = mk(PX / int(P)) > 0.6 ? gnd : AMBER * 0.35;
        o = vec4(col, 1.0); }` }, ext));
}
