// Round 5: the four studies that landed (Whole-song spiral, Phosphor scope, Pinhole plate, Sequin record), taken deeper, combined,
// and the same principle in new objects. Every study names what one pixel is, and why many of them make the instrument.
const hsh = (x, y) => { let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263)) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) & 0xffff) / 65536; };
const WHITE7 = [210, 225, 255];   // the blue-white flash of a P7 radar phosphor (its long afterglow is amber)
// A spiral groove from the outer edge inward, one point per `step` px of arc, every point on a whole pixel.
function spiralPts(W, H, pitch, step = 1, off = 0, r0f = 0.46, r1f = 0.12) {
  const cx = W >> 1, cy = H >> 1, R0 = Math.round(H * r0f), R1 = Math.round(H * r1f), total = (R0 - R1) / pitch * 2 * Math.PI, X = [], Y = [], U = [], A = [], Rr = [];
  let th = 0, lx = -1, ly = -1;
  while (th < total) { const r = R0 - (R0 - R1) * th / total - off, x = cx + Math.round(Math.sin(th) * r), y = cy - Math.round(Math.cos(th) * r);
    if (x !== lx || y !== ly) { X.push(x); Y.push(y); U.push(th / total); A.push(th % (2 * Math.PI)); Rr.push(r); lx = x; ly = y; } th += step / r; }
  return { X: Int32Array.from(X), Y: Int32Array.from(Y), U: Float32Array.from(U), A: Float32Array.from(A), R: Float32Array.from(Rr), n: X.length, cx, cy, R0, R1 };
}
const firstAfter = (U, f) => { let lo = 0, hi = U.length; while (lo < hi) { const m = (lo + hi) >> 1; if (U[m] <= f) lo = m + 1; else hi = m; } return lo; };
// the stereo goniometer of round 1: mid up, side across
function msPts(s, cx, cy, R, gain) { const p = new Int32Array(2048);
  for (let k = 0; k < 1024; k++) { const m = (s.L[k] + s.R[k]) * 0.7071, d = (s.L[k] - s.R[k]) * 0.7071; p[2 * k] = cx + Math.round(d * R * gain); p[2 * k + 1] = cy - Math.round(m * R * gain); } return p; }
function graticule(x, cx, cy, R) {
  for (let a = 0; a < 720; a++) { const t = a / 720 * Math.PI * 2; x.fillStyle = rgb(INK, a % 30 ? 0.16 : 0.5); x.fillRect(cx + Math.round(Math.cos(t) * R), cy + Math.round(Math.sin(t) * R), 1, 1); }
  for (let i = -R; i <= R; i += 4) { x.fillStyle = rgb(INK, 0.13); x.fillRect(cx + Math.round(i * 0.7071), cy - Math.round(i * 0.7071), 1, 1); x.fillRect(cx + Math.round(i * 0.7071), cy + Math.round(i * 0.7071), 1, 1); }
}
const geo = c => ({ W: c.width, H: c.height, cx: Math.round(c.width / 2), cy: Math.round(c.height / 2), R: Math.round(c.height * 0.42) });
// notes held: a group of bands starts a note when it jumps `thr` above its value 0.1 s ago, and holds it while it stays above 85 % of that level
function holds(s, self, n, thr) {
  if (!self.hv || self.hv.length !== n) { self.hv = new Float32Array(n); self.ol = new Float32Array(n); self.past = []; }
  const v = new Float32Array(n);
  for (let k = 0; k < n; k++) { const b0 = Math.floor(k * 64 / n), b1 = Math.max(b0 + 1, Math.floor((k + 1) * 64 / n)); let m = 0; for (let b = b0; b < b1; b++) m = Math.max(m, s.bands[b]); v[k] = m; }
  self.past.push(v); if (self.past.length > 6) self.past.shift(); const old = self.past[0];
  for (let k = 0; k < n; k++) { if (self.hv[k]) { if (v[k] < self.ol[k] * 0.85) self.hv[k] = 0; } else if (v[k] - old[k] > thr) { self.hv[k] = 1; self.ol[k] = v[k]; } }
  return self.hv;
}
const bass = s => { let j = 0; for (let k = 1; k < 7; k++) j += s.bands[k]; return j / 6; };
// round 1's three lamps behind the plate: amber for the bass, teal for the mids, white for the highs
const LAMPS = `uniform float lo, mi, hi;
float blob(vec2 p, vec2 c, float r) { vec2 d = (p - c) / r; return exp(-dot(d, d)); }
vec3 lamps(vec2 uv) { float a = res.x / res.y, t = time * 6.0;
  return AMBER * blob(uv, vec2(a * (0.32 + 0.08 * sin(t * 0.05)), 0.45 + 0.1 * sin(t * 0.04)), 0.32) * (0.25 + 1.4 * lo)
       + TEAL * blob(uv, vec2(a * (0.68 + 0.07 * cos(t * 0.045)), 0.58 + 0.08 * cos(t * 0.06)), 0.26) * (0.15 + 1.3 * mi)
       + INK * blob(uv, vec2(a * (0.5 + 0.2 * sin(t * 0.03 + 1.0)), 0.3), 0.18) * 0.9 * hi; }
vec3 tone(vec3 l) { return 1.0 - exp(-l * (0.8 + 1.8 * slow) * 1.4); }
`;
const lmh = s => ({ lo: band(s.slow, 0.1), mi: band(s.slow, 0.45), hi: band(s.slow, 0.85) });
// the Sequin record's facets: each pixel of the turning disc has a fixed random sensitivity
const REC = `float facet(vec2 d, float ang) { float ca = cos(ang), sa = sin(ang); return hash(ivec2(floor(vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y)))); }
float bow(float phi, float c, float w) { return max(0.0, 1.0 - abs(sin(phi - c)) / w); }
float side(float phi, float c, float w) { return max(0.0, 1.0 - (1.0 - cos(phi - c)) / w); }
`;
const spin = (o, self, dt) => (self.ang = ((self.ang || 0) + dt * o.spin * 3.4907) % 6.2831853);
