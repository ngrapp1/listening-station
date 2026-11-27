// Board: Ripening (round 5, Type board)
{ const RIPE = `vec3 ripe(float a) { int i = int(a * 6.0); return i <= 0 ? vec3(0.32, 0.55, 0.15) : i == 1 ? vec3(0.62, 0.72, 0.16) : i == 2 ? vec3(0.93, 0.8, 0.17) : i == 3 ? vec3(0.85, 0.66, 0.13) : i == 4 ? vec3(0.45, 0.28, 0.1) : i == 5 ? vec3(0.18, 0.11, 0.05) : gnd; }`;
  const avgOf = (s, self, dt) => { if (s.time < (self.lt || 0) - 1 || self.k !== s.name) { self.E = 0; self.Eb = new Float32Array(64); self.k = s.name; } self.lt = s.time; self.E = (self.E || 0) + s.level * dt; self.Eb = self.Eb || new Float32Array(64); for (let i = 0; i < 64; i++) self.Eb[i] += s.bands[i] * dt; return s.time > 1 ? self.E / s.time : 0.35; };
  swap(DEMOS[3],
    TS({ name: "Ripening by register", rule: "on or off per cell, six colours",
      opts: [["cell", "Fruit size (px at 1080)", 4, 24, 1, 9], ["pace", "Letters ripen with loudness", 0.5, 2, 0.05, 1]],
      what: "One pixel is a piece of fruit, and every column of the wall ripens with its own part of the spectrum: the leftmost columns with the bass, the rightmost with the treble. Columns whose frequencies the song uses a lot ripen fast, quiet registers stay green, so the wall slowly becomes a picture of the song's spectrum in ripeness. The title is now set in Doto, one dot per fruit, and ripens with the overall loudness as before; it shows wherever it is out of step with the columns behind it, and the elapsed time sits beneath it.",
      try: ["A bass-heavy track browns the left of the wall first; a bright one the right.", "The title disappears column by column wherever its ripeness matches the register behind it.", "Fruit size 4 is a fine mosaic with a long title; 20 is fruit you can count."],
      spec: [["Wall", "Column → band (log, 40 Hz to 16 kHz); ripeness = progress × that band's average level ÷ 0.3"], ["Letters", "Title and elapsed in Doto and Rewind figures; ripeness = progress × average loudness ÷ 0.35 × pace"], ["States", "Green, yellow-green, yellow, spotted, brown, dark, gone, with a little spread per fruit"], ["Change", "3 × 5 letters → Doto; one wall → a ripeness spectrum"]] },
    { show: RIPE + `uniform float C, rl, rws[64];
      void main() { int Ci = int(C); ivec2 c = PX / Ci, q = PX - c * Ci; vec3 col = gnd;
        if (q.x < Ci - 1 && q.y < Ci - 1) { float x = (float(c.x) + 0.5) / floor(res.x / C), rw = rws[int(clamp(x * 64.0, 0.0, 63.0))]; col = ripe(clamp((mk(c) > 0.6 ? rl : rw) + (hash(c) - 0.5) * 0.12, 0.0, 1.2)); }
        o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const avg = avgOf(s, self, dt), pr = Math.min(1, s.time / s.duration), C = px1080(self.c, o.cell), cols = Math.floor(self.c.width / C), rows = Math.floor(self.c.height / C), I = trackInfo(s, self, dt);
      self.rw = self.rw || new Float32Array(64); for (let i = 0; i < 64; i++) self.rw[i] = pr * 1.1 * (s.time > 1 ? self.Eb[i] / s.time : 0.3) / 0.3;
      return { C, rl: pr * 1.1 * avg / 0.35 * o.pace, rws: self.rw, mrows: upMask(self, cols, rows, I, G => layout(G, I, [[{ k: "title", m: 1, al: "c" }], [{ k: "time", m: 2, al: "c" }]], { x: 3, y: Math.floor(rows * 0.22), w: cols - 6, h: Math.floor(rows * 0.56) }, 4)) }; }),
    TS({ name: "Fruit clock", rule: "on or off per cell, six colours",
      opts: [["cell", "Fruit size (px at 1080)", 4, 24, 1, 9], ["life", "Fruit ripens in (s)", 10, 240, 5, 60]],
      what: "One pixel is a piece of fruit, and the clock is planted. The running time is set into the wall in Rewind's figures, and every second, the fruit that make up the new figure are planted fresh, green, while fruit that are no longer part of the time are left to ripen. So the present second is always the greenest, the figures of the last minute show as a trail of yellowing ghosts, and the wall behind ripens with the length of the song. The title, in Doto above it, is planted when the track starts and ripens through it.",
      try: ["Look at the last figure: it is bright green, the figures it replaced fade through yellow.", "Fruit ripens in 10 s keeps only the present readable; 240 s keeps four minutes of ghosts.", "A new track replants the title."],
      spec: [["Planting", "A fruit is replanted (ripeness 0) whenever it becomes part of the figures"], ["Ripening", "Each fruit: (now − planted) ÷ the slider; the wall: progress through the song"], ["Type", "Title in Doto (planted at the start of the track), elapsed time in Rewind figures, 2 fruit per dot"], ["Precedent", "Stefan Sagmeister, Banana Wall"]] },
    { show: RIPE + `uniform float C;
      void main() { int Ci = int(C); ivec2 c = PX / Ci, q = PX - c * Ci; vec3 col = gnd;
        if (q.x < Ci - 1 && q.y < Ci - 1 && c.x < int(imgres.x) && c.y < int(imgres.y)) col = ripe(clamp(texelFetch(img, c, 0).r * 1.25 + (hash(c) - 0.5) * 0.1, 0.0, 1.2));
        o = vec4(col, 1.0); }` },
    (s, o, self, dt) => { const C = px1080(self.c, o.cell), cols = Math.floor(self.c.width / C), rows = Math.floor(self.c.height / C), I = trackInfo(s, self, dt), pr = Math.min(1, s.time / s.duration);
      if (!self.pc || self.pc.width !== cols || self.pc.height !== rows || self.gp !== self.g || self.tk !== s.name || s.time < (self.lt2 || 0) - 1) { self.gp = self.g; self.tk = s.name; self.pc = Object.assign(document.createElement("canvas"), { width: cols, height: rows }); self.id = self.pc.getContext("2d").createImageData(cols, rows); self.plant = new Float32Array(cols * rows).fill(-1e9); self.kind = new Uint8Array(cols * rows); self.tt = ""; }
      self.lt2 = s.time; const tt = fmt(I.elapsed) + "|" + (I.title || "");
      if (tt !== self.tt) { const firstTitle = !self.tt; self.tt = tt; const G = new Grid(cols, rows); layout(G, I, [[{ k: "title", m: 1, al: "c" }]], { x: 3, y: Math.floor(rows * 0.18), w: cols - 6, h: Math.floor(rows * 0.2) }, 2);
        const T = new Grid(cols, rows); layout(T, I, [[{ k: "time", m: 2, al: "c" }]], { x: 3, y: Math.floor(rows * 0.45), w: cols - 6, h: Math.floor(rows * 0.4) }, 2);
        for (let i = 0; i < cols * rows; i++) { const ti = T.a[i] === 2, ti0 = self.kind[i] === 2; if (ti && !ti0) self.plant[i] = s.time; if (G.a[i] === 2 && firstTitle) self.plant[i] = s.time; self.kind[i] = ti ? 2 : G.a[i] === 2 ? 1 : self.plant[i] > -1e8 ? 3 : 0; } }
      const D = self.id.data; for (let i = 0; i < cols * rows; i++) { const k = self.kind[i], r = k === 1 ? pr * 1.1 * 0.6 : k ? Math.min(1.2, (s.time - self.plant[i]) / o.life) : pr * 1.1; D[i * 4] = Math.min(255, r / 1.25 * 255); D[i * 4 + 3] = 255; }
      self.pc.getContext("2d").putImageData(self.id, 0, 0); self.g.setImg(self.pc); return { C, mrows: rows }; }));
}
