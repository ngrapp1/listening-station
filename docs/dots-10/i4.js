// Round 10, board 4: harmony as a map. Key and chords charted with the vocabulary that landed (maps, ledgers, dials).
const ROOT = c => NOTE.indexOf((c || "").split(" ")[0]);
const hOpts = [["pp", "Print pitch (px at 1080)", 1, 3, 1, 1], COVOPT];
const hInk = (o, k) => inkRGB(o, k);
const DEMOS = [
  { name: "Tonnetz", rule: "on or off, the cover's colours or round 2's inks",
    opts: hOpts.concat([["trail", "Path kept (s)", 5, 120, 5, 40]]),
    what: "One pixel is part of a note, a chord or the path between them on the Tonnetz, the map of harmony Euler drew and music theorists still use. Every note is a point on a lattice: moving right is a fifth, moving up and right a major third, so every major and minor triad is a small triangle. Each note's dot grows with how strongly it sounds; the chord sounding now fills its triangle with dots; and the path of the song's harmony over the last forty seconds is traced through the lattice as a dotted line. Songs that stay home draw tight knots; songs that modulate wander across the map.",
    try: ["A four-chord loop draws a small closed circuit.", "A key change sends the path off to a new region of the lattice.", "Path kept 120 s shows the whole harmonic journey of a verse and chorus."],
    spec: [["Lattice", "x = fifths, diagonal = major thirds; note = (7i + 4j) mod 12; node names in Michroma"], ["Notes", "Dot radius 1 to 4 px from the note's share of the strongest"], ["Chord", "Best major or minor triad (0.3 s); its triangle nearest the path's last point is filled with an ordered dot pattern"], ["Path", "Centre of each chord's triangle, joined by dotted lines, for the time kept"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.path = []; }, resize() { this.path = []; },
    frame(dt, s, o) { const x = this.x, W = this.c.width, H = this.c.height, I = trackInfo(s, this, dt), PP = px1080(this.c, o.pp), dx = H / 9, dy = dx * 0.866, mx = Math.max(0.05, ...s.chroma);
      const node = (i, j) => [W / 2 + (i + j / 2) * dx, H / 2 - j * dy]; x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      for (let j = -6; j <= 6; j++) for (let i = -12; i <= 12; i++) { const [X, Y] = node(i, j); if (X < -dx || X > W + dx || Y < -dy || Y > H + dy) continue; const n = ((7 * i + 4 * j) % 12 + 12) % 12, rr = 1 + 3 * s.chroma[n] / mx;
        x.fillStyle = hInk(o, "kl"); for (let yy = -4; yy <= 4; yy++) for (let xx = -4; xx <= 4; xx++) if (xx * xx + yy * yy <= rr * rr) x.fillRect(Math.round(X) + xx, Math.round(Y) + yy, 1, 1);
        const P = michPat(NOTE[n], 5, 1); x.fillStyle = hInk(o, "k2"); putPat(x, P, Math.round(X + 6), Math.round(Y + 4), PP); }
      const r = ROOT(I.chord), minor = I.chord.includes("MINOR"); if (r >= 0) { let best = null; for (let j = -6; j <= 5; j++) for (let i = -12; i <= 11; i++) if (((7 * i + 4 * j) % 12 + 12) % 12 === r) { const tri = minor ? [[i, j], [i + 1, j], [i + 1, j - 1]] : [[i, j], [i + 1, j], [i, j + 1]], c = tri.map(([a, b]) => node(a, b)), m = [(c[0][0] + c[1][0] + c[2][0]) / 3, (c[0][1] + c[1][1] + c[2][1]) / 3], last = this.path.length ? this.path[this.path.length - 1] : [W / 2, H / 2], dd = Math.hypot(m[0] - last[0], m[1] - last[1]); if (!best || dd < best.d) best = { c, m, d: dd }; }
        if (best) { const [A, B, C] = best.c, area = (p) => { const s1 = (B[0] - A[0]) * (p[1] - A[1]) - (B[1] - A[1]) * (p[0] - A[0]), s2 = (C[0] - B[0]) * (p[1] - B[1]) - (C[1] - B[1]) * (p[0] - B[0]), s3 = (A[0] - C[0]) * (p[1] - C[1]) - (A[1] - C[1]) * (p[0] - C[0]); return (s1 >= 0 && s2 >= 0 && s3 >= 0) || (s1 <= 0 && s2 <= 0 && s3 <= 0); };
          x.fillStyle = hInk(o, "k1"); const minX = Math.min(A[0], B[0], C[0]), maxX = Math.max(A[0], B[0], C[0]), minY = Math.min(A[1], B[1], C[1]), maxY = Math.max(A[1], B[1], C[1]);
          for (let yy = Math.floor(minY); yy < maxY; yy++) for (let xx = Math.floor(minX); xx < maxX; xx++) if (area([xx, yy]) && bayer(xx, yy) < 0.35) x.fillRect(xx, yy, 1, 1);
          const last = this.path[this.path.length - 1]; if (!last || Math.hypot(last[0] - best.m[0], last[1] - best.m[1]) > 1) this.path.push([best.m[0], best.m[1], s.time]); } }
      this.path = this.path.filter(p => s.time - p[2] < o.trail && s.time >= p[2] - 1); x.fillStyle = hInk(o, "kl");
      for (let k = 1; k < this.path.length; k++) { const [a, b] = [this.path[k - 1], this.path[k]], L = Math.hypot(b[0] - a[0], b[1] - a[1]); for (let t = 0; t < L; t += 3) x.fillRect(Math.round(a[0] + (b[0] - a[0]) * t / L), Math.round(a[1] + (b[1] - a[1]) * t / L), 2, 2); }
      const T = michPat(I.chord + "   ·   KEY " + I.key, 9, 2); x.fillStyle = hInk(o, "k1"); putPat(x, T, 30 * PP, H - 30 * PP, PP); } },

  { name: "Circle of fifths", rule: "on or off, the cover's colours or round 2's inks",
    opts: hOpts,
    what: "One pixel is part of a note's bar, the key's arc, or a chord's path on the circle of fifths, the musician's standard chart of keys. The twelve notes stand round a dial in order of fifths, C at the top; each has a radial bar of dots as long as it sounds. The song's estimated key is marked by a dotted arc over its seven notes. Each change of chord draws a dotted line across the dial from the old root to the new, the last ten kept, so the dial collects the song's harmonic moves; the centre names the chord in Michroma.",
    try: ["Watch for moves of one step round the circle: the commonest chord changes in music.", "Arcs that jump across the dial are the surprising changes.", "Colours 1 for the cover's palette."],
    spec: [["Dial", "Notes in fifths order, names in Michroma; bar length = note strength, up to 30 % of the radius"], ["Key", "Dotted arc over the seven diatonic notes of the estimated key"], ["Moves", "Last ten root changes as dotted chords across the dial, newest densest"], ["Centre", "Current chord (Michroma), key below"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.moves = []; }, resize() {},
    frame(dt, s, o) { const x = this.x, W = this.c.width, H = this.c.height, I = trackInfo(s, this, dt), PP = px1080(this.c, o.pp), cx = W / 2, cy = H / 2, R = H * 0.36, mx = Math.max(0.05, ...s.chroma), pos = n => ((n * 7) % 12), ang = n => pos(n) / 12 * 2 * Math.PI;
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      for (let n = 0; n < 12; n++) { const a = ang(n), L = R * 0.3 * s.chroma[n] / mx; x.fillStyle = hInk(o, "kl"); for (let t = 0; t < L; t += 2) x.fillRect(Math.round(cx + Math.sin(a) * (R * 0.62 + t)), Math.round(cy - Math.cos(a) * (R * 0.62 + t)), 2, 2);
        const P = michPat(NOTE[n], 9, 1); x.fillStyle = hInk(o, "k2"); putPat(x, P, Math.round(cx + Math.sin(a) * R * 1.12 - P.w * PP / 2), Math.round(cy - Math.cos(a) * R * 1.12 - P.h * PP / 2), PP); }
      const k = ROOT(I.key); if (k >= 0) { const minor = I.key.includes("MINOR"), tonicMaj = minor ? (k + 3) % 12 : k, a0 = ang(tonicMaj) - 1.5 * Math.PI / 6, a1 = a0 + 7 * Math.PI / 6 - 0.0; x.fillStyle = hInk(o, "k1"); for (let a = a0; a < a0 + 6.2 * Math.PI / 6; a += 3 / (R * 1.28)) x.fillRect(Math.round(cx + Math.sin(a) * R * 1.28), Math.round(cy - Math.cos(a) * R * 1.28), 2, 2); }
      const r = ROOT(I.chord); if (r >= 0 && r !== this.lr) { if (this.lr !== undefined && this.lr >= 0) this.moves.push([this.lr, r]); this.lr = r; if (this.moves.length > 10) this.moves.shift(); }
      this.moves.forEach(([p, q], i) => { const A = [cx + Math.sin(ang(p)) * R * 0.58, cy - Math.cos(ang(p)) * R * 0.58], B = [cx + Math.sin(ang(q)) * R * 0.58, cy - Math.cos(ang(q)) * R * 0.58], L = Math.hypot(B[0] - A[0], B[1] - A[1]), st = Math.max(2, 12 - i);
        x.fillStyle = hInk(o, "kl"); for (let t = 0; t < L; t += st) x.fillRect(Math.round(A[0] + (B[0] - A[0]) * t / L), Math.round(A[1] + (B[1] - A[1]) * t / L), 2, 2); });
      const C = michPat(I.chord.replace(" MAJOR", "").replace(" MINOR", " MIN"), 16, 2), K = michPat("KEY " + I.key, 6, 1); x.fillStyle = hInk(o, "kl"); putPat(x, C, Math.round(cx - C.w * PP / 2), Math.round(cy - C.h * PP), PP); x.fillStyle = hInk(o, "k1"); putPat(x, K, Math.round(cx - K.w * PP / 2), Math.round(cy + 6 * PP), PP); } },

  { name: "Chord ledger", rule: "on or off, the cover's colours or round 2's inks",
    opts: hOpts,
    what: "One pixel is a dot of print or of a duration bar. The song's harmony is kept as a ledger, the way a session player writes a chord chart: each chord on its own line, set in Michroma, with the moment it began in Rewind figures and a bar of dots as long as it lasted, the current chord's bar still growing at the bottom. The key is printed at the top. Read down the page and you have the song's progression, with real durations.",
    try: ["A song with a strong loop repeats the same few lines in the same rhythm.", "Long bars are held chords; a run of short bars is a fast change.", "Print pitch 2 or 3 to read from the chair."],
    spec: [["Line", "Start time (Rewind figures) · chord (Michroma) · duration bar, 1 dot = 0.25 s"], ["Chord", "Held 0.4 s before it is written"], ["Page", "Last lines that fit; oldest scroll off the top"], ["Header", "Key and tempo"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.rows = []; }, resize() {},
    frame(dt, s, o) { const x = this.x, W = this.c.width, H = this.c.height, I = trackInfo(s, this, dt), PP = px1080(this.c, o.pp), cn = I.chord; if (s.time < (this.lt || 0) - 1) this.rows = []; this.lt = s.time;
      if (cn !== this.cand) { this.cand = cn; this.ct = 0; } this.ct += dt; const last = this.rows[this.rows.length - 1]; if (this.ct > 0.4 && cn !== "N.C." && (!last || last.c !== cn)) this.rows.push({ c: cn, t: s.time - 0.4 });
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const head = michPat("KEY " + I.key + (I.bpm ? "   ·   " + Math.round(I.bpm) + " BPM" : ""), 9, 2); x.fillStyle = hInk(o, "k1"); putPat(x, head, 40 * PP, 20 * PP, PP);
      const lh = 22 * PP, show = this.rows.slice(-Math.floor((H - 60 * PP) / lh)); show.forEach((rw, i) => { const y = 52 * PP + i * lh, end = this.rows[this.rows.indexOf(rw) + 1], d = (end ? end.t : s.time) - rw.t, G = new Grid(120, 16);
        G.figs(fmt(rw.t), 0, 0, 2, false); x.fillStyle = hInk(o, "k2"); for (let k = 0; k < G.a.length; k++) if (G.a[k] === 2) x.fillRect(40 * PP + (k % 120) * PP, y + Math.floor(k / 120) * PP, PP, PP);
        const P = michPat(rw.c.replace(" MAJOR", "").replace(" MINOR", " MIN"), 9, 1); x.fillStyle = hInk(o, "kl"); putPat(x, P, 130 * PP, y, PP); x.fillStyle = end ? hInk(o, "kl") : hInk(o, "k1");
        for (let q = 0; q < Math.min(200, d * 4); q++) x.fillRect(260 * PP + q * 4 * PP, y + 4 * PP, 3 * PP, 3 * PP); }); } },
];
