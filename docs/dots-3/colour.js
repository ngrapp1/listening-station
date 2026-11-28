// Round 3: colour comes from the cover. PAL holds the cover's colours and every study's shader receives them.
// Sources, cycled with C: the album cover Station reports (live only), six made-up test covers, and round 2's inks.
const TESTS = [["Dusk", ["#1b1440", "#b0306a", "#f08a2c", "#f6e3c0"]], ["Pool", ["#0b4f5c", "#19b5c8", "#f2f7f5", "#ff6f59"]], ["Forest", ["#12301f", "#5c7a2e", "#c9962b", "#e9e2cf"]],
               ["Signal", ["#d81e1e", "#111111", "#f4f4f0", "#f2c200"]], ["Orchid", ["#3a1d4d", "#9b6fc0", "#e59ab8", "#cfd3da"]], ["Silver", ["#101010", "#555555", "#9a9a9a", "#e8e8e8"]]];
const SRC = ["album", 0, 1, 2, 3, 4, 5, "ink"];
function testCover(p) { const c = Object.assign(document.createElement("canvas"), { width: 300, height: 300 }), x = c.getContext("2d"); x.scale(300 / 64, 300 / 64);
  const g = x.createLinearGradient(0, 0, 64, 64); g.addColorStop(0, p[0]); g.addColorStop(1, p[1]); x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  x.fillStyle = p[2]; x.beginPath(); x.arc(40, 26, 15, 0, 7); x.fill(); x.fillStyle = p[3]; x.fillRect(6, 46, 34, 7); x.setTransform(1, 0, 0, 1, 0, 0);
  let r = 7; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647; for (let i = 0; i < 2400; i++) { x.fillStyle = p[i % 4]; x.fillRect(Math.floor(rnd() * 300), Math.floor(rnd() * 300), 1 + Math.floor(rnd() * 3), 1); } return c; }
const lumOf = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
const lift = (c, v) => { const m = Math.max(c[0], c[1], c[2]); return m < 0.02 ? [v, v, v] : c.map(k => k * v / m); };
// The cover's colours: five clusters (k-means from a farthest-point start, so one cover always gives one answer).
// k1..k3 are the three that cover the most area, weighted toward vivid ones; kl is the lightest; kd a very dark tint of the average.
function paletteOf(src) {
  const c = Object.assign(document.createElement("canvas"), { width: 32, height: 32 }), x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(src, 0, 0, 32, 32);
  const d = x.getImageData(0, 0, 32, 32).data, px = []; for (let i = 0; i < d.length; i += 4) px.push([d[i] / 255, d[i + 1] / 255, d[i + 2] / 255]);
  const d2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2, mean = [0, 1, 2].map(k => px.reduce((s, p) => s + p[k], 0) / px.length);
  let cen = [px.reduce((a, p) => d2(p, mean) > d2(a, mean) ? p : a)];
  const far = p => Math.min(...cen.map(q => d2(p, q)));
  while (cen.length < 5) cen.push(px.reduce((a, p) => far(p) > far(a) ? p : a));
  let cnt;
  for (let it = 0; it < 8; it++) { const sum = cen.map(() => [0, 0, 0]); cnt = cen.map(() => 0);
    for (const p of px) { let b = 0; for (let k = 1; k < 5; k++) if (d2(p, cen[k]) < d2(p, cen[b])) b = k; cnt[b]++; for (let k = 0; k < 3; k++) sum[b][k] += p[k]; }
    cen = cen.map((q, i) => cnt[i] ? sum[i].map(v => v / cnt[i]) : q); }
  const by = cen.map((q, i) => ({ q, w: cnt[i] * (0.15 + Math.max(...q) - Math.min(...q)) })).sort((a, b) => b.w - a.w).map(o => o.q);
  const ink = q => lift(q, Math.max(0.62, Math.max(...q))), k1 = ink(by[0]), k2 = ink(by[1]), k3 = ink(by[2]);
  const kl = lift(cen.reduce((a, q) => lumOf(q) > lumOf(a) ? q : a), 0.93), kd = lift(mean, 0.07);
  return { k1, k2, k3, kl, kd, q: [k1, k2, k3, kl].sort((a, b) => lumOf(a) - lumOf(b)) };
}
let PAL, COVER = { name: "", map: "" }, colIx = 1, albumCanvas = null;
function usePalette(src, name) { PAL = paletteOf(src); const m = Object.assign(document.createElement("canvas"), { width: 8, height: 8 }); m.getContext("2d").drawImage(src, 0, 0, 8, 8); COVER = { name, map: m.toDataURL(), full: src.toDataURL(), w: src.width, h: src.height }; }
usePalette(testCover(TESTS[0][1]), "Test cover: " + TESTS[0][0]);
// with true black off, the ground is a very dark tint of the cover instead of round 1's grey
function tint() { if (!BLACK) { GR = PAL.kd.map(v => Math.round(v * 255)); GROUND = rgb(GR); } }
function colLabel() { $("colBtn").querySelector("span").textContent = "Colour: " + COVER.name;
  $("sw").innerHTML = [PAL.k1, PAL.k2, PAL.k3, PAL.kl, PAL.kd].map(c => '<i style="display:inline-block;width:1rem;height:1rem;border:1px solid var(--line);background:' + rgb(c.map(v => Math.round(v * 255))) + '"></i>').join(""); }
