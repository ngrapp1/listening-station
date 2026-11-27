// Round 6: Readout. Everything Station knows about the track, written with the elements of the instruments that landed.
const FLIPC = [232, 214, 52];
const SPEC_FULL = [[{ k: "title", m: 2 }], [{ k: "sub", m: 1 }], [{ k: "time", m: 3 }, { k: "left", m: 2, al: "r" }], [{ k: "bar", m: 1 }], [{ k: "notes", m: 1 }], [{ k: "meter", m: 1 }], [{ k: "source", m: 1 }], [{ k: "session", m: 1 }]];
const scale = c => c.height / 1080;
// for shader studies: the readout grid becomes the study's picture; rebuilt only when the text changes (or a fresh context needs it again)
function maskUp(self, cols, rows, I, build) { if (self.gref !== self.g) { self.gref = self.g; self.rk = null; } if (readout(self, cols, rows, I, build)) self.g.setImg(maskCanvas(self.G)); }
function discSprites(D) { const out = [[], []], r = (D - 1.5) / 2, c = (D - 1) / 2;
  for (let side = 0; side < 2; side++) for (let k = 0; k <= 8; k++) { const cv = Object.assign(document.createElement("canvas"), { width: D, height: D }), x = cv.getContext("2d"), d = x.createImageData(D, D), w = Math.max(0.07, k / 8);
    const face = k <= 1 ? INK.map(v => v * 0.45) : side ? FLIPC : (BLACK ? GR : GR.map(v => v + 16));
    for (let j = 0; j < D; j++) for (let i = 0; i < D; i++) { const dx = (i - c) / (r * w), dy = (j - c) / r, q = (j * D + i) * 4, cc = dx * dx + dy * dy <= 1 ? face : GR; d.data[q] = cc[0]; d.data[q + 1] = cc[1]; d.data[q + 2] = cc[2]; d.data[q + 3] = 255; }
    x.putImageData(d, 0, 0); out[side].push(cv); } return out; }

