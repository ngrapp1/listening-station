// Board: Proof sheet (kept twice), refined
{ const cover8 = self => { const im = coverImg(); if (self.cvk === COVER.map + im.complete) return self.cv8; self.cvk = COVER.map + im.complete; const c = Object.assign(document.createElement("canvas"), { width: 8, height: 8 }), x = c.getContext("2d", { willReadFrequently: true });
    if (im.complete && im.naturalWidth) x.drawImage(im, 0, 0, 8, 8); const d = x.getImageData(0, 0, 8, 8).data, inks = [PAL.k1, PAL.k2, PAL.k3, PAL.kl], nz = v => { const l = Math.hypot(...v) || 1; return v.map(q => q / l); };
    self.cv8 = Array.from({ length: 64 }, (_, i) => { const n = nz([d[i * 4], d[i * 4 + 1], d[i * 4 + 2]].map(v => v / 255 + 0.03)); let b = 0, bd = -2; inks.forEach((k, j) => { const e = nz(k).reduce((s, v, q) => s + v * n[q], 0); if (e > bd) { bd = e; b = j; } }); return rgb(inks[b].map(v => Math.round(v * 255))); }); return self.cv8; };
  const dot = (ctx, x0, y0, c, l, ink, ring) => { const R = (0.22 + 0.75 * l) * c / 2; ctx.fillStyle = GROUND; ctx.fillRect(x0, y0, c, c); ctx.fillStyle = ink;
    for (let y = 0; y < c; y++) for (let x = 0; x < c; x++) { const dx = x + 0.5 - c / 2, dy = y + 0.5 - c / 2; if (dx * dx + dy * dy < R * R && bayer(x0 + x, y0 + y) < 0.3 + 0.7 * l) ctx.fillRect(x0 + x, y0 + y, 1, 1); } };
  const keep = DEMOS[4]; keep.name += " (as kept)";
  DEMOS.length = 0; DEMOS.push(keep,
    { name: "Minute rows", rule: "on or off, the cover's colours, plus white",
      opts: [["per", "Seconds per frame", 1, 6, 1, 2], ["pp", "Print pitch (px at 1080)", 1, 3, 1, 2]],
      what: "Proof sheet laid out as a time grid. One pixel is part of a frame's dot of light. Each row of the sheet is exactly one minute of the song, so the columns line up by second across rows: the downbeat of a chorus that recurs every minute stands in the same column, and the rows can be compared like the lines of a score. The minute is printed at the start of each row and the seconds along the top, every 15. Dots keep the kept study's look: size and density from loudness, colour from the cover at that place.",
      try: ["Look down a column: the same second of each minute, compared.", "Seconds per frame 1 gives 60 frames a row; 6 gives ten bold ones.", "The frame being exposed is drawn live in white."],
      spec: [["Row", "One minute = 60 ÷ seconds per frame frames"], ["Margins", "Rewind figures: minutes down the left, seconds 0, 15, 30, 45 along the top"], ["Dot", "As kept: radius and dither density from the loudness of that moment"], ["Colour", "Cover at the frame's place, nearest of its four colours"]],
      init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); }, resize() { this.key = null; },
      frame(dt, s, o) { const W = this.c.width, H = this.c.height, PP = px1080(this.c, o.pp), perRow = Math.round(60 / o.per), rowsN = Math.ceil(s.duration / 60), total = Math.ceil(s.duration / o.per), mL = 30 * PP, mT = 16 * PP,
          cell = Math.max(6, Math.floor(Math.min((W - mL - 10) / perRow, (H - mT - 10) / rowsN))), ox = Math.floor((W - mL - perRow * cell) / 2) + mL, oy = Math.floor((H - mT - rowsN * cell) / 2) + mT, inks = cover8(this), key = [W, H, o.per, PP, BLACK, s.name, COVER.name].join();
        if (this.key !== key || s.time < this.lt - 1) { this.key = key; this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.done = 0;
          const G = new Grid(Math.ceil(W / PP), Math.ceil(H / PP)); for (let r = 0; r < rowsN; r++) { const p = figPat(String(r)); G.put(p, Math.round((ox - 6 * PP) / PP) - p.w, Math.round((oy + r * cell + cell / 2) / PP) - 3, 1); }
          for (const sec of [0, 15, 30, 45]) { const p = figPat(String(sec)); G.put(p, Math.round((ox + (sec / o.per + 0.5) * cell) / PP - p.w / 2), Math.round((oy - 12 * PP) / PP), 1); }
          b.fillStyle = rgb(INK, 0.6); for (let k = 0; k < G.a.length; k++) if (G.a[k] === 2) b.fillRect((k % G.c) * PP, Math.floor(k / G.c) * PP, PP, PP); }
        this.lt = s.time; const b = this.base.getContext("2d"), cur = Math.min(total, Math.floor(s.time / o.per)), at = i => [ox + (i % perRow) * cell, oy + Math.floor(i / perRow) * cell];
        while (this.done < cur) { const i = this.done, [x0, y0] = at(i), u = (i % perRow + 0.5) / perRow, w = (Math.floor(i / perRow) + 0.5) / rowsN; dot(b, x0, y0, cell, s.loud((i + 0.5) * o.per), inks[Math.min(7, Math.floor(w * 8)) * 8 + Math.min(7, Math.floor(u * 8))]); this.done++; }
        this.x.drawImage(this.base, 0, 0); if (cur < total) { const [x0, y0] = at(cur); dot(this.x, x0, y0, cell, Math.min(1, s.level * 1.3), rgb(INK)); } } },
    { name: "Register targets", rule: "on or off, the cover's colours, plus white",
      opts: [["per", "Seconds per frame", 1, 8, 0.5, 2]],
      what: "Proof sheet where every frame is a small target of three rings. One pixel is part of a ring. The centre disc is the bass, the middle ring the mids, the outer ring the treble, each in one of the cover's three main colours and each as full as its register was loud during the frame. So each frame shows the balance of the sound at its moment, and the sheet as a whole shows how the mix moves through the song: a bass-heavy intro is a row of solid centres, a bright chorus a row of outer rings.",
      try: ["Read a row: what carried the music in that stretch.", "Seconds per frame 1 for a fine sheet; 8 for big readable targets.", "Press C for other cover colours."],
      spec: [["Rings", "Centre 0 to 30 % of the frame radius, middle 40 to 65 %, outer 75 to 95 %"], ["Fill", "Each ring dithered by its register's highest level during the frame"], ["Colours", "Cover colours 1, 2, 3"], ["Grid", "As kept: frames fill the screen in reading order"]],
      init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); }, resize() { this.key = null; },
      frame(dt, s, o) { const W = this.c.width, H = this.c.height, total = Math.ceil(s.duration / o.per); let cell = Math.max(8, Math.floor(Math.sqrt(W * H / total))); while (cell > 8 && Math.floor(W / cell) * Math.floor(H / cell) < total) cell--;
        const cols = Math.floor(W / cell), rowsN = Math.ceil(total / cols), ox = Math.floor((W - cols * cell) / 2), oy = Math.floor((H - rowsN * cell) / 2), key = [W, H, o.per, BLACK, s.name, COVER.name].join();
        if (this.key !== key || s.time < this.lt - 1) { this.key = key; this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.done = Math.floor(s.time / o.per); this.mx = [0, 0, 0]; }
        this.lt = s.time; const regs = [band(s.bands, 0.1), band(s.bands, 0.45), band(s.bands, 0.85)]; for (let k = 0; k < 3; k++) this.mx[k] = Math.max(this.mx[k], regs[k]);
        const inks = [PAL.k1, PAL.k2, PAL.k3].map(c => rgb(c.map(v => Math.round(v * 255)))), cur = Math.min(total, Math.floor(s.time / o.per));
        const tgt = (ctx, i, v, white) => { const x0 = ox + (i % cols) * cell, y0 = oy + Math.floor(i / cols) * cell, R = cell / 2; ctx.fillStyle = GROUND; ctx.fillRect(x0, y0, cell, cell);
          for (let y = 0; y < cell; y++) for (let x = 0; x < cell; x++) { const r = Math.hypot(x + 0.5 - R, y + 0.5 - R) / R, L = r < 0.3 ? 0 : r > 0.4 && r < 0.65 ? 1 : r > 0.75 && r < 0.95 ? 2 : -1; if (L < 0 || v[L] <= bayer(x0 + x, y0 + y)) continue; ctx.fillStyle = white ? rgb(INK) : inks[L]; ctx.fillRect(x0 + x, y0 + y, 1, 1); } };
        if (cur > this.done) { tgt(this.base.getContext("2d"), this.done, this.mx, false); this.mx = [0, 0, 0]; this.done = cur; }
        this.x.drawImage(this.base, 0, 0); if (cur < total) tgt(this.x, cur, regs, true); } });
}
