# Derives shell.html (the board page every round-2 board shares) from round 1's page.html, adding the true-black
# switch, Measure, the pixel-rule chip, a status line and the board menu. Run once: python docs/dots-2/make_shell.py
import os
H = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(H, "..", "dots-1", "page.html"), encoding="utf8").read()

def rep(a, b):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b)

rep('<title>Pixel Dots Studies</title>', '<title>/*TITLE*/</title>')
rep('''    <h1>Pixel dots: six studies</h1>
    <p class="muted">A 4K TV has 8.3 million pixels, each about 0.29 mm on a 50" panel. These studies put every dot on one whole pixel, so nothing is smoothed, resampled or able to shimmer. Each one reads one way from the armchair and another at the screen.</p>''',
    '''    <nav class="nav" aria-label="Boards in this round">/*NAV*/</nav>
    <h1>/*H1*/</h1>
    <p class="muted">/*LEDE*/</p>''')
a = s.index('<div class="callout">'); b = s.index('</div>', a) + 6
s = s[:a] + '''<div class="callout">Judge on the TV: <b>F</b> for full screen (the readout and loupe then hide; <b>H</b> brings them back). <b>B</b> switches true black: on, every unlit pixel is exactly 0,0,0; off, the ground is the dark grey of round 1. <b>M</b> measures the picture and reports the share of pixels that are fully off. <b>Live from Windows</b> drives the studies with whatever this PC is playing; it needs Station running and the board opened from Station (see the track line if it cannot connect). Browser zoom must be 100 % for one dot to be one device pixel.</div>''' + s[b:]
rep('<button id="loupeBtn" aria-pressed="true"><kbd>Z</kbd>Loupe</button>',
    '<button id="loupeBtn" aria-pressed="true"><kbd>Z</kbd>Loupe</button>\n    <button id="blackBtn" aria-pressed="true"><kbd>B</kbd>True black</button>\n    <button id="measBtn"><kbd>M</kbd>Measure</button>')
rep('<button id="gen">Generated track</button>', '<button id="liveBtn">Live from Windows</button>\n    <button id="gen">Generated track</button>')
rep('<div class="ctl" id="ctl"></div>', '<div class="bar"><span class="chip" id="rule"></span><span class="track" id="meas"></span></div>\n  <div class="ctl" id="ctl"></div>')
rep('.verdicts { display: flex;', '''.chip { font: 0.75rem var(--mono); border: 1px solid var(--line); border-radius: 999px; padding: 0.1rem 0.6rem; color: var(--ink); }
.nav { display: flex; flex-wrap: wrap; gap: 0.3rem 0.9rem; font-size: 0.85rem; margin-bottom: 0.6rem; }
a { color: var(--accent); }
#stage.fs .ro, #stage.fs #loupe { display: none; }
.verdicts { display: flex;''')
rep('#stage { position: relative; background: #0b0c0f;', '#stage { position: relative; background: #000;')
rep('ptr = null, workMs = 0, opts', 'ptr = null, workMs = 0, hideOv = true, err = "", opts')
rep('canvas.height = H; demo.c && demo.resize && demo.resize(); }', 'canvas.height = H; demo.c && demo.resize && demo.resize(); }')
rep('''  if (canvas) { const g = canvas.getContext(demo.gl ? "webgl2" : "2d"); if (demo.gl) g.getExtension("WEBGL_lose_context")?.loseContext(); canvas.remove(); }''',
    '''  if (canvas) { const g = canvas.getContext("webgl2"); g && g.getExtension("WEBGL_lose_context")?.loseContext(); canvas.remove(); }''')
rep('''  try { demo.init(canvas, sig, opts[i]); } catch (e) { $("ro").textContent = "Could not start: " + e.message; }''',
    '''  err = ""; try { demo.init(canvas, sig, opts[i]); } catch (e) { err = "Could not start: " + e.message; demo.c = null; }
  $("rule").textContent = "Pixel rule: " + demo.rule; $("meas").textContent = "";''')
