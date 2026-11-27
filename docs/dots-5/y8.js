// Round 5, board 8: type. Letters that exist only as the sum of many separate things, each from a researched precedent.
const words = s => clean(String(s.name).replace(/^Live\s*·\s*/, "").replace(/\s*·.*$/, "")).split(" ").filter(Boolean);
const bassHit = (self, s, dt) => { const v = bass(s), j = v - (self.bp ?? v); self.bp = v * 0.15 + (self.bp ?? v) * 0.85; self.cool = (self.cool || 0) - dt; if (dt > 0 && j > 0.12 && self.cool <= 0) { self.cool = 0.2; return true; } return false; };
// a straight one-pixel hand, drawn as runs of pixels along its major axis (same pixels as plotting it point by point)
function hand(x, x0, y0, an, len, th) { const ca = Math.cos(an), sa = Math.sin(an), X = Math.abs(ca) >= Math.abs(sa), n = Math.round(len * (X ? Math.abs(ca) : Math.abs(sa))), s = Math.sign(X ? ca : sa) || 1, k = X ? sa / Math.abs(ca) : ca / Math.abs(sa);
  let i0 = 0, m0 = 0; for (let i = 1; i <= n + 1; i++) { const m = i <= n ? Math.round(k * i) : NaN; if (m !== m0) { const a = s > 0 ? i0 : -(i - 1), L = i - i0; if (X) x.fillRect(x0 + a, y0 + m0, L, th); else x.fillRect(x0 + m0, y0 + a, th, L); i0 = i; m0 = m; } } }
