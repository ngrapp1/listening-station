// Round 10, board 2: the evening. The listening session kept as an object: every track adds to it. Stored in this browser between visits.
const EVE = (() => { let E = []; try { E = JSON.parse(localStorage.getItem("ls-evening") || "[]"); } catch (e) {} return { tracks: E, saved: 0, cur: null }; })();
function eveUpdate(s, dt, demo) {
  if (demo && !EVE.demo) { EVE.demo = true; EVE.real = EVE.tracks; EVE.tracks = Array.from({ length: 6 }, (_, k) => ({ title: "Demo track " + (k + 1), artist: "Generated", key: ["A MINOR", "C MAJOR", "E MINOR", "G MAJOR", "D MINOR", "F MAJOR"][k], bpm: 96 + k * 9, start: Date.now() - (6 - k) * 240000, dur: 180 + k * 20,
    lv: Array.from({ length: (180 + k * 20) * 2 }, (_, i) => Math.max(0, Math.min(1, 0.35 + 0.3 * Math.sin(i / (14 + k * 3)) + 0.2 * Math.sin(i / 3.1 + k))) ), cn: Array.from({ length: (180 + k * 20) * 2 }, (_, i) => 0.3 + 0.15 * Math.sin(i / (30 + k * 5) + k)) })); EVE.cur = null; }
  if (!demo && EVE.demo) { EVE.demo = false; EVE.tracks = EVE.real; EVE.cur = null; }
  if (EVE.demo) return EVE.tracks;
  const I = trackInfo(s, EVE, dt), key = s.name + "|" + Math.round(s.duration);
  if (!EVE.cur || EVE.cur.k !== key) { EVE.cur = { k: key, title: I.title || "Untitled", artist: I.artist || "", key: "", bpm: 0, start: Date.now(), dur: s.duration, lv: [], cn: [] }; EVE.tracks.push(EVE.cur); if (EVE.tracks.length > 40) EVE.tracks.shift(); }
  const c = EVE.cur; c.key = I.key; c.bpm = Math.round(I.bpm || 0); c.dur = s.duration; let w = 0, t = 0; for (let k = 0; k < 64; k++) { w += s.bands[k]; t += s.bands[k] * k / 63; }
  while (c.lv.length < Math.floor(s.time * 2)) { c.lv.push(Math.round(s.level * 100) / 100); c.cn.push(Math.round((w > 0.01 ? t / w : 0.3) * 100) / 100); }
  EVE.saved += dt; if (EVE.saved > 10) { EVE.saved = 0; try { localStorage.setItem("ls-evening", JSON.stringify(EVE.tracks.map(({ k, ...r }) => r))); } catch (e) {} }
  return EVE.tracks; }
