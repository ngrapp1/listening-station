// Round 11: the Instrument, spinning. "Idle fascination, just watching a vinyl spin" (owner, 26 Nov).
// Same instrument as kept (dots-10/i1.js: INST_SIM, instExtra, instMask); only the show shader and the clock differ.
// The disc (score, groove, label) turns clockwise under a fixed needle and comb; the bezel and the lamps stay in the room.
// Screen = disc rotated by `rot`. The groove and score are written by INST_SIM with time running clockwise, so the disc
// reads them mirrored (time then runs counter-clockwise on the disc, as on a real record turning clockwise).
const SPIN_SHOW = INKS + `uniform float P, mode, rot, nA, strobeN, nowMark, tpt, gmode, ringw, foil, cut, covM, covD, sfin, ssel, covb, covt, atmo, gGen, gPh, oA, oGen, oDur, oTpt, oPh, oMode, sA, sGen, sDur, sTpt, sPh, sMode, nf, lab, labt, aa, lfoil, detA; uniform vec3 emph;
// the label's details layer (time, tempo, key), shown on request and faded (details on request, 1 Dec)
float mdet(ivec2 c) { return c.x >= 0 && c.y >= 0 && c.x < int(imgres.x) && c.y < int(mrows) ? texelFetch(img, c, 0).g : 0.0; }
// the score's ink (colour board, 28 Nov): the light ink as kept 0, the cover's main colour 1, its second 2
vec3 sInk() { return ssel < 0.5 ? inkA() : ssel < 1.5 ? inkB() : inkC(); }
  // is this disc pixel on a groove drawn in the given geometry (inner groove mode, song length, turn time, phase)?
  bool grooveOn(float r, float a, float R0, float R1, float stb, float m, float dur_, float tpt_, float ph_, out float lane, out float faO) { float fa = mod(a - ph_ + 12.5663706, 6.2831853) / 6.2831853; lane = 0.0; faO = fa;
    if (m < 0.5) { float tO = max(1.0, ceil(dur_ / tpt_)), pO = (R0 - R1) / tO, sO = (R0 - r) / pO - fa, nO = floor(sO + 0.5); lane = nO; return r < R0 + pO * 0.5 && r > R1 - pO * 0.5 && abs(sO - nO) * pO < 0.5 + stb * pO * 0.24; }
    if (m < 1.5) { float Rm = (R0 + R1) * 0.5, W = (R0 - R1) * 0.5 * ringw; return abs(r - Rm) < 1.0 + stb * W * 0.5; }
    return false; }
  vec3 shade(vec2 fp) { vec2 d0 = fp - res * 0.5; float cr = cos(rot), sr = sin(rot);
    vec2 d = vec2(cr * d0.x - sr * d0.y, sr * d0.x + cr * d0.y);                       // the disc's frame
    ivec2 Gd = ivec2(floor(d + res * 0.5)), Gm = ivec2(floor(vec2(-d.x, d.y) + res * 0.5)); // disc pixel; mirrored disc pixel (groove, score)
    Gm = clamp(Gm, ivec2(0), ivec2(res) - 1); Gd = clamp(Gd, ivec2(0), ivec2(res) - 1);
    float r = length(d0), R = floor(res.y * 0.47), a = atan(-d.x, d.y); if (a < 0.0) a += 6.2831853;   // groove angle, in the writer's convention
    float a0 = atan(d0.x, d0.y); if (a0 < 0.0) a0 += 6.2831853;                         // room angle
    vec3 col = gnd; vec4 st = texelFetch(prev, Gm, 0); float h = hash(Gm), hd = hash(Gd);
    float phi = atan(-d0.y, d0.x);                                                        // the lamps are in the room
    float v = mk(ivec2(Gd.x, int(res.y) - 1 - Gd.y) / int(P)), vb = mk(PX / int(P));     // label print turns; bezel does not
    // Score rings on whole pixels (owner, 26 Nov: fix the moire): each of the 24 tracks is a whole number of pixels (2 or
    // more), its line centred, and ring membership comes from this screen pixel's own radius, which does not change as the
    // disc turns. Only whether the slot is punched comes from the disc, stored across the whole track so rounding stays in it.
    float sr0 = floor(R * 0.72), tp = max(2.0, floor(R * 0.18 / 24.0)), q = floor(r) - sr0, lw = max(1.0, floor(tp / 2.0)), lo = floor((tp - lw) / 2.0), pq = mod(q, tp);
    if (q >= 0.0 && q < tp * 24.0) { 
      // score finish "record bowtie": the punched slots are facets that catch the room's two lamps, as the groove's record
      // finish does; chosen by place on the disc (track, arc length), so they turn with it
      if (st.r > 0.5 && pq >= lo && pq < lo + lw) { if (sfin < 0.5) col = sInk() * (0.55 + 0.45 * slow);
        else { float hf = hash(ivec2(int(q / tp), int(floor(a * r)))), w = 0.25, g1 = max(0.0, 1.0 - abs(sin(phi - 0.9)) / w), g2 = max(0.0, 1.0 - abs(sin(phi + 0.7)) / (w * 0.6));
          col = hf < g1 * g1 * 1.1 ? sInk() : hf < g2 * g2 * 0.9 ? inkB() : sInk() * 0.12; } } float da = abs(a0 - nA); da = min(da, 6.2831853 - da); if (da * r < 0.7 && int(r) % 2 == 0) col = inkB(); }
    float R0 = R * 0.69, R1 = R * 0.41, turns = max(1.0, ceil(dur / tpt)), pitch = (R0 - R1) / turns; bool fut = false;   // a dot of the spiral still to come (the dissolving previous groove shows over it)
    if (gmode < 0.5 && r < R0 + pitch * 0.5 && r > R1 - pitch * 0.5) { float fa = mod(a - gPh + 12.5663706, 6.2831853) / 6.2831853, s = (R0 - r) / pitch - fa, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + fa) * tpt;
      if (st.a > 0.5 && abs(st.a - gGen) < 0.1 && off < 0.5 + st.b * pitch * 0.24) { if (mode < 0.5) col = nowMark > 0.5 && time - t < cut * 2.0 ? inkA() : tint4(clamp((st.g - 0.15) * 2.7, 0.0, 1.0), bayer(Gm));
          else { float hf = hash(ivec2(int(n), int(floor(fa * 6.2831853 * r)))), w = 0.25, g1 = max(0.0, 1.0 - abs(sin(phi - 0.9)) / w), g2 = max(0.0, 1.0 - abs(sin(phi + 0.7)) / (w * 0.6)); col = hf < g1 * g1 * (0.4 + 0.6 * st.b) ? inkA() : hf < g2 * g2 * (0.4 + 0.6 * st.b) * 0.8 ? inkB() : gnd; } }   // facets chosen by place on the disc (lane, arc length), so they turn with it
      else if (t > time && t <= dur && off < 0.5 && hash(ivec2(int(n), int(floor(fa * 6.2831853 * r)))) < 0.12) { col = inkA() * 0.14; fut = true; }   // the spiral still to come: dots chosen by place on the disc (lane, arc length), so they turn with it instead of reshuffling each frame
      float rn = nf >= 0.0 ? R0 - (R0 - R1) * nf : R0 - pitch * time / tpt; if (length(d0 - vec2(sin(nA), cos(nA)) * rn) < 2.5) col = RED; }   // the needle stays in the room, moving inward
    if (gmode > 0.5 && gmode < 1.5) {                                                      // the inner ring renewing each turn, as the score does
      float Rm = (R0 + R1) * 0.5, W = (R0 - R1) * 0.5 * ringw, off = abs(r - Rm), ago = mod(mod(time, tpt) - mod(a - gPh + 12.5663706, 6.2831853) / 6.2831853 * tpt + tpt, tpt);
      if (st.a > 0.5 && abs(st.a - gGen) < 0.1 && off < 1.0 + st.b * W * 0.5) col = nowMark > 0.5 && ago < cut * 2.0 ? inkA() : tint4(clamp((st.g - 0.15) * 2.7, 0.0, 1.0), bayer(Gm));
      if (length(d0 - vec2(sin(nA), cos(nA)) * Rm) < 2.5) col = RED; }
    // the previous generations (the last song's groove, and one still fading when the next change came), each in its own
    // geometry, dissolving into the ground
    if ((oA > 0.0 || sA > 0.0) && st.a > 0.5 && (col == gnd || fut)) { float al = 0.0;
      float ln = 0.0, fo = 0.0, sp = 0.0;
      if (oA > 0.0 && abs(st.a - oGen) < 0.1 && grooveOn(r, a, R0, R1, st.b, oMode, oDur, oTpt, oPh, ln, fo)) { al = oA; sp = oMode; }
      else if (sA > 0.0 && abs(st.a - sGen) < 0.1 && grooveOn(r, a, R0, R1, st.b, sMode, sDur, sTpt, sPh, ln, fo)) { al = sA; sp = sMode; }
      // drawn as it was before the change: in the groove finish, the same glints from the room's lamps (owner, 29 Nov)
      vec3 bc = tint4(clamp((st.g - 0.15) * 2.7, 0.0, 1.0), bayer(Gm));
      if (mode > 0.5 && sp < 0.5) { float hf = hash(ivec2(int(ln), int(floor(fo * 6.2831853 * r)))), w = 0.25, g1 = max(0.0, 1.0 - abs(sin(phi - 0.9)) / w), g2 = max(0.0, 1.0 - abs(sin(phi + 0.7)) / (w * 0.6));
        bc = hf < g1 * g1 * (0.4 + 0.6 * st.b) ? inkA() : hf < g2 * g2 * (0.4 + 0.6 * st.b) * 0.8 ? inkB() : gnd; }
      if (al > 0.0) col = mix(gnd, bc, al); }
    if (strobeN > 0.5 && r > R * 0.905 && r < R * 0.925) {                                // strobe dots on the platter rim, one print pitch each
      float sp = 6.2831853 / strobeN, ad = atan(d.x, d.y), k = floor(ad / sp + 0.5), ak = k * sp + rot, Rs = R * 0.915;
      vec2 c = floor(vec2(sin(ak), cos(ak)) * Rs / P) * P; vec2 q = d0 - c; if (q.x >= 0.0 && q.y >= 0.0 && q.x < P && q.y < P) col = inkB(); }
    if (r > R * 0.93 && r < R) { if (vb > 0.6) col = inkA(); else if (vb > 0.1 && black < 0.5) col = inkA() * 0.075; }
    float al = atan(d.x, d.y), hl = hash(ivec2(int(r), int(floor(al * r))));   // the foil's grain by place on the label (ring, arc length)
    // foil on the label's text (owner, 28 Nov: on any version of the text): glints where the room's lamp catches it, over
    // the text's own colour (base); the grain is fixed to the label, the glint to the room, so it moves as the label turns
    float gF = pow(max(0.0, 1.0 - abs(sin(phi - 0.9)) / 0.3), 2.0) * 1.2;
    // the paper label (board label-1, owner 28 Nov): flat tones that turn with the record. 1 a darker centre inside the
    // names, 2 a lighter centre, 3 the darker centre edged with a fine printed rule, 4 two tones split across the label,
    // 5 a centre in the cover's main colour
    if (r < R * 0.38 && r > R * 0.03) { vec3 pp = paper(); float rc = R * 0.38 * 0.66; bool inC = r < rc;
      // ct: the centre's colour (two tones: the other half's tone), which the text can take (labt, owner 28 Nov)
      vec3 ct = gnd;
      if (lab > 0.5) { if (lab < 1.5) { ct = paper() * 0.62; if (inC) pp = ct; } else if (lab < 2.5) { ct = mix(paper(), inkA(), 0.28); if (inC) pp = ct; }
        else if (lab < 3.5) { ct = paper() * 0.62; if (inC) pp = ct; if (abs(r - rc) < max(1.0, floor(R / 500.0))) pp = mix(paper(), inkA(), 0.45); }
        else if (lab < 4.5) { ct = d.y < 0.0 ? paper() : paper() * 0.68; if (d.y < 0.0) pp *= 0.68; } else { ct = inkB() * 0.5; if (inC) pp = ct; } }
      vec3 tx = labt > 0.5 && lab > 0.5 ? ct : gnd;
      if (lfoil > 0.5) tx = hl < gF ? mix(tx, inkA(), 0.9) : max(tx, inkA() * 0.3);
      if (foil < 0.5) col = v > 0.6 ? tx : pp;
      // the details sit on the centre: where the centre is its own colour they take the paper's tone, so they always read
      if (detA > 0.0 && v <= 0.6 && mdet(ivec2(Gd.x, int(res.y) - 1 - Gd.y) / int(P)) > 0.6) col = mix(col, inC && lab > 0.5 && (lab < 3.5 || lab > 4.5) ? paper() : tx, detA); else col = v > 0.6 ? (hl < pow(max(0.0, 1.0 - abs(sin(phi - 0.9)) / 0.3), 2.0) * 1.2 ? inkA() : inkA() * 0.3) : pp; }
    if (covM > 0.5 && covD > 0.5 && r < R * 0.38 && r > R * 0.03) {
      // The cover as the label (Label: cover; boards docs/cover-1 to 4, kept 27 Nov: "irregular dots on the disc"). One dot
      // in each 2 x 2 cell of the disc, at its own fixed spot in the cell (from the cell's hash), in the cover's full
      // colour, turning with the disc. Irregular, so the dots have no regular spacing to beat against the pixels (a
      // regular grid gave a strong moire). Each dot is one whole screen pixel, the one nearest its turned place; this
      // pixel looks at the nine cells around its own place on the disc. The cover sits below the mask, one texel a cell.
      int y0 = int(mrows) + 8; vec3 cc = gnd; vec2 e = vec2(d.x, -d.y), cb = floor(e / 2.0);
      for (int oy = -1; oy <= 1; oy++) for (int ox = -1; ox <= 1; ox++) { vec2 cl = cb + vec2(ox, oy); ivec2 ic = ivec2(cl);
        vec2 L = cl * 2.0 + vec2(hash(ic), hash(ic + ivec2(7919, 104729))) * 2.0, Ld = vec2(L.x, -L.y);
        vec2 p = vec2(cr * Ld.x + sr * Ld.y, -sr * Ld.x + cr * Ld.y);
        if (ivec2(floor(p + res * 0.5)) == ivec2(G)) { ivec2 c = clamp(ivec2(cl + covD * 0.25), ivec2(0), ivec2(int(covD) / 2 - 1)); cc = texelFetch(img, ivec2(c.x, y0 + c.y), 0).rgb; } }
      // label cover tone (label board, 28 Nov): covb brightness; covt 1 = one colour, the cover's light and dark mapped
      // from the ground through the main ink to the light ink
      if (covt > 0.5) { float l = dot(cc, vec3(0.2126, 0.7152, 0.0722)); cc = l < 0.5 ? mix(gnd, inkB(), l * 2.0) : mix(inkB(), inkA(), l * 2.0 - 1.0); }
      cc = min(vec3(1.0), cc * covb);
      col = v > 0.6 ? (lfoil > 0.5 ? (hl < gF ? inkA() : inkA() * 0.3) : gnd) : cc; }
    // Atmosphere (owner, 28 Nov): a soft linear gradient across the whole background, between the cover's two main
    // colours, on everything outside the quarter-mark circle; inside it the record stays one flat colour.
    if (atmo > 0.5 && col == gnd) { vec2 sp = vec2(G) / res; float rr = length(vec2(G) + 0.5 - res * 0.5);
      if (rr > floor(res.y * 0.47) * 0.93) { float t = clamp((sp.x + 1.0 - sp.y) * 0.5, 0.0, 1.0); col = mix(mix(gnd, inkB(), 0.22), mix(gnd, inkC(), 0.16), t); } }
    return col; }
  // Smoothing (owner, 28 Nov: an option to tighten up the moire and other artifacts of the precision): off, each pixel is
  // shaded once at its centre, exactly as before; on, at four points on a rotated grid inside it, averaged
  void main() { vec2 c = vec2(G) + 0.5; if (aa < 0.5 || length(c - res * 0.5) > floor(res.y * 0.47) * 1.01) { o = vec4(shade(c), 1.0); return; }
    o = vec4((shade(c + vec2(0.125, 0.375)) + shade(c + vec2(0.375, -0.125)) + shade(c + vec2(-0.125, -0.375)) + shade(c + vec2(-0.375, 0.125))) * 0.25, 1.0); }`;

