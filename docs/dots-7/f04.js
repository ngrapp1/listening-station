// Board: Dyed spiral (round 3, Colour board)
{ swap(DEMOS[5],
    { name: "Timbre dye", rule: "on or off, the cover's four colours, plus red",
      opts: [["pitch", "Groove pitch (px at 1080)", 2, 10, 1, 4], ["pp", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "One pixel is one moment of the song, and its colour is how bright that moment sounded. As the needle moves, each stretch of groove is dyed with one of the cover's four colours: its darkest for moments dominated by bass, its lightest for moments full of treble, the two between for everything in between; the groove is thicker where it was louder. So the finished record shows the song's timbre as bands of colour as well as its loudness, and in the centre the label prints the title, artist, running time and time left in the same dots.",
      try: ["Leave it for a song with a quiet acoustic verse and a bright chorus: the chorus rings show a different colour.", "Groove pitch 2 is a dense disc; 8 to 10 shows each turn clearly.", "Press C for another cover's palette."],
      spec: [["Colour", "Spectral centroid of the moment (0.3 s average), in four steps, cover colours dark to light"], ["Thickness", "Loudness of the moment, in whole pixels"], ["Label", "Doto letters, Rewind figures; curved title and artist, time in the centre"], ["Live", "Moments are dyed as they play; nothing is guessed ahead"]],
      init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.sp = null; },
      resize() { this.sp = null; },
      frame(dt, s, o) { const W = this.c.width, H = this.c.height, pitch = px1080(this.c, o.pitch), PP = px1080(this.c, o.pp), I = trackInfo(s, this, dt);
        const key = [W, H, pitch, BLACK, s.name, s.duration, COVER.name].join();
        if (!this.sp || this.key !== key || s.time < this.lt - 1) { this.key = key; this.sp = spiralPts(W, H, pitch, 1, 0, 0.46, 0.2); this.i = firstAfter(this.sp.U, s.time / s.duration); this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.rk = null; }
        this.lt = s.time; let w = 0, t = 0; for (let k = 0; k < 64; k++) { w += s.bands[k]; t += s.bands[k] * k / 63; } const cen = w > 0.01 ? t / w : 0.3; this.cen = (this.cen ?? cen) + (cen - (this.cen ?? cen)) * Math.min(1, dt / 0.3);
        const ink = rgb(PAL.q[Math.max(0, Math.min(3, Math.floor((this.cen - 0.15) * 8)))].map(v => Math.round(v * 255))), P = this.sp, b = this.base.getContext("2d"), f = s.time / s.duration, th = Math.round(s.level * (pitch - 1));
        b.fillStyle = ink; while (this.i < P.n && P.U[this.i] <= f) { const a = P.A[this.i], r = P.R[this.i]; for (let k = -(th >> 1); k <= (th >> 1); k++) b.fillRect(P.cx + Math.round(Math.sin(a) * (r - k)), P.cy - Math.round(Math.cos(a) * (r - k)), 1, 1); this.i++; }
        const x = this.x; x.drawImage(this.base, 0, 0); const RL = Math.floor(H * 0.2) - pitch * 2, cols = Math.ceil(W / PP), rows = Math.ceil(H / PP);
        if (readout(this, cols, rows, I, G => labelText(G, I, W / 2 / PP, H / 2 / PP, RL / PP))) { this.dots = []; for (let k = 0; k < this.G.a.length; k++) if (this.G.a[k] === 2) this.dots.push(k); }
        x.fillStyle = rgb(PAL.kl.map(v => Math.round(v * 255))); for (const k of this.dots) x.fillRect((k % cols) * PP, Math.floor(k / cols) * PP, PP, PP);
        const j = Math.max(0, this.i - 1); x.fillStyle = rgb(RED); x.fillRect(P.X[j] - 1, P.Y[j] - 1, 3, 3); } },
    TS({ name: "Minute dye", rule: "on or off, the cover's colours",
      opts: [["glow", "Afterglow (s)", 2, 60, 1, 10], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
      what: "Dyed spiral joined with the Minute spiral you kept. One pixel is one moment, one turn is one minute, and the groove is dyed with the cover's colour at that place on the disc, so the cover's colours surface through the record as the song plays, ring by ring. The bezel carries the seconds like a watch, and each ring is numbered with its minute; the centre prints the running time, the time left and the title. The groove just played glows in the cover's lightest colour before settling into its dye.",
      try: ["Read the time from the disc: rings for minutes, the bezel for seconds.", "Afterglow 60 s keeps the last minute bright.", "Press C to compare covers: the same song dyed differently."],
      spec: [["Groove", "One turn = 60 s; width = loudness; colour = nearest cover colour at that place"], ["Bezel", "60 tick dots, larger every 5 s, Rewind figures at 0, 15, 30, 45"], ["Centre", "Elapsed (large), remaining, title, artist"], ["From", "Dyed spiral + Minute spiral"]] },
    { show: `uniform float glow, P;
      void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d), R0 = floor(res.y * 0.42), R1 = floor(res.y * 0.21), turns = max(1.0, ceil(dur / 60.0)), pitch = (R0 - R1) / turns; vec3 col = gnd;
        if (r < R0 + pitch * 0.5 && r > R1 - pitch * 0.5) { float a = fract(atan(d.x, -d.y) / 6.2831853), s = (R0 - r) / pitch - a, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + a) * 60.0;
          if (t >= 0.0 && t <= dur) { float l = loud(t / max(dur, 1.0)); if (off < 0.5 + l * pitch * 0.2) {
            if (t <= time) { float age = time - t; if (off < 0.5 || l > bayer(PX)) col = age < glow * 0.1 ? kl : near(cv8(d / (2.0 * R0) + 0.5)) * (0.55 + 0.45 * exp(-age / glow)); }
            else if (off < 0.5 && hash(PX) < 0.1) col = q0 * 0.5; } } }
        float v = mk(PX / int(P)); if (v > 0.6) col = kl; else if (v > 0.1 && black < 0.5) col = kl * 0.075;
        o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt);
      const cx = W / 2 / P, cy = H / 2 / P, R0 = Math.floor(H * 0.42) / P, R1 = Math.floor(H * 0.21) / P, turns = Math.max(1, Math.ceil(s.duration / 60)), pitch = (R0 - R1) / turns;
      return { P, mrows: upMask(self, cols, rows, I, G => { for (let k = 0; k < 60; k++) { const a = k / 60 * 2 * Math.PI, rr = R0 + pitch * 0.5 + 4, big = k % 5 === 0; for (let q = 0; q < (big ? 3 : 1); q++) G.a[Math.round(cy - Math.cos(a) * (rr + q)) * cols + Math.round(cx + Math.sin(a) * (rr + q))] = 2; }
          [["0", 0], ["15", 0.25], ["30", 0.5], ["45", 0.75]].forEach(([t, f]) => { const p = figPat(t), a = f * 2 * Math.PI, rr = R0 + pitch * 0.5 + 14; G.put(p, Math.round(cx + Math.sin(a) * rr - p.w / 2), Math.round(cy - Math.cos(a) * rr - 3.5), 1); });
          for (let n = 1; n < turns; n++) { const p = figPat(String(n)); G.put(p, Math.round(cx - p.w - 3), Math.round(cy - (R0 - n * pitch) - 3.5), 1); }
          layout(G, I, [[{ k: "time", m: 3, al: "c" }], [{ k: "left", m: 1, al: "c" }], [{ k: "title", m: 1, al: "c" }], [{ k: "sub", m: 1, al: "c" }]], { x: Math.floor(cx - R1 * 0.72), y: Math.floor(cy - R1 * 0.62), w: Math.floor(R1 * 1.44), h: Math.floor(R1 * 1.24) }, 2); }) }; }));
}
