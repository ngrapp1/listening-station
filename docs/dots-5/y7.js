// Round 5, board 7: improvisers. Each one keeps what the song has done and uses it to decide what comes next.
const DEMOS = [
  { name: "Déjà entendu", rule: "on or off, one ink, plus amber and red",
    opts: [["thr", "Alike when similarity is over", 0.6, 0.98, 0.01, 0.86], ["ahead", "Guess ahead (s)", 0, 20, 0.5, 8]],
    status() { return (this.n || 0) + " moments · " + (this.run ? "repeating what happened " + (this.lag * 0.5).toFixed(1) + " s ago" : "nothing repeating yet"); },
    what: "One pixel is a pair of moments, one along the top and one down the side, and it is lit if the two sounded alike: the same notes in the same balance. As the song plays, the square fills along its diagonal, and every time the music returns to something it did before, a line appears parallel to the diagonal, at the distance of how long ago that was. A chorus returning draws a long line; a riff repeating draws a ladder. Then it improvises: when it finds itself in the middle of such a line, it guesses that the repetition will go on and draws its guess ahead in amber. When the song does what it guessed, the amber is overwritten in white; when the song surprises it, the guess stays behind as amber.",
    try: ["Leave it for a whole pop song: verse and chorus appear as blocks and lines, the song's architecture.", "Watch the amber run ahead in the second chorus, and the moment it is wrong at the bridge.", "Similarity 0.95 shows only near-identical returns; 0.7 shows every vague resemblance."],
    spec: [["Moment", "Half a second: the 12 note strengths, compared by cosine similarity"], ["Square", "Moment i across, moment j down; cells sized so the whole song fits"], ["Guess", "If the last 4 moments all match moments a fixed lag earlier, the next ones are predicted to match too"], ["Real", "A recurrence plot, used in music analysis to find a song's form"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.reset(); },
    resize() { this.reset(); },
    reset() { this.m = []; this.acc = 0; this.n = 0; this.key = null; },
    cell(b, i, j, ink) { const g = this.g; b.fillStyle = ink; b.fillRect(g.x0 + i * g.c, g.y0 + j * g.c, g.c - (g.c > 3 ? 1 : 0), g.c - (g.c > 3 ? 1 : 0)); },
    frame(dt, s, o) { const W = this.c.width, H = this.c.height;
      if (this.key !== s.name + s.duration + BLACK + W || s.time < this.lt - 1) { this.reset(); this.key = s.name + s.duration + BLACK + W; const N = Math.ceil(s.duration / 0.5), c = Math.max(1, Math.floor(H * 0.92 / N));
        this.g = { N, c, x0: Math.floor((W - N * c) / 2), y0: Math.floor((H - N * c) / 2) }; this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); }
      this.lt = s.time; const b = this.base.getContext("2d");
      this.acc += dt; while (this.acc >= 0.5 && this.n < this.g.N) { this.acc -= 0.5; const v = s.chroma.slice(), l = Math.hypot(...v) || 1; this.m.push(v.map(x => x / l)); const i = this.n++;
        for (let j = 0; j <= i; j++) { let d = 0; for (let k = 0; k < 12; k++) d += this.m[i][k] * this.m[j][k]; if (d > o.thr) { this.cell(b, i, j, rgb(INK)); this.cell(b, j, i, rgb(INK)); } }
        this.run = 0; for (let L = 4; L < i - 4; L++) { let ok = true; for (let q = 0; q < 4 && ok; q++) { let d = 0; for (let k = 0; k < 12; k++) d += this.m[i - q][k] * this.m[i - q - L][k]; ok = d > o.thr; } if (ok) { this.run = 1; this.lag = L; break; } }
        if (this.run) for (let q = 1; q <= o.ahead * 2 && i + q < this.g.N; q++) { this.cell(b, i + q, i + q - this.lag, rgb(AMBER)); this.cell(b, i + q - this.lag, i + q, rgb(AMBER)); } }
      this.x.drawImage(this.base, 0, 0); const g = this.g, i = Math.max(0, this.n - 1); this.x.fillStyle = rgb(RED); this.x.fillRect(g.x0 + i * g.c - 1, g.y0 + i * g.c - 1, g.c + 2, g.c + 2); } },

  { name: "Markov pen", rule: "on or off, two inks, plus red",
    opts: [["speed", "Pen speed (px/s)", 20, 600, 10, 160], ["learn", "Listen every (s)", 0.1, 1, 0.05, 0.25]],
    status() { return (this.seen || 0) + " note changes learned · the pen agrees with the music " + Math.round((this.agree || 0) * 100) + " % of the time"; },
    what: "One pixel is one step of an improviser. A pen walks across the screen leaving a one-pixel line. Each of the twelve notes is a direction on a clock face, C straight up. The pen listens to which note follows which in the song so far, and builds a table of habits; at every step it chooses its next note from that table, the way a jazz player improvises in the style of what was just played, and moves one pixel in that note's direction. Steps where its choice is the note actually sounding are white; steps where it went its own way are amber. The drawing is the song's harmonic habits, made into a path.",
    try: ["A song that circles four chords makes the pen walk in a repeating closed figure.", "Watch the white share grow as the pen learns the song.", "Pen speed 600 fills the screen with the song's habits in minutes; 20 is a slow, single line."],
    spec: [["Learning", "Every 0.25 s the strongest note is recorded; each change from note a to note b counts once in a 12 × 12 table (reset on a new track)"], ["Choice", "Next note drawn at random in proportion to the counts from the current note"], ["Step", "One pixel in the note's direction (C up, then clockwise every 30°), wrapping at the edges"], ["Real", "A first-order Markov chain, the oldest trick in generative music"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.resize(); },
    resize() { const W = this.c.width, H = this.c.height; this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.px = W / 2; this.py = H / 2; this.T = new Float32Array(144); this.cur = 0; this.prevN = -1; this.acc = 0; this.lacc = 0; this.seen = 0; this.hits = 0; this.steps = 0; this.black = BLACK; },
    frame(dt, s, o) { if (this.black !== BLACK) this.resize(); const W = this.c.width, H = this.c.height, b = this.base.getContext("2d");
      if (this.key !== s.name + s.duration) { this.key = s.name + s.duration; this.T.fill(0); this.seen = 0; }
      let now = 0; for (let k = 1; k < 12; k++) if (s.chroma[k] > s.chroma[now]) now = k;
      this.lacc += dt; if (this.lacc >= o.learn) { this.lacc = 0; if (this.prevN >= 0 && now !== this.prevN) { this.T[this.prevN * 12 + now]++; this.seen++; } this.prevN = now; }
      this.acc += dt * o.speed;
      while (this.acc >= 1) { this.acc -= 1; let tot = 0; for (let k = 0; k < 12; k++) tot += this.T[this.cur * 12 + k];
        let nx = this.cur; if (tot > 0) { let r = Math.random() * tot; for (let k = 0; k < 12; k++) { r -= this.T[this.cur * 12 + k]; if (r <= 0) { nx = k; break; } } } else nx = now;
        if (Math.random() < 0.97) this.cur = nx; const a = this.cur * Math.PI / 6; this.px = (this.px + Math.sin(a) + W) % W; this.py = (this.py - Math.cos(a) + H) % H;
        const ok = this.cur === now; this.steps++; if (ok) this.hits++; b.fillStyle = ok ? rgb(INK) : rgb(AMBER); b.fillRect(Math.floor(this.px), Math.floor(this.py), 1, 1); }
      this.agree = this.steps ? this.hits / this.steps : 0; if (this.steps > 5000) { this.steps /= 2; this.hits /= 2; }
      this.x.drawImage(this.base, 0, 0); this.x.fillStyle = rgb(RED); this.x.fillRect(Math.floor(this.px) - 1, Math.floor(this.py) - 1, 3, 3); } },

  { name: "Canon", rule: "on or off, four inks",
    opts: [["delay", "Each voice enters after (s)", 0.5, 8, 0.5, 2], ["memory", "Memory (s)", 4, 40, 1, 16], ["turn", "Steering", 0.2, 4, 0.1, 1.4]],
    what: "One pixel is one step of one voice, in a round. The first voice is a pen steered by the music: louder moves it faster, brighter sound turns it one way and darker sound the other. The second voice enters a few seconds later and plays back exactly what the first did, turned a quarter turn; the third enters later still, turned half a turn; the fourth three quarters. So the picture is always the music of now answered by its own recent past, four times over, like the voices of a canon. Lines older than the memory disappear.",
    try: ["Watch for the moment a figure drawn by the first voice is redrawn by the others, rotated.", "Delay 0.5 makes a tight four-fold mandala; 8 makes four separate phrases.", "Steering 4 makes curls and knots; 0.3 long straight runs."],
    spec: [["Voice 1", "Speed 30 + 400 × loudness px/s; heading turns by (brightness − its 4 s average) × steering"], ["Voices 2 to 4", "The same steps, delayed 1, 2 and 3 × the delay, rotated 90°, 180°, 270°, each from its own start point"], ["Inks", "Off-white, amber, teal, red"], ["Real", "Canon and round: a melody imitated by later voices"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.steps = []; this.t = 0; this.h = 0; },
    resize() { this.steps = []; },
    frame(dt, s, o) { const W = this.c.width, H = this.c.height, x = this.x;
      if (dt > 0) { let w = 0, c = 0; for (let i = 0; i < 64; i++) { w += s.bands[i]; c += s.bands[i] * i / 63; } c = w > 0.01 ? c / w : 0.5; this.cm = (this.cm ?? c) + (c - (this.cm ?? c)) * Math.min(1, dt / 4);
        this.h += (c - this.cm) * o.turn * 20 * dt; const v = (30 + 400 * s.level) * dt * H / 1080; this.t += dt; this.steps.push([this.t, Math.sin(this.h) * v, -Math.cos(this.h) * v]);
        while (this.steps.length && this.steps[0][0] < this.t - o.memory - 3 * o.delay) this.steps.shift(); }
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const inks = [INK, AMBER, TEAL, RED];
      for (let k = 0; k < 4; k++) { const d = k * o.delay, ca = Math.round(Math.cos(k * Math.PI / 2)), sa = Math.round(Math.sin(k * Math.PI / 2)); let px = 0, py = 0; x.fillStyle = rgb(inks[k]);
        for (const [t, dx, dy] of this.steps) { if (t > this.t - d) break; px += dx * ca - dy * sa; py += dx * sa + dy * ca; if (t >= this.t - d - o.memory) x.fillRect(Math.round((((W / 2 + px) % W) + W) % W), Math.round((((H / 2 + py) % H) + H) % H), 1, 1); } } } },

  { name: "Fortune groove", rule: "on or off, one ink, plus amber and red",
    opts: [["pitch", "Groove pitch (px)", 2, 8, 1, 3], ["win", "Memory window (s)", 2, 16, 0.5, 6]],
    status() { return this.match !== undefined ? "the song now most resembles " + mmss(this.match) + " · guesses right " + Math.round((this.right || 0) * 100) + " %" : ""; },
    what: "Whole-song spiral that improvises the rest of the song. One pixel is one moment, heard or guessed. The played part of the groove is drawn from what the song actually did, as before. The part still to come is drawn in amber, as the board's guess: it takes the last few seconds, finds the earlier stretch that sounded most like them, and assumes that what followed then will follow again, over and over, to the end of the track. It revises the guess every two seconds. As the needle catches up, the real loudness replaces the guess, and you can see where the song was predictable and where it was not.",
    try: ["In a song with a repeated chorus, watch the amber forecast a second chorus in the right place.", "A through-composed or improvised piece keeps the forecast wrong; that is a measure of surprise.", "Memory window 2 s guesses from tiny details; 16 s from whole phrases."],
    spec: [["Heard", "Loudness every 0.25 s as it plays (not taken from the file in advance, so live and file behave the same)"], ["Guess", "Analog forecasting: the next value is what followed the earlier window most similar to the last one"], ["Right", "Share of guessed moments within 0.15 of what then played"], ["From", "Whole-song spiral, improvising"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.sp = null; },
    resize() { this.sp = null; },
    frame(dt, s, o) { const W = this.c.width, H = this.c.height;
      if (!this.sp || this.key !== [o.pitch, s.name, s.duration, BLACK, W].join() || s.time < this.lt - 1) { this.key = [o.pitch, s.name, s.duration, BLACK, W].join(); this.sp = spiralPts(W, H, o.pitch); this.lv = []; this.guess = []; this.i = 0; this.acc = 0; this.fc = 9; this.ok = 0; this.tot = 0;
        this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); }
      this.lt = s.time; const M = Math.ceil(s.duration / 0.25); while (this.lv.length < Math.min(M, Math.floor(s.time / 0.25))) { const j = this.lv.length; if (this.guess[j] !== undefined) { this.tot++; if (Math.abs(this.guess[j] - s.level) < 0.15) this.ok++; } this.lv.push(s.level); }
      this.right = this.tot ? this.ok / this.tot : 0; const P = this.sp, b = this.base.getContext("2d"), mo = u => Math.min(M - 1, Math.floor(u * M));
      const f = s.time / s.duration; while (this.i < P.n && P.U[this.i] <= f) { const x = P.X[this.i], y = P.Y[this.i], v = this.lv[mo(P.U[this.i])] ?? 0; b.fillStyle = GROUND; b.fillRect(x, y, 1, 1); if (v > bayer(x, y)) { b.fillStyle = rgb(INK); b.fillRect(x, y, 1, 1); } this.i++; }
      this.fc += dt; const w = Math.round(o.win * 4), L = this.lv;
      if (this.fc > 2 && L.length > 2 * w) { this.fc = 0; const g = L.slice(); let bestJ = -1;
        while (g.length < M) { const n = g.length; let best = 1e9, bj = -1;
          for (let j = w - 1; j < n - 1 - (w >> 1); j++) { let d = 0; for (let q = 0; q < w; q++) { const e = g[j - q] - g[n - 1 - q]; d += e * e; } if (d < best) { best = d; bj = j; } }
          if (bj < 0) break; if (bestJ < 0) bestJ = bj; g.push(g[bj + 1]); }
        this.match = bestJ * 0.25; this.guess = g.map((v, j) => j >= L.length ? v : undefined);
        for (let i = this.i; i < P.n; i++) { const x = P.X[i], y = P.Y[i], v = g[mo(P.U[i])] ?? 0; b.fillStyle = GROUND; b.fillRect(x, y, 1, 1); if (v > bayer(x, y)) { b.fillStyle = rgb(AMBER); b.fillRect(x, y, 1, 1); } } }
      this.x.drawImage(this.base, 0, 0); const i = Math.max(0, this.i - 1); this.x.fillStyle = rgb(RED); this.x.fillRect(P.X[i] - 1, P.Y[i] - 1, 3, 3); } },
];