// The spiral's moments are written across their whole lane plus a pixel (was only the line's width, 1 to 3 px at 4 s a
// turn): the show draws the line from this pixel's exact position but reads the moment from the nearest disc pixel, up to
// 0.7 px away through the rotation, so a thin write was missed and hit on alternate frames (measured: 3.1 % of groove
// pixels flipped each frame while turning).
const SPIN_SIM = INST_SIM.replace("uniform float H0,", "uniform float tpt, gmode, ringw, cut, gGen, gWipe, gPh, H0,")
  .replace("fa = a / 6.2831853,", "fa = mod(a - gPh + 12.5663706, 6.2831853) / 6.2831853,")
  .replace("c.g = cen; c.b = lev; c.a = 1.0; }", "c.g = cen; c.b = lev; c.a = gGen; }")
  .replace("    o = c; }", "    if (gWipe > 0.0 && abs(c.a - gWipe) < 0.1) c.a = 0.0;\n    o = c; }").replace(/60\.0/g, "tpt")
  .replace("if (r > R * 0.72 && r < R * 0.9) { bool pass", "if (r > R * 0.72 - 1.0 && r < R * 0.95) { bool pass")
  .replace("float tr = (r - R * 0.72) / (R * 0.18) * 24.0; int k = int(floor(tr)); float f = fract(tr); c.r = f > 0.28 && f < 0.72 && notes[min(k, 23)] > 0.5 ? 1.0 : 0.0;",
           "float r0 = floor(R * 0.72), tp = max(2.0, floor(R * 0.18 / 24.0)), q = floor(r) - r0; c.r = q >= 0.0 && q < tp * 24.0 && notes[min(int(q / tp), 23)] > 0.5 ? 1.0 : 0.0;")
  .replace("if (t >= 0.0 && t <= time && t > time - 0.35 && off < 0.5 + pitch * 0.24)", "if (gmode < 0.5 ? t >= 0.0 && t <= time && t > time - cut && off < pitch * 0.5 + 1.0 : gmode < 1.5 && abs(r - (R0 + R1) * 0.5) < (R0 - R1) * 0.5 * ringw + 1.0 && mod(mod(time, tpt) - fa * tpt + tpt, tpt) < cut)");   // the kept sim, with the groove's seconds a turn as a setting
