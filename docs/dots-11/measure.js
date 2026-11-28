// Milestone step 6: measured checks, run inside the face itself (Station's window cannot take scripts from outside).
// Active only with ?measure (Station: LS_FACE_QUERY=measure&frames=states.jsonl). Uses the scripted states so every run
// sees the same music, then reports to Station (`stats` command; read back from /api/state as engine stats).
//  - frame timing for 10 s while playing (requestAnimationFrame intervals);
//  - pixels: the canvas is exactly the screen's device pixels;
//  - flicker: a burst of 120 consecutive frames over a 1024 x 1024 crop (score, groove, label edge), counting one-frame
//    flips (a pixel that changes and returns on the next frame), while playing and while paused (paused must be 0);
//  - true black: with true black on, every pixel outside the disc is exactly 0,0,0.
if (new URLSearchParams(location.search).has("measure")) (async () => {
  const raf = () => new Promise(r => requestAnimationFrame(r)), wait = ms => new Promise(r => setTimeout(r, ms));
  const until = async f => { while (!f()) await wait(20); };
  await until(() => window.__goto && window.__frame);
  const res = { at: new Date().toISOString(), ua: navigator.userAgent.match(/Edg\/[\d.]+|Chrome\/[\d.]+/)?.[0] };
  const r = canvas.getBoundingClientRect(), dpr = devicePixelRatio;
  res.pixels = { canvas: [canvas.width, canvas.height], css: [r.width, r.height], dpr, screen: [Math.round(screen.width * dpr), Math.round(screen.height * dpr)],
    viewport: [innerWidth, innerHeight],
    exact: Math.abs(r.width * dpr - canvas.width) < 0.01 && Math.abs(r.height * dpr - canvas.height) < 0.01 && canvas.width === Math.round(screen.width * dpr) && canvas.height === Math.round(screen.height * dpr) };
  // ---- frame timing while playing ----
  __goto(10); await wait(1500);
  const iv = []; let last = performance.now();
  for (let i = 0; i < 1500 && performance.now() - last < 60000; i++) { await raf(); const t = performance.now(); iv.push(t - last); last = t; if (iv.length > 1 && iv.reduce((a, b) => a + b, 0) > 10000) break; }
  iv.shift(); const s = [...iv].sort((a, b) => a - b), q = p => s[Math.min(s.length - 1, Math.floor(p * s.length))], mean = iv.reduce((a, b) => a + b, 0) / iv.length;
  const period = q(0.5);
  res.timing = { frames: iv.length, fps: +(1000 / mean).toFixed(1), p50_ms: +q(0.5).toFixed(2), p99_ms: +q(0.99).toFixed(2), p999_ms: +q(0.999).toFixed(2), max_ms: +s[s.length - 1].toFixed(2),
    late_frames: iv.filter(x => x > period * 1.5).length, script_ms: +workMs.toFixed(2) };
  // ---- flicker bursts ----
  const gl = canvas.getContext("webgl2"), W = canvas.width, H = canvas.height, R = Math.floor(H * 0.47), S = Math.min(1024, W, H);
  const x0 = Math.round(W / 2 + R * 0.25), y0 = Math.round(H / 2 - S / 2);   // from inside the label edge out through the groove and score
  // each captured frame steps the scripted clock by exactly `step` seconds (1/120 = the TV's rate; 0 = held still), so
  // the time reading pixels takes (the page drops to about 25 fps) changes neither the motion per frame nor the state
  const burst = async (n, from, step) => { let a = null, b = null, flips = 0; const px = new Uint8Array(S * S);
    for (let i = 0; i < n; i++) { window.__pin = Math.round((from + i * step) * 120); await raf(); await raf(); const c = new Uint8Array(S * S * 4); gl.readPixels(Math.max(0, Math.min(W - S, x0)), y0, S, S, gl.RGBA, gl.UNSIGNED_BYTE, c);
      if (a) for (let k = 0; k < S * S; k++) { const j = k * 4; if (a[j] === c[j] && a[j + 1] === c[j + 1] && a[j + 2] === c[j + 2] && (b[j] !== a[j] || b[j + 1] !== a[j + 1] || b[j + 2] !== a[j + 2])) { flips++; px[k] = 1; } }
      a = b; b = c; }
    window.__pin = undefined; return { frames: n, step_s: step, crop: [S, S], one_frame_flips: flips, pixels_that_flipped: px.reduce((x, v) => x + v, 0) }; };
  __goto(12); await wait(800); res.flicker_playing = await burst(120, 12, 1 / 120);
  __goto(20.6); await wait(1500); res.flicker_paused = await burst(120, 20.6, 0);
  // ---- transitions (owner, 28 Nov: "every transition should be seamless") ----
  // lit groove pixels in the crop's groove band, against the ground as drawn this frame
  const lit = () => { const c = new Uint8Array(S * S * 4), xs = Math.max(0, Math.min(W - S, x0)); gl.readPixels(xs, y0, S, S, gl.RGBA, gl.UNSIGNED_BYTE, c); let n = 0;
    for (let k = 0; k < S * S; k++) { const px = xs + (k % S), py = y0 + Math.floor(k / S), r = Math.hypot(px + 0.5 - W / 2, py + 0.5 - H / 2); if (r < R * 0.41 || r > R * 0.69) continue;
      const j = k * 4; if (Math.abs(c[j] - GR[0]) + Math.abs(c[j + 1] - GR[1]) + Math.abs(c[j + 2] - GR[2]) > 24) n++; } return n; };
  const d0 = DEMOS[cur], TAU = 2 * Math.PI;
  // song change at 35 s in the script: step through it 1/30 s a frame
  { __goto(31); await wait(1200); const rows = []; let lastRot = null;
    for (let i = 0; i < 210; i++) { window.__pin = Math.round((32 + i / 30) * 120); await raf(); await raf();
      const rot = d0.rot, st = lastRot === null ? null : ((rot - lastRot) % TAU + TAU) % TAU; lastRot = rot; rows.push({ n: lit(), st }); }
    window.__pin = undefined;
    const pre = rows.slice(0, 80).reduce((a, r) => a + r.n, 0) / 80, steps = rows.filter(r => r.st !== null).map(r => r.st), med = [...steps].sort((a, b) => a - b)[steps.length >> 1];
    let drop = 0; for (let i = 1; i < rows.length; i++) drop = Math.max(drop, (rows[i - 1].n - rows[i].n) / Math.max(1, pre));
    res.song_change = { frames: rows.length, groove_px_before: Math.round(pre), max_drop_pct: +(drop * 100).toFixed(1), rot_step_deg: +(med * 180 / Math.PI).toFixed(3),
      rot_step_dev_deg: +(Math.max(...steps.map(x => Math.abs(x - med))) * 180 / Math.PI).toFixed(3) }; }
  // resize and the settings sheet: the groove must still be there afterwards
  { __goto(30); await wait(800); window.__pin = 30 * 120; for (let i = 0; i < 4; i++) await raf();
    const a = lit(); stage.style.inset = "8%"; for (let i = 0; i < 8; i++) await raf(); stage.style.inset = ""; for (let i = 0; i < 8; i++) await raf();
    const b = lit(); if (typeof sheetOpen === "function") { sheetOpen(true); for (let i = 0; i < 8; i++) await raf(); sheetOpen(false); for (let i = 0; i < 8; i++) await raf(); }
    const c = lit(); window.__pin = undefined;
    res.keep = { groove_px: a, after_resize_pct: +(b / Math.max(1, a) * 100).toFixed(1), after_settings_pct: +(c / Math.max(1, a) * 100).toFixed(1) }; }
  // ---- true black ----
  const black0 = BLACK; setBlk(true); await wait(600); await raf();
  const all = new Uint8Array(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, all);
  let outside = 0, notZero = 0, offAll = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const j = (y * W + x) * 4, z = !all[j] && !all[j + 1] && !all[j + 2]; if (z) offAll++;
    if (Math.hypot(x + 0.5 - W / 2, y + 0.5 - H / 2) > R * 1.02) { outside++; if (!z) notZero++; } }
  res.true_black = { outside_disc: outside, outside_not_000: notZero, share_of_screen_000: +(offAll / (W * H) * 100).toFixed(2) };
  setBlk(black0);
  res.pass = { fps60: res.timing.fps >= 59, fps120: res.timing.fps >= 118, pixels: res.pixels.exact, black: notZero === 0, flicker_paused: res.flicker_paused.one_frame_flips === 0 };
  window.__measured = res; console.log("measure", JSON.stringify(res));
  fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "stats", fps: res.timing.fps, p50: res.timing.p50_ms, p999: res.timing.p999_ms, frames: res.timing.frames,
    renderer: "webgl2", output: "lathe", width: W, height: H, face: res }) }).catch(() => {});
})();
