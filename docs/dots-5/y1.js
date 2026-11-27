// Round 5, board 1: the Whole-song spiral, deeper. One pixel is one moment, laid in a groove.
const DEMOS = [
  { name: "The evening", rule: "on or off, two levels of one ink, plus red",
    opts: [["per", "Seconds per dot", 0.005, 0.1, 0.005, 0.02], ["pitch", "Groove pitch (px)", 2, 8, 1, 3]],
    status() { return this.sp ? this.tracks.length + " tracks · " + (this.log.length / this.sp.n * 100).toFixed(1) + " % of the spiral · a full spiral holds " + (this.sp.n * this.per / 3600).toFixed(1) + " h" : ""; },
    what: "One pixel is one fiftieth of a second of tonight. The spiral is not one song but the whole listening session: it starts at the outer edge when you open it and winds inward for hours, one dot per moment, lit by how loud that moment was. Each track is its own stretch of groove, and between tracks a short blank run-out is left, as on an LP. The track playing now is bright; earlier ones step down to a dimmer level. By the end of the evening the record holds everything you heard, in order.",
    try: ["Leave it open through several tracks and look at the bands: loud songs, quiet songs, the gaps between them.", "Seconds per dot 0.005 fills the spiral in about an hour and a half at 4K and shows detail; 0.1 holds days.", "It lives in memory: reloading the page starts a new evening."],
    spec: [["Dot", "One moment; lit if that moment's loudness is above the pixel's fixed threshold (8 × 8 ordered)"], ["Tracks", "A new track (or Replay) leaves a 1.5 s blank groove"], ["Capacity", "Shown in the readout; at 4K and 0.02 s a dot, about five hours"], ["Built on", "Whole-song spiral: the same groove, now for the whole evening"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.log = []; this.trk = []; this.tracks = []; this.acc = 0; this.sp = null; },
    resize() { this.sp = null; },
    build(o) { const W = this.c.width, H = this.c.height; this.base.width = W; this.base.height = H; this.sp = spiralPts(W, H, o.pitch); this.pitch = o.pitch; this.black = BLACK;
      const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.drawn = 0; },
    dot(i, dim) { const sp = this.sp, v = this.log[i]; if (i >= sp.n || v < 0) return; const x = sp.X[i], y = sp.Y[i], b = this.base.getContext("2d");
      b.fillStyle = GROUND; b.fillRect(x, y, 1, 1); if (v > bayer(x, y)) { b.fillStyle = dim ? rgb(INK, 0.38) : rgb(INK); b.fillRect(x, y, 1, 1); } },
    frame(dt, s, o) {
      this.per = o.per; if (!this.sp || this.pitch !== o.pitch || this.black !== BLACK) this.build(o);
      const key = s.name + "|" + Math.round(s.duration);
      if (key !== this.key || s.time < this.lastT - 1) {
        if (this.key !== undefined) { this.tracks[this.tracks.length - 1].end = this.log.length; for (let k = 0; k < Math.round(1.5 / o.per); k++) { this.log.push(-1); this.trk.push(-1); } this.redim = true; }
        this.tracks.push({ start: this.log.length }); this.key = key; }
      this.lastT = s.time;
      this.acc += dt; while (this.acc >= o.per) { this.acc -= o.per; this.log.push(s.level); this.trk.push(this.tracks.length - 1); }
      const cur = this.tracks.length - 1;
      while (this.drawn < this.log.length) { this.dot(this.drawn, this.trk[this.drawn] !== cur); this.drawn++; }
      if (this.redim) { this.redim = false; const t = this.tracks[cur - 1]; for (let i = t.start; i < t.end; i++) this.dot(i, true); }
      this.x.drawImage(this.base, 0, 0); const i = Math.min(this.log.length, this.sp.n) - 1;
      if (i >= 0) { this.x.fillStyle = rgb(RED); this.x.fillRect(this.sp.X[i] - 1, this.sp.Y[i] - 1, 3, 3); } } },

  { name: "Two-channel groove", rule: "on or off, two inks, plus red",
    opts: [["pitch", "Groove pitch (px)", 2, 8, 2, 4], ["gain", "Gain", 0.5, 5, 0.1, 2.2]],
    what: "One pixel is one moment of one channel. A real stereo record has one groove carrying both channels; here they are split into two interleaved spirals, like a two-start thread: the white groove is the left channel, the teal one the right, half a groove apart. Each dot is lit by that channel's loudness at that moment. Where the mix is centred, the two grooves are equally dense and read as one fabric; where something is panned, one groove thickens and the other thins, and the stereo image of the song shows up as a weave.",
    try: ["Up close, compare the two neighbouring grooves dot by dot.", "A hard-panned track makes stripes that alternate white and teal.", "Gain 5 saturates both grooves; lower it until loud passages just fill."],
    spec: [["Grooves", "Two spirals, the second offset half a pitch inward"], ["Dot", "Lit when the channel's RMS × gain is above the pixel's fixed threshold"], ["Past", "Only what has played since you opened it; channel loudness is not known in advance"], ["Built on", "Whole-song spiral and the Phosphor scope's stereo"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.A = null; },
    resize() { this.A = null; },
    build(o, s) { const W = this.c.width, H = this.c.height; this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H);
      this.A = spiralPts(W, H, o.pitch); this.B = spiralPts(W, H, o.pitch, 1, o.pitch / 2); const f = s.time / s.duration; this.ia = firstAfter(this.A.U, f); this.ib = firstAfter(this.B.U, f);
      this.pitch = o.pitch; this.black = BLACK; this.dkey = s.name + s.duration; },
    frame(dt, s, o) {
      if (!this.A || this.pitch !== o.pitch || this.black !== BLACK || s.time < this.lastT - 1 || this.dkey !== s.name + s.duration) this.build(o, s); this.lastT = s.time;
      let l = 0, r = 0; for (let k = 0; k < 1024; k++) { l += s.L[k] * s.L[k]; r += s.R[k] * s.R[k]; } l = Math.sqrt(l / 1024) * o.gain; r = Math.sqrt(r / 1024) * o.gain;
      const f = s.time / s.duration, b = this.base.getContext("2d");
      const run = (P, key, v, ink) => { let i = this[key]; b.fillStyle = ink; while (i < P.n && P.U[i] <= f) { if (v > bayer(P.X[i], P.Y[i])) b.fillRect(P.X[i], P.Y[i], 1, 1); i++; } this[key] = i; };
      run(this.A, "ia", l, rgb(INK)); run(this.B, "ib", r, rgb(TEAL));
      this.x.drawImage(this.base, 0, 0); const i = Math.max(0, this.ia - 1); this.x.fillStyle = rgb(RED); this.x.fillRect(this.A.X[i] - 1, this.A.Y[i] - 1, 3, 3); } },

  { name: "Spectral groove", rule: "on or off, one ink, plus amber and red",
    opts: [["width", "Groove width (bands)", 4, 16, 1, 8], ["gain", "Gain", 0.5, 3, 0.1, 1.3]],
    what: "One pixel is one band of frequencies at one moment. The groove is widened to several pixels, and each pixel across it is a part of the spectrum: bass on the outer wall, treble on the inner wall. So the groove carries a cross-section of the sound at every moment, and the whole disc becomes the song's spectrum wound into a spiral: a kick drum is a dot on the outer wall, cymbals sparkle along the inner one, a held chord is a long band across the groove.",
    try: ["Find the bass line: it is the outer edge of every groove.", "Width 4 is a fine thread with four bands; 16 is a broad ribbon you can read from the chair.", "Compare with Spectrogram tape from round 1: same data, but here it has the shape of the record."],
    spec: [["Across", "Pixel k of the groove = band group k of 4 to 16, outer = 40 Hz, inner = 16 kHz"], ["Along", "One pixel of arc per moment, the song from the outer edge inward"], ["Edge", "The pixel beside the groove is amber where the song is now"], ["Built on", "Whole-song spiral (groove) and Spectrogram tape (data)"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.sp = null; },
    resize() { this.sp = null; },
    build(o, s) { const W = this.c.width, H = this.c.height; this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H);
      this.sp = spiralPts(W, H, o.width + 2); this.i = firstAfter(this.sp.U, s.time / s.duration); this.w = o.width; this.black = BLACK; this.dkey = s.name + s.duration; },
    frame(dt, s, o) {
      if (!this.sp || this.w !== o.width || this.black !== BLACK || s.time < this.lastT - 1 || this.dkey !== s.name + s.duration) this.build(o, s); this.lastT = s.time;
      const P = this.sp, f = s.time / s.duration, b = this.base.getContext("2d"), n = o.width; let i = this.i; b.fillStyle = rgb(INK);
      while (i < P.n && P.U[i] <= f) { const a = P.A[i], r = P.R[i], sa = Math.sin(a), ca = Math.cos(a);
        for (let k = 0; k < n; k++) { const x = P.cx + Math.round(sa * (r - k)), y = P.cy - Math.round(ca * (r - k)); if (band(s.bands, k / (n - 1)) * o.gain > bayer(x, y)) b.fillRect(x, y, 1, 1); } i++; }
      this.i = i; this.x.drawImage(this.base, 0, 0);
      if (i > 0) { const a = P.A[i - 1], r = P.R[i - 1] + 1.5; this.x.fillStyle = rgb(RED); this.x.fillRect(P.cx + Math.round(Math.sin(a) * r) - 1, P.cy - Math.round(Math.cos(a) * r) - 1, 3, 3); } } },

  { name: "Strobe groove", rule: "on or off, one ink, plus red",
    opts: [["T", "Seconds a turn (when not locked)", 0.25, 4, 0.001, 2], ["snap", "Lock to the beat", 0, 1, 1, 1], ["pitch", "Groove pitch (px)", 2, 8, 1, 3], ["gain", "Gain", 0.5, 4, 0.1, 1.6]],
    status() { return "one turn = " + (this.T || 0).toFixed(3) + " s" + (this.bpm ? " · beat found at " + this.bpm.toFixed(1) + " BPM" : ""); },
    what: "One pixel is one moment of the bass, and the spiral is a turntable strobe. A real turntable's strobe dots stand still when the speed is exactly right; here the groove turns once per bar, so when the turn time matches the music, every kick drum lands on the same spoke and the beat stands still as straight lines out from the centre. If the tempo drifts, the spokes bend into spirals; a fill or a break shows as a gap across the spokes. With lock on, the board finds the beat itself and sets one turn to four beats; turn lock off and tune it by hand to watch the spokes straighten.",
    try: ["Lock off, then drag the turn time slowly: at the right value the smear snaps into spokes.", "A live drummer bends the spokes; a drum machine keeps them ruler-straight.", "When the beat is locked, a half-time or double-time section changes the number of spokes."],
    spec: [["Dot", "One moment; lit when the 50 to 150 Hz level × gain is above the pixel's fixed threshold"], ["Turn", "Locked: four beats, from the autocorrelation of the last 8 s of bass onsets (50 to 200 BPM)"], ["Redraw", "When the turn time changes the whole song so far is redrawn from its 100 Hz bass record"], ["Built on", "Whole-song spiral, and the strobe ring on a turntable platter"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.h = new Float32Array(100 * 1200); this.hn = 0; this.hacc = 0; this.T = 2; this.dirty = true; this.tD = 0; },
    resize() { this.dirty = true; },
    span(t0, t1, o) {
      const b = this.base.getContext("2d"), W = this.c.width, H = this.c.height, cx = W >> 1, cy = H >> 1, R0 = Math.round(H * 0.46), R1 = Math.round(H * 0.12), N = Math.floor((R0 - R1) / o.pitch), T = this.T;
      let t = t0; while (t < t1) { const q = t / T, r = R0 - o.pitch * (q % N), a = 2 * Math.PI * (q % 1), x = cx + Math.round(Math.sin(a) * r), y = cy - Math.round(Math.cos(a) * r);
        const k = t * 100, i = Math.min(this.hn - 1, Math.floor(k)), v = i < 0 ? 0 : i + 1 < this.hn ? this.h[i] + (this.h[i + 1] - this.h[i]) * (k - i) : this.h[i];
        b.fillStyle = v * o.gain > bayer(x, y) ? rgb(INK) : GROUND; b.fillRect(x, y, 1, 1); t += T / (2 * Math.PI * r) * 0.8; } },
    beat() { const n = Math.min(this.hn, 800); if (n < 400) return 0; const d = new Float32Array(n); for (let i = 1; i < n; i++) d[i] = Math.max(0, this.h[this.hn - n + i] - this.h[this.hn - n + i - 1]);
      let best = 0, bl = 0; for (let L = 30; L <= 120; L++) { let c = 0; for (let i = L; i < n; i++) c += d[i] * d[i - L]; c /= (n - L); if (c > best) { best = c; bl = L; } } return bl / 100; },
    frame(dt, s, o) {
      const W = this.c.width, H = this.c.height;
      if (this.dkey !== s.name + s.duration || s.time < this.lastT - 1) { this.dkey = s.name + s.duration; this.hn = 0; this.dirty = true; } this.lastT = s.time;
      while (this.hn < Math.min(this.h.length, Math.floor(s.time * 100))) this.h[this.hn++] = bass(s);
      if (o.snap) { this.bt = (this.bt || 0) + dt; if (this.bt > 2) { this.bt = 0; const p = this.beat(); if (p) { let T = p * 4; while (T > 4) T /= 2; this.bpm = 60 / p; if (Math.abs(T - this.T) / this.T > 0.004) { this.T = T; this.dirty = true; } } } }
      else { this.bpm = 0; if (this.T !== o.T) { this.T = o.T; this.dirty = true; } }
      if (this.black !== BLACK || this.pitch !== o.pitch || this.gain !== o.gain) { this.black = BLACK; this.pitch = o.pitch; this.gain = o.gain; this.dirty = true; }
      if (this.dirty) { this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H); this.tD = 0; this.dirty = false; }
      const now = this.hn / 100; this.span(this.tD, now, o); this.tD = now;
      this.x.drawImage(this.base, 0, 0);
      const R0 = Math.round(H * 0.46), R1 = Math.round(H * 0.12), N = Math.floor((R0 - R1) / o.pitch), q = now / this.T, r = R0 - o.pitch * (q % N) + 2, a = 2 * Math.PI * (q % 1);
      this.x.fillStyle = rgb(RED); this.x.fillRect((W >> 1) + Math.round(Math.sin(a) * r) - 1, (H >> 1) - Math.round(Math.cos(a) * r) - 1, 3, 3); } },
];