// The clock. Lathe: the disc is time itself (one turn a minute, the needle always on "now"). Platter: a motor at `rpm`
// that spins up and coasts down with the music, advanced in whole display frames so the strobe can stand still.
const REFRESH = [24, 30, 48, 50, 60, 72, 75, 90, 100, 120, 144, 165, 240];
const NEEDLE = Math.PI / 2;   // needle and comb at three o'clock, where a tonearm rests
// Per-song signature (owner, 27 Nov: "every song should be its own visual signature and dynamic"; board docs/signature-1,
// kept: "Calibrated to the song"): the groove's colour is placed within the song's own brightness range (mean and
// spread over about 8 s), as its width already is, so a dark song uses every colour step as a bright one does.
// ?sigv=0 shows the Lathe as built before (0.3.6), for boards.
const SIGV = +(new URLSearchParams(location.search).get("sigv") ?? 1);
const clamp01 = v => Math.min(1, Math.max(0, v));
const spinExtra = (kind, mode) => (s, o, self, dt) => {
  const H = self.c ? self.c.height : 1080, lathe = kind === "lathe";
  // Lathe: print pitch in device pixels (1 = one dot per screen pixel), and the punch threshold calibrated per song: it
  // drifts slowly (about 10 s to double) toward the set share of punched slots, so loud and quiet passages still differ.
  // Streams (release audit, 28 Nov): a browser stream's length grows every second, and Station's engine reports an untimed
  // source 4 minutes ahead in steps; the spiral's spacing comes from the length, so the groove re-spaced each time it grew.
  // A song whose length grows is drawn as a run of 15-minute records instead, each new one starting as a seamless change.
  if (lathe) { const S = self.strm || (self.strm = {});
    if (S.name !== s.name) Object.assign(S, { name: s.name, d0: s.duration, grow: false });
    if (s.duration > S.d0 + 1) S.grow = true;
    if (S.grow) s = Object.assign(Object.create(s), { duration: 900, time: s.time % 900 }); }
  // a track is its name (a browser stream grows its length every second)
  if (lathe) { const key = s.name; if (self.song !== key) { self.song = key; self.thr = 0.1; self.bpmLock = 0; self.bpmSamples = []; }
    // Turn with the tempo (owner, 27 Nov): one turn every 4, 8 or 16 beats. The tempo is locked once steady (8 s into the
    // song) and held for the song, since a new speed re-maps the whole groove; until then the set seconds a turn apply.
    const beats = [0, 4, 8, 16][o.tempo | 0]; let tpt = o.tpt;
    if (beats) { const bpm = (s.info && s.info.bpm) || (self.I && self.I.bpm) || 0;
      // the engine's tempo flips between readings (measured on The xx, Reunion: 111, 150, 109, 150 within 20 s), so the lock
      // takes the median of every reading in the first 16 s rather than whichever came at 8 s (owner, 27 Nov: no visible effect)
      if (self.bpmSong !== self.song) { self.bpmSong = self.song; self.bpmSamples = []; }
      if (!self.bpmLock && bpm > 0) { self.bpmSamples.push(bpm); if (s.time > 16 && self.bpmSamples.length > 60) { const q = [...self.bpmSamples].sort((x, y) => x - y); self.bpmLock = q[q.length >> 1]; } }
      if (self.bpmLock) tpt = Math.min(60, Math.max(2, 60 / self.bpmLock * beats)); }
    self.tptNow = tpt;
    o = Object.assign({}, o, { pitch: o.pitch * 1080 / H, thr: self.thr, rev: tpt, tpt }); }
  const u = instExtra(mode)(s, o, self, dt), TAU = 2 * Math.PI, now = performance.now(), rd = self.lt ? Math.min(0.1, (now - self.lt) / 1000) : 0; self.lt = now;
  (self.iv = self.iv || []).push(rd || 1 / 60); if (self.iv.length > 120) self.iv.shift();
  const med = [...self.iv].sort((x, y) => x - y)[self.iv.length >> 1], raw = 1 / Math.max(1 / 360, med);
  const f = REFRESH.reduce((b, x) => Math.abs(x - raw) < Math.abs(b - raw) ? x : b, REFRESH[0]);   // the display's own rate, snapped to a standard one
  self.hz = f;
  if (lathe) {
    // Start and stop (owner, 28 Nov: the platter "would slow down to a stop and speed up from the start"; the Lathe had
    // locked the disc to the song clock, so a pause stopped it dead). The groove is placed by song time, so while playing
    // the disc follows the cut position (tgt) with a soft spring; paused, it coasts to a stop over the start and stop time
    // (spinup, 0.8 s as the platter); on play it spins up and catches up with the needle. A new song or a jump of more
    // than a quarter turn (seek, tempo lock) sets it straight, as before.
    const T = Math.max(0.1, o.spinup ?? 0.8), w0 = TAU / o.tpt, nowS = now / 1000;
    // Seamless changes (owner, 28 Nov: "every transition should be seamless"). A new song, a jump in the song, a new turn
    // time or a new inner-groove mode starts a new generation of the groove. The disc keeps turning: the new groove is
    // phased to where the disc is (gPh), so the needle stays on the cut and nothing jumps. The previous generation keeps its
    // own geometry and dissolves into the ground over the colour crossfade (8 s, or the player's crossfade when longer;
    // 2 s for the other changes), then is cleared. Generations alternate 0.6 and 1.0 in the groove's written channel. The
    // needle glides back to the outer edge over 1.5 s.
    // Three generation values cycle (0.55, 0.775, 1.0). A change while the previous groove is still dissolving fades that
    // one out over 1.2 s instead of cutting it (owner, 28 Nov: no exceptions); each generation is cleared by its own value
    // once gone (one per frame).
    const NEXTG = { 0.55: 0.775, 0.775: 1, 1: 0.55 };
    if (self.gen === undefined) Object.assign(self, { gen: 1, ph: 0, oldA: 0, staleA: 0, wipes: [] });
    const songKey = self.song, jump = self.lastT2 !== undefined && Math.abs(s.time - self.lastT2 - (s.playing ? nowS - self.lastNowS : 0)) > 1;
    const change = self.th !== undefined && (self.genSong !== songKey || jump || self.genTpt !== o.tpt || self.genMode !== o.groove || Math.abs((self.genDur ?? s.duration) - s.duration) > 1);
    if (change) {
      if (self.staleAt !== undefined) self.wipes.push(self.staleGen);
      if (self.oldAt !== undefined) Object.assign(self, { staleGen: self.oldGen, staleMode: self.oldMode, staleDur: self.oldDur, staleTpt: self.oldTpt, staleP: self.oldPh, stale0: self.oldA, staleAt: nowS });
      else self.staleAt = undefined;
      const tpO = self.genTpt || o.tpt, turnsO = Math.max(1, Math.ceil((self.genDur || 1) / tpO));
      Object.assign(self, { oldGen: self.gen, oldDur: self.genDur || 1, oldTpt: tpO, oldPh: self.ph, oldMode: self.genMode ?? o.groove, oldAt: nowS, oldA: 1,
        oldD: self.genSong !== songKey ? Math.max(8, +((typeof STV !== "undefined" && STV["system.player_crossfade_s"]) || 0)) : 2,
        nFrom: Math.min(1, (self.lastT2 || 0) / tpO / turnsO), nAt: nowS, gen: NEXTG[self.gen] });
      self.ph = self.th - NEEDLE - TAU * (s.time / o.tpt);
    }
    Object.assign(self, { genSong: songKey, genTpt: o.tpt, genMode: o.groove, genDur: s.duration, lastT2: s.time, lastNowS: nowS });
    if (self.oldAt !== undefined) { const k = Math.min(1, (nowS - self.oldAt) / self.oldD); self.oldA = 1 - k * k * (3 - 2 * k);
      if (k >= 1) { self.wipes.push(self.oldGen); self.oldAt = undefined; self.oldA = 0; } }
    if (self.staleAt !== undefined) { const k = Math.min(1, (nowS - self.staleAt) / 1.2); self.staleA = self.stale0 * (1 - k * k * (3 - 2 * k));
      if (k >= 1) { self.wipes.push(self.staleGen); self.staleAt = undefined; self.staleA = 0; } }
    const wipe = self.wipes.length ? self.wipes.shift() : 0;
    let nf = -1;
    if (self.nAt !== undefined) { const k = Math.min(1, (nowS - self.nAt) / 1.5), turnsN = Math.max(1, Math.ceil((s.duration || 1) / o.tpt)), to = Math.min(1, s.time / o.tpt / turnsN);
      nf = self.nFrom + (to - self.nFrom) * k * k * (3 - 2 * k); if (k >= 1) { self.nAt = undefined; nf = -1; } }
    const tgt = NEEDLE + self.ph + TAU * (s.time / o.tpt);
    if (self.th === undefined) { self.th = tgt; self.w = s.playing ? w0 : 0; }
    const wrap = v => (((v || 0) % TAU) + TAU) % TAU;
    // details on request (owner's decision, 1 Dec): with the names only, the time, tempo and key appear for the first 8 s of
    // a song and while paused, fading in and out over about 0.4 s; the names never move
    { const want = INFO === 1 && (!s.playing || s.time < 8) ? 1 : 0; self.detA = (self.detA || 0) + (want - (self.detA || 0)) * Math.min(1, rd / 0.4);
      if (want === 0 && self.detA < 0.01) self.detA = 0; window.DETON = want > 0 || self.detA > 0; }
    if (self.strm && self.strm.grow) Object.assign(u, { time: s.time, dur: s.duration });
    Object.assign(u, { gGen: self.gen, gWipe: wipe, gPh: wrap(self.ph), oA: self.oldA || 0, oGen: self.oldGen || 0, oDur: self.oldDur || 1, oTpt: self.oldTpt || o.tpt, oPh: wrap(self.oldPh), oMode: self.oldMode ?? 0,
      sA: self.staleA || 0, sGen: self.staleGen || 0, sDur: self.staleDur || 1, sTpt: self.staleTpt || o.tpt, sPh: wrap(self.staleP), sMode: self.staleMode ?? 0, nf });
    // in normal play the disc is locked to the cut; the spring runs only after a pause or a dropped record, until it locks
    if (!s.playing || self.dropFree) { self.free = true; self.freeAt = now; }
    if (self.free) { self.dropFree = false;
      const wt = s.playing ? w0 + Math.max(-w0, Math.min(w0, (tgt - self.th) * 4 / T)) : 0;
      self.w += (wt - self.w) * Math.min(1, rd * 3 / T);
      // a coasting disc stops dead below 0.5 % of its speed (an exponential coast never quite stops: one flip in the still-picture check)
      if (!s.playing && self.w < w0 * 0.005) self.w = 0;
      self.th += self.w * rd; }
    // in play the disc turns at its own steady speed and leans 8 % a frame toward the cut: the song clock is interpolated
    // between engine frames and can tick back a hair, which a disc set straight to it showed as jitter (measured 28 Nov)
    // never backwards (30 Nov: a backwards step made the outer ring's sweep wrap the whole circle, rewriting it full or
    // empty in one frame): when ahead of the cut the disc slows, down to a quarter of its speed, and lets the song catch up
    else { self.w = w0; self.th += Math.max(w0 * rd * 0.25, w0 * rd + (tgt - self.th - w0 * rd) * 0.08); }
    // back on the needle (within half a degree, at speed): locked to the cut again, so the new groove sits under it
    // (or after 3 s free while playing, so uneven frames can never leave it hunting)
    if (self.free && s.playing && ((Math.abs(tgt - self.th) < TAU / 720 && Math.abs(self.w - w0) < w0 * 0.05) || now - self.freeAt > 3000)) { self.w = w0; self.free = false; }
    self.rot = ((self.th % TAU) + TAU) % TAU;
    // the measured checks read each drawn frame's own time and angle (measure.js)
    if (window.__trace) window.__trace.push(now, self.th, TAU / o.tpt), window.__trace2 && window.__trace2.push({ t: +s.time.toFixed(4), tgt: +tgt.toFixed(4), th: +self.th.toFixed(4), rd: +(rd * 1000).toFixed(2), free: !!self.free, gen: self.gen, oA: +(self.oldA || 0).toFixed(3), name: (s.name || '').slice(7, 14) });
    // The groove's width follows loudness calibrated to this song (owner, 27 Nov: the inner ring sat solid on loud music):
    // the level is placed within the song's own range, learned as it plays (mean and spread over about 8 s, faster in the
    // first 4 s), so a loud song uses the whole width range as a quiet one does.
    { const lv = u.lev, a = Math.min(1, rd / (s.time < 4 ? 1 : 8)); if (self.lvSong !== self.song) { self.lvSong = self.song; self.lvM = lv; self.lvV = 0.01; }
      self.lvM += (lv - self.lvM) * a; self.lvV += ((lv - self.lvM) ** 2 - self.lvV) * a; u.lev = Math.min(1, Math.max(0, 0.5 + (lv - self.lvM) / (2.5 * Math.sqrt(Math.max(1e-4, self.lvV))))); }
    if (SIGV > 0) { const c = u.cen, a = Math.min(1, rd / (s.time < 4 ? 1 : 8));
      if (self.cnSong !== self.song) { self.cnSong = self.song; self.cnM = c; self.cnV = 0.002; }
      self.cnM += (c - self.cnM) * a; self.cnV += ((c - self.cnM) ** 2 - self.cnV) * a;
      u.cen = clamp01(0.5 + (c - self.cnM) / (2.5 * Math.sqrt(Math.max(1e-5, self.cnV)))); }
  const held = u.notes.reduce((a, v) => a + v, 0) / u.notes.length; if (dt > 0) self.thr = Math.min(0.5, Math.max(0.005, self.thr * Math.exp(0.3 * (held - o.busy) * rd))); }
  else { const frames = Math.round(rd * f), tgt = s.playing ? o.rpm / 60 * TAU : 0, k = Math.min(1, 3 / (f * Math.max(0.05, o.spinup)));
    self.w = self.w ?? tgt; for (let i = 0; i < frames; i++) { self.w += (tgt - self.w) * k; self.rot = ((self.rot || 0) + self.w * speed / f) % TAU; } self.rot = self.rot || 0; }
  const Hs = ((self.rot - NEEDLE) % TAU + TAU) % TAU; let H0 = self.Hs ?? Hs; self.Hs = Hs;
  // the outer ring punches the strip the disc turned past this frame; a backwards step or one over half a turn punches nothing
  if (((Hs - H0) % TAU + TAU) % TAU > Math.PI) H0 = Hs;   // the comb punches where the room's head is
  const N = o.strobe ? Math.round(f * 60 / Math.max(1, o.rpm)) : 0; self.N = N;
  if (lathe) COVM = o.cover ? 1 : 0;
  return Object.assign(u, { detA: lathe ? self.detA || 0 : 0, lfoil: lathe ? o.lfoil || 0 : 0, lab: lathe ? o.lab || 0 : 0, labt: lathe ? o.labt || 0 : 0, aa: lathe ? o.aa || 0 : 0, ssel: lathe ? o.sink || 0 : 0, covb: lathe ? o.covb ?? 1 : 1, covt: lathe ? o.covt || 0 : 0, atmo: lathe ? o.atmo || 0 : 0, sfin: lathe ? o.sfin || 0 : 0, covM: lathe ? COVM : 0, covD: self.covD || 0, H0, H1: Hs, rot: self.rot, nA: NEEDLE, strobeN: N, nowMark: lathe ? 1 : 0, cut: lathe ? Math.max(1.5 / 120, dt * 1.6) : 0.35, tpt: lathe ? o.tpt : 60, gmode: lathe ? o.groove : 0, ringw: lathe ? o.ringw : 1, foil: lathe ? (o.finish >= 2 ? 1 : 0) : mode === "record" ? 1 : 0, mode: lathe ? (o.finish === 1 || o.finish === 3 ? 1 : 0) : mode === "record" ? 1 : 0 });   // the Lathe's finish (setting): groove lit as vinyl for 1 and 3, foil label for 2 and 3
};
// colour and label options (boards colour-1 and cover-5, all kept 28 Nov); a board can still set them in the URL
const CQ = new URLSearchParams(location.search), cq = (k, d) => CQ.has(k) ? +CQ.get(k) : d;
const LATHE_OPTS = [["lfoil", "Label text foil: off 0, on 1", 0, 1, 1, cq("lfoil", 0)], ["labt", "Label text: cut to the ground 0, in the centre colour 1", 0, 1, 1, cq("labt", 0)], ["aa", "Smoothing: off 0, on 1", 0, 1, 1, cq("aa", 0)], ["lab", "Paper label: plain 0, darker centre 1, lighter centre 2, centre and rule 3, two tones 4, colour centre 5", 0, 5, 1, cq("lab", 0)], ["cmode", "Colours: as the cover 0, one hue 1, colour ground 2, subtle colour ground 3", 0, 3, 1, cq("cmode", 0)], ["atmo", "Atmosphere: off 0, linear gradient 1", 0, 1, 1, cq("atmo", 0)], ["sink", "Score ink: light 0, main colour 1, second colour 2", 0, 2, 1, cq("ssel", 0)], ["covb", "Cover label brightness", 0.3, 1.5, 0.05, cq("covb", 1)], ["covt", "Cover label: full colour 0, one colour 1", 0, 1, 1, cq("covt", 0)], ["spinup", "Start and stop time (s)", 0.1, 4, 0.1, 0.8], ["cover", "Label: paper 0 or the cover 1", 0, 1, 1, +(new URLSearchParams(location.search).get("cov") || 0) ? 1 : 0], ["sfin", "Score finish: as kept 0, record bowtie 1", 0, 1, 1, +(new URLSearchParams(location.search).get("sfin") || 0)], ["tempo", "Turn with the tempo: off 0, 4 / 8 / 16 beats a turn 1 to 3", 0, 3, 1, 0], ["finish", "Finish: as kept 0, record groove 1, foil label 2, full finish 3", 0, 3, 1, 0], ["groove", "Inner ring: spiral 0, renewing ring 1, off 2 (key G)", 0, 2, 1, 0], ["ringw", "Renewing ring: width (share of the groove band)", 0.05, 1, 0.01, 0.2], ["tpt", "Seconds a turn (disc, groove and score)", 4, 60, 1, 4], ["busy", "Score: share of slots punched (threshold calibrates per song)", 0.05, 0.6, 0.01, 0.25], ["pitch", "Print pitch (device pixels)", 1, 4, 1, 1], ["palette", "Colours: fixed inks 0 or the cover's 1 (key K)", 0, 1, 1, 1]];
const SPIN_OPTS = [["rpm", "Platter speed (rpm)", 16, 78, 0.01, 33.33], ["spinup", "Start and stop time (s)", 0.1, 4, 0.1, 0.8], ["strobe", "Strobe dots on the rim", 0, 1, 1, 0]];
const spinStatus = function () { return this.hz ? this.hz + " Hz display" + (this.N ? " · " + this.N + " strobe dots" : "") : ""; };
DEMOS.length = 0; DEMOS.push(
  TS({ name: "Lathe", rule: "on or off, the cover's colours or round 2's inks", opts: LATHE_OPTS, status: function () { return spinStatus.call(this) + (this.thr ? " · punch threshold " + this.thr.toFixed(3) : "") + (this.bpmLock ? " · " + Math.round(this.bpmLock) + " BPM, a turn " + this.tptNow.toFixed(2) + " s" : ""); },
    what: "The Instrument as a lathe, kept (26 Nov). The whole disc (score, groove and label) turns clockwise under a needle that stays at three o'clock, by default once every 4 seconds. The groove is cut at the same rate, so the needle is always on now and the song so far winds out from under it as a tight spiral, like a record being cut. The comb that punches the score sits on the same line; its threshold calibrates itself to each song so the score stays busy but not solid. One dot is one screen pixel. The bezel stays still.",
    try: ["Watch the groove come out from under the needle.", "Seconds a turn: 4 is the owner's setting; 60 is the slow original.", "Change songs: the punch threshold (in the readout) resets to 0.1 and settles in about 10 s; Share of slots punched sets how busy the score is."],
    spec: [["Rotation", "Seconds a turn (4 by default), clockwise; disc angle = time / seconds a turn, so the needle is always on now"], ["Groove", "Cut at the same seconds a turn: a 3-minute song is 45 turns between 69 % and 41 % of the radius"], ["Needle and comb", "Fixed at three o'clock; the needle moves inward one groove pitch per turn"], ["Score", "Holds the last turn; punch threshold per song: multiplied by e^(0.3 × (share punched − target) × s), from 0.1, within 0.005 to 0.5"], ["Pixels", "Print pitch in device pixels (1 = one dot per screen pixel); every disc pixel is taken from the nearest disc pixel, no blending"]] },
    { sim: SPIN_SIM, show: SPIN_SHOW }, spinExtra("lathe", "all")),
  TS({ name: "Platter, 33⅓", rule: "on or off, the cover's colours or round 2's inks", opts: [...INST_OPTS, ...SPIN_OPTS], status: spinStatus,
    what: "The Instrument on a turntable platter. The disc turns at 33⅓ like a record: the groove, the punched score and the printed label all go round, while the needle stays at three o'clock and creeps inward through the song. It spins up when the music starts and coasts to a stop when it pauses, like a platter with weight. The groove's dye stays (the song so far as colour), so the colour bands go round with it.",
    try: ["Pause and play: watch it coast down and spin up (Start and stop time sets how heavy it is).", "Try 0.2× playback: the spin slows with it.", "Look closely at the label print in motion: does it shimmer at your screen's rate?"],
    spec: [["Rotation", "33⅓ rpm (1.8 s a turn), clockwise; advanced in whole display frames"], ["Start and stop", "Speed eases to its target over the set time (0.8 s by default, a direct-drive deck)"], ["Needle", "Fixed at three o'clock at the groove's now-radius; the comb on the same line"], ["Score", "Holds the last turn (1.8 s): a music box that keeps replaying its newest bar"], ["Pixels", "Nearest disc pixel; at 4K the rim moves about 30 px a frame at 120 Hz"]] },
    { sim: SPIN_SIM, show: SPIN_SHOW }, spinExtra("platter", "all")),
  TS({ name: "Platter, record finish and strobe", rule: "on or off, the cover's colours or round 2's inks", opts: [...INST_OPTS, ...SPIN_OPTS.map(x => x[0] === "strobe" ? [...x.slice(0, 5), 1] : x)], status: spinStatus,
    what: "The record-finish Instrument spinning at 33⅓. The groove's facets turn but the two lamps do not, so the bowtie highlight stands still while the record moves through it: the thing you watch on a real deck. The label is foil and glints as it passes the lamp. On the platter rim a row of strobe dots, as on a turntable's speed strobe: their number is set from the screen's own refresh rate, so at exactly 33⅓ each dot lands where the last one was and the row stands still. If the speed or the frame rate slips, the row crawls.",
    try: ["Watch the highlight hold still while the record turns under it.", "Find the strobe row on the rim: it stands still. Change the platter speed by 0.1 rpm and it starts to crawl.", "Anything that drops a frame makes the strobe jump: it is also a frame-rate meter."],
    spec: [["Rotation", "33⅓ rpm, clockwise, whole display frames"], ["Highlights", "Two bowties fixed in the room (as Instrument, record finish)"], ["Strobe", "Dots = refresh rate × 60 / rpm (216 at 120 Hz, 259 at 144 Hz); one print pitch square each, at 91.5 % of the radius"], ["Label", "Foil print, glint fixed in the room"], ["Pixels", "Nearest disc pixel"]] },
    { sim: SPIN_SIM, show: SPIN_SHOW }, spinExtra("platter", "record")));
