// Board: Chord chart rim (round 7 keep), refined
{ const DISC = `uniform float H0, H1, notes[24];
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; }
      vec2 d = vec2(G) + 0.5 - sres * 0.5; float r = length(d), R = sres.y * 0.44, R1 = R * 0.34, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853;
      bool pass = H0 <= H1 ? (a > H0 && a <= H1) : (a > H0 || a <= H1);
      if (pass) { float tr = (r - R1) / (R - R1) * 24.0; int k = int(floor(tr)); float f = fract(tr); o = vec4(k >= 0 && k < 24 && f > 0.28 && f < 0.72 && notes[min(k, 23)] > 0.5 ? 1.0 : 0.0, 0.0, 0.0, 1.0); } else o = c; }`;
  const SHOW = `uniform float H1, P;
    void main() { vec2 d = vec2(G) + 0.5 - res * 0.5; float r = length(d), R = res.y * 0.44, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853; vec3 col = gnd;
      if (r < R) { if (texelFetch(prev, G, 0).r > 0.5) col = INK * (0.55 + 0.45 * slow); float da = abs(a - H1); da = min(da, 6.2831853 - da);
        if (da * r < 0.6 && r > R * 0.34 && int(r) % 2 == 0) col = AMBER; if (abs(r - R) < 0.6 && hash(G) < 0.4) col = INK * 0.25; }
      float v = mk(PX / int(P)); if (v > 0.6) col = AMBER; else if (v > 0.1 && black < 0.5) col = AMBER * 0.075;
      o = vec4(col, 1.0); }`;
  const chords = (s, o, self, I, H1) => { self.ch = self.ch || []; const cn = I.chord.replace(" MAJOR", "").replace(" MINOR", "M"); if (cn !== self.cand) { self.cand = cn; self.ct = 0; } self.ct += 1 / 60;
    if (self.ct > 0.4 && cn !== "N.C." && (!self.ch.length || self.ch[self.ch.length - 1].n !== cn)) self.ch.push({ n: cn, a: H1, t: s.time }); self.ch = self.ch.filter(c => s.time - c.t < o.rev && s.time >= c.t); return self.ch; };
  const OPTS = [["rev", "Seconds a turn", 4, 30, 1, 16], ["thr", "Punch threshold", 0.04, 0.4, 0.01, 0.1], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]];
  const keep = DEMOS[2]; keep.name += " (as kept)";
  DEMOS.length = 0; DEMOS.push(keep,
    TS({ name: "Chord in the centre", rule: "on or off, one ink, plus amber", opts: OPTS,
      what: "Chord chart rim with the chord sounding now set large in the centre. One pixel is part of a slot or a dot of print. The rim keeps the chart of the last turn's chords, engraved where the comb stood when each began; the centre now holds the present chord in large Doto letters, with the key and the running time small beneath it. So the disc reads from the inside out as now, then the recent past round the rim, then the score of slots between.",
      try: ["Play along: the centre names the chord, the rim reminds you of the last few.", "On ambient music the centre shows N.C. (no chord).", "Seconds a turn 30 keeps a longer chart."],
      spec: [["Centre", "Current chord, Doto at 3 dots spacing (root and MAJOR or MINOR); key and elapsed below"], ["Rim", "As kept: chord names engraved at the comb's angle, cleared after a turn"], ["Chord", "Best major or minor triad over 0.3 s; held 0.4 s before it is engraved"], ["Slots", "As kept"]] },
    { sim: DISC, show: SHOW },
    (s, o, self, dt) => { const H1 = 2 * Math.PI * ((s.time / o.rev) % 1), H0 = self.H === undefined ? H1 : self.H; self.H = H1; const P = px1080(self.c, o.pitch), W = self.c.width, Hh = self.c.height, cols = Math.floor(W / P), rows = Math.floor(Hh / P), I = trackInfo(s, self, dt), R = Hh * 0.44, ch = chords(s, o, self, I, H1);
      return { H0, H1, notes: holds(s, self, 24, o.thr), P, mrows: upMask(self, cols, rows, I, G => { for (const c of ch) G.arc(textPat(c.n), W / 2 / P, Hh / 2 / P, (R + 14 * P) / P, c.a, 1, false);
          const big = textPat(I.chord), m = Math.max(1, Math.min(3, Math.floor(R * 0.6 / P / big.w))); G.put(big, Math.round(W / 2 / P - big.w * m / 2), Math.round(Hh / 2 / P - 10 * m), m);
          const sm = textPat("KEY " + I.key + "   " + fmt(I.elapsed)); G.put(sm, Math.round(W / 2 / P - sm.w / 2), Math.round(Hh / 2 / P + 6), 1); }, ch.map(c => c.n + c.t.toFixed(1)).join()) }; }),
    TS({ name: "Chord segments", rule: "on or off, one ink, plus amber", opts: OPTS,
      what: "Chord chart rim where every chord has its span. One pixel is part of a slot, an arc or a letter. Just inside the rim, each chord of the last turn is drawn as a dotted arc running from the moment it began to the moment the next one took over, with small bar ticks at the changes, and its name is engraved at the middle of its own arc. Long chords get long arcs and quick changes short ones, so the rim reads as a chord chart with real durations, the way a lead sheet shows bars.",
      try: ["A song with a steady four-chord loop draws four even arcs per cycle.", "A quick turnaround shows as short arcs crowded together.", "The arc of the chord sounding now grows as the comb moves."],
      spec: [["Arc", "Every second pixel at 97 % of the radius, from the chord's start angle to the next start (or the comb)"], ["Ticks", "4-pixel radial ticks at each change"], ["Name", "Doto, curved, at the arc's middle"], ["Clearing", "Arcs older than a turn are removed"]] },
    { sim: DISC, show: SHOW },
    (s, o, self, dt) => { const H1 = 2 * Math.PI * ((s.time / o.rev) % 1), H0 = self.H === undefined ? H1 : self.H; self.H = H1; const P = px1080(self.c, o.pitch), W = self.c.width, Hh = self.c.height, cols = Math.floor(W / P), rows = Math.floor(Hh / P), I = trackInfo(s, self, dt), R = Hh * 0.44, ch = chords(s, o, self, I, H1), cx = W / 2 / P, cy = Hh / 2 / P, rr = R * 0.97 / P;
      return { H0, H1, notes: holds(s, self, 24, o.thr), P, mrows: upMask(self, cols, rows, I, G => { ch.forEach((c, i) => { const a0 = c.a, a1raw = i + 1 < ch.length ? ch[i + 1].a : H1, a1 = a1raw < a0 ? a1raw + 2 * Math.PI : a1raw;
            for (let a = a0; a < a1; a += 2 / rr) G.a[Math.round(cy - Math.cos(a) * rr) * cols + Math.round(cx + Math.sin(a) * rr)] = 2; for (let q = 0; q < 4; q++) G.a[Math.round(cy - Math.cos(a0) * (rr - q)) * cols + Math.round(cx + Math.sin(a0) * (rr - q))] = 2;
            G.arc(textPat(c.n), cx, cy, rr + 10, (a0 + a1) / 2, 1, false); }); }, ch.map(c => c.n + c.t.toFixed(1)).join() + Math.floor(H1 * 20)) }; }));
}
