// Board 1, instruments: single pixels carrying exact measurements.
const DEMOS = [
  { name: "Bit ledger", rule: "on or off, two inks",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.resize(); },
    resize() { this.x.fillStyle = GROUND; this.x.fillRect(0, 0, this.c.width, this.c.height); this.n = null; this.q = []; this.rows = 0; },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height, b = o.bit, per = Math.max(1, Math.floor(W / (17 * b))), rate = s.rate(), now = Math.floor(s.time * rate), x0 = Math.floor((W - per * 17 * b + b) / 2);
      if (this.n === null || now < this.n || now - this.n > rate) this.n = now;
      while (this.n + o.every <= now && this.q.length < per * 60) { this.q.push(s.at(this.n)); this.n += o.every; }
      while (this.q.length >= per) {
        const row = this.q.splice(0, per).map(v => Math.max(-32768, Math.min(32767, Math.round(v * 32767))) & 0xffff);
        x.drawImage(this.c, 0, -b); x.fillStyle = GROUND; x.fillRect(0, H - b, W, b);
        for (const [ink, lo, hi] of [[rgb(AMBER), 15, 15], [rgb(INK), 0, 14]]) { x.fillStyle = ink;
          row.forEach((u, j) => { for (let k = hi; k >= lo; k--) if (u >> k & 1) x.fillRect(x0 + j * 17 * b + (15 - k) * b, H - b, b, b); }); }
        this.rows++; this.per = per;
      }
    },
    status() { return (this.per || 0) + " samples a row, 16 pixels each"; },
    opts: [["bit", "Bit size (px)", 1, 4, 1, 1], ["every", "Show 1 sample in", 1, 64, 1, 16]],
    what: "The sound as it is stored. Every sample is written as its 16 real bits, one pixel per bit, most significant bit first, in reading order. The amber column is the sign bit. Loud passages light the high bits; quiet ones leave them dark and only the low bits flicker. This is the same idea as the bit-statistics view on studio converters, drawn as a page.",
    try: ["Watch the high (left) bits of each group: they stay dark in the quiet intro and fill in at the chorus.", "Set \"Show 1 sample in\" to 1: that is every sample, at about 200 rows a second on a 4K screen.", "Load a real song and compare a quiet master with a loud one."],
    spec: [["Encoding", "16-bit two's complement, as in a CD or FLAC file"], ["Row", "As many 16-bit groups as fit, one blank pixel between"], ["With a loaded song", "The file's own decoded samples"]] },

  { name: "Contact sheet", rule: "on or off, one ink",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.st = []; this.resize(); },
    resize() { this.x.fillStyle = GROUND; this.x.fillRect(0, 0, this.c.width, this.c.height); this.drawn = 0; },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height, per = o.per, total = Math.ceil(s.duration * per);
      let cell = Math.max(6, Math.floor(Math.sqrt(W * H / total))); while (cell > 6 && Math.floor(W / cell) * Math.floor(H / cell) < total) cell--;
      if (s.time < (this.lastT || 0) - 1 || this.key !== s.name + per) { this.st = []; this.resize(); }
      if (cell !== this.cell) { this.cell = cell; this.resize(); }
      this.key = s.name + per; this.lastT = s.time;
      const idx = Math.floor(s.time * per);
      if (!this.st[idx] && s.playing) { const p = new Int8Array(512);
        for (let k = 0; k < 256; k++) { const i = k * 4, m = (s.L[i] + s.R[i]) * 0.7071, d = (s.L[i] - s.R[i]) * 0.7071; p[2 * k] = Math.max(-127, Math.min(127, d * o.gain * 127)); p[2 * k + 1] = Math.max(-127, Math.min(127, -m * o.gain * 127)); }
        this.st[idx] = p; }
      const cols = Math.floor(W / cell), ox = Math.floor((W - cols * cell) / 2), r = (cell >> 1) - 1;
      x.fillStyle = rgb(INK);
      for (let i = this.drawn; i <= idx; i++) { const p = this.st[i]; if (!p) continue; const cx = ox + (i % cols) * cell + (cell >> 1), cy = Math.floor(i / cols) * cell + (cell >> 1);
        for (let k = 0; k < 256; k++) x.fillRect(cx + Math.round(p[2 * k] / 127 * r), cy + Math.round(p[2 * k + 1] / 127 * r), 1, 1); }
      this.drawn = idx + 1;
    },
    status(s, o) { return "one frame every " + (1000 / o.per).toFixed(0) + " ms, " + this.cell + " px each"; },
    opts: [["per", "Frames a second", 1, 8, 1, 4], ["gain", "Gain", 0.5, 5, 0.1, 2.6]],
    what: "A photographer's contact sheet of the song's stereo image. Several times a second, one small goniometer frame is stamped in reading order, and the frame size is chosen so the whole song exactly fills the screen. Narrow vertical frames are mono moments; round, wide frames are wide stereo. By the end, the sheet is a portrait of how the mix moved.",
    try: ["Let a verse and a chorus pass, then compare their frames.", "Load a song: a mono intro that opens into stereo is obvious at a glance.", "8 frames a second gives smaller frames and a finer record."],
    spec: [["Each frame", "256 sample pairs, mid up, side across"], ["Sheet", "Fills over the whole song; restarts with the song"], ["Kept", "Every frame is stored, so the sheet survives the true-black switch"]] },

  { name: "Helicorder", rule: "on or off, two inks",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.v = []; this.resize(); },
    resize() { this.x.fillStyle = GROUND; this.x.fillRect(0, 0, this.c.width, this.c.height); this.drawn = 0; },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height, secs = o.secs, lines = Math.ceil(s.duration / secs), gap = Math.floor(H / (lines + 1)), pps = W / secs;
      if (s.time < (this.lastT || 0) - 1 || this.key !== s.name + secs) { this.v = []; this.resize(); }
      this.key = s.name + secs; this.lastT = s.time;
      const col = Math.floor(s.time * pps);
      if (s.playing) { const d = s.level - s.slowLevel; for (let i = this.v.length; i <= col; i++) this.v[i] = d; }
      for (let i = Math.max(1, this.drawn); i < this.v.length; i++) {
        const px = i % W, base = (Math.floor(i / W) + 1) * gap, y0 = base - Math.round(this.v[i - 1] * gap * o.gain), y1 = base - Math.round(this.v[i] * gap * o.gain);
        x.fillStyle = rgb(INK); x.fillRect(px, Math.min(y0, y1), 1, Math.abs(y1 - y0) + 1);
        if (Math.floor(i / pps) !== Math.floor((i - 1) / pps)) { x.fillStyle = rgb(AMBER); x.fillRect(px, base + Math.round(gap * 0.4), 1, Math.floor(i / pps) % 10 === 0 ? 7 : 2); }
      }
      this.drawn = this.v.length;
    },
    opts: [["secs", "Seconds a line", 10, 60, 5, 30], ["gain", "Gain", 0.5, 6, 0.1, 2.5]],
    what: "A seismograph drum for the song. A single-pixel pen writes the level's sudden changes along a line, wraps to the next line like a helicorder, and leaves the whole song as a page of traces. Calm music draws nearly straight lines; onsets and hits are spikes. Amber ticks mark seconds, longer every ten.",
    try: ["Step back: the choruses are the lines with the densest spikes.", "60 seconds a line packs the song into four lines; 10 spreads it over the screen.", "Raise the gain until neighbouring lines overlap, as real helicorder sheets do."],
    spec: [["Pen", "Level minus its own 0.6 s average, so only changes deflect it"], ["Line", "The screen's width is one line; the song decides how many lines"], ["Ticks", "Every second; a long tick every 10 s"]] },

  S({ name: "Key wheel", rule: "on or off, two inks",
    opts: [["pitch", "Dot pitch (px)", 2, 8, 1, 3]],
    status(s) { return "strongest note so far: " + NOTES[s.key]; },
    what: "The twelve notes as twelve sectors of dots, C at the top, going clockwise. Each sector fills outward with how much of that note is sounding. The note that has been strongest over the song so far is amber, which is a simple estimate of the key. The wheel changes slowly, at the speed of the chords.",
    try: ["In the generated track the chords go A, G, F, E every 8 seconds: watch the lit sectors rotate through them.", "Load a song in a clear key and see whether the amber sector settles on its tonic.", "Dot pitch 2 makes solid petals; 6 to 8 makes a dotted dial."],
    spec: [["Source", "64 bands folded into 12 notes, 80 Hz to 4 kHz, 0.6 s smoothing"], ["Limit", "The bands are wider than a semitone, so neighbours bleed; the engine's constant-Q spectrum would be exact"], ["Ring", "A tick at each note boundary; C has a full arc"]] },
  { show: `uniform float chroma[12]; uniform float pitch, keyi;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = res.y * 0.5, r = length(d) / R, a = atan(d.x, -d.y);
      float s = fract(a / 6.2831853 + 1.0) * 12.0; int k = int(s) % 12; float f = fract(s); int P = int(pitch);
      bool grid = PX.x % P == 0 && PX.y % P == 0; vec3 col = gnd; float r0 = 0.3, r1 = 0.95;
      if (grid && f > 0.07 && f < 0.93 && r > r0 && r < r0 + (r1 - r0) * chroma[k]) col = k == int(keyi) ? AMBER : INK;
      if (abs(length(d) - R * (r0 - 0.03)) < 0.5 && (f < 0.07 || f > 0.93 || k == 0)) col = INK;
      o = vec4(col, 1.0); }` }, s => ({ chroma: s.chroma, keyi: s.key })),

  S({ name: "Dust spectrum", rule: "on or off, two inks",
    opts: [["dens", "Density", 0.2, 3, 0.1, 1.2]],
    what: "The spectrum as a population. Low notes are on the left, high on the right. Every pixel has its own fixed threshold; it lights when the energy in its column passes that threshold, so a louder band is a denser, taller cloud of single pixels around the centre line. Because thresholds never change, pixels join and leave in a fixed order and nothing shimmers.",
    try: ["Up close, pick one pixel and watch when it joins: it always joins at the same loudness.", "From the chair it reads as a soft, grainy spectrum with an amber horizon.", "Density 3 is nearly solid; 0.3 is a few sparks."],
    spec: [["Columns", "64 log bands, 40 Hz to 16 kHz, interpolated"], ["Threshold", "A fixed hash of the pixel's position"], ["Height", "Follows the fast band; density follows the 0.6 s band"]] },
  { show: `uniform float dens;
    void main() { vec2 uv = (vec2(PX) + 0.5) / res; float y = abs(uv.y - 0.5) * 2.0, e = sband(uv.x), n = band(uv.x);
      float d = pow(e, 1.5) * exp(-y * 3.5 / (0.15 + n)) * dens;
      o = vec4(hash(PX) < d ? (y < 0.012 ? AMBER : INK) : gnd, 1.0); }` }),

  S({ name: "Test card", rule: "on or off, one ink at a set level",
    opts: [["lumi", "Lit pixel level", 0.05, 1, 0.05, 1]],
    what: "An instrument for the TV itself, to learn what it does with single pixels before judging anything else. The outermost row and column of pixels are lit: if any edge is missing, the TV is overscanning and nothing is pixel-exact. Row 1 is sixteen densities, 1/16 to 16/16 of pixels lit. Row 2 is checkerboards of 1, 2, 3, 4, 8 and 16 pixels. Row 3 is line pairs, vertical then horizontal, 1 to 4 pixels. Row 4 is lone pixels spaced 2 to 64 apart.",
    try: ["Full screen on the TV: check all four edge lines are there.", "With true black on, look at row 4 from the chair: how far apart must lone pixels be before the backlight zones stop glowing between them?", "Lower the lit pixel level and see when the 1-pixel checkerboard stops looking grey and starts looking dark.", "Does the 1-pixel checkerboard look even, or does it shimmer or tint? That shows any sharpening or chroma subsampling in the HDMI link."],
    spec: [["Edge frame", "Pixels 0 and last in both directions"], ["Why", "Mini-LED zones are far larger than pixels; this shows the real floor for every other study"], ["Music", "None: this one does not move"]] },
  { show: `uniform float lumi;
    void main() { ivec2 p = PX, R = ivec2(res); bool on = false; int m = R.y / 16;
      if (p.x == 0 || p.y == 0 || p.x == R.x - 1 || p.y == R.y - 1) on = true;
      else { ivec2 q = p - m, a = R - 2 * m;
        if (q.x >= 0 && q.y >= 0 && q.x < a.x && q.y < a.y) { int rh = a.y / 4, row = min(3, q.y / rh), yy = q.y - row * rh;
          if (yy < rh - m / 2) {
            if (row == 0) { int cw = a.x / 16, k = min(15, q.x / cw); if (q.x - k * cw < cw - 4) on = bayer(p) < (float(k) + 1.0) / 16.0; }
            else if (row == 1) { int cw = a.x / 6, k = min(5, q.x / cw), s = k < 4 ? k + 1 : (k == 4 ? 8 : 16); if (q.x - k * cw < cw - 4) on = ((p.x / s + p.y / s) & 1) == 0; }
            else if (row == 2) { int cw = a.x / 8, k = min(7, q.x / cw), s = (k % 4) + 1; if (q.x - k * cw < cw - 4) on = k < 4 ? (p.x / s) % 2 == 0 : (p.y / s) % 2 == 0; }
            else { int cw = a.x / 6, k = min(5, q.x / cw), s = 2 << k; if (q.x - k * cw < cw - 4) on = p.x % s == 0 && p.y % s == 0; } } } }
      o = vec4(on ? INK * lumi : gnd, 1.0); }` }),
];