// the Lathe never clears its drawing when the clock goes back: a song change or a jump is a new generation (spinExtra)
DEMOS[0].keep = true;

// Keys (owner, 26 Nov): K switches the cover's colours on and off; G steps the inner ring: spiral, renewing ring, off, spiral.
addEventListener("keydown", e => { if (/TEXTAREA|INPUT/.test(e.target.tagName) && e.target.type !== "range") return;
  const k = e.key.toLowerCase(), set = (id, v) => { if (!(id in opts[cur])) return; opts[cur][id] = v; const inp = document.getElementById("o-" + cur + "-" + id); if (inp) { inp.value = v; inp.nextSibling.textContent = v; } };
  if (k === "k") set("palette", opts[cur].palette ? 0 : 1); else if (k === "g") set("groove", ((opts[cur].groove || 0) + 1) % 3); else return; if (cur === 0) latheChanged(k === "k" ? "palette" : "groove"); });

// Label information (owner, 26 Nov: "almost too much movement and information to process passively"). Key I steps it:
// title and artist only (start), nothing, everything as kept (times, tempo, key, chord), and back.
let INFO = +(new URLSearchParams(location.search).get("info") ?? 1), self_fit = null; const instMaskAll = instMask;
// the details, drawn into the mask's second layer (G.b), in the full label's places: the elapsed time above the spindle,
// the time left and the tempo, and the key, below it
const detailsInto = (G, I, W, H, P) => { const cx = W / 2 / P, cy = H / 2 / P, R = Math.floor(H * 0.47) / P, RL = R * 0.38, cap = Math.max(5, Math.round(RL * 0.09));
  const a = G.a; G.b = G.b || new Uint8Array(a.length); G.a = G.b;
  try { const t = fmt(I.elapsed), m = Math.max(2, Math.min(5, Math.floor(RL * 1.1 / figPat(t).w))); G.figs(t, Math.round(cx - figW(t, m) / 2), Math.round(cy - RL * 0.12 - 7 * m), m, false);
    const s1 = michPat(fmt(-I.remaining) + "   " + (I.bpm ? Math.round(I.bpm) + " BPM" : ""), Math.max(4, cap - 3), 1), s2 = michPat(I.key || "", Math.max(4, cap - 3), 1);
    G.put(s1, Math.round(cx - s1.w / 2), Math.round(cy + RL * 0.14), 1); if (I.key) G.put(s2, Math.round(cx - s2.w / 2), Math.round(cy + RL * 0.14 + s1.h + 3), 1); } finally { G.a = a; } };
