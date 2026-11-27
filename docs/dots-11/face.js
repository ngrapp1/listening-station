// Face mode (?face): the board's own Instrument as Station's player. Same code, no board chrome: the stage fills the
// window at device pixels, readout and loupe off (H brings the readout back), live from Station.
if (new URLSearchParams(location.search).has("face")) {
  document.head.append(Object.assign(document.createElement("style"), { textContent:
    "html.face body { margin: 0; padding: 0; background: #000; overflow: hidden; cursor: none }" +
    "html.face .wrap > :not(#stage) { display: none !important }" +
    "html.face .wrap { max-width: none; margin: 0 }" +
    "html.face #stage { position: fixed; inset: 0; border-radius: 0; aspect-ratio: auto; max-width: none }" }));
  document.documentElement.classList.add("face");
  hideOv = true; loupeOn = false; stage.classList.add("fs");
  fit = function () {   // the board's fit(), with the window's own height instead of 16:9
    const dpr = devicePixelRatio || 1, r = stage.getBoundingClientRect(), W = Math.round(r.width * dpr), H = Math.round(r.height * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; demo.c && demo.resize && demo.resize(); }
    canvas.style.width = W / dpr + "px"; canvas.style.height = H / dpr + "px";
  };
  fit();   // the board's ResizeObserver calls it from here on
  addEventListener("keydown", e => { if (e.key.toLowerCase() === "h") stage.classList.toggle("fs", hideOv); });
  // P: Station's settings panel over the right of the face (its Lathe group holds the face's settings); P or Esc closes it.
  let panel = null; const togglePanel = () => { if (panel) { panel.remove(); panel = null; document.body.style.cursor = ""; return; }
    panel = Object.assign(document.createElement("iframe"), { src: "/#lathe", title: "Station settings" });
    panel.style.cssText = "position:fixed;top:0;right:0;width:min(560px,40vw);height:100vh;border:0;z-index:10;background:#111;cursor:auto"; document.body.append(panel); };
  addEventListener("keydown", e => { const k = e.key.toLowerCase(); if (k === "p" || (k === "escape" && panel)) togglePanel(); });
}
