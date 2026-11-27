// Round 7: refinements of the 13 studies kept from rounds 3 to 6. Each board shows the study as kept, then two refinements.
// Shared here: a type mask that also carries the cover (8 x 8) for shader studies, curved type, and a record label in print.
const px1080 = (c, v) => Math.max(1, Math.round(v * c.height / 1080));
const TGL = `uniform float mrows;
vec3 cv8(vec2 uv) { ivec2 q = clamp(ivec2(floor(uv * 8.0)), ivec2(0), ivec2(7)); return texelFetch(img, ivec2(q.x, int(mrows) + q.y), 0).rgb; }   // the cover, 8 x 8, nearest
float mk(ivec2 c) { return c.x >= 0 && c.y >= 0 && c.x < int(imgres.x) && c.y < int(mrows) ? texelFetch(img, c, 0).r : 0.0; }                        // the type mask, one texel per cell (row 0 = top)
`;
let COVIMG = null, COVKEY = "";
function coverImg() { if (COVKEY !== COVER.map) { COVKEY = COVER.map; COVIMG = new Image(); COVIMG.src = COVER.map; } return COVIMG; }
function maskWithCover(G) { const c = Object.assign(document.createElement("canvas"), { width: Math.max(8, G.c), height: G.r + 8 }), x = c.getContext("2d"), d = x.createImageData(c.width, G.r);
  for (let j = 0; j < G.r; j++) for (let i = 0; i < G.c; i++) { const v = G.a[j * G.c + i], q = (j * c.width + i) * 4; d.data[q] = v === 2 ? 255 : v === 1 ? 64 : 0; d.data[q + 1] = G.b && G.b[j * G.c + i] === 2 ? 255 : 0; d.data[q + 3] = 255; }
  x.putImageData(d, 0, 0); const im = coverImg(); if (im.complete && im.naturalWidth) { x.imageSmoothingEnabled = false; x.drawImage(im, 0, G.r, 8, 8); } return c; }
// upload the mask when the text, the cover or the GL context changes; returns the number of mask rows (the cover sits below them)
function upMask(self, cols, rows, I, build, extraKey = "") { if (self.gref !== self.g) { self.gref = self.g; self.rk = null; } const ck = COVER.map + (coverImg().complete ? 1 : 0) + extraKey; if (self.ck !== ck) { self.ck = ck; self.rk = null; }
  if (readout(self, cols, rows, I, build)) self.g.setImg(maskWithCover(self.G)); return self.G ? self.G.r : rows; }
// a shader study with the cover's colours (k1 k2 k3 kl kd, q0..q3) and the type mask
const TS = (meta, def, extra, steps) => { def.show = COLGL + TGL + def.show; if (def.sim) def.sim = COLGL + TGL + def.sim; return S(meta, def, (s, o, self, dt) => Object.assign(colU(), extra ? extra(s, o, self, dt) : null), steps); };
// mixed letters and figures as one pattern (14 rows; caps occupy rows 2 to 8)
function textPat(str, maxW = 1e9) { const g = new Grid(Math.min(6000, Math.max(8, String(str).length * 14 + 8)), 14), w = Math.max(1, g.text(str, 0, 2, 1, maxW)), a = new Uint8Array(w * 14);
  for (let j = 0; j < 14; j++) for (let i = 0; i < w; i++) a[j * w + i] = g.a[j * g.c + i] === 2 ? 2 : 0; return { w, h: 14, a, top: 2 }; }
// a pattern laid along a circle: top arcs read clockwise with letter tops outward, bottom arcs read the other way with tops inward
Grid.prototype.arc = function (P, cx, cy, r, a0, m = 1, bottom = false) { const n = P.w, dth = m / r;
  for (let j = 0; j < P.h; j++) for (let i = 0; i < n; i++) { if (P.a[j * n + i] !== 2) continue; const k = i - (n - 1) / 2, a = bottom ? a0 - k * dth : a0 + k * dth, rr = bottom ? r + (j - P.h / 2) * m : r - (j - P.h / 2) * m;
    const X = Math.round(cx + Math.sin(a) * rr), Y = Math.round(cy - Math.cos(a) * rr); if (X >= 0 && Y >= 0 && X < this.c && Y < this.r) this.a[Y * this.c + X] = 2; } };
// a record label in print, in cells: title on the top arc, artist on the bottom arc, the time above the spindle, time left and key below
function labelText(G, I, cx, cy, rc) {
  const arcW = Math.floor(rc * 0.8 * 2.3); G.arc(textPat(I.title || "", arcW), cx, cy, rc * 0.8, 0, 1, false);
  G.arc(textPat([I.artist, I.album].filter(Boolean).join(" · "), arcW), cx, cy, rc * 0.8, Math.PI, 1, true);
  const t = figPat(fmt(I.elapsed)), m = Math.max(1, Math.min(4, Math.floor(rc * 1.0 / t.w))); G.put(t, Math.round(cx - t.w * m / 2), Math.round(cy - rc * 0.16 - 7 * m), m);
  const l = textPat(fmt(-I.remaining) + "  " + (I.bpm ? Math.round(I.bpm) + " BPM" : "")); G.put(l, Math.round(cx - l.w / 2), Math.round(cy + rc * 0.14), 1);
  const k = textPat(I.key + "  " + I.chord.replace(" MAJOR", "").replace(" MINOR", "M"), Math.floor(rc * 1.3)); G.put(k, Math.round(cx - k.w / 2), Math.round(cy + rc * 0.14 + 12), 1); }
const swap = (keep, ...more) => { keep.name += " (as kept)"; DEMOS.length = 0; DEMOS.push(keep, ...more); };