const DEMOS = [
  { name: "Drop type", rule: "on or off, one ink",
    opts: [["drop", "Drop size (px)", 1, 8, 1, 3], ["sub", "Drops per letter dot (across)", 1, 6, 1, 4], ["every", "A word every (hits)", 1, 8, 1, 4], ["g", "Gravity", 0.3, 3, 0.1, 1]],
    what: "One pixel is a falling drop. As in Julius Popp's bit.fall, a row of nozzles along the top releases drops at precisely computed moments, so that for one instant they all stand in the shape of a word, and then they keep falling and the word stretches and rains away. The words are the track's title, one at a time, released on the bass hits. Because the drops fall under gravity, each word is crisp only at the reading line and is drawn out above and below it: the type exists for a fraction of a second, and only because of timing.",
    try: ["Watch the reading line, a little above the middle: each word snaps into focus there.", "Gravity 3 makes the word flash past; 0.3 lets it hang and stretch slowly.", "Between words a few drops fall at random, more when the music is loud: the nozzles idling."],
    spec: [["Drop", "One square, released from its nozzle at T − √(2y / g) so it is at height y at time T"], ["Letters", "The 3 × 5 face; each lit dot is a square of n × n drops from n nozzles"], ["Trigger", "A bass hit (50 to 150 Hz jumps 0.12); every n hits the next title word"], ["Precedent", "Julius Popp, bit.fall (2001 on): words written in falling water"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.d = []; this.t = 0; this.n = 0; this.wi = 0; },
    resize() { this.d = []; },
    frame(dt, s, o) { const x = this.x, W = this.c.width, H = this.c.height, a = o.g * H * 1.6, y0 = Math.round(H * 0.4); this.t += dt;
      if (bassHit(this, s, dt) && ++this.n >= o.every) { this.n = 0; const ws = words(s), w = ws[this.wi++ % ws.length] || "LISTEN", c = Math.max(o.drop + 1, Math.min(Math.floor(W * 0.86 / (w.length * 4)), Math.floor(H * 0.07))), x0 = Math.round((W - (w.length * 4 - 1) * c) / 2);
        const T = this.t + Math.sqrt(2 * (y0 + 5 * c) / a) + 0.05;
        const k = o.sub, e = c / k; [...w].forEach((ch, i) => { const b = f3(ch); for (let r = 0; r < 5; r++) for (let q = 0; q < 3; q++) if (b >> (14 - (r * 3 + q)) & 1) for (let v = 0; v < k; v++) for (let u = 0; u < k; u++) this.d.push([Math.round(x0 + (i * 4 + q) * c + u * e), T - Math.sqrt(2 * (y0 + r * c + v * e) / a)]); }); }
      if (dt > 0 && Math.random() < s.level * dt * 30) this.d.push([Math.round(Math.random() * W), this.t]);
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); x.fillStyle = rgb(INK, 0.25); for (let i = 0; i < W; i += 6) x.fillRect(i, 0, 2, 1);
      x.fillStyle = rgb(INK); this.d = this.d.filter(([px, tr]) => { const e = this.t - tr; if (e < 0) return true; const y = 0.5 * a * e * e; if (y > H) return false; x.fillRect(px, Math.round(y), o.drop, o.drop); return true; }); } },

  { name: "Hands", rule: "on or off, one ink",
    opts: [["every", "Show the time every (s)", 4, 30, 1, 10], ["hold", "Hold it for (s)", 1, 8, 0.5, 3.5], ["ease", "Hand speed", 0.5, 6, 0.1, 2]],
    what: "One pixel is part of a clock hand. The screen is a grid of 253 small clocks, each with two hands, as in Humans since 1982's A Million Times. Most of the time the hands sweep in a slow current set by the music, each column turning with its part of the spectrum: the screen is texture, not text. Every few seconds they all turn to their places and, for a moment, the hands of the clocks together spell the elapsed time of the song in large figures. Then they let go and swirl again. The type is only a pause in the movement.",
    try: ["Wait for the tenth second: the field slows, turns, and the time appears.", "Hand speed 0.5 makes the formation slow and graceful; 6 snaps it.", "Show the time every 4 s keeps it mostly legible; 30 makes it a rare event."],
    spec: [["Clock", "Two hands from its centre, each 47 % of the cell, 1 px wide (2 px from 80 px cells)"], ["Figures", "The 4 × 7 figures; a clock inside a stroke points its hands along the stroke to its neighbours, a clock outside rests at 225°"], ["Field", "Hand angles from time, column band and row"], ["Precedent", "Humans since 1982, A Million Times and ClockClock 24"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.a = new Float32Array(23 * 11 * 2); },
    frame(dt, s, o) { const x = this.x, W = this.c.width, H = this.c.height, C = 23, R = 11, cs = Math.floor(Math.min(W / C, H / R)), ox = Math.floor((W - C * cs) / 2), oy = Math.floor((H - R * cs) / 2);
      const ph = s.time % o.every, show = ph < o.hold, txt = mmss(s.time - ph).padStart(4, " ").slice(-4), on = (cx, cy) => { cx -= 2; cy -= 2; if (cx < 0 || cy < 0 || cy >= 7 || cx >= 19) return false; const ch = Math.floor(cx / 5), q = cx % 5; return q < 4 && glyph(txt[ch], cy, q); };
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); x.fillStyle = rgb(INK); const len = cs * 0.47, th = cs >= 80 ? 2 : 1, t = s.time;
      for (let j = 0; j < R; j++) for (let i = 0; i < C; i++) { let t1, t2;
        if (show) { if (on(i, j)) { const d = []; if (on(i, j - 1)) d.push(-Math.PI / 2); if (on(i + 1, j)) d.push(0); if (on(i, j + 1)) d.push(Math.PI / 2); if (on(i - 1, j)) d.push(Math.PI);
            if (on(i, j - 1) && on(i, j + 1)) { t1 = -Math.PI / 2; t2 = Math.PI / 2; } else if (on(i - 1, j) && on(i + 1, j)) { t1 = 0; t2 = Math.PI; } else { t1 = d[0] ?? 0; t2 = d[1] ?? d[0] ?? Math.PI; } }
          else t1 = t2 = Math.PI * 0.75; }
        else { const e = band(s.slow, i / (C - 1)); t1 = t * 0.5 + e * 4 + j * 0.35; t2 = -t * 0.35 + e * 3 + i * 0.25; }
        const k = (j * C + i) * 2, cx = ox + i * cs + (cs >> 1), cy = oy + j * cs + (cs >> 1);
        [t1, t2].forEach((tg, h) => { let d = ((tg - this.a[k + h]) % (2 * Math.PI) + 3 * Math.PI) % (2 * Math.PI) - Math.PI; this.a[k + h] += d * Math.min(1, dt * o.ease * 2);
          hand(x, cx, cy, this.a[k + h], len, th); }); } } },

  S({ name: "Sundial type", rule: "on or off, one ink at any level",
    opts: [["pitch", "Hole pitch (px)", 2, 8, 1, 3], ["tol", "How long a word shows", 0.2, 1, 0.05, 0.55]],
    what: "One pixel is a hole drilled at an angle, as in Deep holes, and the song is the sun. Mojoptix's Digital Sundial shows the time in light because its holes are aimed so that only the holes of the right digits line up with the sun at that hour. Here every hole of the plate has an aim; the holes that make up each word of the track's title are all aimed at one moment of the song, and the other holes are aimed at random. As the song moves on, the light sweeps through the angles: most of the time you see a sparse scatter of stray light, and then, word by word, the title lights up out of the scatter at its own moment and goes again.",
    try: ["Play a track through: the title is read in order across the length of the song, one word at a time.", "How long a word shows 1 makes neighbouring words overlap; 0.2 makes each a brief flash.", "Up close every lit point is a single hole, letter or stray."],
    spec: [["Hole", "One pixel on a pitch grid, with a fixed aim"], ["Word holes", "Holes inside a word's glyphs (shared among overlapping words at random) aim at (k + 0.5) / number of words of the song"], ["Light", "Lit where |aim − progress| < width × (0.5 + random); level by closeness"], ["Precedent", "Mojoptix, Digital Sundial (2015); Kumi Yamashita, Light and Shadow"]] },
  { show: `uniform float pitch, tol, nw; uniform int txt[48]; uniform float lens[4];
    bool inWord(ivec2 p, int k, float gp) { int n = int(lens[k]); if (n == 0) return false; vec2 org = floor((res - vec2(float(n * 4 - 1), 5.0) * gp) * 0.5); ivec2 q = ivec2(floor((vec2(p) - org) / gp));
      if (q.x < 0 || q.y < 0 || q.y >= 5 || q.x >= n * 4) return false; int ch = q.x / 4, cx = q.x - ch * 4; if (cx > 2) return false; return ((txt[k * 12 + ch] >> (14 - (q.y * 3 + cx))) & 1) == 1; }
    void main() { ivec2 p = PX; int P = int(pitch); vec3 col = gnd;
      if (p.x % P == 0 && p.y % P == 0) { ivec2 c = p / P; float mx = max(max(lens[0], lens[1]), max(lens[2], lens[3])), gp = floor(min(res.x * 0.9 / (mx * 4.0), res.y * 0.5 / 5.0) / pitch) * pitch;
        int cand[4]; int m = 0; for (int k = 0; k < 4; k++) if (float(k) < nw && inWord(p, k, gp)) { cand[m] = k; m++; }
        float aim = m > 0 ? (float(cand[min(int(hash(c + ivec2(5, 9)) * float(m)), m - 1)]) + 0.5) / nw : hash(c + ivec2(13, 7)), now = clamp(time / max(dur, 1.0), 0.0, 1.0), w = tol * 0.5 / nw;
        float e = abs(aim - now) / (w * (0.5 + hash(c))); if (e < 1.0) col = INK * (0.35 + 0.65 * (1.0 - e)) * (0.6 + 0.4 * slow); }
      o = vec4(col, 1.0); }` }, (s, o, self) => { const ws = words(s).slice(0, 4); if (self.wk !== ws.join()) { self.wk = ws.join(); self.txt = new Int32Array(48); self.lens = new Float32Array(4); ws.forEach((w, k) => { const t = w.slice(0, 12); self.lens[k] = t.length; for (let i = 0; i < t.length; i++) self.txt[k * 12 + i] = f3(t[i]); }); }
    return { txt: self.txt, lens: self.lens, nw: Math.max(1, ws.length) }; }),

  S({ name: "Ripening", rule: "on or off per cell, six colours",
    opts: [["cell", "Fruit size (px)", 4, 24, 1, 10], ["pace", "Letters ripen with loudness", 0.5, 2, 0.05, 1]],
    status(s) { return "average loudness so far " + Math.round((this.avg || 0) * 100) + " %: the title is ripening " + ((this.avg || 0) * this.pace / 0.35 > 1 ? "faster" : "slower") + " than the wall"; },
    what: "One pixel is a piece of fruit on a wall. Stefan Sagmeister's Banana Wall wrote a sentence in green bananas on a wall of yellow ones; as they ripened, the sentence faded, reappeared as the letters turned brown first, and vanished as everything rotted. Here the wall ripens with the song's time, green to yellow to brown to nothing, a cell at a time; the letters of the title ripen with the song's loudness instead. In a quiet song the title stays greener than the wall; in a loud one it overtakes the wall and darkens; when the two are in step the title disappears. By the end of the track the wall is gone.",
    try: ["Watch the moment the title vanishes: that is when the song's loudness so far exactly matches its length so far.", "A loud track writes the title dark on yellow; a quiet one green on yellow.", "Fruit size 4 is a fine mosaic; 24 is fruit you can count."],
    spec: [["Wall", "Ripeness = progress through the song, ± a little per fruit"], ["Letters", "Ripeness = progress × average loudness so far ÷ 0.35 × pace"], ["States", "Green, yellow-green, yellow, spotted, brown, dark brown, then gone; each fruit switches state at its own threshold"], ["Precedent", "Stefan Sagmeister, Banana Wall (2008); Helsingin Sanomat, Climate Crisis font (2019)"]] },
  { show: `uniform float cell, rw, rl, tlen; uniform int txt[16];
    vec3 ripe(float a) { int i = int(a * 6.0); return i <= 0 ? vec3(0.32, 0.55, 0.15) : i == 1 ? vec3(0.62, 0.72, 0.16) : i == 2 ? vec3(0.93, 0.8, 0.17) : i == 3 ? vec3(0.85, 0.66, 0.13) : i == 4 ? vec3(0.45, 0.28, 0.1) : i == 5 ? vec3(0.18, 0.11, 0.05) : gnd; }
    void main() { int C = int(cell); ivec2 p = PX, c = p / C, q = p - c * C; vec3 col = gnd;
      if (q.x < C - 1 && q.y < C - 1) { float n = tlen, cols = floor(res.x / cell), rows = floor(res.y / cell), gp = max(1.0, floor(min(cols * 0.9 / (n * 4.0), rows * 0.45 / 5.0)));
        vec2 org = floor((vec2(cols, rows) - vec2(n * 4.0 - 1.0, 5.0) * gp) * 0.5); ivec2 g = ivec2(floor((vec2(c) - org) / gp)); bool let_ = false;
        if (g.x >= 0 && g.y >= 0 && g.y < 5 && g.x < int(n) * 4) { int ch = g.x / 4, cx = g.x - ch * 4; let_ = cx < 3 && ((txt[ch] >> (14 - (g.y * 3 + cx))) & 1) == 1; }
        col = ripe(clamp((let_ ? rl : rw) + (hash(c) - 0.5) * 0.12, 0.0, 1.2)); }
      o = vec4(col, 1.0); }` }, (s, o, self, dt) => { if (s.time < (self.lt || 0) - 1 || self.k !== s.name) { self.E = 0; self.k = s.name; } self.lt = s.time; self.E = (self.E || 0) + s.level * dt;
    self.avg = s.time > 1 ? self.E / s.time : 0.35; self.pace = o.pace; const pr = Math.min(1, s.time / s.duration), t = words(s).join(" ").slice(0, 16);
    return { rw: pr * 1.1, rl: pr * 1.1 * self.avg / 0.35 * o.pace, txt: f3Codes(t || "LISTEN", 16), tlen: (t || "LISTEN").length }; }),
];
