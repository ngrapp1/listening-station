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
  // transitions are judged on a matte record: the groove finish and foil glint by design, frame to frame
  const keepO = { ...opts[0] }; Object.assign(opts[0], { finish: 0, sfin: 0, lfoil: 0 });
  // the groove's brightness: the summed difference from the ground over the groove band (a fade lowers it smoothly; a
  // threshold count drops all at once as a fading colour crosses it)
  const glow = () => { const c = new Uint8Array(S * S * 4), xs = Math.max(0, Math.min(W - S, x0)); gl.readPixels(xs, y0, S, S, gl.RGBA, gl.UNSIGNED_BYTE, c); let n = 0;
    for (let k = 0; k < S * S; k++) { const px = xs + (k % S), py = y0 + Math.floor(k / S), r = Math.hypot(px + 0.5 - W / 2, py + 0.5 - H / 2); if (r < R * 0.41 || r > R * 0.69) continue;
      const j = k * 4; n += Math.abs(c[j] - GR[0]) + Math.abs(c[j + 1] - GR[1]) + Math.abs(c[j + 2] - GR[2]); } return n / 255; };
  // what the page does at a song change, timed (the stalls measured 28 Nov: frames of 109 and 139 ms at the change)
  const cost = {}; const timeIt = (name, get, set) => { const f = get(); set(function (...a) { const t = performance.now(); try { return f.apply(this, a); } finally { const d = performance.now() - t; const c = cost[name] || (cost[name] = { calls: 0, max_ms: 0, total_ms: 0 }); c.calls++; c.max_ms = Math.max(c.max_ms, +d.toFixed(1)); c.total_ms = +(c.total_ms + d).toFixed(1); } }); };
  timeIt("upMask", () => upMask, f => upMask = f); timeIt("maskWithCover", () => maskWithCover, f => maskWithCover = f); timeIt("usePalette", () => usePalette, f => usePalette = f);
  timeIt("labelCover", () => labelCover, f => labelCover = f); timeIt("trackInfo", () => trackInfo, f => trackInfo = f);
  timeIt("michPat", () => michPat, f => michPat = f); timeIt("instMask", () => instMask, f => instMask = f);
  { const a0 = Grid.prototype.arc; Grid.prototype.arc = function (...a) { const t = performance.now(); try { return a0.apply(this, a); } finally { const d = performance.now() - t, c = cost.arc || (cost.arc = { calls: 0, max_ms: 0, total_ms: 0 }); c.calls++; c.max_ms = Math.max(c.max_ms, +d.toFixed(1)); c.total_ms = +(c.total_ms + d).toFixed(1); } }; }
  // song change at 35 s in the script, in real time as on the TV, twice: first nothing but the turn and the frame times
  // (constant speed and no long frame = no jump, no stall), then the groove's brightness every 4th frame (a hard cut
  // would drop it in one sample; reading pixels slows those frames, so the turn is not judged on that pass)
  const pass = async readGlow => { __goto(30); await wait(400); const rows = []; let lastRot = d0.rot, lastT = performance.now(), i = 0;
    while (window.__frame.i < 39 * 120) { await raf(); const now = performance.now(), dt = (now - lastT) / 1000; lastT = now;
      const st = ((d0.rot - lastRot) % TAU + TAU) % TAU; lastRot = d0.rot; const w = TAU / (d0.tptNow || 4);
      rows.push({ at: window.__frame.i, dev: Math.abs(((st - w * dt) % TAU + TAU + Math.PI) % TAU - Math.PI) * 180 / Math.PI, dt: dt * 1000, n: readGlow && i++ % 4 === 0 ? glow() : null, song: window.__frame.i >= 35 * 120, at: window.__frame.i, t: +sig.time.toFixed(4), pend: !!d0.pending, free: !!d0.free, oA: +(d0.oldA || 0).toFixed(2) }); }
    return rows; };
  { window.__trace = []; window.__trace2 = []; const a = await pass(false); const tr = window.__trace, tr2 = window.__trace2; window.__trace = null; window.__trace2 = null; const b = await pass(true);
    const ns = b.filter(r => r.n !== null), before = ns.filter(r => !r.song), pre = before.reduce((x, r) => x + r.n, 0) / Math.max(1, before.length);
    let drop = 0; for (let k = 1; k < ns.length; k++) drop = Math.max(drop, (ns[k - 1].n - ns[k].n) / Math.max(1, pre));
    // each drawn frame's own turn against the speed for that frame's time (from the disc's own record)
    const devs = [], dts = [], idx = []; for (let k = 6; k < tr.length; k += 3) { idx.push(k / 3); if (tr2[k / 3] && tr2[k / 3].free) continue; const dt = (tr[k] - tr[k - 3]) / 1000, dth = tr[k + 1] - tr[k - 2]; devs.push(Math.abs(dth - tr[k + 2] * dt) * 180 / Math.PI); dts.push(dt * 1000); }
    res.song_change = { frames: a.length, groove_px_before: Math.round(pre), max_drop_pct: +(drop * 100).toFixed(1), rot_step_deg: +(TAU / (d0.tptNow || 4) / 120 * 180 / Math.PI).toFixed(3),
      rot_step_dev_deg: +Math.max(...devs).toFixed(3), longest_frame_ms: +Math.max(...dts).toFixed(1), cost, rotWorst: (w => tr2.slice(w - 3, w + 3))(idx[devs.indexOf(Math.max(...devs))]), dimAt: (k => ns.slice(Math.max(0, k - 2), k + 3).map(r => [r.at, Math.round(r.n), r.song]))(ns.findIndex((r, q) => q > 0 && (ns[q - 1].n - r.n) / Math.max(1, pre) === drop)), worst: (k => a.slice(Math.max(0, k - 2), k + 3))(2 + devs.indexOf(Math.max(...devs))) }; }
  // where the groove dims at the change: the crop just before and just after, loss by radius (10 rings over the groove)
  { const grab = () => { const c = new Uint8Array(S * S * 4); gl.readPixels(Math.max(0, Math.min(W - S, x0)), y0, S, S, gl.RGBA, gl.UNSIGNED_BYTE, c); return c; };
    window.__pin = Math.round(34.98 * 120); for (let i = 0; i < 6; i++) await raf(); const A = grab(); window.__pin = Math.round(35.02 * 120); for (let i = 0; i < 2; i++) await raf(); const Bx = grab(); window.__pin = undefined;
    const ring = new Array(10).fill(0), gain = new Array(10).fill(0), xs = Math.max(0, Math.min(W - S, x0));
    for (let k = 0; k < S * S; k++) { const r = Math.hypot(xs + (k % S) + 0.5 - W / 2, y0 + Math.floor(k / S) + 0.5 - H / 2) / R; if (r < 0.41 || r > 0.69) continue; const b = Math.min(9, Math.floor((r - 0.41) / 0.028)), j = k * 4;
      const d = (Bx[j] + Bx[j + 1] + Bx[j + 2]) - (A[j] + A[j + 1] + A[j + 2]); if (d < 0) ring[b] -= d; else gain[b] += d; }
    res.change_rings = { loss: ring.map(v => Math.round(v / 255)), gain: gain.map(v => Math.round(v / 255)) }; }
  // resize and the settings sheet: the groove must still be there afterwards
  { __goto(30); await wait(800); window.__pin = 30 * 120; for (let i = 0; i < 4; i++) await raf();
    const a = lit(); stage.style.inset = "8%"; for (let i = 0; i < 8; i++) await raf(); stage.style.inset = ""; for (let i = 0; i < 8; i++) await raf();
    const b = lit(); if (typeof sheetOpen === "function") { sheetOpen(true); for (let i = 0; i < 8; i++) await raf(); sheetOpen(false); for (let i = 0; i < 90; i++) await raf(); }
    const c = lit(); window.__pin = undefined;
    res.keep = { groove_px: a, after_resize_pct: +(b / Math.max(1, a) * 100).toFixed(1), after_settings_pct: +(c / Math.max(1, a) * 100).toFixed(1) }; }
  // the outer ring across a pause and resume (30 Nov: a backward step rewrote it full or empty in one frame): its
  // brightness, every 2nd frame from 24 s (paused) to 28 s (playing again), must never jump by a fifth in one sample
  { const ring = () => { const c = new Uint8Array(S * S * 4), xs = Math.max(0, Math.min(W - S, x0)); gl.readPixels(xs, y0, S, S, gl.RGBA, gl.UNSIGNED_BYTE, c); let n = 0, m = 0;
      for (let k = 0; k < S * S; k++) { const r = Math.hypot(xs + (k % S) + 0.5 - W / 2, y0 + Math.floor(k / S) + 0.5 - H / 2); if (r < R * 0.72 || r > R * 0.9) continue; const j = k * 4; m++; if (Math.abs(c[j] - GR[0]) + Math.abs(c[j + 1] - GR[1]) + Math.abs(c[j + 2] - GR[2]) > 15) n++; } return 100 * n / Math.max(1, m); };
    // the condition behind the bug, made on purpose: playing, the disc pushed 17° ahead of the song (as a long coast leaves it)
    __goto(26.5); await wait(600); const v = []; let i = 0; const at = []; DEMOS[cur].th += 0.3; while (window.__frame.i < 29 * 120) { await raf(); if (i++ % 2 === 0) { v.push(ring()); at.push([window.__frame.i, +sig.time.toFixed(2), sig.playing ? 1 : 0, +(DEMOS[cur].w || 0).toFixed(3)]); } }
    const mean = v.reduce((a, b) => a + b, 0) / Math.max(1, v.length); let jump = 0; for (let k = 1; k < v.length; k++) jump = Math.max(jump, Math.abs(v[k] - v[k - 1]) / 100);
    let wk = 1; for (let k = 1; k < v.length; k++) if (Math.abs(v[k] - v[k - 1]) / 100 >= jump - 1e-9) wk = k;
    res.ring_resume = { samples: v.length, mean: Math.round(mean), max_jump_pct: +(jump * 100).toFixed(1), around: at.slice(Math.max(0, wk - 2), wk + 2).map((a, q) => a.concat(Math.round(v[Math.max(0, wk - 2) + q]))) }; }
  // power: paused and still (the script is paused from 20 to 25 s), the record should be drawn about 15 times a second
  { __goto(21); window.__pin = 21 * 120; await wait(9500); const n0 = window.__draws || 0, t0 = performance.now(); await wait(2000); res.paused_draws = +(((window.__draws || 0) - n0) / ((performance.now() - t0) / 1000)).toFixed(1); window.__pin = undefined; }
  // details on request: with the names only, the details show in the label's centre for a song's first 8 s and fade after
  { const info0 = INFO; INFO = 1; FONTREV++;
    const centre = () => { const RL = R * 0.38, S2 = Math.max(8, Math.round(RL * 1.2)), c = new Uint8Array(S2 * S2 * 4); gl.readPixels(Math.round(W / 2 - S2 / 2), Math.round(H / 2 - S2 / 2), S2, S2, gl.RGBA, gl.UNSIGNED_BYTE, c); return c; };
    __goto(5.5); await wait(1500); const a1 = centre(), d1 = DEMOS[cur].detA || 0; __goto(16); await wait(1800); const a2 = centre(), d2 = DEMOS[cur].detA || 0;
    let diff = 0; for (let j = 0; j < a1.length; j += 4) if (Math.abs(a1[j] - a2[j]) + Math.abs(a1[j + 1] - a2[j + 1]) + Math.abs(a1[j + 2] - a2[j + 2]) > 30) diff++;
    res.details = { at_start: +d1.toFixed(2), later: +d2.toFixed(2), centre_pixels_changed: diff }; INFO = info0; FONTREV++; }
  Object.assign(opts[0], keepO);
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
