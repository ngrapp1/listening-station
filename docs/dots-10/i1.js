// Round 10, board 1: one instrument, many readings. One disc carries the score (music-box slots, outer band), the timbre groove
// (one turn = one minute, middle band) and the printed label (centre), inside a watch bezel. Shared needle, bezel and label.
const INST_SIM = `uniform float H0, H1, notes[24], cen, lev;
  void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; }
    vec2 d = vec2(G) + 0.5 - sres * 0.5; float r = length(d), R = floor(sres.y * 0.47), a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853;
    if (r > R * 0.72 && r < R * 0.9) { bool pass = H0 <= H1 ? (a > H0 && a <= H1) : (a > H0 || a <= H1); if (pass) { float tr = (r - R * 0.72) / (R * 0.18) * 24.0; int k = int(floor(tr)); float f = fract(tr); c.r = f > 0.28 && f < 0.72 && notes[min(k, 23)] > 0.5 ? 1.0 : 0.0; } }
    float R0 = R * 0.69, R1 = R * 0.41, turns = max(1.0, ceil(dur / 60.0)), pitch = (R0 - R1) / turns, fa = a / 6.2831853, s = (R0 - r) / pitch - fa, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + fa) * 60.0;
    if (t >= 0.0 && t <= time && t > time - 0.35 && off < 0.5 + pitch * 0.24) { c.g = cen; c.b = lev; c.a = 1.0; }
    o = c; }`;
const INST_SHOW = INKS + `uniform float H1, P, mode; uniform vec3 emph;
  void main() { vec2 d = vec2(G) + 0.5 - res * 0.5; float r = length(d), R = floor(res.y * 0.47), a = atan(d.x, d.y); if (a < 0.0) a += 6.2831853; vec3 col = gnd; vec4 st = texelFetch(prev, G, 0); float h = hash(G);
    float phi = atan(-d.y, d.x), v = mk(PX / int(P));
    if (r > R * 0.72 && r < R * 0.9) { if (st.r > 0.5) col = inkA() * (0.55 + 0.45 * slow); float da = abs(a - H1); da = min(da, 6.2831853 - da); if (da * r < 0.7 && int(r) % 2 == 0) col = inkB(); if (h > emph.x) col = gnd; }
    float R0 = R * 0.69, R1 = R * 0.41, turns = max(1.0, ceil(dur / 60.0)), pitch = (R0 - R1) / turns;
    if (r < R0 + pitch * 0.5 && r > R1 - pitch * 0.5) { float fa = a / 6.2831853, s = (R0 - r) / pitch - fa, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + fa) * 60.0;
      if (st.a > 0.5 && off < 0.5 + st.b * pitch * 0.24) { if (mode < 0.5) col = time - t < 0.6 ? inkA() : tint4(clamp((st.g - 0.15) * 2.7, 0.0, 1.0), bayer(G));
          else { float w = 0.25, g1 = max(0.0, 1.0 - abs(sin(phi - 0.9)) / w), g2 = max(0.0, 1.0 - abs(sin(phi + 0.7)) / (w * 0.6)); col = h < g1 * g1 * (0.4 + 0.6 * st.b) ? inkA() : h < g2 * g2 * (0.4 + 0.6 * st.b) * 0.8 ? inkB() : gnd; } }
      else if (t > time && t <= dur && off < 0.5 && h < 0.12) col = inkA() * 0.14;
      if (h > emph.y && col != gnd) col = gnd;
      float tn = time / 60.0, rn = R0 - pitch * tn, an = fract(tn) * 6.2831853; if (length(d - vec2(sin(an), cos(an)) * rn) < 2.5) col = RED; }
    if (r > R * 0.93 && r < R) { if (v > 0.6) col = inkA(); else if (v > 0.1 && black < 0.5) col = inkA() * 0.075; }
    if (r < R * 0.38 && r > R * 0.03) { if (mode < 0.5) col = v > 0.6 ? gnd : paper(); else col = v > 0.6 ? (h < pow(max(0.0, 1.0 - abs(sin(phi - 0.9)) / 0.3), 2.0) * 1.2 ? inkA() : inkA() * 0.3) : paper(); if (h > emph.z && col != gnd) col = gnd; }
    o = vec4(col, 1.0); }`;
