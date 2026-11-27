// Round 3, board 3: hybrids. Each crosses two kept studies, in the cover's colours.
const rms = a => { let s = 0; for (let i = 0; i < a.length; i += 4) s += a[i] * a[i]; return Math.sqrt(s / (a.length / 4)); };
const DEMOS = [
  CS({ name: "Ripple tank", rule: "on or off, the cover's colours",
    opts: [["levels", "Line sensitivity", 2, 60, 1, 8], ["pitchHz", "Ripples a second", 1, 12, 0.5, 4], ["damp", "Calm-down", 0.98, 0.9995, 0.0005, 0.996], CELL],
    what: "The stereo image as water. Two points disturb a still surface: the left one moves with the loudness of the left channel, the right one with the right. Their rings spread, cross and cancel, exactly as waves do, and the picture is the contour lines of that surface. A centred mono sound gives a symmetric pattern with still lines down the middle; anything panned to one side tips it over. When the music stops, the water goes flat and the screen goes black.",
    try: ["Find a track with hard left and right panning, then a mono one, and compare the patterns.", "Pause the music: the rings run out to the edges and the screen empties.", "Line sensitivity 4 shows only the strongest crests; 40 draws every ripple."],
    spec: [["Surface", "The wave equation on the pixel grid, 240 steps a second, with an absorbing rim so nothing bounces back"], ["Sources", "At 30 % and 70 % of the width; strength = that channel's loudness, rate = the slider"], ["Lines", "Lit where the height crosses a level between a pixel and its neighbour; colour from the height"], ["Built on", "Phosphor scope (stereo) and Contour map (lines), both kept"]] },
  { cell: "cell", float: true,
    sim: `uniform float damp, sL, sR;
    void main() { if (init > 0.5) { o = vec4(0.0); return; } vec4 c = old(ivec2(0)); float u = c.r;
      float lap = old(ivec2(1, 0)).r + old(ivec2(-1, 0)).r + old(ivec2(0, 1)).r + old(ivec2(0, -1)).r - 4.0 * u, nu = u + (u - c.g) * damp + 0.24 * lap;
      vec2 p = vec2(G) + 0.5; float e = min(min(p.x, sres.x - p.x), min(p.y, sres.y - p.y)); nu *= 0.93 + 0.07 * smoothstep(0.0, 48.0, e);
      if (length(p - sres * vec2(0.3, 0.5)) < 2.5) nu += sL; if (length(p - sres * vec2(0.7, 0.5)) < 2.5) nu += sR;
      o = vec4(nu, u, 0.0, 1.0); }`,
    show: `uniform float cell, levels;
    void main() { ivec2 g = G / int(cell); float a = floor(texelFetch(prev, g, 0).r * levels + 0.5), b = floor(texelFetch(prev, g + ivec2(1, 0), 0).r * levels + 0.5), c = floor(texelFetch(prev, g + ivec2(0, 1), 0).r * levels + 0.5);
      o = vec4(a != b || a != c ? pick(abs(a) / 5.0, hash(g)) : gnd, 1.0); }` },
  (s, o, self, dt) => { self.ph = ((self.ph || 0) + dt * o.pitchHz * 6.2831853) % 6.2831853; const w = Math.sin(self.ph) * 0.9; return { sL: w * rms(s.L), sR: w * rms(s.R) }; }, stepper(240)),

  CS({ name: "Frosted side", rule: "on or off, the cover's colours",
    opts: [["rate", "Growth", 0.05, 1, 0.01, 0.5], ["turn", "Wander and fork", 0, 1, 0.01, 0.3], ["branch", "Side shoots", 0, 0.05, 0.0005, 0.006], CELL],
    what: "A record that ices over as it plays. Frost starts at the edge of the label and can only grow outward as far as the song has got, so the frosted area is the part of the side you have heard, and at the end of the track the whole side is covered. As in Mineral frost, each pixel keeps the colour of how loud the music was when it froze, so the finished side is a ring-by-ring picture of the song's dynamics. A thin dotted ring marks now.",
    try: ["Let a whole track play. At the end you have that song's own pressing; the next track starts a clean side in its cover's colours.", "Use Replay and the generated track to watch a full side form.", "Wander and fork at 0 gives straight needles; at 0.6 dense fern."],
    spec: [["Limit", "Frost may grow only between the label and a ring whose radius is the position in the song"], ["Colour", "Loudness (0.6 s average) at the moment each pixel froze, in four steps"], ["Rule", "Round 2's frost, seeded on the label's edge"], ["Built on", "Frost and Sequin record (both kept), with Whole-song spiral's idea of the side as the song"]] },
  { cell: "cell", sim: FROST,
    show: `uniform float cell, prog;
    void main() { ivec2 g = G / int(cell); vec4 c = texelFetch(prev, g, 0); vec2 d = vec2(g) + 0.5 - sres * 0.5; float r = length(d), R = floor(sres.y * 0.47); vec3 col = gnd;
      if (c.r > 0.5) col = c.g > 0.02 ? kl : stop(int(c.a * 3.999));
      else if (abs(r - R * (0.36 + 0.64 * prog)) < 0.5 && bayer(g) < 0.5) col = q0;
      else if (r < R * 0.33 && bayer(G) < 0.22 + 0.25 * slow) col = near(cov(vec2(d.x, -d.y) / (R * 0.66) + 0.5));
      o = vec4(col, 1.0); }` }, s => ({ disc: 1, prog: Math.min(1, s.time / Math.max(1, s.duration)) }), stepper(60)),

  CS({ name: "Living plate", rule: "any level, never blended",
    opts: [["pitch", "Hole spacing (px)", 3, 16, 1, 6], ["size", "Hole size (px)", 1, 8, 1, 3], ["gens", "Generations a second", 0.5, 30, 0.5, 5], ["feed", "Feeding", 0, 1, 0.02, 0.6]],
    what: "Pinhole plate, where the holes are alive. Behind the plate three pools of light in the cover's colours move slowly and follow bass, middle and treble, as in round 1. But a hole is only open where a cell of the Game of Life is alive, so the light is seen through a population that grows, dies back and wanders. The music feeds it: louder bands sow new cells in their part of the plate. Cells that survive grow brighter with age.",
    try: ["Pause the music: nothing is sown, and the population settles into a few still and blinking shapes.", "Generations at 1 is slow weather; at 20 it boils.", "Hole spacing 3 with size 1 is a fine veil; spacing 12 with size 6 is a perforated sheet."],
    spec: [["Rule", "Conway's Life (a dead cell with 3 neighbours is born; a live one with 2 or 3 stays)"], ["Feeding", "Each generation, a dead cell may be sown; chance = feeding × loudness × its column's band"], ["Light", "Three moving pools in the cover's three main colours; a hole shows the light at its place at one level"], ["Built on", "Pinhole plate and Life (both kept)"]] },
  { cell: "pitch",
    sim: `uniform float feed;
    void main() { vec4 c = old(ivec2(0)); bool al = c.r > 0.5; int n = 0;
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if ((i != 0 || j != 0) && old(ivec2(i, j)).r > 0.5) n++;
      bool nx = al ? (n == 2 || n == 3) : n == 3; if (init > 0.5) nx = hash(G) < 0.18;
      if (!nx && hash(G + ivec2(int(tick) * 13, int(tick) * 7)) < feed * 0.12 * level * band((float(G.x) + 0.5) / sres.x)) nx = true;
      o = vec4(nx ? 1.0 : 0.0, al && nx ? min(1.0, c.g + 0.03) : 0.0, 0.0, 1.0); }`,
    show: `uniform float pitch, size;
    void main() { int P = int(pitch); ivec2 c = G / P, in_ = G - c * P; vec4 st = texelFetch(prev, c, 0); vec2 uv = (vec2(c) + 0.5) * pitch / res.y; float a = res.x / res.y;
      vec3 light = k1 * blob(uv, vec2(a * (0.3 + 0.08 * sin(time * 0.05)), 0.45 + 0.1 * sin(time * 0.04)), 0.42) * (0.3 + 1.3 * sband(0.08))
                 + k2 * blob(uv, vec2(a * (0.7 + 0.07 * cos(time * 0.045)), 0.58 + 0.08 * cos(time * 0.06)), 0.36) * (0.2 + 1.3 * sband(0.45))
                 + k3 * blob(uv, vec2(a * 0.5, 0.5 + 0.2 * sin(time * 0.03)), 0.5) * (0.12 + 1.2 * sband(0.8));
      bool hole = st.r > 0.5 && in_.x < int(size) && in_.y < int(size);
      o = vec4(hole ? min(vec3(1.0), (light * 1.8 + 0.14 * kl) * (0.55 + 0.45 * st.g)) : gnd, 1.0); }` }, null, stepper(o => o.gens)),

  CS({ name: "Island", rule: "on or off, the cover's colours",
    opts: [["levels", "Contour lines", 3, 30, 1, 10], ["swell", "Swell on the sea", 0, 1, 0.05, 0.4]],
    what: "The song as an island on a chart. Time runs clockwise from twelve o'clock, once around per track, and the coast lies further out where the song was louder. The island rises toward the middle, higher where it was louder, and is drawn only in contour lines, tinted by height in the cover's colours. It builds clockwise as the song plays; the part not yet played is open sea. A short mark on the coast shows now, and faint depth lines in the sea move with the music.",
    try: ["After one full track you have that song's island. Loud songs are large and steep; quiet ones are low atolls.", "Use Replay on the generated track to watch one build. Its sections show as headlands and bays.", "Contour lines 4 gives a simple chart; 25 a dense one."],
    spec: [["Coast", "Radius = 16 % to 46 % of screen height from the loudness at that moment"], ["Height", "Falls from the centre to the coast; scaled by loudness, so loud stretches show more lines"], ["Sea", "Dotted depth lines whose spacing breathes with the 0.6 s loudness"], ["Built on", "Whole-song spiral and Contour map (both kept)"]] },
  { show: `uniform float levels, swell;
    float hgt(vec2 px) { vec2 d = (px - res * 0.5) / res.y; float r = length(d), a = fract(atan(d.x, -d.y) / 6.2831853), now = clamp(time / max(dur, 1.0), 0.0, 1.0);
      float l = 0.0; for (int k = -6; k <= 6; k++) l += loud(clamp(a + float(k) * 0.004, 0.0, now)) / 13.0; if (a > now) l = 0.0; float rc = a <= now ? 0.16 + 0.3 * l : 0.05;
      return r < rc ? (1.0 - r / rc) * (0.35 + 0.9 * l) : -(r - rc) * (3.0 + swell * 2.0 * slow); }
    void main() { vec2 p = vec2(PX) + 0.5; float h = hgt(p), hx = hgt(p + vec2(1.0, 0.0)), hy = hgt(p + vec2(0.0, 1.0)); vec3 col = gnd;
      if (h >= 0.0 || hx >= 0.0 || hy >= 0.0) { float a = floor(h * levels), b = floor(hx * levels), c = floor(hy * levels);
        if (h < 0.0 || hx < 0.0 || hy < 0.0) col = kl; else if (a != b || a != c) col = stop(int(clamp(h * 3.4, 0.0, 3.0))); }
      else if (h > -0.9) { float a = floor(h * 5.0), b = floor(hx * 5.0), c = floor(hy * 5.0); if ((a != b || a != c) && bayer(PX) < 0.4) col = q0; }
      vec2 d = (p - res * 0.5) / res.y; float now = clamp(time / max(dur, 1.0), 0.0, 1.0), an = now * 6.2831853, t = dot(d, vec2(sin(an), -cos(an)));
      if (abs(d.x * cos(an) + d.y * sin(an)) * res.y < 0.6 && t > 0.47 && t < 0.49) col = kl;
      o = vec4(col, 1.0); }` }),

  CS({ name: "Proof sheet", rule: "on or off, the cover's colours",
    opts: [["per", "Seconds per frame", 0.5, 8, 0.5, 2]],
    what: "Contact sheet crossed with the pinhole plate and the cover. The song is cut into short frames laid out in reading order, and the frames together fill the screen. Each frame is one dot of dithered light: its size and density are how loud that moment was, and its colour is the cover's colour at that place on the sheet. As the song plays, the cover develops frame by frame, but written in the song's dynamics, so two songs from the same album give two different sheets. The frame being exposed now follows the live level.",
    try: ["After a full track, stand back: the cover's colour layout, with the song's loud and quiet stretches as texture.", "Seconds per frame 0.5 is a fine mosaic of thousands of frames; 8 is a few dozen large ones.", "Use Replay on the generated track to watch it expose."],
    spec: [["Frame", "A square cell; the grid is sized so that all the song's frames just fit"], ["Dot", "Radius and dither density from the loudness of that frame's moment"], ["Colour", "The cover at the frame's place, reduced to the nearest of its four colours; one colour per frame"], ["Built on", "Contact sheet and Pinhole plate (both kept)"]] },
  { show: `uniform float per;
    void main() { float total = ceil(dur / per), cell = max(6.0, floor(sqrt(res.x * res.y / total)));
      for (int k = 0; k < 12; k++) if (cell > 6.0 && floor(res.x / cell) * floor(res.y / cell) < total) cell -= 1.0;
      float cols = floor(res.x / cell), rows = ceil(total / cols); vec2 org = floor((res - vec2(cols, rows) * cell) * 0.5), q = vec2(PX) - org; vec3 col = gnd;
      if (q.x >= 0.0 && q.y >= 0.0 && q.x < cols * cell) { vec2 c = floor(q / cell); float idx = c.y * cols + c.x, u = (idx + 0.5) / total, now = time / max(dur, 1.0);
        if (idx < total && u - 0.5 / total <= now) { bool cur = now < u + 0.5 / total; float l = cur ? clamp(level * 1.4, 0.0, 1.0) : loud(u);
          vec2 e = (q - c * cell + 0.5 - cell * 0.5) / (cell * 0.5);
          if (length(e) < 0.22 + 0.75 * l && bayer(PX) < 0.3 + 0.7 * l) col = cur ? kl : near(cov((c + 0.5) / vec2(cols, rows))); } }
      o = vec4(col, 1.0); }` }),

  CS({ name: "Sundial", rule: "on or off, the cover's colours",
    opts: [["thick", "Shadow width (px)", 1, 15, 2, 5], ["glow", "Dial light", 0.1, 1, 0.05, 0.55]],
    status(s) { return "strongest note so far: " + NOTES[s.key]; },
    what: "Key wheel crossed with Pin shadows. A round dial is lit from its centre by a lamp, drawn as a pool of single pixels in the cover's colours. Twelve pins stand in a ring, one for each note, C at the top and going clockwise. Each pin throws a shadow outward, and the shadow is as long as that note is strong right now. So the harmony is read in what is missing: a chord is three or four dark spokes. The pin of the note that has been strongest over the song is marked in the lightest colour.",
    try: ["On the generated track the chords change every 8 seconds: watch the spokes move to the new notes.", "With true black on, the shadows are pixels that are fully off inside a lit field.", "Shadow width 1 is a hairline; 11 to 15 is a bold wedge you can read from the chair."],
    spec: [["Notes", "64 bands folded into 12 notes, as in Key wheel; bands are wider than a semitone, so neighbours leak"], ["Shadow", "Length = that note's share of the strongest note; whole pixels, fully off"], ["Dial", "Fixed per-pixel thresholds under a centre-weighted light that breathes with loudness"], ["Built on", "Key wheel and Pin shadows (both kept)"]] },
  { show: `uniform float chroma[12], thick, glow, tonic;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float r = length(d), R = res.y * 0.46, R0 = R * 0.3; vec3 col = gnd;
      if (r < R) { if (hash(PX) < glow * (0.2 + 0.9 * exp(-r * r / (R * R) * 2.2) * (0.5 + 0.8 * slow))) col = pick(1.0 - r / R, bayer(PX));
        for (int k = 0; k < 12; k++) { float ak = float(k) * 0.5235988; vec2 dir = vec2(sin(ak), -cos(ak)), v = d - dir * R0; float t = dot(v, dir);
          if (t > 0.0 && t < chroma[k] * (R - R0) * 0.96 && abs(v.x * dir.y - v.y * dir.x) < thick * 0.5) col = gnd;
          if (length(v) < (float(k) == tonic ? 4.5 : 2.5)) col = float(k) == tonic ? kl : q2; } }
      o = vec4(col, 1.0); }` }, (s, o, self) => { const m = Math.max(0.05, ...s.chroma); self.ch = self.ch || new Float32Array(12); for (let k = 0; k < 12; k++) self.ch[k] = s.chroma[k] / m; return { chroma: self.ch, tonic: s.key }; }),
];
