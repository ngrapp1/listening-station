// Round 5, board 5: together. Instruments made of two or three of the four that landed.
const DEMOS = [
  S({ name: "Phosphor groove", rule: "any level, never blended",
    opts: [["pitch", "Groove pitch (px)", 3, 12, 1, 4], ["glow", "Afterglow (s)", 2, 60, 1, 15]],
    what: "Whole-song spiral drawn on a phosphor screen. One pixel is one moment of the song and also one grain of P7 phosphor. The stylus is the beam: the groove it has just played flashes blue-white, then glows amber and fades over the following seconds to a low steady level, so the record shows the whole song played so far, with the last stretch still warm behind the needle. Dot density is loudness, as in the original spiral.",
    try: ["Watch the warm comet that follows the stylus around the disc.", "Afterglow 60 s keeps the last minute bright; 2 s leaves only a short spark.", "The part still to come is a faint scatter; with a loaded file its loudness is already known."],
    spec: [["Groove", "One spiral, outer edge = start; a pixel is lit when the loudness there is above its fixed threshold"], ["Glow", "Blue-white for 0.25 s after it is played, then amber at 30 % + 70 % × e^(−age / afterglow)"], ["To come", "10 % of groove pixels at a dim level"], ["From", "Whole-song spiral + Phosphor scope"]] },
  { show: `uniform float pitch, glow;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d), R0 = floor(res.y * 0.46), R1 = floor(res.y * 0.12); vec3 col = gnd;
      if (r < R0 + pitch && r > R1 - pitch) { float a = fract(atan(d.x, -d.y) / 6.2831853), turns = (R0 - R1) / pitch, s = (R0 - r) / pitch - a, n = floor(s + 0.5), off = abs(s - n) * pitch, u = (n + a) / turns, now = time / max(dur, 1.0);
        if (u >= 0.0 && u <= 1.0 && off < 0.5) { float l = loud(u);
          if (u <= now) { float age = (now - u) * dur; if (l > bayer(PX)) col = age < 0.25 ? vec3(0.82, 0.88, 1.0) : AMBER * (0.3 + 0.7 * exp(-age / glow)); }
          else if (hash(PX) < 0.1) col = INK * 0.12; } }
      o = vec4(col, 1.0); }` }),

  S({ name: "Music box disc", rule: "on or off, one ink, plus amber",
    opts: [["rev", "Seconds a turn", 4, 30, 1, 12], ["thr", "Punch threshold", 0.04, 0.4, 0.01, 0.1]],
    what: "A punched music-box disc, lit from below. One pixel is part of a hole punched for a note. Like the steel discs of a Polyphon, the disc carries 24 tracks, one per pitch range, bass at the centre; as it turns past the comb (the amber line), a slot is punched in a track for as long as a note is held there. Light from beneath shows through the slots. Over one turn the disc becomes the score of the last few seconds; on the next turn the comb punches the new music over the old, so the disc always holds exactly one turn of the song.",
    try: ["A held chord punches long arcs; a fast melody punches short stitches that climb across the tracks.", "Seconds a turn 4 shows a few bars; 30 holds a whole verse.", "With true black on, everything that is not a slot is fully off."],
    spec: [["Tracks", "24 groups of bands, 40 Hz at the centre to 16 kHz at the rim"], ["Note", "A group starts a note when it jumps above its value 0.1 s ago by the threshold, and holds while above 85 % of that level"], ["Slot", "The middle 40 % of the track's width, along the arc swept while the note holds"], ["From", "Pinhole plate (holes, light behind) + record (a turning disc) + spiral (one turn = time)"]] },
  { sim: `uniform float H0, H1, notes[24];
    void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; }
      vec2 d = vec2(G) + 0.5 - sres * 0.5; float r = length(d), R = sres.y * 0.46, R1 = R * 0.28, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853;
      bool pass = H0 <= H1 ? (a > H0 && a <= H1) : (a > H0 || a <= H1);
      if (pass) { float tr = (r - R1) / (R - R1) * 24.0; int k = int(floor(tr)); float f = fract(tr); bool punch = k >= 0 && k < 24 && f > 0.3 && f < 0.7 && notes[min(k, 23)] > 0.5; o = vec4(punch ? 1.0 : 0.0, 0.0, 0.0, 1.0); }
      else o = c; }`,
    show: `uniform float H1;
    void main() { vec2 d = vec2(G) + 0.5 - res * 0.5; float r = length(d), R = res.y * 0.46, a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853; vec3 col = gnd;
      if (r < R) { if (texelFetch(prev, G, 0).r > 0.5) col = INK * (0.55 + 0.45 * slow); float da = abs(a - H1); da = min(da, 6.2831853 - da);
        if (da * r < 0.6 && r > R * 0.28 && int(r) % 2 == 0) col = AMBER; if (abs(r - R) < 0.6 && hash(G) < 0.4) col = INK * 0.25; if (r < 3.0) col = INK * 0.4; }
      o = vec4(col, 1.0); }` }, (s, o, self) => { const H1 = 2 * Math.PI * ((s.time / o.rev) % 1), H0 = self.H === undefined ? H1 : self.H; self.H = H1; return { H0, H1, notes: holds(s, self, 24, o.thr) }; }),

  { name: "The instrument", rule: "on or off, two inks at two levels, plus teal and red",
    opts: [["pitch", "Groove pitch (px)", 2, 6, 1, 3], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22], ["gain", "Scope gain", 0.5, 4, 0.1, 2.4]],
    what: "Three of the four in one record. The grooves are the Whole-song spiral: one pixel is one moment of the song. But you only see a groove where it catches the light, as with Sequin record's facets, so the song appears as two bowtie highlights made of its own moments, white from one lamp and amber from the other. The part already played shines at full level; the part to come is there too, at a lower level. In the label, the Phosphor scope shows the stereo image of now. Nothing on the disc moves except the stylus and the light of what has been played.",
    try: ["From the chair it is a record under two lamps; up close the highlights are made of the song's loud and quiet stretches.", "Highlight width 0.6 shows almost the whole song; 0.08 just two blades of light.", "The scope in the label is the only fast-moving thing on the screen."],
    spec: [["Groove", "One spiral, one pixel per moment, lit by loudness × the highlight at its angle × the pixel's fixed sensitivity"], ["Played / to come", "Full level / 35 %"], ["Label", "The stereo goniometer, last 10 frames, clipped to the label"], ["From", "Whole-song spiral + Sequin record + Phosphor scope"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.base = document.createElement("canvas"); this.sp = null; this.hist = []; },
    resize() { this.sp = null; },
    pt(i, s, o, played) { const P = this.sp, x = P.X[i], y = P.Y[i], phi = P.A[i] - Math.PI / 2, w = o.width, m = 0.35 + 0.65 * s.loud(P.U[i] * s.duration), h = hsh(x, y);
      const g1 = Math.max(0, 1 - Math.abs(Math.sin(phi - 0.9)) / w), g2 = Math.max(0, 1 - Math.abs(Math.sin(phi + 0.7)) / (w * 0.6)), b = this.base.getContext("2d"), k = played ? 1 : 0.35;
      b.fillStyle = GROUND; b.fillRect(x, y, 1, 1); if (h < g1 * g1 * m) { b.fillStyle = rgb(INK, k); b.fillRect(x, y, 1, 1); } else if (h < g2 * g2 * m * 0.8) { b.fillStyle = rgb(AMBER, k); b.fillRect(x, y, 1, 1); } },
    frame(dt, s, o) { const W = this.c.width, H = this.c.height, f = s.time / s.duration;
      if (!this.sp || this.key !== [o.pitch, o.width, BLACK, s.name, s.duration, s.envRev].join() || s.time < this.lastT - 1) {
        this.key = [o.pitch, o.width, BLACK, s.name, s.duration, s.envRev].join(); this.base.width = W; this.base.height = H; const b = this.base.getContext("2d"); b.fillStyle = GROUND; b.fillRect(0, 0, W, H);
        this.sp = spiralPts(W, H, o.pitch, 1, 0, 0.46, 0.2); this.i = firstAfter(this.sp.U, f); for (let i = 0; i < this.sp.n; i++) this.pt(i, s, o, i < this.i); }
      this.lastT = s.time; while (this.i < this.sp.n && this.sp.U[this.i] <= f) this.pt(this.i++, s, o, true);
      const x = this.x; x.drawImage(this.base, 0, 0); const P = this.sp, cx = P.cx, cy = P.cy, RL = Math.round(P.R1 * 0.85);
      if (dt > 0) { this.hist.unshift(msPts(s, cx, cy, RL, o.gain)); this.hist.length = Math.min(this.hist.length, 10); }
      x.fillStyle = GROUND; x.beginPath(); x.arc(cx, cy, RL + 1, 0, 7); x.fill(); const n = this.hist.length;
      for (let a = n - 1; a >= 0; a--) { x.fillStyle = rgb(TEAL, Math.pow(1 - a / n, 2)); const p = this.hist[a]; for (let k = 0; k < p.length; k += 2) { const dx = p[k] - cx, dy = p[k + 1] - cy; if (dx * dx + dy * dy < RL * RL) x.fillRect(p[k], p[k + 1], 1, 1); } }
      const i = Math.max(0, this.i - 1); x.fillStyle = rgb(RED); x.fillRect(P.X[i] - 1, P.Y[i] - 1, 3, 3); } },

  { name: "Plate over the scope", rule: "any level, never blended (the dots fade)",
    opts: [["pitch", "Hole pitch (px)", 2, 8, 1, 3], ["glow", "Afterglow (s)", 0.2, 3, 0.1, 1.2], ["gain", "Gain", 0.5, 4, 0.1, 2.6]],
    what: "A perforated plate in front of a phosphor tube. One pixel is a hole, and behind it is a grain of the scope's screen. The stereo trace is drawn behind the plate in P7 colours, blue-white where the beam is now and amber where it is fading, but you only see it through the holes: the figure is broken into an exact lattice of single points, which from the chair reads as a soft glowing shape and at the screen as pure geometry. With true black on, everything between the holes is fully off.",
    try: ["Walk from the chair to the screen: a glowing cloud becomes a field of separate points.", "Pitch 2 shows nearly the whole trace; 6 to 8 is a sparse constellation.", "Compare with P7 afterglow on the Phosphor board: same tube, without the plate."],
    spec: [["Trace", "Goniometer, three-pixel beam spot so the holes catch it, P7 flash and afterglow"], ["Plate", "One-pixel holes on a square pitch grid, aligned to the device pixels"], ["Mask", "The trace is cut by the hole pattern, so nothing between holes is lit"], ["From", "Pinhole plate + Phosphor scope"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); this.off = document.createElement("canvas"); this.hist = []; },
    frame(dt, s, o) { const g = geo(this.c), x = this.x, f = this.off; if (f.width !== g.W || f.height !== g.H) { f.width = g.W; f.height = g.H; }
      if (dt > 0) { this.hist.unshift(msPts(s, g.cx, g.cy, g.R, o.gain)); this.hist.length = Math.min(this.hist.length, Math.round(o.glow * 60)); }
      const b = f.getContext("2d"); b.globalCompositeOperation = "source-over"; b.clearRect(0, 0, g.W, g.H); const n = this.hist.length;
      for (let a = n - 1; a >= 0; a--) { const p = this.hist[a], st = a > 40 ? 8 : a > 18 ? 4 : a > 6 ? 2 : 1; b.fillStyle = a < 2 ? rgb(WHITE7) : rgb(AMBER, Math.pow(1 - a / n, 1.5)); for (let k = 0; k < p.length; k += 2 * st) b.fillRect(p[k] - 1, p[k + 1] - 1, 3, 3); }
      if (this.pp !== o.pitch) { this.pp = o.pitch; const t = Object.assign(document.createElement("canvas"), { width: o.pitch, height: o.pitch }); t.getContext("2d").fillRect(0, 0, 1, 1); this.pat = b.createPattern(t, "repeat"); }
      b.globalCompositeOperation = "destination-in"; b.fillStyle = this.pat; b.fillRect(0, 0, g.W, g.H); b.globalCompositeOperation = "source-over";
      x.fillStyle = GROUND; x.fillRect(0, 0, g.W, g.H); x.drawImage(f, 0, 0); } },
];