// the mask: bezel (60 ticks, solid figures at 0, 15, 30, 45), minute numbers on the groove, the label (Michroma arcs, solid time figures, Michroma details)
const arcFit = (txt, cap, maxW) => { const t = String(txt || ""); let n = t.length, p = michPat(t, cap, 1); while (p.w > maxW && n > 1) p = michPat(t.slice(0, --n).trimEnd() + "...", cap, 1); return p; };
function instMask(G, I, W, H, P) { const cx = W / 2 / P, cy = H / 2 / P, R = Math.floor(H * 0.47) / P, cols = G.c;
  for (let k = 0; k < 60; k++) { const a = k / 60 * 2 * Math.PI, big = k % 5 === 0; for (let q = 0; q < (big ? 6 : 3); q++) { const rr = R * 0.995 - q; G.a[Math.round(cy - Math.cos(a) * rr) * cols + Math.round(cx + Math.sin(a) * rr)] = 2; } }
  [["0", 0], ["15", 0.25], ["30", 0.5], ["45", 0.75]].forEach(([t, f]) => { const a = f * 2 * Math.PI, rr = R * 0.955, w = figW(t, 2); G.figs(t, Math.round(cx + Math.sin(a) * rr - w / 2), Math.round(cy - Math.cos(a) * rr - 7), 2, false); });
  const RL = R * 0.38, cap = Math.max(5, Math.round(RL * 0.09)); G.arc(michPat(I.title, cap, 1), cx, cy, RL * 0.8, 0, 1, false); G.arc(arcFit(I.artist, Math.max(4, cap - 2), RL * 0.8 * 2 * Math.PI / 3), cx, cy, RL * 0.8, Math.PI, 1, true);   // artist only (owner, 26 Nov); cut at 120° so it never reaches the key line
  const t = fmt(I.elapsed), m = Math.max(2, Math.min(5, Math.floor(RL * 1.1 / figPat(t).w))); G.figs(t, Math.round(cx - figW(t, m) / 2), Math.round(cy - RL * 0.12 - 7 * m), m, true);
  const s1 = michPat(fmt(-I.remaining) + "   " + (I.bpm ? Math.round(I.bpm) + " BPM" : ""), Math.max(4, cap - 3), 1), s2 = michPat(I.key + "  ·  " + I.chord.replace(" MAJOR", "").replace(" MINOR", " MIN"), Math.max(4, cap - 3), 1);
  G.put(s1, Math.round(cx - s1.w / 2), Math.round(cy + RL * 0.14), 1); G.put(s2, Math.round(cx - s2.w / 2), Math.round(cy + RL * 0.14 + s1.h + 3), 1); }
const instExtra = mode => (s, o, self, dt) => { const H1 = 2 * Math.PI * ((s.time / o.rev) % 1), H0 = self.H === undefined ? H1 : self.H; self.H = H1; const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, I = trackInfo(s, self, dt);
  let w = 0, t = 0; for (let k = 0; k < 64; k++) { w += s.bands[k]; t += s.bands[k] * k / 63; } const c = w > 0.01 ? t / w : 0.3; self.cen = (self.cen ?? c) + (c - (self.cen ?? c)) * Math.min(1, dt / 0.3);
  let emph = [1, 1, 1]; if (mode === "auto") { self.cs = self.cs || new Float32Array(12); self.cl = self.cl || new Float32Array(12); for (let k = 0; k < 12; k++) { self.cs[k] += (s.chroma[k] - self.cs[k]) * Math.min(1, dt / 3); self.cl[k] += (s.chroma[k] - self.cl[k]) * Math.min(1, dt / 16); }
    const dot = self.cs.reduce((a, v, k) => a + v * self.cl[k], 0) / (Math.hypot(...self.cs) * Math.hypot(...self.cl) + 1e-6); self.since = (self.since || 0) + dt; if (dot < 0.86 && self.since > 10) { self.since = 0; self.rd = ((self.rd || 0) + 1) % 3; }
    self.em = self.em || [1, 0.25, 0.25]; const tgt = [0, 1, 2].map(k => k === (self.rd || 0) ? 1 : 0.22); for (let k = 0; k < 3; k++) self.em[k] += (tgt[k] - self.em[k]) * Math.min(1, dt / 1.5); emph = self.em; self.reading = ["the score", "the groove", "the label"][self.rd || 0]; }
  return { H0, H1, notes: holds(s, self, 24, o.thr), cen: self.cen, lev: Math.min(1, s.level * 1.2), P, palette: o.palette, mode: mode === "record" ? 1 : 0, emph, mrows: upMask(self, Math.floor(W / P), Math.floor(H / P), I, G => instMask(G, I, W, H, P), String(FONTREV) + o.palette) }; };