instMask = function (G, I, W, H, P) { if (INFO > 1) return instMaskAll(G, I, W, H, P); const cx = W / 2 / P, cy = H / 2 / P, R = Math.floor(H * 0.47) / P, cols = G.c;
  for (let k = 0; k < 60; k++) { const a = k / 60 * 2 * Math.PI, big = k % 5 === 0; for (let q = 0; q < (big ? 6 : 3); q++) { const rr = R * 0.995 - q; G.a[Math.round(cy - Math.cos(a) * rr) * cols + Math.round(cx + Math.sin(a) * rr)] = 2; } }
  [["0", 0], ["15", 0.25], ["30", 0.5], ["45", 0.75]].forEach(([t, f]) => { const a = f * 2 * Math.PI, rr = R * 0.955, w = figW(t, 2); G.figs(t, Math.round(cx + Math.sin(a) * rr - w / 2), Math.round(cy - Math.cos(a) * rr - 7), 2, false); });
  if (!INFO) return;
  // Title on the top arc, artist on the bottom (owner, 26 Nov). Both keep their size unless they would meet; then both
  // shrink together, one pixel of letter height at a time, to 4 and 3 pixels (owner, 28 Nov: "only permissible if the song
  // title or artist name is overlapping"); only past that is the artist shortened, then the title.
  // Both lines share one centre line, halfway between the label's edge and the centre circle (0.66 of the label radius,
  // as the shader draws it), so the space above and below the type is the same (owner, 28 Nov: the two lines sat on
  // different radii and crossed). Each pattern carries headroom above its capitals, so a line is placed by the centre of
  // its capitals, not of its pattern.
  const RL = R * 0.38, RM = RL * (1 + 0.66) / 2, C = 2 * Math.PI * RM, cap0 = Math.max(5, Math.round(RL * 0.09)), gap = cap0 * 2;
  const capOff = P => { if (P.inkC === undefined) { let lo = P.h, hi = -1; for (let j = 0; j < P.h; j++) for (let i = 0; i < P.w; i++) if (P.a[j * P.w + i] === 2) { lo = Math.min(lo, j); hi = Math.max(hi, j); break; }
    P.inkC = hi < 0 ? P.h / 2 : (lo + hi) / 2; } return P.inkC + 0.5 - P.h / 2; };   // the middle of the letters' actual ink
  let cap = cap0, ca = Math.max(4, cap0 - 2), pt = michPat(I.title, cap, 1), pa = michPat(I.artist, ca, 1);
  const fits = () => pt.w + pa.w + 2 * gap <= C;
  if (!fits()) { cap = Math.max(4, Math.floor(cap0 * (C - 2 * gap) / (pt.w + pa.w))); ca = Math.max(3, cap - 2); pt = michPat(I.title, cap, 1); pa = michPat(I.artist, ca, 1);
    while (!fits() && cap > 4) { cap--; ca = Math.max(3, cap - 2); pt = michPat(I.title, cap, 1); pa = michPat(I.artist, ca, 1); } }
  if (!fits()) { if (pt.w > C * 0.6) pt = arcFit(I.title, cap, C * 0.6); pa = arcFit(I.artist, ca, Math.max(cap * 4, C - pt.w - 2 * gap)); }
  self_fit = { cap, ca, title_w: pt.w, artist_w: pa.w, room: Math.round(C - 2 * gap) };
  G.arc(pt, cx, cy, RM + capOff(pt), 0, 1, false); G.arc(pa, cx, cy, RM - capOff(pa), Math.PI, 1, true);
  if (INFO === 1 && window.DETON) detailsInto(G, I, W, H, P);
};
addEventListener("keydown", e => { if (/TEXTAREA|INPUT/.test(e.target.tagName) && e.target.type !== "range") return; if (e.key.toLowerCase() === "i") { INFO = (INFO + 2) % 3; FONTREV++; latheChanged("info"); } });