function setCol(ix) { colIx = ix; const s = SRC[ix];
  if (s === "album") usePalette(albumCanvas, "Album cover");
  else if (s === "ink") { usePalette(testCover(["#ff9e48", "#7ff5e6", "#e84030", "#ece8de"]), "Round 2 inks"); const f = c => c.map(v => v / 255); Object.assign(PAL, { k1: f(AMBER), k2: f(TEAL), k3: f(RED), kl: f(INK), kd: [11 / 255, 12 / 255, 15 / 255] }); PAL.q = [PAL.k3, PAL.k1, PAL.k2, PAL.kl]; }
  else usePalette(testCover(TESTS[s][1]), "Test cover: " + TESTS[s][0]);
  tint(); stage.style.background = GROUND; colLabel(); const i = cur; cur = -1; show(i); }
function nextCol() { let i = colIx; do i = (i + 1) % SRC.length; while (SRC[i] === "album" && !(albumCanvas && sig.source === "live")); setCol(i); }
// Live: fetch the cover when the track changes, and a few more times after, because players publish the picture late.
let artKey = 0, artTries = 0, artName = "";
setInterval(async () => { if (typeof sig === "undefined" || sig.source !== "live") return; if (sig.name !== artName) { artName = sig.name; artTries = 6; } if (!artTries) return; artTries--;
  // ?art=: a recorded song's cover (docs/signature-1), in place of Station's /art
  try { const r = await fetch(window.ARTSRC || new URLSearchParams(location.search).get("art") || "/art", { cache: "no-store" }); if (!r.ok) return; const b = await r.blob(), u = new Uint8Array(await b.arrayBuffer()); let h = u.length; for (let i = 0; i < u.length; i += 997) h = (h * 31 + u[i]) >>> 0;
    if (h === artKey) return; const bm = await createImageBitmap(b), first = !albumCanvas; const n = Math.min(512, bm.width, bm.height); albumCanvas = Object.assign(document.createElement("canvas"), { width: n, height: n }); albumCanvas.getContext("2d").drawImage(bm, 0, 0, n, n); artKey = h;
    // the first cover is applied at once, not crossfaded from the placeholder (owner, 28 Nov: the startup)
    if (first) { const k = typeof SONGM !== "undefined" ? SONGM.kind : null; if (k) SONGM.kind = "none"; setCol(0); if (k) SONGM.kind = k; }
    else if (SRC[colIx] === "album") setCol(0); } catch (e) {} }, 1000);

