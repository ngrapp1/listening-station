// Board: Music box disc (round 5, Together board)
{ const DISC = `uniform float H0, H1, notes[36], tracks;
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; }
      vec2 d = vec2(G) + 0.5 - sres * 0.5; float r = length(d), R = sres.y * 0.44, R1 = R * 0.34, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853;
      bool pass = H0 <= H1 ? (a > H0 && a <= H1) : (a > H0 || a <= H1);
      if (pass) { float tr = (r - R1) / (R - R1) * tracks; int k = int(floor(tr)); float f = fract(tr); bool punch = k >= 0 && k < int(tracks) && f > 0.28 && f < 0.72 && notes[min(k, 35)] > 0.5; o = vec4(punch ? 1.0 : 0.0, 0.0, 0.0, 1.0); }
      else o = c; }`;
  const SHOW = `uniform float H1, P;
    void main() { vec2 d = vec2(G) + 0.5 - res * 0.5; float r = length(d), R = res.y * 0.44, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853; vec3 col = gnd;
      if (r < R) { if (texelFetch(prev, G, 0).r > 0.5) col = INK * (0.55 + 0.45 * slow); float da = abs(a - H1); da = min(da, 6.2831853 - da);
        if (da * r < 0.6 && r > R * 0.34 && int(r) % 2 == 0) col = AMBER; if (abs(r - R) < 0.6 && hash(G) < 0.4) col = INK * 0.25; if (r < 3.0) col = INK * 0.4; }
      float v = mk(PX / int(P)); if (v > 0.6) col = AMBER; else if (v > 0.1 && black < 0.5) col = AMBER * 0.075;
      o = vec4(col, 1.0); }`;
  const H = (s, o, self) => { const H1 = 2 * Math.PI * ((s.time / o.rev) % 1), H0 = self.H === undefined ? H1 : self.H; self.H = H1; return { H0, H1 }; };
  swap(DEMOS[1],
    TS({ name: "Note tracks", rule: "on or off, one ink, plus amber",
      opts: [["rev", "Seconds a turn", 4, 30, 1, 12], ["thr", "Note threshold", 0.3, 0.95, 0.01, 0.7], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "One pixel is part of a slot punched for a note, and now the disc's tracks are real notes. There are 36 tracks: the twelve notes in three registers, low near the centre, middle, and high at the rim, C to B within each register outward. A slot is punched in a note's track while that note is clearly sounding in that register. Along the comb, at the top, every track is labelled with its note name in small print, so a held chord reads as three slots side by side whose names you can look up at the comb; the centre carries the title and the running time.",
      try: ["Play a song you know the chords of and read them at the comb as they pass.", "Note threshold 0.95 punches only the strongest note of each register; 0.4 punches every note present.", "Seconds a turn 30 keeps a whole verse of score on the disc."],
      spec: [["Track", "36 = 12 notes × 3 registers (40 to 250 Hz, 250 Hz to 2 kHz, 2 to 16 kHz)"], ["Note", "On when the note's strength ≥ threshold × the strongest note and its register is above 0.15"], ["Comb labels", "Doto letters beside the comb, one per track; C labels a little larger"], ["Centre", "Title and elapsed, printed"]] },
    { sim: DISC, show: SHOW },
    (s, o, self, dt) => { const mx = Math.max(0.05, ...s.chroma), reg = [band(s.bands, 0.1), band(s.bands, 0.45), band(s.bands, 0.85)]; self.n36 = self.n36 || new Float32Array(36);
      for (let g = 0; g < 3; g++) for (let k = 0; k < 12; k++) self.n36[g * 12 + k] = s.chroma[k] >= o.thr * mx && reg[g] > 0.15 ? 1 : 0;
      const P = px1080(self.c, o.pitch), W = self.c.width, Hh = self.c.height, cols = Math.floor(W / P), rows = Math.floor(Hh / P), I = trackInfo(s, self, dt), R = Hh * 0.44, R1 = R * 0.34;
      const mr = upMask(self, cols, rows, I, G => { for (let t = 0; t < 36; t++) { const nm = NOTE[t % 12], p = textPat(nm), y = (Hh / 2 - (R1 + (t + 0.5) / 36 * (R - R1))) / P; if (t % 12 === 0 || (R - R1) / 36 / P > 9) G.put(p, Math.round(W / 2 / P - p.w - 3), Math.round(y - 5), 1); }
        layout(G, I, [[{ k: "time", m: 2, al: "c" }], [{ k: "title", m: 1, al: "c" }]], { x: Math.floor((W / 2 - R1 * 0.8) / P), y: Math.floor((Hh / 2 - R1 * 0.5) / P), w: Math.floor(R1 * 1.6 / P), h: Math.floor(R1 / P) }, 2); });
      return Object.assign(H(s, o, self), { notes: self.n36, tracks: 36, P, mrows: mr }); }),
    TS({ name: "Chord chart rim", rule: "on or off, one ink, plus amber",
      opts: [["rev", "Seconds a turn", 4, 30, 1, 16], ["thr", "Punch threshold", 0.04, 0.4, 0.01, 0.1], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "One pixel is part of a punched slot or of an engraved letter, and the disc carries its own chord chart. The tracks are punched as in the kept disc. In addition, each time the chord changes, its name is engraved round the rim at the angle where the comb stood at that moment, so the rim of the disc becomes a chart of the last turn's harmony, written in the order it happened. As the comb comes round again, the old names are cleared and the new ones engraved, exactly as the slots are re-punched.",
      try: ["Watch a name being engraved at the comb when the harmony moves.", "Seconds a turn 30 keeps a long chart; 6 shows only the last bar or two.", "On ambient music with no clear chords the rim stays almost empty."],
      spec: [["Engraving", "Chord name (root and major or minor) in Doto, curved along the rim, at the comb's angle when the chord changed; a chord must hold 0.4 s"], ["Clearing", "Names older than one turn are removed"], ["Tracks", "As kept: 24 band groups, punched while a note holds"], ["Centre", "Elapsed and key, printed"]] },
    { sim: DISC, show: SHOW },
    (s, o, self, dt) => { const h = holds(s, self, 24, o.thr); self.n36 = self.n36 || new Float32Array(36); for (let k = 0; k < 36; k++) self.n36[k] = k < 24 ? h[k] : 0;
      const hh = H(s, o, self), P = px1080(self.c, o.pitch), W = self.c.width, Hh = self.c.height, cols = Math.floor(W / P), rows = Math.floor(Hh / P), I = trackInfo(s, self, dt), R = Hh * 0.44;
      self.ch = self.ch || []; const cn = I.chord.replace(" MAJOR", "").replace(" MINOR", "M"); if (cn !== self.cand) { self.cand = cn; self.ct = 0; } self.ct += dt;
      if (self.ct > 0.4 && cn !== "N.C." && (!self.ch.length || self.ch[self.ch.length - 1].n !== cn)) self.ch.push({ n: cn, a: hh.H1, t: s.time });
      self.ch = self.ch.filter(c => s.time - c.t < o.rev && s.time >= c.t);
      const mr = upMask(self, cols, rows, I, G => { for (const c of self.ch) G.arc(textPat(c.n), W / 2 / P, Hh / 2 / P, (R + 14 * P) / P, c.a, 1, false);
        layout(G, I, [[{ k: "time", m: 2, al: "c" }], [{ k: "key", m: 1, al: "c" }]], { x: Math.floor((W / 2 - R * 0.27) / P), y: Math.floor((Hh / 2 - R * 0.16) / P), w: Math.floor(R * 0.54 / P), h: Math.floor(R * 0.4 / P) }, 2); }, self.ch.map(c => c.n + c.t.toFixed(1)).join());
      return Object.assign(hh, { notes: self.n36, tracks: 24, P, mrows: mr }); }));
}