// Settings (owner, 26 Nov: "both"). Served by Station: the Lathe's settings are Station's parameters (registry group
// "lathe", shown in Station's panel); the face follows them live over /ws and writes back what its keys and sliders change.
// On claude.ai: the board keeps them in its own database, where Claude reads them.
const LABELS = ["none", "names", "all"], GROOVES = ["spiral", "ring", "off"];
const LATHE_IDS = { lfoil: "lathe.label_foil", lab: "lathe.paper_label", labt: "lathe.label_text_colour", aa: "lathe.smoothing", cmode: "lathe.colour_mode", atmo: "lathe.atmosphere", sink: "lathe.score_ink", covb: "lathe.cover_brightness", covt: "lathe.cover_tone", spinup: "lathe.spinup_s", tpt: "lathe.turn_s", groove: "lathe.groove", ringw: "lathe.ring_width", busy: "lathe.busy", pitch: "lathe.pitch_px", palette: "lathe.cover_colours", info: "lathe.label", black: "lathe.true_black", finish: "lathe.finish", tempo: "lathe.tempo_turn", sfin: "lathe.score_finish", cover: "lathe.cover_label" };
const FINISHES = ["kept", "groove", "foil", "full"], SFINS = ["kept", "bowtie"], COVERS = ["paper", "cover"], TEMPOS = ["off", "4", "8", "16"];
const LABS = ["plain", "darker_centre", "lighter_centre", "rule", "two_tones", "colour_centre"], LTEXT = ["ground", "centre"];
const CMODES = ["cover", "one_hue", "colour_ground", "subtle_ground"], SINKS = ["light", "main", "second"], CTONES = ["full", "one_colour"];
const toParam = (k, v) => k === "lfoil" ? !!v : k === "lab" ? LABS[v] : k === "labt" ? LTEXT[v] : k === "aa" ? !!v : k === "cmode" ? CMODES[v] : k === "sink" ? SINKS[v] : k === "covt" ? CTONES[v] : k === "atmo" ? !!v : k === "cover" ? COVERS[v] : k === "sfin" ? SFINS[v] : k === "tempo" ? TEMPOS[v] : k === "finish" ? FINISHES[v] : k === "black" ? !!v : k === "groove" ? GROOVES[v] : k === "palette" ? !!v : k === "info" ? LABELS[v] : v;
const fromParam = (k, v) => k === "lfoil" ? (v ? 1 : 0) : k === "lab" ? Math.max(0, LABS.indexOf(String(v))) : k === "labt" ? Math.max(0, LTEXT.indexOf(String(v))) : k === "aa" ? (v ? 1 : 0) : k === "cmode" ? Math.max(0, CMODES.indexOf(String(v))) : k === "sink" ? Math.max(0, SINKS.indexOf(String(v))) : k === "covt" ? Math.max(0, CTONES.indexOf(String(v))) : k === "atmo" ? (v ? 1 : 0) : k === "cover" ? Math.max(0, COVERS.indexOf(String(v))) : k === "sfin" ? Math.max(0, SFINS.indexOf(String(v))) : k === "tempo" ? Math.max(0, TEMPOS.indexOf(String(v))) : k === "finish" ? Math.max(0, FINISHES.indexOf(v)) : k === "black" ? !!v : k === "groove" ? Math.max(0, GROOVES.indexOf(v)) : k === "palette" ? (v ? 1 : 0) : k === "info" ? Math.max(0, LABELS.indexOf(v)) : +v;
const latheVal = k => k === "info" ? INFO : k === "black" ? BLACK : opts[0][k];
const latheNow = () => Object.fromEntries(Object.entries(LATHE_IDS).map(([k, id]) => [id, toParam(k, latheVal(k))]));
function latheApply(values) {
  // Station-wide settings the face uses (the Dial's Station page, room dimming) follow live too
  if (typeof STV !== "undefined") { for (const id in values) if (id in STV) STV[id] = values[id]; if (typeof SHEET !== "undefined") SHEET.dirty = true; }
  for (const [k, id] of Object.entries(LATHE_IDS)) { if (!(id in values)) continue; const v = fromParam(k, values[id]);
    if (k === "info") { if (INFO !== v) { INFO = v; FONTREV++; } continue; }
    if (k === "black") { if (BLACK !== v) setBlk(v); continue; }
    opts[0][k] = v; const inp = document.getElementById("o-0-" + k); if (inp) { inp.value = v; inp.nextSibling.textContent = v; } } }
