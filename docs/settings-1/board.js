// The settings board (round 1): three copies of the Lathe as kept, one per sheet, sharing one set of settings.
{ const L = DEMOS[0], meta = [
    { name: "Rule sheet", what: "Every setting on one ruled line down the right of the screen: the Lathe's eight, then Station's seven. Labels engraved in Michroma; numbers in Rewind's dot figures; choices printed side by side with the chosen one lit, the rest ghosted. The line you are on carries a short bar in the accent ink. Nothing moves except what you change.",
      try: ["↑ ↓ to choose a line, ← → to change it; or click a choice.", "Change Seconds a turn and watch the disc behind follow at once.", "P hides and shows the sheet."],
      spec: [["Width", "30 % of the screen (at least 30 % of its height)"], ["Line", "4.6 % of the screen height; rule 1 px at 12 % ink"], ["Type", "Michroma 1.25 %; values: dot figures 2.2 % tall on whole device pixels, Doto 1.7 %"], ["Settings", "15: Lathe 8, Station 7 (user-relevant only, of what is wired)"]] },
    { name: "Dial", what: "One setting at a time, as large as the label on the disc. All fifteen sit as ticks on an arc at the sheet's edge, like the bezel; the one you are on is long and in the accent ink. Made to be turned: the Surface Dial (or ↑ ↓) walks the arc, a press (or ← →) changes the value. Readable from the armchair.",
      try: ["↑ ↓ walk the arc; ← → change.", "Click the arc above or below the middle to step.", "Compare legibility from across the room with the other two."],
      spec: [["Width", "34 % of the screen"], ["Arc", "15 ticks of whole-pixel dots, the chosen one twice as long"], ["Value", "dot figures 7 % of the screen tall, or Doto 5.4 %"], ["Controls", "Dial rotate = choose, press = change (wiring the Dial to the face is the next step if kept)"]] },
    { name: "Liner notes", what: "The settings set like the back of a record sleeve: Side A is the Lathe, Side B is Station, each setting numbered like a track (A1 to A8, B1 to B7) with a dotted leader to its value. Everything readable at once, small and dense, like printed notes you read up close.",
      try: ["↑ ↓ choose; ← → change; click a line to cycle a choice.", "Read it top to bottom as you would a sleeve.", "P hides and shows the sheet."],
      spec: [["Width", "36 % of the screen"], ["Line", "3.4 %; dotted leader at 35 % ink"], ["Type", "Michroma 1.1 %; values Doto 1.45 %; track numbers Doto"], ["Order", "Side A Lathe (8), Side B Station (7)"]] }];
  DEMOS.length = 0;
  for (const m of meta) DEMOS.push(Object.assign(Object.create(Object.getPrototypeOf(L)), L, m, { rule: L.rule }));
  setTimeout(() => { opts[1] = opts[0]; opts[2] = opts[0]; sheetFrame(); }, 0);
}
// on this board E would jump to the third sheet (the Lathe's E opens the evening view, which this board does not carry)
document.addEventListener("keydown", e => { if (e.key.toLowerCase() === "e" && !/TEXTAREA|INPUT/.test(e.target.tagName)) e.stopPropagation(); }, true);
