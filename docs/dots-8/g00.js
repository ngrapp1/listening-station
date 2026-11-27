// Round 8: dimensional illusions from single pixels. Every illusion only changes WHICH source pixel a screen pixel shows
// (one source pixel per screen pixel, or one per colour channel); nothing is blended or blurred. The scenes are kept studies.
const SCENES = `uniform float ang, width, P, lo, mi, hi;
float mk2(ivec2 c) { return c.x >= 0 && c.y >= 0 && c.x < int(imgres.x) && c.y < int(mrows) ? texelFetch(img, c, 0).g : 0.0; }
float bowS(float phi, float c, float w) { return max(0.0, 1.0 - abs(sin(phi - c)) / w); }
// the record with its printed label (Sequin record + Label)
vec3 sRecordAt(vec2 d, ivec2 p, float shift) { float R = floor(res.y * 0.47), r = length(d), phi = atan(d.y, d.x); vec3 col = gnd;
  if (r < R && r > R * 0.4) { float ca = cos(ang), sa = sin(ang), h = hash(ivec2(floor(vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y)))); bool land = int(r) % 3 == 0;
    float m = 0.35 + 0.65 * loud((R - r) / (R * 0.6)), w = width * (0.4 + 0.9 * slow), g1 = bowS(phi, 0.9 + shift, w), g2 = bowS(phi, -0.7 + shift, w * 0.6);
    if (!land && h < g1 * g1 * m) col = INK; else if (!land && h < g2 * g2 * m * 0.8) col = AMBER; }
  else if (r <= R * 0.38 && r > R * 0.035) col = mk(ivec2(floor((d + res * 0.5) / P))) > 0.6 ? gnd : AMBER * 0.38;
  return col; }
vec3 sRecord(ivec2 p) { return sRecordAt(vec2(p) + 0.5 - res * 0.5, p, 0.0); }
// the minute spiral (one turn = one minute, phosphor afterglow)
vec3 sSpiral(ivec2 p) { vec2 d = vec2(p) + 0.5 - res * 0.5; float r = length(d), R0 = floor(res.y * 0.44), R1 = floor(res.y * 0.12), turns = max(1.0, ceil(dur / 60.0)), pitch = (R0 - R1) / turns; vec3 col = gnd;
  if (r < R0 + pitch * 0.5 && r > R1 - pitch * 0.5) { float a = fract(atan(d.x, -d.y) / 6.2831853), s = (R0 - r) / pitch - a, n = floor(s + 0.5), off = abs(s - n) * pitch, t = (n + a) * 60.0;
    if (t >= 0.0 && t <= dur) { float l = loud(t / max(dur, 1.0)); if (off < 0.5 + l * pitch * 0.22) {
      if (t <= time) { float age = time - t; if (off < 0.5 || l > bayer(p)) col = age < 0.3 ? vec3(0.82, 0.88, 1.0) : AMBER * (0.3 + 0.7 * exp(-age / 12.0)); }
      else if (off < 0.5 && hash(p) < 0.18) col = INK * 0.16; } } }
  return col; }
// the pinhole plate with its three lamps (amber bass, teal mids, white highs)
vec3 lampsAt(vec2 uv) { float a = res.x / res.y, t = time * 6.0;
  return AMBER * blob(uv, vec2(a * (0.32 + 0.08 * sin(t * 0.05)), 0.45 + 0.1 * sin(t * 0.04)), 0.32) * (0.25 + 1.4 * lo) + TEAL * blob(uv, vec2(a * (0.68 + 0.07 * cos(t * 0.045)), 0.58 + 0.08 * cos(t * 0.06)), 0.26) * (0.15 + 1.3 * mi)
       + INK * blob(uv, vec2(a * (0.5 + 0.2 * sin(t * 0.03 + 1.0)), 0.3), 0.18) * 0.9 * hi; }
vec3 sPlate(ivec2 p) { int Pp = max(2, int(res.y / 270.0)); ivec2 q = p % Pp; if (q.x != 0 || q.y != 0) return gnd; return max(1.0 - exp(-lampsAt((vec2(p) + 0.5) / res.y) * (0.8 + 1.8 * slow) * 1.4), vec3(0.05)); }
// the title and running time in large dots (mask layer 2), on a dark floor with a faint tile grid
vec3 sType(ivec2 p) { if (mk2(ivec2(floor(vec2(p) / P))) > 0.6) return INK; int T = int(res.y / 18.0); return (p.x % T == 0 || p.y % T == 0) && hash(p) < 0.25 ? INK * 0.12 : gnd; }
`;
// masks: layer 1 (red) = the record label in print; layer 2 (green) = title and time in large dots (each dot 2 x 2 cells of 3)
function maskAll(G, I, W, H, P) { const cols = G.c, rows = G.r; labelText(G, I, W / 2 / P, H / 2 / P, Math.floor(H * 0.47) * 0.38 / P);
  G.b = new Uint8Array(cols * rows); const T = new Grid(Math.floor(cols / 3), Math.floor(rows / 3));
  layout(T, I, [[{ k: "title", m: 1, al: "c" }], [{ k: "time", m: 3, al: "c" }], [{ k: "left", m: 1, al: "c" }]], { x: 2, y: Math.floor(T.r * 0.2), w: T.c - 4, h: Math.floor(T.r * 0.6) }, 3);
  for (let j = 0; j < T.r; j++) for (let i = 0; i < T.c; i++) if (T.a[j * T.c + i] === 2) for (let b = 0; b < 2; b++) for (let a = 0; a < 2; a++) G.b[(j * 3 + b) * cols + i * 3 + a] = 2; }
// a hit: the bass jumps 0.12 above its recent level
const hitG = (self, s, dt) => { const v = bass(s), j = v - (self.bp ?? v); self.bp = v * 0.15 + (self.bp ?? v) * 0.85; self.cool = (self.cool || 0) - dt; if (dt > 0 && j > 0.12 && self.cool <= 0) { self.cool = 0.25; return true; } return false; };
// every illusion's extras: the record's angle, the masks, the lamps, a smoothed bass, then the study's own uniforms
const ill = fn => (s, o, self, dt) => { const P = px1080(self.c, 2), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt);
  const mr = upMask(self, cols, rows, I, G => maskAll(G, I, W, H, P)); self.bs = (self.bs ?? 0) + (bass(s) - (self.bs ?? 0)) * Math.min(1, dt / 0.15);
  return Object.assign({ ang: spin({ spin: 0.05 }, self, dt), width: 0.22, P, mrows: mr }, lmh(s), fn ? fn(s, o, self, dt, W, H) : null); };
const IS = (meta, show, fn) => TS(meta, { show: SCENES + show }, ill(fn));