let latheDb = null, latheSave = 0;
function latheChanged(k) {
  if (location.port === "47800") { const id = LATHE_IDS[k]; if (id) fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "set", id, value: toParam(k, latheVal(k)) }) }).catch(() => {}); }
  if (latheDb) { clearTimeout(latheSave); latheSave = setTimeout(() => latheDb.doc("settings/lathe").set({ values: latheNow(), at: new Date().toISOString() }).catch(() => {}), 600); } }
document.addEventListener("input", e => { const m = /^o-0-(\w+)$/.exec(e.target.id || ""); if (m && cur === 0) latheChanged(m[1]); });
if (location.port === "47800") { const go = () => { const ws = new WebSocket("ws://" + location.host + "/ws");
    ws.onmessage = m => { try { const x = JSON.parse(m.data); if (x.type === "hello") latheApply(x.bootstrap.values); else if (x.type === "params") latheApply(x.values); } catch (e) {} };
    ws.onclose = () => setTimeout(go, 1000); }; go(); }
else (async () => { try { latheDb = window.claude && await window.claude.use("db"); if (!latheDb) return; const d = await latheDb.doc("settings/lathe").get(); if (d.exists && d.data().values) latheApply(d.data().values); } catch (e) {} })();
// The ground defaults to the dark grey (owner, 26 Nov: "a nice atmosphere"); B still switches true black, and is saved.
setTimeout(() => { if (typeof setBlk === "function" && BLACK) setBlk(false); }, 0);
addEventListener("keydown", e => { if (e.key.toLowerCase() === "b" && !/TEXTAREA|INPUT/.test(e.target.tagName)) setTimeout(() => latheChanged("black"), 0); });

