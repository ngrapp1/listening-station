// Round 4: the cover as material. COVER.full is the cover at its own size (up to 512 px); it is always drawn at a whole-number scale,
// so one cover pixel is an exact square of device pixels. XS() is CS() from round 3 with the full cover as the picture.
const XGL = `uniform float cs;
// the cover at its own size, centred in the state grid (g counts from the bottom); alpha 0 outside it
vec4 cvG(ivec2 g) { ivec2 n = ivec2(imgres), q = g - (ivec2(sres) - n) / 2; if (q.x < 0 || q.y < 0 || q.x >= n.x || q.y >= n.y) return vec4(0.0); return vec4(texelFetch(img, ivec2(q.x, n.y - 1 - q.y), 0).rgb, 1.0); }
// the largest whole-number scale at which the cover fits in this share of the screen height
int kFit(float share) { return max(1, int(floor(res.y * share / imgres.y))); }
// the cover at scale K, centred on the screen (p counts from the top); alpha 0 outside it
vec4 cvP(ivec2 p, int K) { ivec2 n = ivec2(imgres), q = p - (ivec2(res) - n * K) / 2; if (q.x < 0 || q.y < 0 || q.x >= n.x * K || q.y >= n.y * K) return vec4(0.0); return vec4(texelFetch(img, q / K, 0).rgb, 1.0); }
// the smallest whole-number scale at which the cover fills the screen, and the cover cropped to fill it
int kCover() { return int(ceil(max(res.x / imgres.x, res.y / imgres.y))); }
vec3 cvFill(ivec2 p, int K) { ivec2 n = ivec2(imgres), q = p - (ivec2(res) - n * K) / 2; return texelFetch(img, clamp(q / K, ivec2(0), n - 1), 0).rgb; }
// swap rules: every cell belongs to exactly one pair this step. k = 0 pairs left-right, 1 down-up, 2 and 3 the two diagonals. 'first' is the left or lower cell.
ivec2 mate(int k, int par, out bool first) { if (k == 0) { first = ((G.x + par) & 1) == 0; return first ? ivec2(1, 0) : ivec2(-1, 0); }
  int s = k == 1 ? 0 : k == 2 ? 1 : -1; first = ((G.y + par) & 1) == 0; return first ? ivec2(s, 1) : ivec2(-s, -1); }
bool inside(ivec2 g) { return g.x >= 0 && g.y >= 0 && g.x < int(sres.x) && g.y < int(sres.y); }
float roll(ivec2 g) { return hash(ivec2(int(hash(g) * 65536.0), int(tick))); }   // a fresh random number per cell (or pair) per step
`;
const XS = (meta, def, extra, steps) => { def.show = COLGL + XGL + def.show; if (def.sim) def.sim = COLGL + XGL + def.sim;
  Object.defineProperty(def, "img", { get: () => COVER.full }); if (!def.cell) def.cell = "cs";
  return S(meta, def, (s, o, self, dt) => { o.cs = Math.max(1, Math.floor((self.c ? self.c.height : 900) * 0.92 / COVER.h)); return Object.assign(colU(), extra ? extra(s, o, self, dt) : null); }, steps); };
// a hit: the bass bands (about 50-150 Hz) jump well above their 0.6 s average. Returns a pulse that is 1 on the hit and dies away; self.hitN counts hits.
function hitEnv(s, self, dt, decay = 0.15) {
  let j = 0; for (let k = 1; k < 7; k++) j += (s.bands[k] - s.slow[k]) / 6; self.cool = (self.cool || 0) - dt;
  self.hit = (self.hit || 0) * Math.exp(-dt / decay);
  if (dt > 0 && j > 0.2 && self.cool <= 0) { self.hit = 1; self.cool = 0.2; self.hitN = (self.hitN || 0) + 1; }
  return self.hit;
}
const prog = s => Math.min(1, s.time / Math.max(1, s.duration));
