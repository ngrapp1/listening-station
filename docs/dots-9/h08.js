// Board: Canon (kept twice), refined
{ const steer = (s, self, dt, o) => { let a = 0, c = 0; for (let i = 0; i < 64; i++) { a += s.bands[i]; c += s.bands[i] * i / 63; } c = a > 0.01 ? c / a : 0.5; self.cm = (self.cm ?? c) + (c - (self.cm ?? c)) * Math.min(1, dt / 4);
    self.h += (c - self.cm) * o.turn * 20 * dt; return c; };
  const BASE = { init(c) { this.c = c; this.x = c.getContext("2d"); this.steps = []; this.t = 0; this.h = 0; }, resize() { this.steps = []; } };
  const OPTS = [["delay", "Each voice enters after (s)", 0.5, 8, 0.5, 2], ["memory", "Memory (s)", 4, 40, 1, 16], ["turn", "Steering", 0.2, 4, 0.1, 1.4]];
  const walk = (x, steps, now, k, d, mem, W, H, plot) => { const ca = Math.round(Math.cos(k * Math.PI / 2)), sa = Math.round(Math.sin(k * Math.PI / 2)); let px = 0, py = 0, X = 0, Y = 0;
    for (const [t, dx, dy] of steps) { if (t > now - d) break; px += dx * ca - dy * sa; py += dx * sa + dy * ca; X = Math.round((((W / 2 + px) % W) + W) % W); Y = Math.round((((H / 2 + py) % H) + H) % H); if (t >= now - d - mem) plot(X, Y, (now - d - t) / mem); } return [X, Y]; };
  const keep = DEMOS[2]; keep.name += " (as kept)";
  DEMOS.length = 0; DEMOS.push(keep,
    Object.assign(Object.create(BASE), { name: "Fading canon", rule: "on or off, the cover's colours",
      opts: OPTS.concat([["kick", "Kick jump", 0, 3, 0.1, 1.2]]),
      what: "Canon that fades the honest way and jumps on the beat. One pixel is one step of one voice. Older steps are not dimmed, they are thinned: each pixel of a line survives with a chance that falls with its age, so the oldest parts of a phrase dissolve into scattered single dots while the newest are solid. On every kick drum the first voice leaps forward, so the rhythm is drawn into the line as gaps and dashes that the other voices repeat a delay later. The four voices are the cover's four colours.",
      try: ["Watch the dashes from the kicks reappear in the following voices.", "Kick jump 3 makes the beat dominate; 0 is the kept canon's smooth line.", "Memory 40 s keeps long dissolving trails."],
      spec: [["Fade", "A step of age a (0 new, 1 at the memory limit) is drawn if its pixel's fixed threshold is above a"], ["Kick", "On a bass jump the pen moves the jump × 40 px (scaled) in one step, leaving a gap"], ["Voices", "As kept: delays 0, 1, 2, 3 × delay, turned 0°, 90°, 180°, 270°"], ["Colours", "Cover colours 1, 2, 3 and the lightest"]],
      frame(dt, s, o) { const W = this.c.width, H = this.c.height, x = this.x;
        if (dt > 0) { steer(s, this, dt, o); const j = bass(s) - (this.bp ?? bass(s)); this.bp = bass(s) * 0.15 + (this.bp ?? bass(s)) * 0.85; this.cool = (this.cool || 0) - dt; let v = (30 + 400 * s.level) * dt * H / 1080; if (j > 0.12 && this.cool <= 0) { this.cool = 0.2; v += o.kick * 40 * H / 1080; }
          this.t += dt; this.steps.push([this.t, Math.sin(this.h) * v, -Math.cos(this.h) * v]); while (this.steps.length && this.steps[0][0] < this.t - o.memory - 3 * o.delay) this.steps.shift(); }
        x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const inks = [PAL.k1, PAL.k2, PAL.k3, PAL.kl].map(c => rgb(c.map(v => Math.round(v * 255))));
        for (let k = 0; k < 4; k++) { x.fillStyle = inks[k]; walk(x, this.steps, this.t, k, k * o.delay, o.memory, W, H, (X, Y, a) => { if (hsh(X, Y) > a) x.fillRect(X, Y, 1, 1); }); } } }),
    Object.assign(Object.create(BASE), { name: "Time on the pen", rule: "on or off, four inks",
      opts: OPTS.concat([["pp", "Print pitch (px at 1080)", 1, 3, 1, 1]]),
      what: "Canon where the time rides on the pens. One pixel is one step of one voice, or one dot of print. Each voice's head is marked by a small square, and beside it is printed the moment that voice is playing: the first voice carries the running time of the song, the others carry the same time minus their delay. So the information travels with the drawing, and you can see which moment each voice is answering, without any fixed readout on the screen.",
      try: ["Follow the first voice's head: its time label moves with it.", "Delay 4 s: the four labels read 4 s apart.", "Print pitch 2 or 3 to read the labels from the chair."],
      spec: [["Heads", "3 × 3 pixel square at each voice's newest step"], ["Labels", "Rewind figures, the voice's moment (elapsed − delay × voice), placed just right of the head and kept on screen"], ["Voices", "As kept"], ["Inks", "Off-white, amber, teal, red"]],
      frame(dt, s, o) { const W = this.c.width, H = this.c.height, x = this.x, PP = px1080(this.c, o.pp);
        if (dt > 0) { steer(s, this, dt, o); const v = (30 + 400 * s.level) * dt * H / 1080; this.t += dt; this.steps.push([this.t, Math.sin(this.h) * v, -Math.cos(this.h) * v]); while (this.steps.length && this.steps[0][0] < this.t - o.memory - 3 * o.delay) this.steps.shift(); }
        x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const inks = [INK, AMBER, TEAL, RED];
        for (let k = 0; k < 4; k++) { x.fillStyle = rgb(inks[k]); const [X, Y] = walk(x, this.steps, this.t, k, k * o.delay, o.memory, W, H, (X, Y) => x.fillRect(X, Y, 1, 1)); x.fillRect(X - 1, Y - 1, 3, 3);
          const p = figPat(fmt(Math.max(0, s.time - k * o.delay))), lx = Math.min(W - p.w * PP - 4, X + 6), ly = Math.min(H - 8 * PP, Math.max(2, Y - 3 * PP)); for (let j = 0; j < p.h; j++) for (let i = 0; i < p.w; i++) if (p.a[j * p.w + i] === 2) x.fillRect(lx + i * PP, ly + j * PP, PP, PP); } } }));
}