const COLGL = `uniform vec3 k1, k2, k3, kl, kd, q0, q1, q2, q3;
vec3 stop(int i) { return i <= 0 ? q0 : i == 1 ? q1 : i == 2 ? q2 : q3; }                       // the cover's colours from dark to light
vec3 pick(float t, float thr) { float x = clamp(t, 0.0, 0.9999) * 3.0; int i = int(x); return stop(thr < x - float(i) ? i + 1 : i); }   // one pure colour, chosen by a threshold
vec3 cov(vec2 uv) { return texture(img, (0.5 + clamp(uv, 0.0, 1.0) * 7.0) / 8.0).rgb; }          // the cover reduced to 8 x 8 colours, spread smoothly
vec3 near(vec3 c) { vec3 n = normalize(c + 0.03), b = k1; float d = dot(n, normalize(k1)), e;     // the cover colour closest in hue
  e = dot(n, normalize(k2)); if (e > d) { d = e; b = k2; } e = dot(n, normalize(k3)); if (e > d) { d = e; b = k3; } e = dot(n, normalize(kl)); if (e > d) b = kl; return b; }
float vn(vec2 p) { ivec2 i = ivec2(floor(p)); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + ivec2(1, 0)), f.x), mix(hash(i + ivec2(0, 1)), hash(i + ivec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { return 0.5 * vn(p) + 0.3 * vn(p * 2.03 + 7.1) + 0.2 * vn(p * 4.01 + 3.3); }
float blob(vec2 p, vec2 c, float r) { vec2 d = (p - c) / r; return exp(-dot(d, d)); }
`;
const colU = () => ({ k1: PAL.k1, k2: PAL.k2, k3: PAL.k3, kl: PAL.kl, kd: PAL.kd, q0: PAL.q[0], q1: PAL.q[1], q2: PAL.q[2], q3: PAL.q[3] });
// a colour study: S() plus the palette uniforms and the cover map as its picture
const CS = (meta, def, extra, steps) => { def.show = COLGL + def.show; if (def.sim) def.sim = COLGL + def.sim; Object.defineProperty(def, "img", { get: () => COVER.map });
  return S(meta, def, (s, o, self, dt) => Object.assign(colU(), extra ? extra(s, o, self, dt) : null), steps); };
const CELL = ["cell", "Cell size (px)", 1, 4, 1, 2];
// the frost rule from round 2, with two additions: each frozen pixel remembers how loud the music was (alpha), and it can be confined to a record
const FROST = `uniform float rate, branch, turn, disc, prog;
int dirOf(ivec2 d) { return d == ivec2(1, 0) ? 0 : d == ivec2(1, 1) ? 1 : d == ivec2(0, 1) ? 2 : d == ivec2(-1, 1) ? 3 : d == ivec2(-1, 0) ? 4 : d == ivec2(-1, -1) ? 5 : d == ivec2(0, -1) ? 6 : 7; }
void main() { vec4 c = old(ivec2(0)); bool lit = c.r > 0.5; float fresh = max(0.0, c.g - 1.0 / 255.0), dir = c.b, hue = c.a;
  vec2 dc = vec2(G) + 0.5 - sres * 0.5; float rr = length(dc), R = floor(sres.y * 0.47);
  if (init > 0.5) { lit = disc > 0.5 ? (abs(rr - R * 0.36) < 0.75 && hash(G) < 0.1) : G == ivec2(sres) / 2; fresh = lit ? 1.0 : 0.0; dir = 0.0; hue = 0.0; }
  else if (!lit) { int n4 = 0, n8 = 0, k = 0; float pb = 0.0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { if (i == 0 && j == 0) continue; vec4 q = old(ivec2(i, j)); if (q.r > 0.5) { n8++; if (i == 0 || j == 0) n4++; k = dirOf(ivec2(-i, -j)); pb = q.b; } }
    float pr = 0.0;
    if (n8 == 1) { int pd = int(pb * 16.0 + 0.5) - 1, df = min((k - pd + 8) % 8, (pd - k + 8) % 8); pr = pd < 0 ? 1.0 : df == 0 ? 1.0 : df == 1 ? turn : 0.0; }
    else if (n4 == 1 && n8 == 2) pr = branch;
    float e = band(fract(atan(dc.y, dc.x) / 6.2831853 + 0.5));
    bool room = disc < 0.5 || (rr > R * 0.36 && rr < R * (0.36 + 0.64 * prog));
    if (room && hash(G + ivec2(int(tick) * 7, int(tick) * 13)) < pr * rate * (disc > 0.5 ? 0.25 + level : 0.02 + level) * (0.5 + e)) { lit = true; fresh = 1.0; dir = (float(k) + 1.0) / 16.0; hue = clamp(slow * slow * 1.1, 0.02, 1.0); } }
  o = vec4(lit ? 1.0 : 0.0, fresh, dir, hue); }`;
