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
  const q = SONGM.p || {};   // round 2: out and in times (s), depth toward the ground, swell
  if (PT.kind === "breath") { const o = q.out || 1.6, n = q.in || 2.6, dp = q.depth ?? 0.8; if (e < o) P = palBlend(PT.from, PT.from, 0, dp * smooth(e / o), 1); else { const a = smooth(Math.min(1, (e - o) / n)); P = palBlend(PT.to, PT.to, 0, dp * (1 - a), 1); done = e >= o + n; } }
  else if (PT.kind === "crossfade") { const n = q.in || 6; P = palBlend(PT.from, PT.to, smooth(Math.min(1, e / n)), 0, 1); done = e >= n; }
  else { const n = q.in || 3, sw = q.swell || 0.25; P = palBlend(PT.from, PT.to, smooth(Math.min(1, e / n)), 0, 1 + sw * Math.sin(Math.PI * Math.min(1, e / 1.2))); done = e >= n; }
  PAL = done ? PT.to : P; if (done) PT = null;
  tint(); stage.style.background = GROUND; if (done) SHEET.dirty = true;
}
requestAnimationFrame(palFrame);
// T: a new song's cover arrives (the next test cover), as it would live: the disc carries on, only the inks change
{ let ti = 0; addEventListener("keydown", e => { if (e.key.toLowerCase() !== "t" || /TEXTAREA|INPUT/.test(e.target.tagName)) return;
    ti = (ti + 1) % TESTS.length; usePalette(testCover(TESTS[ti][1]), "Test cover: " + TESTS[ti][0]); if (!PT) { tint(); stage.style.background = GROUND; } SHEET.dirty = true; }); }

// ---- the board (song transitions, round 2; owner, 27 Nov: "they didn't seem to come through visibly") ----
// A new song's cover arrives on its own every 12 s (T still brings one at once); a caption on the stage names the
// transition and counts down to the next song. Four stronger transitions, all colour across the whole picture.
{ const L = DEMOS[0], common = { opts: L.opts, status: L.status, rule: L.rule }, V = [
    { name: "Breath, deeper", songMotion: "breath", p: { out: 2, in: 3, depth: 1 }, what: "The kept breath, deeper: the inks sink all the way to the ground over 2 s, then rise in the new cover's colours over 3 s.", try: ["Wait for the next song (the caption counts down), or press T.", "Try 0.5x."], spec: [["Out", "2 s to the ground"], ["In", "3 s in the new inks"]] },
    { name: "Long breath", songMotion: "breath", p: { out: 4, in: 6, depth: 1 }, what: "A slow exhale and inhale: 4 s down to the ground, 6 s up into the new colours. The change is felt more than seen.", try: ["Let two songs change on their own."], spec: [["Out", "4 s"], ["In", "6 s"]] },
    { name: "Slow crossfade", songMotion: "crossfade", p: { in: 8 }, what: "No dip: the old cover's colours turn into the new ones evenly over 8 s, for players that crossfade.", try: ["Watch the label paper and the groove dye change hue."], spec: [["Blend", "8 s, smooth step"]] },
    { name: "Strong pulse", songMotion: "pulse", p: { in: 3, swell: 0.6 }, what: "The inks swell once, by 60 %, as the new song arrives, and settle into its colours over 3 s.", try: ["Watch the bezel and the score flare once."], spec: [["Swell", "60 % over 1.2 s"], ["Settle", "3 s"]] }];
  DEMOS.length = 0;
  for (const v of V) DEMOS.push(Object.assign(Object.create(Object.getPrototypeOf(L)), L, common, v));
  let seen = -1, next = performance.now() + 12000; const cap = document.createElement("div");
  cap.style.cssText = "position:absolute;left:16px;bottom:12px;z-index:6;font:800 13px Doto,monospace;letter-spacing:0.08em;color:#ece8de;opacity:0.75;pointer-events:none";
  const follow = () => { requestAnimationFrame(follow); if (!cap.parentNode) stage.append(cap);
    if (cur !== seen && cur >= 0) { seen = cur; SONGM.kind = DEMOS[cur].songMotion; SONGM.p = DEMOS[cur].p; next = performance.now() + 4000; }
    const left = (next - performance.now()) / 1000;
    if (left <= 0) { dispatchEvent(new KeyboardEvent("keydown", { key: "t" })); next = performance.now() + 12000 / Math.max(0.05, speed); }
    cap.textContent = (DEMOS[cur] ? DEMOS[cur].name.toUpperCase() : "") + (PT ? "   CHANGING" : "   NEXT SONG IN " + Math.max(0, Math.ceil(left)) + " S"); };
  setTimeout(() => { for (let i = 1; i < DEMOS.length; i++) opts[i] = opts[0]; follow(); }, 0);
}
document.addEventListener("keydown", e => { if (e.key.toLowerCase() === "e" && !/TEXTAREA|INPUT/.test(e.target.tagName)) e.stopPropagation(); }, true);
