// Board: Minute spiral (round 6, Readout board)
{ const GROOVE = `float R0 = floor(res.y * 0.42), R1 = floor(res.y * 0.21), turns = max(1.0, ceil(dur / 60.0)), pitch = (R0 - R1) / turns;
      if (r < R0 + pitch * 0.5 && r > R1 - pitch * 0.5) { float a = fract(atan(d.x, -d.y) / 6.2831853), s = (R0 - r) / pitch - a, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + a) * 60.0;
        if (t >= 0.0 && t <= dur) { float l = loud(t / max(dur, 1.0)); if (off < 0.5 + l * pitch * 0.18) {
          if (t <= time) { float age = time - t; if (off < 0.5 || l > bayer(PX)) col = age < 0.3 ? vec3(0.82, 0.88, 1.0) : AMBER * (0.3 + 0.7 * exp(-age / glow)); }
          else if (off < 0.5 && hash(PX) < 0.12) col = INK * 0.12; } } }`;
  const bezel = (G, cx, cy, R0, pitch, turns, cols) => { for (let k = 0; k < 60; k++) { const a = k / 60 * 2 * Math.PI, rr = R0 + pitch * 0.5 + 4, big = k % 5 === 0; for (let q = 0; q < (big ? 3 : 1); q++) { const X = Math.round(cx + Math.sin(a) * (rr + q)), Y = Math.round(cy - Math.cos(a) * (rr + q)); if (X >= 0 && Y >= 0 && X < G.c && Y < G.r) G.a[Y * G.c + X] = 2; } }
    [["0", 0], ["15", 0.25], ["30", 0.5], ["45", 0.75]].forEach(([t, f]) => { const p = figPat(t), a = f * 2 * Math.PI, rr = R0 + pitch * 0.5 + 14; G.put(p, Math.round(cx + Math.sin(a) * rr - p.w / 2), Math.round(cy - Math.cos(a) * rr - 3.5), 1); });
    for (let n = 1; n < turns; n++) { const p = figPat(String(n)); G.put(p, Math.round(cx - p.w - 3), Math.round(cy - (R0 - n * pitch) - 3.5), 1); } };
  const geom = (s, self, o) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height; return { P, W, H, cols: Math.floor(W / P), rows: Math.floor(H / P), cx: W / 2 / P, cy: H / 2 / P, R0: Math.floor(H * 0.42) / P, R1: Math.floor(H * 0.21) / P, turns: Math.max(1, Math.ceil(s.duration / 60)) }; };
  const PRINT = `float v = mk(PX / int(P)); if (v > 0.6) col = INK; else if (v > 0.1 && black < 0.5) col = INK * 0.075;`;
  swap(DEMOS[4],
    TS({ name: "Watch dial", rule: "any level, never blended",
      opts: [["glow", "Afterglow (s)", 2, 60, 1, 12], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "Minute spiral with its print set like a watch dial. One pixel of the groove is one moment, one turn one minute. The bezel now has a tick dot for every second, longer every five, with the 0, 15, 30 and 45 figures outside it, so the needle's place reads as a precise second. Inside, the dial's centre is organised by importance: the running time as large as the space allows, the time left beneath it, the title curved along the top of the centre and the artist along the bottom, as a watch prints its maker, and the key and chord in the smallest print between.",
      try: ["Read the time twice: from the figures in the centre, and from the needle against the bezel.", "Print pitch 1 is fine dial print; 3 is bold and readable from across the room.", "Afterglow 60 s keeps the whole last minute warm."],
      spec: [["Bezel", "60 tick dots (3 dots long every 5 s), Rewind figures at 0, 15, 30, 45 s; minute numbers at each ring's start"], ["Centre", "Elapsed (largest that fits), remaining, key · chord; title curved on the top arc, artist on the bottom"], ["Groove", "As kept: phosphor colours, width by loudness"], ["Change", "Hierarchy and curved type in place of a plain stack"]] },
    { show: `uniform float glow, P;
      void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d); vec3 col = gnd; ` + GROOVE + PRINT + ` o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const g = geom(s, self, o), I = trackInfo(s, self, dt), pitch = (g.R0 - g.R1) / g.turns;
      return { P: g.P, mrows: upMask(self, g.cols, g.rows, I, G => { bezel(G, g.cx, g.cy, g.R0, pitch, g.turns, g.cols); const rc = g.R1 - pitch * 0.5 - 2, aw = Math.floor(rc * 0.82 * 2.2);
        G.arc(textPat(I.title || "", aw), g.cx, g.cy, rc * 0.82, 0, 1, false); G.arc(textPat(I.artist || "", aw), g.cx, g.cy, rc * 0.82, Math.PI, 1, true);
        const t = figPat(fmt(I.elapsed)), m = Math.max(1, Math.min(5, Math.floor(rc * 1.05 / t.w))); G.put(t, Math.round(g.cx - t.w * m / 2), Math.round(g.cy - 7 * m * 0.8), m);
        const l = textPat(fmt(-I.remaining)); G.put(l, Math.round(g.cx - l.w / 2), Math.round(g.cy + 7 * m * 0.3 + 2), 1);
        const k = textPat(I.key + "  " + I.chord.replace(" MAJOR", "").replace(" MINOR", "M"), Math.floor(rc * 1.3)); G.put(k, Math.round(g.cx - k.w / 2), Math.round(g.cy + 7 * m * 0.3 + 14), 1); }) }; }),
    TS({ name: "Scope centre", rule: "any level, never blended",
      opts: [["glow", "Afterglow (s)", 2, 60, 1, 12], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2], ["gain", "Scope gain", 0.5, 4, 0.1, 2]],
      what: "Minute spiral with the Phosphor scope at its heart. One pixel of the groove is one moment; one pixel of the centre is a grain struck by the stereo beam right now. The groove is the song's past, the scope is its present: as you look from the rim inward you go from the start of the track to this instant. The title runs round the top of the centre and the running time and time left round the bottom, curved so they never cross the scope, and the bezel carries the seconds as on the Watch dial.",
      try: ["Look from the needle to the centre: the past at the groove, the present in the scope.", "Scope gain 4 fills the centre on quiet music; 1 for loud masters.", "A mono passage draws a vertical line in the centre; a wide one a cloud."],
      spec: [["Scope", "Every second sample of the newest 1,024, mid up and side across, inside 70 % of the centre's radius; blue-white"], ["Type", "Title on the top arc, elapsed and remaining on the bottom arc; bezel as Watch dial"], ["Groove", "As kept"], ["From", "Minute spiral + Phosphor scope"]] },
    { show: `uniform float glow, P, gain;
      void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d); vec3 col = gnd; ` + GROOVE + `
        float Rs = R1 * 0.62; if (r < Rs) { for (int i = 0; i < 1024; i += 2) { vec2 w = wav(i), q = vec2((w.x - w.y) * 0.7071, -(w.x + w.y) * 0.7071) * Rs * gain; if (abs(q.x - d.x) < 0.75 && abs(q.y - d.y) < 0.75) { col = i > 900 ? vec3(0.82, 0.88, 1.0) : TEAL * (0.35 + 0.65 * float(i) / 1024.0); } } }
        ` + PRINT + ` o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const g = geom(s, self, o), I = trackInfo(s, self, dt), pitch = (g.R0 - g.R1) / g.turns;
      return { P: g.P, gain: o.gain, mrows: upMask(self, g.cols, g.rows, I, G => { bezel(G, g.cx, g.cy, g.R0, pitch, g.turns, g.cols); const rc = g.R1 - pitch * 0.5 - 2, aw = Math.floor(rc * 0.86 * 2.2);
        G.arc(textPat(I.title || "", aw), g.cx, g.cy, rc * 0.86, 0, 1, false); G.arc(textPat(fmt(I.elapsed) + "   " + fmt(-I.remaining), aw), g.cx, g.cy, rc * 0.86, Math.PI, 1, true); }) }; }));
}
