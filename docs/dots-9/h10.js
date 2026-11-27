// Board: Watch dial (round 7 keep), refined
{ const GROOVE = (ink) => `float R0 = floor(res.y * 0.42), R1 = floor(res.y * 0.21), turns = max(1.0, ceil(dur / 60.0)), pitch = (R0 - R1) / turns;
      if (r < R0 + pitch * 0.5 && r > R1 - pitch * 0.5) { float a = fract(atan(d.x, -d.y) / 6.2831853), s = (R0 - r) / pitch - a, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + a) * 60.0;
        if (t >= 0.0 && t <= dur) { float l = loud(t / max(dur, 1.0)); if (off < 0.5 + l * pitch * 0.18) {
          if (t <= time) { float age = time - t; if (off < 0.5 || l > bayer(PX)) col = age < 0.3 ? vec3(0.82, 0.88, 1.0) : AMBER * (0.3 + 0.7 * exp(-age / 12.0)); }
          else if (off < 0.5 && hash(PX) < 0.12) col = INK * 0.12; } } }`;
  const bezel = (G, cx, cy, R0, pitch, turns) => { for (let k = 0; k < 60; k++) { const a = k / 60 * 2 * Math.PI, rr = R0 + pitch * 0.5 + 4, big = k % 5 === 0; for (let q = 0; q < (big ? 3 : 1); q++) { const X = Math.round(cx + Math.sin(a) * (rr + q)), Y = Math.round(cy - Math.cos(a) * (rr + q)); if (X >= 0 && Y >= 0 && X < G.c && Y < G.r) G.a[Y * G.c + X] = 2; } }
      [["0", 0], ["15", 0.25], ["30", 0.5], ["45", 0.75]].forEach(([t, f]) => { const p = figPat(t), a = f * 2 * Math.PI, rr = R0 + pitch * 0.5 + 14; G.put(p, Math.round(cx + Math.sin(a) * rr - p.w / 2), Math.round(cy - Math.cos(a) * rr - 3.5), 1); });
      for (let n = 1; n < turns; n++) { const p = figPat(String(n)); G.put(p, Math.round(cx - p.w - 3), Math.round(cy - (R0 - n * pitch) - 3.5), 1); } };
  const geo = (s, self, o) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, turns = Math.max(1, Math.ceil(s.duration / 60)), R0 = Math.floor(H * 0.42) / P, R1 = Math.floor(H * 0.21) / P; return { P, W, H, cols: Math.floor(W / P), rows: Math.floor(H / P), cx: W / 2 / P, cy: H / 2 / P, R0, R1, turns, pitch: (R0 - R1) / turns }; };
  const SUBS = [[-0.45, 0.12], [0.45, 0.12], [0, 0.5]];   // sub-dial centres, as fractions of the centre's radius (x, y)
  const keep = DEMOS[1]; keep.name += " (as kept)";
  DEMOS.length = 0; DEMOS.push(keep,
    TS({ name: "Chronograph", rule: "any level, never blended",
      opts: [["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "Watch dial grown into a chronograph. One pixel is one moment of the groove, a dot of print, or a dot of a hand. Inside the centre, below the running time, three small sub-dials read the music like a chronograph's counters: on the left the tempo (60 to 180 BPM), on the right the stereo width (mono to wide), at the bottom the progress through the track. Each has a ring of tick dots, a label and a dotted hand that moves smoothly; together with the bezel they put every live measurement on one dial.",
      try: ["Watch the BPM hand settle once the beat is found.", "A mono passage swings the stereo hand to its left stop.", "The bottom hand makes one sweep per track."],
      spec: [["Sub-dials", "Radius 18 % of the centre; 270° scales with 11 tick dots; Doto labels BPM, STEREO, TRACK"], ["Hands", "Dotted, lightest ink; tempo 60 to 180 BPM, stereo correlation +1 to −1, progress 0 to 100 %"], ["Main", "Elapsed time above the sub-dials; title on the top arc"], ["Kept", "Groove, bezel and minute numbers as Watch dial"]] },
    { show: `uniform float P, h0, h1, h2;
      void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d); vec3 col = gnd; ` + GROOVE() + `
        float rc = R1 - pitch * 0.5 - 2.0 * P, sr = rc * 0.18; vec2 S[3] = vec2[3](vec2(-0.45, 0.12), vec2(0.45, 0.12), vec2(0.0, 0.5)); float H[3] = float[3](h0, h1, h2);
        for (int i = 0; i < 3; i++) { vec2 q = d - S[i] * rc; float a = -2.356 + H[i] * 4.712; vec2 hd = vec2(sin(a), -cos(a)); float al = dot(q, hd), ac = abs(q.x * hd.y - q.y * hd.x); if (al > 0.0 && al < sr * 0.85 && ac < 0.6 && int(al) % 2 == 0) col = INK; if (length(q) < 1.5) col = INK; }
        float v = mk(PX / int(P)); if (v > 0.6) col = INK; else if (v > 0.1 && black < 0.5) col = INK * 0.075;
        o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const g = geo(s, self, o), I = trackInfo(s, self, dt), rc = g.R1 - g.pitch * 0.5 - 2, sr = rc * 0.18, sm = (k, v) => (self[k] = (self[k] ?? v) + (v - (self[k] ?? v)) * Math.min(1, dt / 0.4));
      const h0 = sm("_bpmHand", I.bpm ? Math.max(0, Math.min(1, (I.bpm - 60) / 120)) : 0), h1 = sm("_stereoHand", Math.max(0, Math.min(1, (1 - I.corr) / 2))), h2 = I.pct;
      return { P: g.P, h0, h1, h2, mrows: upMask(self, g.cols, g.rows, I, G => { bezel(G, g.cx, g.cy, g.R0, g.pitch, g.turns); G.arc(textPat(I.title || "", Math.floor(rc * 1.8)), g.cx, g.cy, rc * 0.86, 0, 1, false);
          const t = figPat(fmt(I.elapsed)), m = Math.max(1, Math.min(3, Math.floor(rc * 0.7 / t.w))); G.put(t, Math.round(g.cx - t.w * m / 2), Math.round(g.cy - rc * 0.45 - 3.5 * m), m);
          SUBS.forEach(([fx, fy], i) => { const x = g.cx + fx * rc, y = g.cy + fy * rc; for (let k = 0; k <= 10; k++) { const a = -2.356 + k / 10 * 4.712; G.a[Math.round(y - Math.cos(a) * sr) * g.cols + Math.round(x + Math.sin(a) * sr)] = 2; }
            const l = textPat(["BPM", "STEREO", "TRACK"][i]); G.put(l, Math.round(x - l.w / 2), Math.round(y + sr * 0.35), 1); }); }) }; }),
    TS({ name: "Lume", rule: "any level, never blended",
      opts: [["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2], ["charge", "Charge time (s)", 2, 60, 1, 12]],
      what: "Watch dial with luminous markers, like a diver's watch in the dark. One pixel is one moment of the groove or a dot of lume paint. The bezel ticks, the figures and the centre print are drawn in lume green, and the lume charges up from the music: loud passages fill it toward full brightness, and in quiet passages it slowly fades, as phosphorescent paint does after the lights go off. So the dial glows brightest after a loud chorus and sinks to a dim glow in the quiet, while the groove keeps its amber afterglow.",
      try: ["Play a loud passage then a quiet one: the markings glow, then slowly fade.", "Charge time 2 s follows the music closely; 60 s keeps an evening's glow.", "With true black on, a fully faded dial still shows its markings faintly."],
      spec: [["Lume", "Colour (140, 255, 200); level = charge, which moves toward the loudness over the charge time and never below 12 %"], ["Markings", "Bezel, figures, minute numbers, centre print"], ["Groove", "As kept"], ["Real", "Luminous paint (strontium aluminate) on watch dials"]] },
    { show: `uniform float P, lume;
      void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d); vec3 col = gnd; ` + GROOVE() + `
        float v = mk(PX / int(P)); if (v > 0.6) col = vec3(0.55, 1.0, 0.78) * lume; else if (v > 0.1 && black < 0.5) col = vec3(0.55, 1.0, 0.78) * 0.06;
        o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const g = geo(s, self, o), I = trackInfo(s, self, dt), rc = g.R1 - g.pitch * 0.5 - 2; self.lume = (self.lume ?? 0.3) + (Math.min(1, s.level * 1.3) - (self.lume ?? 0.3)) * Math.min(1, dt / o.charge);
      return { P: g.P, lume: Math.max(0.12, self.lume), mrows: upMask(self, g.cols, g.rows, I, G => { bezel(G, g.cx, g.cy, g.R0, g.pitch, g.turns); const aw = Math.floor(rc * 0.82 * 2.2);
          G.arc(textPat(I.title || "", aw), g.cx, g.cy, rc * 0.82, 0, 1, false); G.arc(textPat(I.artist || "", aw), g.cx, g.cy, rc * 0.82, Math.PI, 1, true);
          const t = figPat(fmt(I.elapsed)), m = Math.max(1, Math.min(5, Math.floor(rc * 1.05 / t.w))); G.put(t, Math.round(g.cx - t.w * m / 2), Math.round(g.cy - 7 * m * 0.8), m); const l = textPat(fmt(-I.remaining)); G.put(l, Math.round(g.cx - l.w / 2), Math.round(g.cy + 7 * m * 0.3 + 2), 1); }) }; }));
}
