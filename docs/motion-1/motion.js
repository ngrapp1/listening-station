// Motion round 1 (owner, 27 Nov): "an animation and transition phase for things like these settings, as well as from one
// song to the next". Three distinct approaches, each covering the settings opening and closing, a value changing, and the
// colours breathing from one song's cover to the next. All motion is in whole pixels or in a fixed pixel order; the
// playback speed buttons (1x, 0.5x, 0.2x) slow every transition.

// ---- song to song: the palette moves from the old cover's inks to the new one's ----
// "none" (as built: the new inks at once); "breath" (the inks sink toward the ground for 1.6 s, then rise in the new
// song's colours over 2.6 s); "crossfade" (a slow, even blend over 6 s, no dip, for crossfading players); "pulse" (the
// inks brighten once, by a quarter, over the first 1.2 s while settling into the new colours over 3 s)
const SONGM = { kind: "none" };   // (SONG is taken: the Evening board keeps the song name in it)
let PT = null;
const clonePal = p => JSON.parse(JSON.stringify(p));
const smooth = t => t * t * (3 - 2 * t);
const usePalette0 = usePalette;
usePalette = function (src, name) {
  const from = PAL ? clonePal(PAL) : null; usePalette0(src, name);
  if (from && SONGM.kind !== "none") { PT = { from, to: clonePal(PAL), t0: performance.now(), kind: SONGM.kind }; PAL = clonePal(from); }
};
function palBlend(A, B, t, dip, bright) {
  const mix = (a, b) => a.map((v, i) => v + (b[i] - v) * t), out = { kd: mix(A.kd, B.kd) };
  const inkOf = (a, b) => mix(a, b).map((v, i) => Math.min(1, (v + (out.kd[i] - v) * dip) * bright));
  for (const k of ["k1", "k2", "k3", "kl"]) out[k] = inkOf(A[k], B[k]);
  out.q = A.q.map((q, i) => inkOf(q, B.q[i]));
  return out;
}
function palFrame() {
  requestAnimationFrame(palFrame);
  if (!PT) return;
  const e = (performance.now() - PT.t0) / 1000 * Math.max(0.05, speed); let P, done = false;
  if (PT.kind === "breath") { if (e < 1.6) P = palBlend(PT.from, PT.from, 0, 0.8 * smooth(e / 1.6), 1); else { const a = smooth(Math.min(1, (e - 1.6) / 2.6)); P = palBlend(PT.to, PT.to, 0, 0.8 * (1 - a), 1); done = e >= 4.2; } }
  else if (PT.kind === "crossfade") { P = palBlend(PT.from, PT.to, smooth(Math.min(1, e / 6)), 0, 1); done = e >= 6; }
  else { P = palBlend(PT.from, PT.to, smooth(Math.min(1, e / 3)), 0, 1 + 0.25 * Math.sin(Math.PI * Math.min(1, e / 1.2))); done = e >= 3; }
  PAL = done ? PT.to : P; if (done) PT = null;
  tint(); stage.style.background = GROUND; if (done) SHEET.dirty = true;
}
requestAnimationFrame(palFrame);
// T: a new song's cover arrives (the next test cover), as it would live: the disc carries on, only the inks change
{ let ti = 0; addEventListener("keydown", e => { if (e.key.toLowerCase() !== "t" || /TEXTAREA|INPUT/.test(e.target.tagName)) return;
    ti = (ti + 1) % TESTS.length; usePalette(testCover(TESTS[ti][1]), "Test cover: " + TESTS[ti][0]); if (!PT) { tint(); stage.style.background = GROUND; } SHEET.dirty = true; }); }

// ---- the board: the Lathe as kept with the Dial, once per approach ----
{ const L = DEMOS[0], common = { opts: L.opts, status: L.status, rule: L.rule }, V = [
    { name: "As built", sheet: "none", songMotion: "none", what: "No motion, for comparison: the Dial appears and changes at once, and a new song's colours arrive at once.",
      try: ["P opens and closes the Dial; arrows choose and change.", "T: a new song's cover arrives."], spec: [["Settings", "instant"], ["Song to song", "instant"]] },
    { name: "Dissolve and breath", sheet: "dissolve", songMotion: "breath", what: "The Dial arrives and leaves pixel by pixel, in a fixed 8 × 8 order, the way the instrument already lets pixels drop out; every change dissolves in the same order. From one song to the next the colours breathe: the inks sink toward the ground, then rise again in the new cover's colours.",
      try: ["P: watch the Dial assemble out of single pixels.", "Arrows: each change dissolves in.", "T: the breath between two covers. Try 0.2x to see it slowly."],
      spec: [["Open, close", "320 ms; 64 steps of an 8 × 8 ordered pattern"], ["Change", "180 ms, same order"], ["Song", "out 1.6 s to 80 % of the way to the ground, in 2.6 s in the new inks; smooth steps"]] },
    { name: "Drawer and crossfade", sheet: "drawer", songMotion: "crossfade", what: "The Dial slides in from the edge of the screen like a drawer, in whole-pixel steps, easing to a stop; values change at once, like a mechanism. From one song to the next the colours blend evenly over six seconds with no dip, gradual and quiet, for players that crossfade.",
      try: ["P: the drawer.", "Arrows: values switch at once.", "T: the slow blend between covers."],
      spec: [["Open, close", "280 ms, cubic ease-out, whole pixels"], ["Change", "instant"], ["Song", "6 s even blend, smooth step, no dip"]] },
    { name: "Lathe cut and pulse", sheet: "cut", songMotion: "pulse", what: "A one-pixel line, like the lathe's cutting tool, travels across the Dial and leaves the new picture behind it: opening, closing and every change are cut in. From one song to the next the inks swell once, a single soft pulse, while they settle into the new cover's colours.",
      try: ["P: the cut opening.", "Arrows: each change is cut in.", "T: the pulse between covers."],
      spec: [["Open, close", "260 ms, cubic ease-out; the tool line 1 px in the accent ink"], ["Change", "200 ms"], ["Song", "one swell to 125 % over 1.2 s; new inks over 3 s"]] }];
  DEMOS.length = 0;
  for (const v of V) DEMOS.push(Object.assign(Object.create(Object.getPrototypeOf(L)), L, common, v));
  // (the variant field is songMotion, not song: the Lathe keeps the current song's name in self.song)
  let seen = -1; const follow = () => { requestAnimationFrame(follow); if (cur !== seen && cur >= 0) { seen = cur; SHEET.motion = DEMOS[cur].sheet; SONGM.kind = DEMOS[cur].songMotion; } };
  setTimeout(() => { for (let i = 1; i < DEMOS.length; i++) opts[i] = opts[0]; SHEET.open = true; SHEET.dirty = true; follow(); }, 0);
}
// on this board E would jump to the last variant (the Lathe's E opens the evening view, which this board does not carry)
document.addEventListener("keydown", e => { if (e.key.toLowerCase() === "e" && !/TEXTAREA|INPUT/.test(e.target.tagName)) e.stopPropagation(); }, true);
