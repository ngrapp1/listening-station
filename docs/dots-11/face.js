// Face mode (?face): the board's own Instrument as Station's player. Same code, no board chrome: the stage fills the
// window at device pixels, readout and loupe off (H brings the readout back), live from Station.
if (new URLSearchParams(location.search).has("face")) {
  document.head.append(Object.assign(document.createElement("style"), { textContent:
    "html.face body { margin: 0; padding: 0; background: #000; overflow: hidden; cursor: none }" +
    "html.face .wrap > :not(#stage) { display: none !important }" +
    "html.face .wrap { max-width: none; margin: 0 }" +
    "html.face #stage { position: fixed; inset: 0; border-radius: 0; aspect-ratio: auto; max-width: none }" +
    // the board's magnifier is a development tool; in a window it showed as a square in the corner (owner, 29 Nov)
    "html.face #loupe, html.face #ro { display: none !important }" }));
  document.documentElement.classList.add("face");
  hideOv = true; loupeOn = false; stage.classList.add("fs");
  fit = function () {   // the board's fit(), with the window's own height instead of 16:9
    const dpr = devicePixelRatio || 1, r = stage.getBoundingClientRect(), W = Math.round(r.width * dpr), H = Math.round(r.height * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; demo.c && demo.resize && !demo.keep && demo.resize(); }
    canvas.style.width = W / dpr + "px"; canvas.style.height = H / dpr + "px";
  };
  fit();   // the board's ResizeObserver calls it from here on
  addEventListener("keydown", e => { if (e.key.toLowerCase() === "h") stage.classList.toggle("fs", hideOv); });
  // Not full screen: press and drag anywhere on the picture to move the window (owner, 27 Nov); Station starts the
  // system's own window move, so it follows the mouse exactly
  stage.addEventListener("mousedown", e => { if (e.button !== 0 || e.target.closest && e.target.closest("#sheet")) return;
    const full = Math.abs(innerWidth - screen.width) < 2 && Math.abs(innerHeight - screen.height) < 2; if (full || location.port !== "47800") return;
    e.preventDefault(); fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "reader_query", drag: true }) }).catch(() => {}); });
  // Startup (28 Nov recording: a purple test cover, then a grey record, then the song's own colours after about 10 s):
  // on Station the picture stays black until the playing song's cover has arrived (at most 5 s), then fades in over
  // 1.5 s. Not for the measured checks (?measure), which time their own frames.
  // Station keeps its window hidden until this page says it is ready (face_ready), so nothing before that (a browser
  // page, a test cover, a grey record) can reach the TV. Polled with timers: a hidden window may get no animation frames.
  // until the first cover arrives, Station's palette is the neutral round-2 inks, never a test cover
  if (location.port === "47800" && !albumCanvas) { const k = typeof SONGM !== "undefined" ? SONGM.kind : null; if (k) SONGM.kind = "none"; setCol(SRC.indexOf("ink")); if (k) SONGM.kind = k; }
  if (location.port === "47800" && !new URLSearchParams(location.search).has("measure")) {
    stage.style.opacity = "0"; const t0 = performance.now();
    const reveal = () => { if (!albumCanvas && performance.now() - t0 < 5000) return void setTimeout(reveal, 50);
      fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "face_ready" }) }).catch(() => {});
      // the window appears black, then the picture fades in
      setTimeout(() => { stage.style.transition = "opacity 1.5s ease"; stage.style.opacity = "1"; }, 150); };
    setTimeout(reveal, 50);
  } else if (location.port === "47800") fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "face_ready" }) }).catch(() => {});
  // On Station only the owner's keys work (F full screen, P the settings, I label text, B black, G inner groove, K colours,
  // and the arrows, Enter and Escape in the settings). The board's development keys (H readout, C test covers, E and the
  // numbers other studies, Space pause, M, Z, 0) would show the machinery (release audit, 28 Nov).
  if (location.port === "47800" && !new URLSearchParams(location.search).has("measure")) {
    const ok = new Set(["f", "p", "i", "b", "g", "k", "arrowup", "arrowdown", "arrowleft", "arrowright", "enter", "escape"]);
    addEventListener("keydown", e => { if (!ok.has(e.key.toLowerCase()) && !e.ctrlKey && !e.altKey && !e.metaKey) { e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  }
  // Power (gap from the beta review, 1 Dec): paused, the disc stopped, nothing dissolving or crossfading and the settings
  // closed, the picture does not change, so the record is drawn 15 times a second instead of every frame; anything moving
  // brings back every frame at once. draws counts the real draws (the measured checks read it).
  if (location.port === "47800") { const d = DEMOS[0], f0 = d.frame; let k = 0; window.__draws = 0;
    d.frame = function (...a) { const still = !sig.playing && !this.w && !(this.oldA > 0) && !(this.staleA > 0) && !(typeof SHEET !== "undefined" && SHEET.open) && !(typeof PT !== "undefined" && PT);
      if (still && (k = (k + 1) % 8)) return; k = 0; window.__draws++; return f0.apply(this, a); }; }
  // a recorded song (?frames=) plays anywhere, not only from Station
  if (location.port !== "47800" && new URLSearchParams(location.search).has("frames")) goLive();
  // P opens the settings Dial over the face (docs/settings-1/sheets.js, kept 27 Nov); Station's full panel stays at http://127.0.0.1:47800/
}