const EVE_OPTS = [["pp", "Print pitch (px at 1080)", 1, 3, 1, 1], ["demo", "Show a demo evening (6 made-up tracks)", 0, 1, 1, 0], COVOPT];
const clock = t => { const d = new Date(t); return String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0"); };
const DEMOS = [
  { name: "Evening rings", rule: "on or off, the cover's colours or round 2's inks",
    opts: EVE_OPTS,
    what: "One disc for the whole evening. One pixel is half a second of one track. The first track you play is the outer ring; each new track adds the next ring inward, one full turn per track, so the disc keeps the order of the night. Each ring is drawn as its loudness, dotted, and dyed by how bright each moment sounded; its title is set in Michroma round the outside of the ring where it begins. The ring being played grows round the disc as the track goes on. The evening is kept in this browser, so tomorrow it starts where tonight left off until you clear it.",
    try: ["Play a few tracks and watch the rings stack inward.", "Turn on the demo evening to see six tracks at once (clearly made-up data).", "Colours 1 dyes the rings in the cover's palette."],
    spec: [["Ring", "One per track, outermost first; one turn = the track's length; ring width shrinks to fit up to 12 tracks"], ["Moment", "Half a second: dotted by loudness (ordered threshold), colour by spectral centroid in four steps"], ["Title", "Michroma, along the ring at its start"], ["Memory", "This browser's storage, up to 40 tracks"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); }, resize() {},
    frame(dt, s, o) { const T = eveUpdate(s, dt, o.demo), x = this.x, W = this.c.width, H = this.c.height, cx = W / 2, cy = H / 2, R0 = H * 0.46, R1 = H * 0.1, PP = px1080(this.c, o.pp), n = Math.max(1, Math.min(12, T.length)), band = (R0 - R1) / n;
      this.acc = (this.acc || 0) + dt; if (this.acc < 0.25 && this.drawn) return; this.acc = 0; this.drawn = 1; x.fillStyle = GROUND; x.fillRect(0, 0, W, H);
      T.slice(-12).forEach((tr, k) => { const rOut = R0 - k * band, th = Math.max(1, Math.floor(band * 0.55)), N = Math.max(1, tr.dur * 2);
        for (let i = 0; i < tr.lv.length; i++) { const a = i / N * 2 * Math.PI, l = tr.lv[i]; x.fillStyle = tintRGB(o, tr.cn[i] || 0.3); const step = Math.max(1, Math.round(1 / (rOut * 2 * Math.PI / N)));
          for (let q = 0; q < th; q++) { const rr = rOut - band * 0.32 - q, X = Math.round(cx + Math.sin(a) * rr), Y = Math.round(cy - Math.cos(a) * rr); if (l > bayer(X, Y) * 1.1) x.fillRect(X, Y, 1, 1); } }
        const G = new Grid(Math.ceil(W / PP), Math.ceil(H / PP)); G.arc(michPat(tr.title + (tr.artist ? "  ·  " + tr.artist : ""), 7, 1), cx / PP, cy / PP, (rOut - band * 0.12) / PP, 0.35, 1, false); x.fillStyle = inkRGB(o, "kl"); for (let i = 0; i < G.a.length; i++) if (G.a[i] === 2) x.fillRect((i % G.c) * PP, Math.floor(i / G.c) * PP, PP, PP); });
      const P = michPat(T.length + (T.length === 1 ? " TRACK" : " TRACKS") + "  ·  " + clock(T[0] ? T[0].start : Date.now()), 7, 1); x.fillStyle = inkRGB(o, "k1"); putPat(x, P, Math.round(cx - P.w * PP / 2), Math.round(cy - 4 * PP), PP); } },

  { name: "Night sheet", rule: "on or off, the cover's colours or round 2's inks",
    opts: EVE_OPTS.concat([["per", "Seconds per frame", 1, 10, 1, 4]]),
    what: "The evening as a contact sheet. One pixel is part of a frame of one track. Each track is a row: its title printed at the left in Michroma, then its frames in order, a few seconds each, as dots sized and dithered by loudness and dyed by brightness, the way a photographer's contact sheet shows a whole roll. Rows stack downward through the night, so the sheet reads like a diary of the listening: long tracks, quiet tracks, the loud stretch after midnight.",
    try: ["Play several tracks, then read the sheet top to bottom.", "Seconds per frame 2 for fine rows; 10 for a few bold frames per track.", "Turn on the demo evening to see a full sheet."],
    spec: [["Row", "One per track, newest at the bottom, up to the screen's height"], ["Frame", "Square cell; dot radius and dither from that stretch's loudness; colour from its spectral centroid"], ["Label", "Michroma title and start clock time at the left"], ["Memory", "As Evening rings"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); }, resize() {},
    frame(dt, s, o) { const T = eveUpdate(s, dt, o.demo), x = this.x, W = this.c.width, H = this.c.height, PP = px1080(this.c, o.pp); this.acc = (this.acc || 0) + dt; if (this.acc < 0.3 && this.drawn) return; this.acc = 0; this.drawn = 1;
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const L = W * 0.22, cell = Math.max(6, Math.floor(Math.min((W - L - 20) / Math.max(10, Math.ceil(Math.max(...T.map(t => t.dur), 60) / o.per)), (H - 40) / Math.max(4, T.length)))), rows = T.slice(-Math.floor((H - 40) / cell));
      rows.forEach((tr, rI) => { const y0 = 20 + rI * cell, P = michPat(tr.title, Math.min(9, Math.max(5, Math.floor(cell / PP * 0.3))), 1), Pc = michPat(clock(tr.start), 5, 1); x.fillStyle = inkRGB(o, "kl"); putPat(x, P, 16, y0 + 2, PP); x.fillStyle = inkRGB(o, "k1"); putPat(x, Pc, 16, y0 + 4 + P.h * PP, PP);
        const per2 = o.per * 2; for (let f = 0; f * per2 < tr.lv.length; f++) { let l = 0, c = 0, n = 0; for (let i = f * per2; i < Math.min(tr.lv.length, (f + 1) * per2); i++) { l = Math.max(l, tr.lv[i]); c += tr.cn[i] || 0.3; n++; } c /= n || 1;
          const X0 = Math.round(L + f * cell), R = (0.2 + 0.75 * l) * cell / 2; x.fillStyle = tintRGB(o, c); for (let yy = 0; yy < cell; yy++) for (let xx = 0; xx < cell; xx++) { const dx = xx + 0.5 - cell / 2, dy = yy + 0.5 - cell / 2; if (dx * dx + dy * dy < R * R && bayer(X0 + xx, y0 + yy) < 0.3 + 0.7 * l) x.fillRect(X0 + xx, y0 + yy, 1, 1); } } }); } },

  { name: "Evening ledger", rule: "on or off, the cover's colours or round 2's inks",
    opts: EVE_OPTS,
    what: "The evening kept like a logbook, typeset. One pixel is a dot of print or of a level strip. Each track gets a line, as in a ship's log or a radio station's play log: the clock time it started, the title and artist in Michroma, its length, its key and tempo in small print, and a strip of dots beside it showing its loudness from start to end. The track playing now is at the bottom with its strip still growing. It is the most legible of the evening objects, and the one that reads best from across the room.",
    try: ["After a few tracks, read the night down the left column of times.", "Compare the strips: which track was loudest, which quietest.", "Print pitch 2 or 3 for reading from the chair."],
    spec: [["Line", "Clock time · title · artist · length · key · tempo, Michroma at two sizes; Rewind figures for the clock"], ["Strip", "60 dots, each the loudness of a 60th of the track, dithered in a 3-dot column"], ["Order", "Oldest at the top; scrolls when the page is full"], ["Memory", "As Evening rings"]],
    init(c) { this.c = c; this.x = c.getContext("2d"); }, resize() {},
    frame(dt, s, o) { const T = eveUpdate(s, dt, o.demo), x = this.x, W = this.c.width, H = this.c.height, PP = px1080(this.c, o.pp); this.acc = (this.acc || 0) + dt; if (this.acc < 0.3 && this.drawn) return; this.acc = 0; this.drawn = 1;
      x.fillStyle = GROUND; x.fillRect(0, 0, W, H); const lh = 34 * PP, rows = T.slice(-Math.floor((H - 60 * PP) / lh)), head = michPat("THE EVENING  ·  " + T.length + " TRACKS", 9, 2); x.fillStyle = inkRGB(o, "k1"); putPat(x, head, 40 * PP, 16 * PP, PP);
      rows.forEach((tr, i) => { const y = 44 * PP + i * lh, G = new Grid(200, 14); G.figs(clock(tr.start), 0, 0, 2, false); x.fillStyle = inkRGB(o, "k1"); for (let k = 0; k < G.a.length; k++) if (G.a[k] === 2) x.fillRect(40 * PP + (k % 200) * PP, y + Math.floor(k / 200) * PP, PP, PP);
        const t1 = michPat(tr.title, 9, 1), t2 = michPat([tr.artist, fmt(tr.dur), tr.key, tr.bpm ? tr.bpm + " BPM" : ""].filter(Boolean).join("   ·   "), 5, 1); x.fillStyle = inkRGB(o, "kl"); putPat(x, t1, 110 * PP, y - PP, PP); x.fillStyle = inkRGB(o, "k2"); putPat(x, t2, 110 * PP, y + 13 * PP, PP);
        const sx = W - 60 * 6 * PP - 40 * PP; for (let k = 0; k < 60; k++) { const i0 = Math.floor(k / 60 * tr.dur * 2), l = tr.lv[i0]; if (l === undefined) break; x.fillStyle = tintRGB(o, tr.cn[i0] || 0.3); for (let q = 0; q < 6; q++) if (l > bayer(k, q) * 1.1) x.fillRect(sx + k * 6 * PP, y + q * 3 * PP, 4 * PP, 2 * PP); } }); } },
];