// The evening view (milestone step 5): the Evening board's "Evening rings", exactly as kept (docs/dots-10/i2.js), as a
// fourth study. Served by Station, its tracks are the engine's evening (/api/evening, kept on disk across restarts)
// instead of this browser's storage. E switches between the Lathe and the evening.
DEMOS.push(EVENING_RINGS);
if (location.port === "47800") { const eve0 = eveUpdate; let eng = [], at = -1e9;
  eveUpdate = (s, dt, demo) => { if (demo || s.source !== "live") return eve0(s, dt, demo);
    if (performance.now() - at > 2000) { at = performance.now(); fetch("/api/evening").then(r => r.json()).then(e => { eng = e.tracks || []; EVENING_RINGS.drawn = 0; })   /* redraw on new data, also while paused */.catch(() => {}); }
    return eng; }; }
addEventListener("keydown", e => { if (/TEXTAREA|INPUT/.test(e.target.tagName) || e.key.toLowerCase() !== "e") return; show(cur === DEMOS.length - 1 ? 0 : DEMOS.length - 1); });

// Step 6 (measured on the TV: 22.5 fps, 64 ms of script a frame): the label's dot mask was rebuilt and uploaded almost
// every frame, because its cache key held values the label never shows (loudness, stereo correlation, progress), and
// at one dot per pixel the mask is the whole 3840 x 2160 screen. Key it on what the label shows: the names, plus time,
// tempo, key and chord only when the label shows everything (I).
const upMask0 = upMask;
upMask = (self, cols, rows, I, build, extraKey) => {
  const all = INFO > 1 || (INFO === 1 && !!window.DETON), k = { det: INFO === 1 && !!window.DETON, ...I, db: 0, corr: 0, pct: 0, listened: 0, tracks: 0, app: "", device: "", rate: 0, bits: 0,
    elapsed: all ? Math.floor(I.elapsed) : 0, remaining: all ? Math.floor(I.remaining) : 0, bpm: all ? Math.round(I.bpm || 0) : 0, key: all ? I.key : "", chord: "" };   // the chord is no longer printed, so it never rebuilds the mask
  return upMask0(self, cols, rows, k, build, extraKey);
};

// The cover as the label (owner, 27 Nov: "the actual album artwork, pixel per pixel"): Lathe setting Label: cover
// (lathe.cover_label), or ?cov=1 on boards. The cover (Station's /art, or a recorded song's ?art=) is resized once per
// song to half the label's diameter, one texel per 2 x 2 cell of dots, in full colour.
let COVM = +(new URLSearchParams(location.search).get("cov") || 0) ? 1 : 0;
const LCOV = { key: "", src: "", img: null, D: 0, cv: null };
function labelCover(D) {   // D: the label diameter in device pixels
  // the source: a recorded song's cover (?art=), or live, the cover colour.js re-fetches on every track change (albumCanvas,
  // keyed by its content hash artKey). 27 Nov: the old live source was /art?<cover name>, but that name is always
  // "Album cover", so the label never changed with the song.
  const arg = window.ARTSRC || new URLSearchParams(location.search).get("art");
  let src;
  if (arg) {
    src = arg;
    if (LCOV.src !== src) { LCOV.src = src; LCOV.img = null; LCOV.cv = null; const im = new Image(); im.onload = () => { if (LCOV.src === src) LCOV.img = { im, w: im.naturalWidth, h: im.naturalHeight }; }; im.src = src; }
  } else {
    if (typeof albumCanvas === "undefined" || !albumCanvas) return null;
    src = "live:" + artKey;
    if (LCOV.src !== src) { LCOV.src = src; LCOV.img = { im: albumCanvas, w: albumCanvas.width, h: albumCanvas.height }; LCOV.cv = null; }
  }
  if (!LCOV.img) return null;
  const key = src + "|" + D;
  if (LCOV.key === key && LCOV.cv) return LCOV.cv;
  // centre-crop the cover to a square, then resize once to D / 2 x D / 2 with high-quality smoothing
  D = D / 2;
  const { im, w, h } = LCOV.img, s = Math.min(w, h), c = Object.assign(document.createElement("canvas"), { width: D, height: D }), x = c.getContext("2d");
  x.imageSmoothingEnabled = true; x.imageSmoothingQuality = "high"; x.drawImage(im, (w - s) / 2, (h - s) / 2, s, s, 0, 0, D, D);
  LCOV.key = key; LCOV.cv = c; return c;
}
{
  const mwc0 = maskWithCover;
  maskWithCover = G => { const m = mwc0(G), cv = LCOV.cv; if (!cv) return m;
    const c = Object.assign(document.createElement("canvas"), { width: Math.max(m.width, cv.width), height: m.height + cv.height }), x = c.getContext("2d");
    x.drawImage(m, 0, 0); x.drawImage(cv, 0, m.height); return c; };
  const upM = upMask;
  upMask = (self, cols, rows, I, build, extraKey = "") => { const H = self.c ? self.c.height : 1080, R = Math.floor(H * 0.47), D = 2 * Math.ceil(R * 0.38);
    const cv = COVM ? labelCover(D) : null; self.covD = cv ? D : 0; return upM(self, cols, rows, I, build, extraKey + (cv ? LCOV.key : "")); };
}
// The mask as raw pixels, given to the renderer row by row (lib.js setImg): type mask rows (red 255 ink, 64 ghost; green
// 255 the second layer), then the 8 x 8 cover, then the label cover. 28 Nov: the old way drew all 8.3 million cells
// through a 2D canvas and stalled the song change for up to 472 ms.
let C8K = "", C8 = null;
const cover8 = () => { const im = coverImg(); if (!(im.complete && im.naturalWidth)) return null;
  if (C8K !== COVER.map) { const c = Object.assign(document.createElement("canvas"), { width: 8, height: 8 }), x = c.getContext("2d", { willReadFrequently: true }); x.imageSmoothingEnabled = false; x.drawImage(im, 0, 0, 8, 8); C8 = x.getImageData(0, 0, 8, 8).data; C8K = COVER.map; }
  return C8; };
maskWithCover = G => {
  const cv = LCOV.cv, c8 = cover8(), lab = cv ? cv.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, cv.width, cv.height).data : null;
  const W = Math.max(8, G.c, cv ? cv.width : 0), Hh = G.r + 8 + (cv ? cv.height : 0), A = G.a, B = G.b, C = G.c;
  return { w: W, h: Hh, band: 64, rowsAt(r0, n) { const out = new Uint8Array(W * n * 4), o = new Uint32Array(out.buffer); o.fill(0xFF000000);
    for (let j = r0; j < r0 + n; j++) { const q0 = (j - r0) * W;
      if (j < G.r) { const k0 = j * C; for (let i = 0; i < C; i++) { const v = A[k0 + i], g = B && B[k0 + i] === 2; if (v || g) o[q0 + i] = 0xFF000000 | (v === 2 ? 255 : v === 1 ? 64 : 0) | (g ? 0xFF00 : 0); } }
      else if (j < G.r + 8) { if (c8) for (let i = 0; i < 8; i++) { const s = ((j - G.r) * 8 + i) * 4; o[q0 + i] = 0xFF000000 | c8[s] | (c8[s + 1] << 8) | (c8[s + 2] << 16); } }
      else if (lab) { const y = j - G.r - 8, w = cv.width; for (let i = 0; i < w; i++) { const s = (y * w + i) * 4; o[q0 + i] = 0xFF000000 | lab[s] | (lab[s + 1] << 8) | (lab[s + 2] << 16); } } }
    return out; } };
};