rep('''  $("spec").innerHTML = demo.spec.map(''', '''  $("spec").innerHTML = [["Pixel rule", demo.rule]].concat(demo.spec).map(''')
rep('''$("gen").onclick''', '''const setBlk = v => { setBlack(v); $("blackBtn").setAttribute("aria-pressed", v); stage.style.background = GROUND; demo && demo.c && demo.resize && demo.resize(); $("meas").textContent = ""; };
$("blackBtn").onclick = () => setBlk(!BLACK);
function measure() {
  const W = canvas.width, H = canvas.height, c2 = canvas.getContext("2d"); let d;
  if (c2) d = c2.getImageData(0, 0, W, H).data; else { const gl = canvas.getContext("webgl2"); d = new Uint8Array(W * H * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, d); }
  let off = 0; const seen = new Set();
  for (let i = 0; i < d.length; i += 4) { const v = d[i] << 16 | d[i + 1] << 8 | d[i + 2]; if (!v) off++; if (seen.size < 9999) seen.add(v); }
  const n = W * H;
  $("meas").textContent = "Measured: " + (off / n * 100).toFixed(2) + " % of pixels fully off (0,0,0) \\u00b7 " + (n - off).toLocaleString() + " of " + n.toLocaleString() + " lit \\u00b7 " + (seen.size > 9998 ? "10,000+" : seen.size) + " distinct values";
  return { off, lit: n - off, total: n, values: seen.size };
}
window.__measure = measure;
const goLive = async () => { $("track").textContent = "Connecting to Station\u2026";
  try { await sig.live(); replay(); } catch (e) { sig.name = "Live audio not reachable: start Station, then open this board from http://127.0.0.1:47800/dots/" + BOARD + ".html \u00b7 generated track"; } };
$("liveBtn").onclick = goLive;
if (location.port === "47800") goLive();
$("measBtn").onclick = measure;
$("gen").onclick''')
rep('''if (n >= 0) show(n); else if (k === "0") replay(); else if (k === "f") full(); else if (k === "z") setLoupe(!loupeOn);''',
    '''if (n >= 0 && n < DEMOS.length) show(n); else if (k === "0") replay(); else if (k === "f") full(); else if (k === "z") setLoupe(!loupeOn); else if (k === "b") setBlk(!BLACK); else if (k === "m") measure();
  else if (k === "h") { hideOv = !hideOv; stage.classList.toggle("fs", document.fullscreenElement === stage && hideOv); }''')
rep('document.addEventListener("fullscreenchange", () => setTimeout(fit, 50));',
    'document.addEventListener("fullscreenchange", () => { stage.classList.toggle("fs", document.fullscreenElement === stage && hideOv); setTimeout(fit, 50); });')
rep('''  const t0 = performance.now(); try { demo.frame(dt * speed, sig, opts[cur]); } catch (e) { $("ro").textContent = e.message; }''',
    '''  const t0 = performance.now(); if (demo.c) try { demo.frame(sig.playing ? dt * speed : 0, sig, opts[cur]); } catch (e) { err = e.message; }''')
rep('''" fps · " + workMs.toFixed(1) + " ms work";''',
    '''" fps · " + workMs.toFixed(1) + " ms work" + (demo.status && demo.c ? " · " + demo.status(sig, opts[cur]) : "") + (err ? ' · <span class="bad">' + err + "</span>" : "");''')
rep('''let last = performance.now(), fpsN = 0, fpsT = last, fps = 0;''', '''let last = performance.now(), fpsN = 0, fpsT = last, fps = 0;
window.__err = () => err;''')
rep('''show(0); setSpeed(1); requestAnimationFrame(loop);''', '''setBlack(true); show(0); setSpeed(1); requestAnimationFrame(loop);''')
rep('''data-v="dots-' + (i + 1) + '">''', '''data-v="' + BOARD + "-" + (i + 1) + '">''')
rep("docs/dots-1/verdicts.md", "docs/dots-2/verdicts.md")
rep('''if (location.port === "47800") goLive();''', '''if (location.port === "47800") { goLive(); document.querySelectorAll(".nav a[data-b]").forEach(a => { a.href = a.dataset.b + ".html"; a.removeAttribute("target"); }); }''')
rep('''$("track").textContent = sig.name + " · " + mmss(sig.time) + " / " + mmss(sig.duration);''', '''$("track").textContent = sig.name + " · " + mmss(sig.time) + " / " + mmss(sig.duration) + (sig.source === "live" && sig.note ? " · " + sig.note : "");''')
open(os.path.join(H, "shell.html"), "w", encoding="utf8").write(s)
print("shell.html")
