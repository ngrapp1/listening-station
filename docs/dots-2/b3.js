// Board 3, type and time: letters, figures and clocks built from whole pixels.
const peakHz = s => { let b = 0; for (let i = 1; i < 64; i++) if (s.slow[i] > s.slow[b]) b = i; const f = bandHz(b); return f >= 1000 ? (f / 1000).toFixed(1) + "K" : String(Math.round(f)); };
const DEMOS = [
  S({ name: "One millisecond, one pixel", rule: "on or off, one ink",
    opts: [["order", "Fill: 0 reading order, 1 scattered", 0, 1, 1, 0]],
    status(s) { const u = this.unit || 1, n = Math.floor(s.duration * 1000 / u); return "1 pixel = " + u + " ms · " + Math.min(n, Math.floor(s.time * 1000 / u)).toLocaleString() + " of " + n.toLocaleString() + " lit"; },
    what: "Time counted in pixels. The block holds exactly one pixel for every slice of the song, and one more pixel lights for each slice that has passed, in reading order. When the song ends the block is full. Four corner marks show how big the whole song is. Scattered order lights the same number of pixels at random places instead, so the block brightens evenly like a fade made of an exact count.",
    try: ["Read the status line: it says how long one pixel lasts and how many are lit.", "Up close in reading order you can see the edge advance pixel by pixel.", "A 3:30 song at 0.1 ms a pixel is 2.1 million pixels, a quarter of a 4K screen."],
    spec: [["Unit", "The smallest round step (0.05 to 20 ms) at which the song fits in 80 % of the screen"], ["Block", "16:9, centred, corner marks 4 px outside"], ["Scattered", "Each pixel has a fixed random rank; the count is approximate, not exact"]] },
  { show: `uniform float unit, order, wpx, hpx;
    void main() { ivec2 q = PX - ivec2((res - vec2(wpx, hpx)) * 0.5); int W = int(wpx), H = int(hpx); bool on = false;
      if (q.x >= 0 && q.y >= 0 && q.x < W && q.y < H) { float idx = float(q.y) * wpx + float(q.x), total = dur * 1000.0 / unit, lit = time * 1000.0 / unit;
        if (idx < total) on = order < 0.5 ? idx < lit : hash(q) < lit / total; }
      bool cx = q.x == -4 || q.x == W + 3, cy = q.y == -4 || q.y == H + 3;
      bool nx = (q.x >= -4 && q.x < 8) || (q.x >= W - 8 && q.x <= W + 3), ny = (q.y >= -4 && q.y < 8) || (q.y >= H - 8 && q.y <= H + 3);
      if ((cx && ny) || (cy && nx)) on = true;
      o = vec4(on ? INK : gnd, 1.0); }` },
    (s, o, self) => { const W = self.c.width, H = self.c.height, ms = s.duration * 1000; let unit = 20;
      for (const u of [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20]) { const n = ms / u, w = Math.round(Math.sqrt(n * 16 / 9)); if (w <= W * 0.8 && Math.ceil(n / w) <= H * 0.8) { unit = u; break; } }
      const n = ms / unit, w = Math.round(Math.sqrt(n * 16 / 9)); self.unit = unit; return { unit, wpx: w, hpx: Math.ceil(n / w) }; }),

  S({ name: "Microprint", rule: "on or off, two inks",
    opts: [["ms", "Micro type size (px)", 1, 3, 1, 1], ["outside", "Faint text outside", 0, 1, 1, 0]],
    what: "The time, written in the track's own name. From the chair you read large figures. At the screen, the figures turn out to be a page of tiny text, five pixels tall, repeating the track's name; the figures are simply where that text is printed. Banknotes hide microprinting the same way.",
    try: ["On the TV, read the time from the chair, then walk up and read the name inside it.", "Micro type size 1 is five pixels tall, about 1.4 mm on the 50″ screen.", "Turn on the faint text outside: every fourth line of the page continues in amber beyond the figures."],
    spec: [["Micro face", "3 × 5 pixels in a 4 × 6 cell"], ["Figures", "The Rewind 4 × 7 figures, as solid regions"], ["Text", "The file name, or “GENERATED TRACK”"]] },
  { show: FIG + `uniform int txt[48]; uniform float tlen, ms, outside;
    void main() { ivec2 p = PX; int C = figC(); bool inside = fig(p, figO(C), C); ivec2 mp = p / int(ms);
      int line = mp.y / 6, colm = mp.x / 4, gx = mp.x % 4, gy = mp.y % 6, ch = txt[(colm + line * 7) % int(tlen)];
      bool bit = gx < 3 && gy < 5 && ((ch >> (14 - (gy * 3 + gx))) & 1) == 1;
      bool on = bit && (inside || (outside > 0.5 && line % 4 == 0));
      o = vec4(on ? (inside ? INK : AMBER) : gnd, 1.0); }` },
    s => { const t = (clean(s.name) + "  ").slice(0, 48); return { figs: figCodes(mmss(s.time)), txt: f3Codes(t, 48), tlen: t.length }; }),

  { name: "Eye chart", rule: "on or off, two inks",
    init(c) { this.c = c; this.x = c.getContext("2d"); },
    frame(dt, s) {
      const x = this.x, W = this.c.width, H = this.c.height; x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      const sizes = []; for (let v = Math.max(6, Math.floor(H / 60)); v >= 1; v = v > 3 ? Math.floor(v * 0.68) : v - 1) sizes.push(v);
      const n = Math.floor(s.time * s.rate());
      const lines = [mmss(s.time), clean(s.name), "LEVEL " + Math.round(s.slowLevel * 100), "KEY " + NOTES[s.key] + "  PEAK " + peakHz(s) + " HZ", "STEREO " + (s.corr >= 0 ? "+" : "-") + Math.abs(s.corr).toFixed(2) + "  SAMPLE " + n,
        s.rate() + " HZ  " + mmss(s.duration) + " LONG  " + Math.round(s.time / s.duration * 100) + "% PLAYED", "EACH LINE IS NAMED BY THE DISTANCE IN METRES FROM WHICH IT CAN JUST BE READ ON A 50 INCH 4K SCREEN",
        "A PIXEL IS A PIXEL AND IT IS NOT TRYING TO BE ANYTHING MORE. THE COMBINATION OF PIXELS BECOMES A GREATER THING."];
      const gap = v => Math.max(6, v * 3), total = sizes.reduce((a, v) => a + 5 * v + gap(v), 0); let y = Math.max(8, Math.floor((H - total) / 2));
      sizes.forEach((v, i) => { const t = lines[Math.min(i, lines.length - 1)], max = Math.floor((W * 0.86) / (4 * v)), txt = t.slice(0, max), w = txt.length * 4 * v - v;
        text3(x, v + " M", Math.floor(W * 0.03), y + Math.max(0, 5 * v - 5), 1, rgb(AMBER));
        text3(x, txt, Math.floor((W - w) / 2), y, v, rgb(INK)); y += 5 * v + gap(v); });
    },
    opts: [],
    what: "Now-playing as an optician's chart. Each line is set in a face five units tall with one-unit strokes, which is how real eye-chart letters are built, and each line is smaller than the one above. The amber label is the distance in metres from which that line can just be read with normal sight on your 50″ 4K screen, because there one pixel is one arc-minute at almost exactly one metre per pixel of size.",
    try: ["On the TV in full screen, sit in the chair and find the lowest line you can read: its label is roughly how far away you are.", "Walk forward and count the lines that come into focus.", "The last line is five pixels tall and reads from one metre."],
    spec: [["Rule used", "A letter 5 arc-minutes tall is the limit of 20/20 sight"], ["On a 50″ 4K panel", "A pixel is 0.288 mm, which is 1 arc-minute at 0.99 m"], ["Only true", "In full screen at 100 % zoom on that TV; at the desk the labels do not hold"]] },

  { name: "Paper tape", rule: "on or off, two inks",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.x.imageSmoothingEnabled = false; this.a = []; this.b = []; this.qa = ""; this.qb = ""; this.off = 0; this.acc = 0; },
    resize() { this.sp = null; },
    sprite(p, r, ink) { const c = Object.assign(document.createElement("canvas"), { width: p, height: p }), x = c.getContext("2d"); x.fillStyle = ink;
      for (let j = 0; j < p; j++) for (let i = 0; i < p; i++) { const dx = i + 0.5 - p / 2, dy = j + 0.5 - p / 2; if (dx * dx + dy * dy <= r * r) x.fillRect(i, j, 1, 1); } return c; },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height, p = o.pitch;
      if (!this.sp || this.sp.p !== p) this.sp = { p, d: this.sprite(p, p * 0.36, rgb(INK)), f: this.sprite(p, p * 0.23, rgb(AMBER)) };
      if (dt > 0) { this.acc += o.px * s.speed; const mv = Math.floor(this.acc); this.acc -= mv; this.off += mv; }
      while (this.off >= p) { this.off -= p;
        if (!this.qa) this.qa = clean(s.name) + "   "; if (!this.qb) this.qb = mmss(s.time) + "  ";
        this.a.unshift(this.qa.charCodeAt(0)); this.qa = this.qa.slice(1); this.b.unshift(this.qb.charCodeAt(0)); this.qb = this.qb.slice(1);
        const max = Math.ceil(W / p) + 2; this.a.length = Math.min(this.a.length, max); this.b.length = Math.min(this.b.length, max); }
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      const rowsY = [0, 1, 2, 4, 5, 6, 7, 8], th = 9 * p;
      [[this.a, Math.floor(H / 2 - th - p)], [this.b, Math.floor(H / 2 + p)]].forEach(([arr, y0]) => {
        x.fillStyle = rgb(INK); for (let i = 0; i < W; i += 4) { x.fillRect(i, y0 - Math.ceil(p / 2), 1, 1); x.fillRect(i, y0 + th + Math.floor(p / 2), 1, 1); }
        arr.forEach((code, k) => { const cx = W - k * p - this.off; if (cx < -p) return;
          let par = 0; for (let b = 0; b < 7; b++) par ^= code >> b & 1; const v = (code & 127) | par << 7;
          x.drawImage(this.sp.f, cx, y0 + 3 * p);
          for (let b = 0; b < 8; b++) if (v >> b & 1) x.drawImage(this.sp.d, cx, y0 + rowsY[b] * p); }); });
    },
    opts: [["pitch", "Hole pitch (px)", 4, 24, 1, 10], ["px", "Pixels moved per frame", 0, 4, 1, 1]],
    what: "Two punched paper tapes. The top one carries the track's name, the bottom one the time, each character punched as it enters on the right: eight data holes and a smaller amber feed hole, in real 7-bit ASCII with an even parity hole on the eighth channel. Anyone who reads tape can read it. The tapes move a whole number of pixels every frame, so the holes never blur or judder.",
    try: ["Find the row of small amber feed holes: three data channels are above it and five below, as on real one-inch tape.", "Set pixels per frame to 0 to stop and read a column: bottom-up from the top row is bit 1 to bit 8.", "At 120 Hz, 1 pixel a frame is 120 pixels a second; the speed is tied to the screen, not to a clock."],
    spec: [["Code", "ASCII, 7 bits plus even parity on channel 8"], ["Layout", "Channels 1–3, feed holes, channels 4–8; holes 0.72 and 0.46 of the pitch, as on real tape"], ["Motion", "A whole number of pixels per frame"]] },

  { name: "Odometer", rule: "on or off, two inks",
    init(c) { this.c = c; this.x = c.getContext("2d"); },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height, t = s.time, sc = Math.max(2, Math.floor(Math.min(W * 0.8 / 19, H * 0.42 / 8))), Dh = 8 * sc, cw = 5 * sc;
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      const w0 = t % 10, f0 = Math.max(0, w0 - 9), d1 = Math.floor(t / 10) % 6, w1 = d1 + f0, f1 = d1 === 5 ? f0 : 0, w2 = Math.floor(t / 60) % 10 + f1;
      const x0 = Math.floor((W - 19 * sc) / 2), yc = Math.floor(H / 2), winH = Math.round(Dh * o.win), top = yc - Math.floor(winH / 2);
      const wheel = (v, base, col, ink) => { const d = Math.floor(v), off = Math.round((v - d) * Dh);
        x.save(); x.beginPath(); x.rect(x0 + col * sc, top, 4 * sc, winH); x.clip();
        for (let k = -1; k <= 2; k++) { const dig = ((d + k) % base + base) % base, y = yc - Math.floor(7 * sc / 2) + k * Dh - off;
          for (let r = 0; r < 7; r++) for (let c = 0; c < 4; c++) if (glyph(String(dig), r, c)) { x.fillStyle = ink; x.fillRect(x0 + (col + c) * sc, y + r * sc, sc - 1, sc - 1); } }
        x.restore(); };
      wheel(w2, 10, 0, rgb(INK)); wheel(w1, 6, 10, rgb(INK)); wheel(w0, 10, 15, rgb(AMBER));
      x.fillStyle = rgb(INK); for (const r of [2, 5]) x.fillRect(x0 + 6 * sc, yc - Math.floor(7 * sc / 2) + r * sc, sc - 1, sc - 1);
      for (let i = x0 - sc; i < x0 + 20 * sc; i += 2) { x.fillRect(i, top - 3, 1, 1); x.fillRect(i, top + winH + 2, 1, 1); }
    },
    opts: [["win", "Window height (digits)", 1, 3, 0.1, 1.6]],
    what: "A mechanical counter. The amber seconds wheel turns continuously, one digit a second, and each wheel to its left only turns during the last step of the wheel before it, exactly as the wheels of a tape counter or a car odometer carry. The drums move in whole pixels and are cut off by a window, so you see the next digit arriving.",
    try: ["Watch 0:59 become 1:00: three wheels turn together.", "Window height 1 shows one digit at a time; 3 shows the drum above and below.", "0.2× to see the whole-pixel steps of the drum."],
    spec: [["Wheels", "Minutes, tens of seconds (0–5), seconds"], ["Carry", "A wheel turns only while the wheel to its right goes from 9 to 0"], ["Step", "Drum offset rounded to whole pixels"]] },

  { name: "Log printer", rule: "on or off, two inks",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.lines = []; this.resize(); },
    resize() { this.redraw = true; },
    put(txt, from, to, row, sz) { const x = this.x, y = 6 + row * 7 * sz; for (let i = from; i < to; i++) text3(x, txt[i], 8 + i * 4 * sz, y, sz, rgb(i < 5 ? AMBER : INK)); },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height, sz = o.size, lh = 7 * sz, rows = Math.max(2, Math.floor((H - 12) / lh)), cols = Math.floor((W - 16) / (4 * sz)), sec = Math.floor(s.time);
      if (s.time < (this.lastT || 0) - 1 || this.sz !== sz) { if (this.sz === sz) this.lines = []; this.redraw = true; this.cur = null; }
      this.lastT = s.time; this.sz = sz;
      if (this.redraw) { this.redraw = false; x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const show = this.lines.slice(-(rows - 1)); show.forEach((l, i) => this.put(l, 0, Math.min(l.length, cols), i, sz)); this.row = show.length; this.typed = 0; }
      if (this.cur && sec !== this.sec) { this.put(this.cur, this.typed, Math.min(this.cur.length, cols), this.row, sz); this.lines.push(this.cur); this.cur = null;
        if (this.row >= rows - 1) { x.drawImage(this.c, 0, -lh); x.fillStyle = GROUND; x.fillRect(0, 6 + (rows - 1) * lh, W, H); } else this.row++; }
      if (!this.cur && s.playing) { this.sec = sec; this.typed = 0; const lv = Math.round(s.slowLevel * 100);
        this.cur = mmss(sec).padStart(5, " ") + "  LVL " + String(lv).padStart(3, " ") + "  PEAK " + peakHz(s).padStart(5, " ") + " HZ  KEY " + NOTES[s.key].padEnd(2, " ") + "  ST " + (s.corr >= 0 ? "+" : "-") + Math.abs(s.corr).toFixed(2) + "  " + "-".repeat(Math.round(lv / 4)); }
      if (this.cur) { const n = Math.min(this.cur.length, cols, Math.floor((s.time - this.sec) * this.cur.length * 1.3)); if (n > this.typed) { this.put(this.cur, this.typed, n, this.row, sz); this.typed = n; } }
    },
    opts: [["size", "Type size (px)", 1, 4, 1, 2]],
    what: "The station's log, printed like a flight recorder strip. Once a second a new line is typed, character by character: the time in amber, then the level, the strongest frequency, the strongest note so far, the stereo correlation, and a bar. When the page is full it feeds up by one line. After a song, the page is its record.",
    try: ["Read down the LVL column to see the song's shape as numbers.", "Type size 1 is five pixels tall: a 4K screen then holds about 300 lines, five minutes of log.", "Load a song and watch ST: near +1.00 is mono, near 0 is very wide."],
    spec: [["Line", "Time, level 0–100, peak band, key estimate, correlation −1 to +1, bar"], ["Face", "3 × 5 pixels, each font pixel a whole block of device pixels"], ["Typing", "A line is typed over the first three-quarters of its second"]] },
];