const DEMOS = [
  { name: "Departure board", rule: "on or off, one ink",
    opts: [["rows", "Discs down", 100, 180, 1, 108], ["flip", "Flip time (s)", 0.04, 0.5, 0.01, 0.12]],
    what: "One pixel is one disc of a flip-disc departure board, and every letter and figure is made of discs: one dot of the Doto letters or of Rewind's figures is one disc. The board lists everything Station knows about the track: title and artist, elapsed and remaining time with a progress bar, the estimated key and the chord sounding now, the tempo, the level and stereo width, the player, the sample rate and output, and how many tracks you have heard. When anything changes, only the discs that must change flip, sweeping left to right like a station board, so the seconds tick over as a little ripple of turning discs.",
    try: ["Watch the seconds: a few discs turn every second; a new track turns over the whole board.", "Discs down 108 fits everything; 180 makes finer discs.", "Flip time 0.4 is a sleepy old board; 0.04 a crisp new one."],
    spec: [["Disc", "A circle in a square cell; yellow face or black face, edge-on while it turns"], ["Type", "Doto 800 letters and Rewind's 5 × 7 figures, one dot per disc, spacing 1 to 3 discs"], ["Key", "Krumhansl-Kessler key profiles against the note strengths so far"], ["Chord", "Best major or minor triad over the last 0.3 s; N.C. when nothing is tonal"], ["Tempo", "Autocorrelation of 50 to 150 Hz onsets over the last 8 s"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.t = 0; this.sz = ""; },
    resize() { this.sz = ""; },
    frame(dt, s, o) { const W = this.c.width, H = this.c.height, D = Math.max(4, Math.floor(H / o.rows)), cols = Math.floor(W / D), rows = Math.floor(H / D), x = this.x, ox = (W - cols * D) >> 1, oy = (H - rows * D) >> 1;
      if (this.sz !== [W, H, D, BLACK].join()) { this.sz = [W, H, D, BLACK].join(); this.sp = discSprites(D); const n = cols * rows; this.side = new Uint8Array(n); this.tgt = new Uint8Array(n); this.st = new Float64Array(n).fill(Infinity); this.ph = new Float32Array(n); this.act = new Set(); this.rk = null;
        x.fillStyle = GROUND; x.fillRect(0, 0, W, H); for (let i = 0; i < n; i++) x.drawImage(this.sp[0][8], ox + (i % cols) * D, oy + Math.floor(i / cols) * D); this.cols = cols; }
      this.t += dt; const I = trackInfo(s, this, dt);
      if (readout(this, cols, rows, I, G => layout(G, I, SPEC_FULL, { x: 3, y: 3, w: cols - 6, h: rows - 6 })))
        for (let i = 0; i < cols * rows; i++) { const t = this.G.a[i] === 2 ? 1 : 0; if (t !== this.tgt[i]) { this.tgt[i] = t; this.st[i] = this.t + (i % cols) * 0.004 + Math.random() * 0.03; this.act.add(i); } }
      for (const i of this.act) { if (this.st[i] > this.t) continue; const X = ox + (i % cols) * D, Y = oy + Math.floor(i / cols) * D;
        this.ph[i] += dt / o.flip; if (this.ph[i] >= 1 || this.tgt[i] === this.side[i] && this.ph[i] === 0) { this.side[i] = this.tgt[i]; this.ph[i] = 0; this.st[i] = Infinity; this.act.delete(i); x.drawImage(this.sp[this.side[i]][8], X, Y); continue; }
        const p = this.ph[i]; x.drawImage(this.sp[p < 0.5 ? this.side[i] : this.tgt[i]][Math.round(Math.abs(Math.cos(p * Math.PI)) * 8)], X, Y); } } },

  { name: "Scope readout", rule: "any level, never blended (the dots fade)",
    opts: [["pitch", "Text dot pitch (px at 1080)", 2, 6, 1, 3], ["glow", "Afterglow (s)", 0.2, 3, 0.1, 0.8], ["gain", "Gain", 0.5, 4, 0.1, 2.4]],
    what: "One pixel is a grain of phosphor, and the readout is written by the same beam as the trace, as on a laboratory oscilloscope with on-screen readout. In the middle, the stereo goniometer in P7 colours. Around it, in the four corners, the track's information is drawn dot by dot: every letter and figure dot is a single grain. The beam refreshes the text in reading order about twice a second, so each dot flashes blue-white as the beam passes and then glows amber until it comes round again: the text is alive, and the newest part of it is always brightest.",
    try: ["Look at the corners: a white front runs through the text, line by line.", "Text dot pitch 2 is fine instrument print; 5 to 6 is bold and readable from across the room.", "Afterglow 3 s turns the trace into a cloud; the text keeps its own refresh."],
    spec: [["Text", "Each lit dot is a grain of about half the pitch; dots in reading order"], ["Refresh", "0.6 s per pass; a dot is blue-white for 40 ms after the beam, then amber from full to 45 % level"], ["Trace", "Goniometer, mid up and side across, P7 flash and afterglow"], ["Layout", "Title, artist, key, chord and meters top left; time, remaining, source and session top right"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.hist = []; this.t = 0; },
    frame(dt, s, o) { const W = this.c.width, H = this.c.height, x = this.x, P = Math.max(2, Math.round(o.pitch * scale(this.c))), cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, this, dt); this.t += dt;
      if (readout(this, cols, rows, I, G => { const bw = Math.floor(cols * 0.31);
        layout(G, I, [[{ k: "title", m: 2 }], [{ k: "sub", m: 1 }], [{ k: "key", m: 1 }], [{ k: "chord", m: 1 }], [{ k: "meter", m: 1 }]], { x: 4, y: 4, w: bw, h: rows - 8 });
        layout(G, I, [[{ k: "time", m: 3, al: "r" }], [{ k: "left", m: 2, al: "r" }], [{ k: "bar", m: 1 }], [{ k: "source", m: 1, al: "r" }], [{ k: "session", m: 1, al: "r" }]], { x: cols - 4 - bw, y: 4, w: bw, h: rows - 8 }); })) {
        this.dots = []; for (let i = 0; i < this.G.a.length; i++) if (this.G.a[i]) this.dots.push([(i % cols) * P, Math.floor(i / cols) * P, this.G.a[i]]); }
      const cx = W >> 1, cy = H >> 1, R = Math.round(H * 0.3); if (dt > 0) { this.hist.unshift(msPts(s, cx, cy, R, o.gain)); this.hist.length = Math.min(this.hist.length, Math.round(o.glow * 60)); }
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); graticule(x, cx, cy, R); const n = this.hist.length;
      for (let a = n - 1; a >= 0; a--) { const p = this.hist[a], st = a > 40 ? 8 : a > 18 ? 4 : a > 6 ? 2 : 1; x.fillStyle = a < 2 ? rgb(WHITE7) : rgb(AMBER, Math.pow(1 - a / n, 1.5) * 0.9); for (let k = 0; k < p.length; k += 2 * st) x.fillRect(p[k], p[k + 1], 1, 1); }
      const g = Math.max(1, Math.round(P * 0.5)), N = this.dots.length, T = 0.6, inks = [rgb(WHITE7), ...Array.from({ length: 8 }, (_, k) => rgb(AMBER, 0.45 + 0.55 * Math.exp(-k / 3)))];
      const bk = Array.from({ length: 10 }, () => []);
      for (let i = 0; i < N; i++) { const d = this.dots[i]; if (d[2] === 1) { if (GHOST) bk[9].push(d); continue; } const age = ((this.t - i / N * T) % T + T) % T; bk[age < 0.04 ? 0 : 1 + Math.min(7, Math.floor(age / T * 8))].push(d); }
      bk.forEach((L, k) => { if (!L.length) return; x.fillStyle = k === 9 ? rgb(AMBER, 0.075) : inks[k]; for (const d of L) x.fillRect(d[0], d[1], g, g); }); } },

  S({ name: "Punched plate", rule: "any level, never blended",
    opts: [["pitch", "Hole pitch (px at 1080)", 3, 12, 1, 5], ["size", "Hole size (px at 1080)", 1, 6, 1, 3]],
    what: "One pixel is a hole punched in a dark plate, and the track's information is the pattern of holes. Every dot of every letter and figure is one hole; nothing else on the plate is open. Behind it the three coloured lamps of the Pinhole plate move with the bass, mids and highs, so the readout glows warmer or cooler with the music and the light drifts across the letters. When the seconds change, a few holes close and a few open. From the chair it is a lit sign; at the screen it is a field of single holes.",
    try: ["Watch the elapsed time: its holes re-punch every second.", "Hole pitch 3 makes small, dense type; 10 to 12 makes a big perforated sign.", "With true black off, the unlit dots of the figures show as faint closed holes."],
    spec: [["Hole", "Square, size × size device pixels, centred in its pitch cell"], ["Type", "Doto 800 letters and Rewind's 5 × 7 figures, one dot per hole, spacing 1 to 6"], ["Light", "Round 1's three lamps: amber bass, teal mids, white highs"], ["From", "Pinhole plate + the Departure board's readout"]] },
  { show: LAMPS + `uniform float P, sz;
    void main() { ivec2 p = PX; int Pi = int(P); ivec2 c = p / Pi, q = p - c * Pi; int s = int(sz), m0 = (Pi - s) / 2; vec3 col = gnd;
      if (q.x >= m0 && q.x < m0 + s && q.y >= m0 && q.y < m0 + s && c.x < int(imgres.x) && c.y < int(imgres.y)) { float v = texelFetch(img, c, 0).r;
        if (v > 0.6) col = min(vec3(1.0), tone(lamps((vec2(p) + 0.5) / res.y)) + INK * 0.2); else if (v > 0.1 && black < 0.5) col = INK * 0.06; }
      o = vec4(col, 1.0); }` },
  (s, o, self, dt) => { const k = scale(self.c), P = Math.max(2, Math.round(o.pitch * k)), sz = Math.max(1, Math.min(P - 1, Math.round(o.size * k))), cols = Math.floor(self.c.width / P), rows = Math.floor(self.c.height / P), I = trackInfo(s, self, dt);
    maskUp(self, cols, rows, I, G => layout(G, I, [[{ k: "title", m: 3 }], [{ k: "sub", m: 2 }], [{ k: "time", m: 6 }, { k: "left", m: 3, al: "r" }], [{ k: "bar", m: 2 }], [{ k: "notes", m: 2 }], [{ k: "meter", m: 2 }], [{ k: "source", m: 1 }], [{ k: "session", m: 1 }]], { x: 4, y: 4, w: cols - 8, h: rows - 8 }));
    return Object.assign(lmh(s), { P, sz }); }),

  S({ name: "Label", rule: "any level, never blended",
    opts: [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
    what: "The record from Worn grooves, with everything about the track printed on its label. One pixel of the label is one dot of print: the paper is lit at an even level and the letters are the dots left unprinted, as with ink on a real label, so the type is made of pixels that are fully off. Title, artist and album, the running time and the time remaining, the key, chord and tempo are set in the label's centre in Doto and Rewind's figures. Outside the label, the played grooves shine and the unplayed are matte, with the stylus at the boundary.",
    try: ["Read the label from the chair: the elapsed time is the biggest thing on it.", "Print pitch 1 gives the finest print a 4K screen allows; 3 to 4 is a bold label.", "Spin 0 holds the vinyl still; the label does not turn, so it stays readable."],
    spec: [["Label", "Radius 44 % of the disc; paper = amber at a fixed level, print = off"], ["Type", "Doto 800 letters and Rewind's 5 × 7 figures, centred, one dot per print cell"], ["Grooves", "Worn grooves: played facets polished, unplayed matte"], ["Note", "A real label would turn with the record; it is held still here so it can be read"]] },
  { show: REC + `uniform float ang, width, P;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d); vec3 col = gnd;
      float now = clamp(time / max(dur, 1.0), 0.0, 1.0), rn = R - now * R * 0.53;
      if (r < R && r > R * 0.47) { float h = facet(d, ang), phi = atan(d.y, d.x), u = (R - r) / (R * 0.53), m = 0.35 + 0.65 * loud(u); bool played = r >= rn, land = int(r) % 3 == 0;
        float w = width * (played ? 0.6 : 1.6), g1 = bow(phi, 0.9, w), g2 = bow(phi, -0.7, w * 0.6), k = played ? 1.0 : 0.5;
        if (!land && h < g1 * g1 * m * k) col = played ? INK : INK * 0.35; else if (!land && h < g2 * g2 * m * 0.8 * k) col = played ? AMBER : AMBER * 0.35; }
      else if (r <= R * 0.44 && r > R * 0.025) { ivec2 c = PX / int(P); float v = c.x < int(imgres.x) && c.y < int(imgres.y) ? texelFetch(img, c, 0).r : 0.0; if (v < 0.6) col = AMBER * (0.3 + 0.08 * slow); }
      if (length(d - vec2(rn, 0.0)) < 2.0) col = RED;
      o = vec4(col, 1.0); }` },
  (s, o, self, dt) => { const P = Math.max(1, Math.round(o.pitch * scale(self.c))), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), RL = Math.floor(H * 0.47) * 0.44, I = trackInfo(s, self, dt);
    const bw = Math.floor(RL * 1.5 / P), bh = Math.floor(RL * 1.3 / P), bx = Math.floor(W / 2 / P - bw / 2), by = Math.floor(H / 2 / P - bh / 2);
    const hole = Math.ceil(H * 0.47 * 0.06 / P), half = Math.floor(bh / 2) - hole;   // keep the spindle hole clear: print above and below it
    maskUp(self, cols, rows, I, G => { layout(G, I, [[{ k: "title", m: 2, al: "c" }], [{ k: "sub", m: 1, al: "c" }], [{ k: "time", m: 4, al: "c" }]], { x: bx, y: by, w: bw, h: half }, 2);
      layout(G, I, [[{ k: "left", m: 2, al: "c" }], [{ k: "key", m: 1, al: "c" }], [{ k: "chord", m: 1, al: "c" }], [{ k: "bpm", m: 1, al: "c" }]], { x: bx, y: by + half + 2 * hole, w: bw, h: half }, 2); });
    return { ang: spin(o, self, dt), P }; }),

  S({ name: "Minute spiral", rule: "any level, never blended",
    opts: [["glow", "Afterglow (s)", 2, 60, 1, 12], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2]],
    what: "Whole-song spiral where one turn is one minute, so the record is also a clock face. One pixel of the groove is one moment; the groove is wider where the song was louder, and the part just played glows blue-white, then amber. Seconds 0, 15, 30 and 45 are marked around the rim like a watch bezel, and each turn is numbered with its minute where it starts at the top, so you can read the elapsed time from the needle's place: count the rings, read the seconds off the bezel. In the centre, printed in the same dots: the running time, the time left, the title, the key and the chord.",
    try: ["Read the position: third ring, needle at the 30 mark, means 2:30.", "A long track has many rings close together; a two-minute song has two broad ones.", "Afterglow 60 s keeps the whole last minute warm."],
    spec: [["Groove", "One turn = 60 s; ring spacing = space ÷ the number of minutes in the song"], ["Width", "0.5 px + loudness × 18 % of the ring spacing; dots dithered by loudness"], ["Bezel", "Rewind figures at 0, 15, 30, 45 s; minute numbers at the start of each ring"], ["Centre", "Elapsed (large), remaining, title, key, chord"]] },
  { show: `uniform float glow, P;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d), R0 = floor(res.y * 0.42), R1 = floor(res.y * 0.21), turns = max(1.0, ceil(dur / 60.0)), pitch = (R0 - R1) / turns; vec3 col = gnd;
      if (r < R0 + pitch * 0.5 && r > R1 - pitch * 0.5) { float a = fract(atan(d.x, -d.y) / 6.2831853), s = (R0 - r) / pitch - a, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + a) * 60.0;
        if (t >= 0.0 && t <= dur) { float l = loud(t / max(dur, 1.0)); if (off < 0.5 + l * pitch * 0.18) {
          if (t <= time) { float age = time - t; if (off < 0.5 || l > bayer(PX)) col = age < 0.3 ? vec3(0.82, 0.88, 1.0) : AMBER * (0.3 + 0.7 * exp(-age / glow)); }
          else if (off < 0.5 && hash(PX) < 0.12) col = INK * 0.12; } } }
      ivec2 c = PX / int(P); float v = c.x < int(imgres.x) && c.y < int(imgres.y) ? texelFetch(img, c, 0).r : 0.0; if (v > 0.6) col = INK; else if (v > 0.1 && black < 0.5) col = INK * 0.075;
      o = vec4(col, 1.0); }` },
  (s, o, self, dt) => { const P = Math.max(1, Math.round(o.pitch * scale(self.c))), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt);
    const cx = W / 2, cy = H / 2, R0 = Math.floor(H * 0.42), R1 = Math.floor(H * 0.21), turns = Math.max(1, Math.ceil(s.duration / 60)), pitch = (R0 - R1) / turns, bw = Math.floor(R1 * 1.4 / P), bh = Math.floor(R1 * 1.3 / P);
    maskUp(self, cols, rows, I, G => { const fig = (t, X, Y, m) => { const p = figPat(t); G.put(p, Math.round(X / P - p.w * m / 2), Math.round(Y / P - 3.5 * m), m); }, gap = R0 + pitch * 0.5 + 10 * P;
      fig("0", cx, cy - gap, 2); fig("15", cx + gap + 6 * P, cy, 2); fig("30", cx, cy + gap, 2); fig("45", cx - gap - 6 * P, cy, 2);
      for (let n = 1; n < turns; n++) fig(String(n), cx - 9 * P, cy - (R0 - n * pitch), 1);
      layout(G, I, [[{ k: "time", m: 3, al: "c" }], [{ k: "left", m: 1, al: "c" }], [{ k: "title", m: 1, al: "c" }], [{ k: "key", m: 1, al: "c" }], [{ k: "chord", m: 1, al: "c" }]], { x: Math.floor(cx / P - bw / 2), y: Math.floor(cy / P - bh / 2), w: bw, h: bh }, 2); });
    return { P }; }),
];
