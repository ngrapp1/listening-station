// Board: Canon (round 5, Improvisers board)
{ const voiceDraw = (x, steps, now, d, mem, k, X0, Y0, W, H, ink) => { const ca = Math.round(Math.cos(k * Math.PI / 2)), sa = Math.round(Math.sin(k * Math.PI / 2)); let px = 0, py = 0; x.fillStyle = ink;
    for (const [t, dx, dy] of steps) { if (t > now - d) break; px += dx * ca - dy * sa; py += dx * sa + dy * ca; if (t >= now - d - mem) x.fillRect(X0 + Math.round((((W / 2 + px) % W) + W) % W), Y0 + Math.round((((H / 2 + py) % H) + H) % H), 1, 1); } };
  const BASE = { init(c) { this.c = c; this.x = c.getContext("2d"); this.steps = []; this.t = 0; this.h = 0; }, resize() { this.steps = []; } };
  swap(DEMOS[2],
    Object.assign(Object.create(BASE), { name: "Bar canon", rule: "on or off, the cover's colours",
      opts: [["memory", "Memory (bars)", 2, 16, 1, 6], ["speed", "Pen speed", 0.2, 3, 0.05, 1]],
      status() { return "one voice per bar: " + (this.bar || 0).toFixed(2) + " s" + (this.bpm ? " at " + Math.round(this.bpm) + " BPM" : " (no beat found yet)"); },
      what: "One pixel is one step of one voice, and the voices now keep musical time. The first voice walks in the direction of the note that is sounding, C straight up and the other notes round the clock, at a speed set by the loudness, so it draws the melody as a path. Each following voice enters exactly one bar later, measured from the beat the board finds, and repeats the path turned by a quarter, a half and three quarters. When the song repeats a phrase the voices line up into a symmetrical figure; the four voices are the cover's four colours.",
      try: ["A song with a steady beat and a repeated riff: watch a four-fold figure lock together.", "Memory 16 bars keeps a big figure; 2 bars only the last moments.", "In a break with no beat found yet, the voices fall back to two seconds apart."],
      spec: [["Direction", "Strongest note → one of 12 directions (C up, clockwise every 30°)"], ["Speed", "(30 + 400 × loudness) × pen speed px/s, scaled to the screen"], ["Delay", "One bar = 4 beats from the board's tempo (onset autocorrelation); 2 s when none"], ["Colours", "Cover colours 1, 2, 3 and the lightest, one per voice"]],
      frame(dt, s, o) { const W = this.c.width, H = this.c.height, x = this.x, I = trackInfo(s, this, dt); this.bpm = I.bpm; this.bar = I.bpm ? 240 / I.bpm : 2;
        if (dt > 0) { let n = 0; for (let k = 1; k < 12; k++) if (s.chroma[k] > s.chroma[n]) n = k; const a = n * Math.PI / 6, v = (30 + 400 * s.level) * o.speed * dt * H / 1080; this.t += dt; this.steps.push([this.t, Math.sin(a) * v, -Math.cos(a) * v]);
          while (this.steps.length && this.steps[0][0] < this.t - (o.memory + 3) * this.bar) this.steps.shift(); }
        x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const inks = [PAL.k1, PAL.k2, PAL.k3, PAL.kl].map(c => rgb(c.map(v => Math.round(v * 255))));
        for (let k = 0; k < 4; k++) voiceDraw(x, this.steps, this.t, k * this.bar, o.memory * this.bar, k, 0, 0, W, H, inks[k]); } }),
    Object.assign(Object.create(BASE), { name: "Four rooms", rule: "on or off, four inks",
      opts: [["delay", "Each voice enters after (s)", 0.5, 8, 0.5, 2], ["memory", "Memory (s)", 4, 40, 1, 16], ["turn", "Steering", 0.2, 4, 0.1, 1.4], ["pp", "Print pitch (px at 1080)", 1, 3, 1, 2]],
      what: "One pixel is one step of one voice, and each voice now has its own room. The screen is divided into four quarters; the first voice draws in the top left, steered by the music as in the kept canon, and the others repeat it in their own quarters, turned and delayed, so you can compare the answer with the call side by side instead of on top of each other. Each room is captioned in small print with its voice, its delay and its turn, and the running time sits where the four rooms meet.",
      try: ["Compare the top-left room (the music now) with the bottom-right (the same, three delays ago, turned three quarters).", "Delay 0.5 makes the four rooms nearly identical; 8 makes them four different phrases.", "Steering 4 draws knots; 0.3 long sweeps."],
      spec: [["Rooms", "Four quarters, each wrapping its own voice at its edges"], ["Voices", "As kept: delays 0, 1, 2, 3 × the delay; turned 0°, 90°, 180°, 270°"], ["Captions", "Doto and Rewind figures: VOICE n, +delay S, turn"], ["Centre", "Elapsed and remaining at the crossing"]],
      frame(dt, s, o) { const W = this.c.width, H = this.c.height, x = this.x, w = W >> 1, h = H >> 1, PP = px1080(this.c, o.pp), I = trackInfo(s, this, dt);
        if (dt > 0) { let a = 0, c = 0; for (let i = 0; i < 64; i++) { a += s.bands[i]; c += s.bands[i] * i / 63; } c = a > 0.01 ? c / a : 0.5; this.cm = (this.cm ?? c) + (c - (this.cm ?? c)) * Math.min(1, dt / 4);
          this.h += (c - this.cm) * o.turn * 20 * dt; const v = (30 + 400 * s.level) * dt * H / 2160; this.t += dt; this.steps.push([this.t, Math.sin(this.h) * v, -Math.cos(this.h) * v]); while (this.steps.length && this.steps[0][0] < this.t - o.memory - 3 * o.delay) this.steps.shift(); }
        x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const inks = [INK, AMBER, TEAL, RED];
        for (let k = 0; k < 4; k++) voiceDraw(x, this.steps, this.t, k * o.delay, o.memory, k, (k & 1) * w, (k >> 1) * h, w, h, rgb(inks[k]));
        const cols = Math.ceil(W / PP), rows = Math.ceil(H / PP);
        if (readout(this, cols, rows, I, G => { for (let k = 0; k < 4; k++) G.text("VOICE " + (k + 1) + "  +" + (k * o.delay).toFixed(1) + " S  " + k * 90 + "°", (k & 1) * (cols >> 1) + 4, (k >> 1) * (rows >> 1) + 4, 1);
          const t = textPat(fmt(I.elapsed) + "  " + fmt(-I.remaining)); G.put(t, (cols >> 1) - (t.w >> 1), (rows >> 1) - 7, 1); })) { this.dots = []; for (let k = 0; k < this.G.a.length; k++) if (this.G.a[k] === 2) this.dots.push(k); }
        x.fillStyle = rgb(INK, 0.55); for (const k of this.dots) x.fillRect((k % cols) * PP, Math.floor(k / cols) * PP, PP, PP); x.fillStyle = rgb(INK, 0.18); x.fillRect(w, 0, 1, H); x.fillRect(0, h, W, 1); } }));
}
