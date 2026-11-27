// Round 3, board 2: atmosphere. The whole screen as air and light, in the cover's colours.
const slowT = k => (s, o, self, dt) => { self.t2 = (self.t2 || 0) + dt * (o[k] === undefined ? 1 : o[k]) * (0.35 + 1.3 * s.slowLevel); return { t2: self.t2 }; };
const DEMOS = [
  CS({ name: "Pointillist air", rule: "on or off, the cover's four colours",
    opts: [["dens", "Density", 0.05, 1, 0.01, 0.42], ["drift", "Drift", 0, 1, 0.05, 0.6]],
    what: "The cover dissolved into air. The screen is a field of single pixels, and every lit pixel is exactly one of the cover's four colours, never a mixture. Where the cover is mostly one colour, most pixels there are that colour; in between, the colours are interleaved pixel by pixel and your eye does the mixing from the chair, as in a pointillist painting. The field drifts slowly, and the music only changes how many pixels are lit.",
    try: ["From the chair it is a soft coloured haze with no picture in it. At the screen it is four pure colours and black.", "Press M: count the distinct values. It should be five (four colours and off).", "Drift 0 holds the field still, and then only the density breathes with the music."],
    spec: [["Colour choice", "Each pixel has a fixed random number; it picks among the four colours in proportion to how close each is to the cover's colour at that place"], ["Lit share", "Density × (0.25 + 0.75 × loudness averaged over 0.6 s) × the cover's brightness there"], ["Motion", "The cover map slides under the fixed pixels at a few pixels a second"], ["New", "Not built on a kept study; it applies Three grains' fixed random threshold to colour"]] },
  { show: `uniform float dens, drift;
    void main() { vec2 uv = (vec2(PX) + 0.5) / res; vec2 w = uv + drift * 0.3 * (vec2(fbm(uv * 1.7 + time * 0.021), fbm(uv * 1.7 + 9.0 - time * 0.017)) - 0.5);
      vec3 c = cov(w), n = normalize(c + 0.03); float h = hash(PX), h2 = hash(PX + ivec2(517, 133));
      vec4 wt = pow(max(vec4(dot(n, normalize(k1)), dot(n, normalize(k2)), dot(n, normalize(k3)), dot(n, normalize(kl))), 0.0), vec4(40.0)); wt /= wt.x + wt.y + wt.z + wt.w;
      vec3 ink = h2 < wt.x ? k1 : h2 < wt.x + wt.y ? k2 : h2 < wt.x + wt.y + wt.z ? k3 : kl;
      o = vec4(h < dens * (0.25 + 0.75 * slow) * (0.35 + 0.9 * lum(c)) ? ink : gnd, 1.0); }` }),

  CS({ name: "Edge light", rule: "on or off, the cover's colours",
    opts: [["reach", "Reach", 0.02, 0.5, 0.01, 0.14], ["floor", "Light when silent", 0, 1, 0.05, 0.25]],
    what: "The picture gets out of the way. The middle of the screen is fully off, and the light lives at the frame: a border of single pixels, dense at the very edge and thinning to nothing toward the centre. The music pushes the light inward. Bass enters from the bottom, treble from the top, the same on the left and right. From the chair the TV becomes a softly lit frame around true black, closer to a lamp than to a picture.",
    try: ["Sit back and look at something else in the room; this one is meant to be seen from the corner of your eye.", "Press M with true black on: most of the screen should be exactly off.", "Reach 0.4 nearly fills the screen on loud passages; 0.05 is a thin rim."],
    spec: [["Reach", "Distance from the edge at which the light has fallen to a third, as a share of screen height, scaled by that band's level"], ["Band", "Angle around the centre: bottom = 40 Hz, top = 16 kHz, mirrored left and right"], ["Colour", "Lightest at the edge, darkest at the inner fringe"], ["New", "Not built on a kept study; it is the plainest answer to 'do not distract'"]] },
  { show: `uniform float reach, floor_;
    void main() { vec2 p = vec2(PX) + 0.5; float d = min(min(p.x, res.x - p.x), min(p.y, res.y - p.y));
      float f = 1.0 - abs(atan(p.x - res.x * 0.5, res.y * 0.5 - p.y)) / 3.14159265, e = sband(f);
      float rp = res.y * reach * (floor_ * 0.5 + 1.8 * e * e), v = exp(-d / max(1.0, rp));
      o = vec4(hash(PX) < v * v ? pick(v * (0.35 + 0.65 * e), hash(PX + ivec2(71, 13))) : gnd, 1.0); }` }, (s, o) => ({ floor_: o.floor })),

  CS({ name: "Pool floor", rule: "on or off, the cover's colours",
    opts: [["scale", "Ripple size", 0.6, 4, 0.1, 1.6], ["speed", "Water speed", 0, 1, 0.02, 0.25], ["gain", "Light", 0.2, 3, 0.1, 1.2]],
    what: "Sunlight on the floor of a pool. The bright net of lines that water throws on a pool floor is drawn in single pixels: dense where the light gathers, empty between. The water moves faster when the music has more energy and almost stops when it is quiet, and the net is brighter when the music is louder. Colour runs from the cover's dark colour at the faint edges of each line to its lightest in the brightest knots.",
    try: ["Watch it through a quiet passage: the water settles.", "Ripple size 0.6 is a fine mesh; 3 to 4 is a few slow bright ropes.", "Water speed 0 freezes the surface; the light still breathes with loudness."],
    spec: [["Pattern", "A standard short formula for water caustics: four passes of bent sine waves"], ["Pixels", "Each pixel has a fixed threshold; it is lit when the light there exceeds it"], ["Speed", "Water time advances at speed × (0.35 + 1.3 × loudness)"], ["Caution", "Moving light over fixed thresholds makes pixels switch; if that reads as shimmer from the chair, lower the speed"]] },
  { show: `uniform float scale, gain, t2;
    void main() { vec2 uv = (vec2(PX) + 0.5) / res.y; vec2 p = mod(uv * 6.2831853 / scale, 6.2831853) - 250.0, i = p; float c = 1.0, inten = 0.005, t = t2 * 0.6;
      for (int n = 0; n < 4; n++) { float tt = t * (1.0 - 3.5 / float(n + 1)); i = p + vec2(cos(tt - i.x) + sin(tt + i.y), sin(tt - i.y) + cos(tt + i.x));
        c += 1.0 / length(vec2(p.x / (sin(i.x + tt) / inten), p.y / (cos(i.y + tt) / inten))); }
      c = 1.17 - pow(c / 4.0, 1.4); float v = pow(abs(c), 8.0) * gain * (0.3 + 0.9 * slow);
      o = vec4(hash(PX) < v ? pick(v * 0.8, hash(PX + ivec2(3, 77))) : gnd, 1.0); }` }, slowT("speed")),

  CS({ name: "Dust in the beam", rule: "on or off, the cover's colours",
    opts: [["count", "Dust", 0.1, 1, 0.05, 0.7], ["haze", "Haze in the beam", 0, 1, 0.05, 0.3], ["speed", "Air movement", 0, 1, 0.05, 0.4]],
    what: "A shaft of light across a dark room, seen only by the dust in it. Almost every pixel is off. Motes are single pixels drifting slowly upward on three layers, near ones faster and lighter in colour, far ones slower and darker. A mote is only visible while it is inside the beam, and more of them catch the light when the music is louder. The beam itself swings a little over minutes.",
    try: ["Press M: with true black on, well over 99 % of the screen should be fully off.", "In a quiet passage a handful of motes hang in the beam; a loud one fills it.", "Haze 0 shows only motes; raise it and the beam itself becomes faintly visible."],
    spec: [["Mote", "One pixel; each cell of three grids (17, 29, 43 px) holds one, wandering inside its cell"], ["Beam", "A widening shaft from above the upper left; a mote is lit when its fixed number is below beam × dust × loudness"], ["Movement", "Upward drift of 3, 6 and 11 px a second per layer, scaled by loudness"], ["Built on", "Pinhole plate and Dust spectrum (both kept): light that only shows where something catches it"]] },
  { show: `uniform float count, haze, t2;
    void main() { vec2 p = vec2(PX) + 0.5, uv = p / res.y; float a = res.x / res.y;
      vec2 src = vec2(a * 0.18, -0.2); float sw = 0.62 + 0.16 * sin(time * 0.045); vec2 dir = vec2(sin(sw), cos(sw)), v = uv - src;
      float along = dot(v, dir), across = abs(v.x * dir.y - v.y * dir.x), b = along > 0.0 ? exp(-pow(across / (0.05 + 0.15 * along), 2.0) * 2.0) : 0.0;
      vec3 col = gnd; if (hash(PX) < haze * 0.06 * b * (0.4 + slow)) col = q0;
      for (int L = 0; L < 3; L++) { float C = L == 0 ? 43.0 : L == 1 ? 29.0 : 17.0, sp = L == 0 ? 3.0 : L == 1 ? 6.0 : 11.0;
        vec2 q = p + vec2(sin(t2 * 0.11 + float(L)) * 20.0, t2 * sp); ivec2 cell = ivec2(floor(q / C)); float h = hash(cell + ivec2(L * 91, 0)), h2 = hash(cell + ivec2(7, L * 53));
        vec2 m = (vec2(cell) + 0.5 + 0.38 * vec2(sin(t2 * (0.2 + h) + h2 * 6.28), cos(t2 * (0.15 + h2) + h * 6.28))) * C;
        if (ivec2(floor(q)) == ivec2(floor(m)) && h < count * b * (0.25 + 1.2 * slow)) col = L == 0 ? q1 : L == 1 ? q2 : kl; }
      o = vec4(col, 1.0); }` }, slowT("speed")),

  CS({ name: "Leadlight", rule: "any level, never blended",
    opts: [["pane", "Pane size (px)", 24, 240, 2, 96], ["lead", "Lead width (px)", 1, 8, 0.5, 2.5]],
    what: "A stained-glass window made from the cover. The screen is cut into irregular panes by black lead lines. Each pane is one flat colour: the cover's colour at that place, reduced to one of its four. Light comes from behind. A slow sun crosses the window, and each pane also brightens with its own part of the spectrum, bass panes on the left and treble on the right. The leads are pixels that are fully off.",
    try: ["From the chair, with a strongly coloured cover, it should feel like a window, not a screen.", "Pane size 24 is a mosaic; 200 is a few large sheets of glass.", "With true black on, the leads are exactly off: press M and compare lead width 1 and 6."],
    spec: [["Panes", "Nearest of a jittered grid of points; a pixel is lead where two points are almost equally near"], ["Glass", "One of the cover's four colours per pane, by hue"], ["Light", "One level per pane: a floor, the passing sun, and that pane's band; no gradient inside a pane"], ["New", "Not built on a kept study; it uses the cover's layout, abstracted past recognition"]] },
  { show: `uniform float pane, lead;
    void main() { vec2 p = vec2(PX) + 0.5; ivec2 ci = ivec2(floor(p / pane)), bid = ci; float f1 = 1e9, f2 = 1e9; vec2 best = vec2(0.0);
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { ivec2 c = ci + ivec2(i, j); vec2 pt = (vec2(c) + 0.15 + 0.7 * vec2(hash(c), hash(c + ivec2(31, 17)))) * pane; float d = length(p - pt);
        if (d < f1) { f2 = f1; f1 = d; best = pt; bid = c; } else if (d < f2) f2 = d; }
      vec3 col = gnd;
      if (f2 - f1 > lead) { vec2 uv = best / res; float a = res.x / res.y;
        float sun = exp(-pow(length((uv - vec2(0.5 + 0.38 * sin(time * 0.04), 0.45 + 0.25 * cos(time * 0.031))) * vec2(a, 1.0)) * 1.6, 2.0));
        col = near(cov(uv)) * min(1.0, 0.1 + 0.5 * sun + 0.6 * sband(clamp(uv.x, 0.0, 1.0)) * (0.4 + 0.6 * hash(bid + ivec2(5, 9)))); }
      o = vec4(col, 1.0); }` }),

  CS({ name: "Day of the song", rule: "on or off, the cover's colours",
    opts: [["hor", "Horizon height", 0.4, 0.85, 0.01, 0.64], ["glit", "Glitter on the water", 0, 1, 0.05, 0.5]],
    what: "One song is one day. A sun rises at the left edge when the track starts, stands highest at the middle of the song and sets at the right as it ends. The sky is the cover's colours, dark at the top and light at the horizon, brighter as the sun climbs; before sunrise and after sunset a few single-pixel stars are out. Below the horizon the sun lies on water as broken dashes, and the dashes spread and glitter with the music. You can tell how far into the song you are without reading anything.",
    try: ["Leave it on for a whole track, then let the next one start: night, then a new dawn in new colours.", "Glitter 0 gives a still reflection that only widens with loudness.", "Use the speed buttons and Replay to watch a whole day quickly on the generated track."],
    spec: [["Sun", "Position in the song = position across the sky; height follows a half sine"], ["Sky", "Ordered dither between the cover's colours; brightness from the sun's height and its glow"], ["Water", "Every second row; dash chance from distance to the sun's column, widened by that row's band"], ["Built on", "Whole-song spiral (kept): the song's length as one slow shape"]] },
  { show: `uniform float hor, glit;
    void main() { vec2 uv = (vec2(PX) + 0.5) / res; float a = res.x / res.y, now = clamp(time / max(dur, 1.0), 0.0, 1.0), day = sin(now * 3.14159265);
      vec2 sun = vec2(0.1 + 0.8 * now, hor - 0.015 - (hor - 0.14) * day); vec3 col = gnd; float thr = bayer(PX);
      if (uv.y < hor) { float up = (hor - uv.y) / hor, ds = length((uv - sun) * vec2(a, 1.0)), glow = exp(-ds * 3.2) * (0.45 + 0.55 * slow);
        float v = (0.05 + 0.6 * day) * (1.0 - 0.8 * up) + glow;
        if (ds < 0.032) col = kl; else if (thr < v) col = pick(clamp(v * 0.9 + glow * 0.5 - 0.1, 0.0, 1.0), hash(PX));
        else if (day < 0.3 && hash(PX) < 0.0008 * (1.0 - day / 0.3)) col = kl;
      } else { float dn = (uv.y - hor) / (1.0 - hor), wdt = 0.012 + 0.1 * dn * (0.4 + 1.2 * sband(dn));
        float dx = abs(uv.x - sun.x + 0.012 * sin(float(PX.y) * 0.7 + time * 0.5) * (0.3 + level)) * a, v = exp(-pow(dx / wdt, 2.0)) * (0.15 + 0.85 * day);
        float tw = mix(0.5, hash(ivec2(PX.x / 5, PX.y) + ivec2(int(time * 1.5), 0)), glit);
        if (PX.y % 2 == 0 && tw < v * 0.9) col = pick(0.4 + 0.6 * v, thr);
        else if (PX.y % 4 == 0 && thr < 0.05 * day * (1.0 - dn)) col = q0; }
      o = vec4(col, 1.0); }` }),
];
