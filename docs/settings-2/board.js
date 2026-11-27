// Settings, round 2 (owner, 27 Nov, on motion round 1): the Dial kept with Dissolve, plus Rotate in; type redone:
// Michroma only for the setting's title, small; Doto for the value, the one-sentence description and the hints; values
// near the title's size. Two Doto treatments: solid at one pixel per pixel, or dots (one Doto dot = one screen pixel).
{ const L = DEMOS[0], common = { opts: L.opts, status: L.status, rule: L.rule }, V = [
    { name: "Dissolve, solid type", motion: "dissolve", type: "solid", what: "The kept motion with the new type. Titles in Michroma, small; everything else in Doto, drawn solid at one pixel per pixel. One sentence per setting.",
      try: ["P opens and closes; arrows choose and change.", "Read a few settings from where you sit."], spec: [["Title", "Michroma, cap 1.25 % of the height"], ["Value", "Rewind figures or Doto, about 1.3 %"], ["Body", "Doto solid, cap 0.85 %"], ["Motion", "Dissolve, 320 / 180 ms"]] },
    { name: "Dissolve, dot type", motion: "dissolve", type: "dots", what: "The same, with Doto as dots: every dot of a letter is a single screen pixel, spaced on a 2 px (or larger) pitch, like the rest of the instrument.",
      try: ["Look closely: one dot, one pixel.", "Compare legibility with solid type."], spec: [["Body", "Doto dots, 1 px each, pitch from the size"], ["Motion", "Dissolve"]] },
    { name: "Rotate in, solid type", motion: "rotate", type: "solid", what: "The Dial swings in about the disc's centre, as if it were part of the circle; closing swings it out, and each change turns the old reading out and the new one in by a small step, like a detent. Drawn without smoothing, every pixel taken whole.",
      try: ["P: watch it swing in around the disc.", "Arrows: each change turns like a detent."], spec: [["Open, close", "420 ms, 0.55 rad about the disc's centre, cubic ease-out"], ["Change", "240 ms, 0.14 rad"], ["Type", "solid"]] },
    { name: "Rotate in, dot type", motion: "rotate", type: "dots", what: "Rotate in with the dot type.", try: ["P and the arrows."], spec: [["Motion", "Rotate in"], ["Type", "dots"]] }];
  DEMOS.length = 0;
  for (const v of V) DEMOS.push(Object.assign(Object.create(Object.getPrototypeOf(L)), L, common, v));
  let seen = -1; const follow = () => { requestAnimationFrame(follow); if (cur !== seen && cur >= 0) { seen = cur; SHEET.motion = DEMOS[cur].motion; SHEET.type = DEMOS[cur].type; SHEET.dirty = true; } };
  setTimeout(() => { for (let i = 1; i < DEMOS.length; i++) opts[i] = opts[0]; SHEET.open = true; SHEET.dirty = true; follow(); }, 0);
}
document.addEventListener("keydown", e => { if (e.key.toLowerCase() === "e" && !/TEXTAREA|INPUT/.test(e.target.tagName)) e.stopPropagation(); }, true);
