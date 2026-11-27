// Board: Minute dye (round 7 keep), refined
{ const bezel = (G, cx, cy, R0, pitch, turns) => { for (let k = 0; k < 60; k++) { const a = k / 60 * 2 * Math.PI, rr = R0 + pitch * 0.5 + 4, big = k % 5 === 0; for (let q = 0; q < (big ? 3 : 1); q++) { const X = Math.round(cx + Math.sin(a) * (rr + q)), Y = Math.round(cy - Math.cos(a) * (rr + q)); if (X >= 0 && Y >= 0 && X < G.c && Y < G.r) G.a[Y * G.c + X] = 2; } }
      [["0", 0], ["15", 0.25], ["30", 0.5], ["45", 0.75]].forEach(([t, f]) => { const p = figPat(t), a = f * 2 * Math.PI, rr = R0 + pitch * 0.5 + 14; G.put(p, Math.round(cx + Math.sin(a) * rr - p.w / 2), Math.round(cy - Math.cos(a) * rr - 3.5), 1); });
      for (let n = 1; n < turns; n++) { const p = figPat(String(n)); G.put(p, Math.round(cx - p.w - 3), Math.round(cy - (R0 - n * pitch) - 3.5), 1); } };
  const centre = (G, I, cx, cy, R1) => layout(G, I, [[{ k: "time", m: 3, al: "c" }], [{ k: "left", m: 1, al: "c" }], [{ k: "title", m: 1, al: "c" }], [{ k: "sub", m: 1, al: "c" }]], { x: Math.floor(cx - R1 * 0.72), y: Math.floor(cy - R1 * 0.62), w: Math.floor(R1 * 1.44), h: Math.floor(R1 * 1.24) }, 2);
  const keep = DEMOS[2]; keep.name += " (as kept)";
  DEMOS.length = 0; DEMOS.push(keep,
    { name: "Minute timbre", rule: "on or off, the cover's four colours, plus red",
      opts: [["pp", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "Minute dye with the colour of Timbre dye. One pixel is one moment, one turn is one minute, and each moment is dyed by how bright it sounded, between the cover's darkest colour for bass-heavy moments and its lightest for bright ones, mixed pixel by pixel where it falls between two. The groove is as wide as the moment was loud. With the watch bezel and the minute numbers, you can read when in the song its timbre changed: the second verse starts at the gold band, two rings in.",
      try: ["After a song, read its colour story ring by ring.", "Press C for another cover palette on the same song.", "Compare with Minute dye (variant 1): position-on-cover colour versus timbre colour."],
      spec: [["Groove", "One turn = 60 s; drawn as the song plays, radial width = loudness × 40 % of the ring spacing"], ["Colour", "Spectral centroid (0.3 s), two neighbouring cover colours mixed by an ordered pattern"], ["Bezel and centre", "As Minute dye"], ["From", "Minute dye + Timbre dye"]],
      init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.key = null; }, resize() { this.key = null; },
      frame(dt, s, o) { const W = this.c.width, H = this.c.height, PP = px1080(this.c, o.pp), I = trackInfo(s, this, dt), R0 = Math.floor(H * 0.42), R1 = Math.floor(H * 0.21), turns = Math.max(1, Math.ceil(s.duration / 60)), pitch = (R0 - R1) / turns, cx = W / 2, cy = H / 2;
        const key = [W, H, BLACK, s.name, s.duration, COVER.name].join(); if (this.key !== key || s.time < this.lt - 1) { this.key = key; this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.tD = s.time; this.rk = null; }
        this.lt = s.time; let w = 0, t = 0; for (let k = 0; k < 64; k++) { w += s.bands[k]; t += s.bands[k] * k / 63; } const cc = w > 0.01 ? t / w : 0.3; this.cen = (this.cen ?? cc) + (cc - (this.cen ?? cc)) * Math.min(1, dt / 0.3);
        const b = this.base.getContext("2d"), q = Math.max(0, Math.min(2.999, (this.cen - 0.15) * 8)), k0 = Math.floor(q), fr = q - k0, inks = PAL.q.map(c => rgb(c.map(v => Math.round(v * 255)))), half = Math.max(0.5, s.level * pitch * 0.2);
        for (let tt = this.tD; tt < s.time; ) { const qq = tt / 60, r = R0 - pitch * qq, a = 2 * Math.PI * (qq % 1); for (let k = -half; k <= half; k++) { const X = Math.round(cx + Math.sin(a) * (r - k)), Y = Math.round(cy - Math.cos(a) * (r - k)); b.fillStyle = inks[fr > bayer(X, Y) ? k0 + 1 : k0]; b.fillRect(X, Y, 1, 1); } tt += 60 / (2 * Math.PI * r) * 0.8; }
        this.tD = s.time; const x = this.x; x.drawImage(this.base, 0, 0); const cols = Math.ceil(W / PP), rows = Math.ceil(H / PP);
        if (readout(this, cols, rows, I, G => { bezel(G, cx / PP, cy / PP, R0 / PP, pitch / PP, turns); centre(G, I, cx / PP, cy / PP, R1 / PP); })) { this.dots = []; for (let k = 0; k < this.G.a.length; k++) if (this.G.a[k] === 2) this.dots.push(k); }
        x.fillStyle = rgb(PAL.kl.map(v => Math.round(v * 255))); for (const k of this.dots) x.fillRect((k % cols) * PP, Math.floor(k / cols) * PP, PP, PP); } },
    TS({ name: "Seconds hand", rule: "on or off, the cover's colours",
      opts: [["glow", "Afterglow (s)", 2, 60, 1, 10], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "Minute dye with a seconds hand and the minute still to come. One pixel is one moment of the groove, or one dot of the hand. A thin dotted hand sweeps from the centre to the needle like a watch's seconds hand, in the cover's lightest colour, so the time can be read at a glance from across the room. The rest of the current ring, the part of this minute not yet played, is drawn as a denser dotted line than the rings further on, so you can see how much of the minute remains, and how much of the song.",
      try: ["Read the time from the hand against the bezel.", "Watch the dotted remainder of the ring shorten as the needle moves.", "Press C for another palette."],
      spec: [["Hand", "From the centre label to the needle, every second pixel, lightest cover colour"], ["This minute", "Unplayed part of the current ring: half its pixels in the second cover colour"], ["Later", "Rest of the song: 10 %, darkest colour"], ["Kept", "Dyed groove, bezel and centre print as Minute dye"]] },
    { show: `uniform float glow, P;
      void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d), R0 = floor(res.y * 0.42), R1 = floor(res.y * 0.21), turns = max(1.0, ceil(dur / 60.0)), pitch = (R0 - R1) / turns; vec3 col = gnd;
        float an = atan(d.x, -d.y); if (an < 0.0) an += 6.2831853; float a = an / 6.2831853;
        if (r < R0 + pitch * 0.5 && r > R1 - pitch * 0.5) { float s = (R0 - r) / pitch - a, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + a) * 60.0;
          if (t >= 0.0 && t <= dur) { float l = loud(t / max(dur, 1.0)); if (off < 0.5 + l * pitch * 0.2) {
            if (t <= time) { float age = time - t; if (off < 0.5 || l > bayer(PX)) col = age < glow * 0.1 ? kl : near(cv8(d / (2.0 * R0) + 0.5)) * (0.55 + 0.45 * exp(-age / glow)); }
            else if (off < 0.5) { float ringEnd = (floor(time / 60.0) + 1.0) * 60.0; if (t <= ringEnd) { if (hash(PX) < 0.5) col = q1; } else if (hash(PX) < 0.1) col = q0 * 0.5; } } } }
        float ah = fract(time / 60.0) * 6.2831853, rn = R0 - pitch * time / 60.0; vec2 hd = vec2(sin(ah), -cos(ah)); float along = dot(d, hd), across = abs(d.x * hd.y - d.y * hd.x);
        if (along > R1 * 0.95 && along < rn - 3.0 && across < 0.6 && int(along) % 2 == 0) col = kl;
        float v = mk(PX / int(P)); if (v > 0.6) col = kl; else if (v > 0.1 && black < 0.5) col = kl * 0.075;
        o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt), cx = W / 2 / P, cy = H / 2 / P, R0 = Math.floor(H * 0.42) / P, R1 = Math.floor(H * 0.21) / P, turns = Math.max(1, Math.ceil(s.duration / 60));
      return { P, mrows: upMask(self, cols, rows, I, G => { bezel(G, cx, cy, R0, (R0 - R1) / turns, turns); centre(G, I, cx, cy, R1); }) }; }));
}