const INST_OPTS = [["rev", "Score: seconds a turn", 4, 30, 1, 12], ["thr", "Score: punch threshold", 0.04, 0.4, 0.01, 0.1], ["pitch", "Print pitch (px at 1080)", 1, 4, 1, 2], COVOPT];
const DEMOS = [
  TS({ name: "Instrument", rule: "on or off, the cover's colours or round 2's inks",
    opts: INST_OPTS,
    what: "One instrument with all its readings at once, made from the studies you kept. One pixel is a slot in the score, a moment in the groove, a tick of the bezel or a dot of print. The outer band is the music-box score: a head turns and punches slots for the notes held. The middle band is the groove, one turn per minute, dyed by how bright each moment sounded, as wide as it was loud, with the red needle at now. The centre is a printed label: title and artist set round it in Michroma, the time in large solid Rewind figures, time left, tempo, key and chord small beneath. A watch bezel frames it all.",
    try: ["Read it from the outside in: what is playing now (score), the song so far (groove), the facts (label).", "Colours 1 takes every ink from the cover; 0 uses the round-2 inks.", "Print pitch 1 for fine print; 3 to read from the chair."],
    spec: [["Score", "72 to 90 % of the radius: 24 tracks, punched while a note holds, one head turn per 12 s"], ["Groove", "41 to 69 %: one turn = 60 s; colour = spectral centroid in four steps (dithered between), width = loudness"], ["Label", "Below 38 %: Michroma title and artist arcs, solid Rewind time, Michroma details; print = pixels off on lit paper"], ["Bezel", "60 ticks, 0/15/30/45 in solid figures"]] },
  { sim: INST_SIM, show: INST_SHOW }, instExtra("all")),
  TS({ name: "Instrument, reading itself", rule: "on or off, the cover's colours or round 2's inks",
    opts: INST_OPTS,
    status() { return "now reading " + (this.reading || "the score"); },
    what: "The same instrument, which chooses what to show. One pixel is still a slot, a moment or a dot of print. All three readings keep running, but only one is shown in full: when the music moves to a new section (its harmony changes for more than a few seconds), the instrument turns its attention to the next reading, and the other bands thin out to a fifth of their pixels, the others dissolving out pixel by pixel over a second and a half. The label's print stays readable throughout. So the face changes with the song's form, not with a timer.",
    try: ["Wait for a chorus or bridge: the face changes reading.", "Watch the dissolve up close: pixels drop out one by one, nothing fades.", "The readout line names the reading in front."],
    spec: [["Section change", "Cosine similarity of the note strengths over 3 s against 16 s falls below 0.86, at least 10 s after the last change"], ["Readings", "Score → groove → label, in turn"], ["Dissolve", "A band shows pixels whose fixed number is below its emphasis; emphasis moves to 1 or 0.22 over 1.5 s"], ["Same instrument", "As Instrument"]] },
  { sim: INST_SIM, show: INST_SHOW }, instExtra("auto")),
  TS({ name: "Instrument, record finish", rule: "on or off, the cover's colours or round 2's inks",
    opts: INST_OPTS,
    what: "The same instrument finished as a record. One pixel is a facet of vinyl or of foil. The groove's moments are not dyed here: they are facets that catch two lamps, lit more readily where the music was louder, so the song so far appears as the bowtie highlight of a record, the minute rings showing as bands in the light. The label is foil-stamped: its print glints white where the lamp's highlight crosses it, and is dim elsewhere. The score and the bezel are as on Instrument.",
    try: ["Compare with Instrument (variant 1): dye versus light.", "Colours 1: the record's glints take the cover's colours.", "Watch the foil print glint inside the highlight."],
    spec: [["Groove", "Facets lit when their fixed value is below highlight² × (0.4 + 0.6 × loudness of that moment)"], ["Label", "Foil print: white within the highlight, 30 % elsewhere; paper as Instrument"], ["Highlights", "Two bowties at fixed angles, as Sequin record"], ["Same instrument", "Score, bezel, needle as Instrument"]] },
  { sim: INST_SIM, show: INST_SHOW }, instExtra("record")),
];
