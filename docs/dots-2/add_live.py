# Adds the live source (whatever Windows is playing, from Station's /pcm stream) to signal.js, lib.js and
# make_shell.py. Run once: python docs/dots-2/add_live.py ; then make_shell.py and build.py.
import os
H = os.path.dirname(os.path.abspath(__file__))

def patch(name, pairs):
    p = os.path.join(H, name); s = open(p, encoding="utf8").read()
    if "sig.live" in s and name == "signal.js": print(name, "already patched"); return
    for a, b in pairs:
        assert a in s, (name, a[:70]); s = s.replace(a, b, 1)
    open(p, "w", encoding="utf8").write(s); print(name)

LIVE = r'''
  // ---- live: whatever Windows is playing, from Station's /pcm stream (interleaved stereo f32 blocks) ----
  // The song clock runs on the samples received, anchored to the position Windows reports, so every sample a
  // study asks for has arrived. ponytail: sample counter is a 32-bit index, good for 12 hours; reconnect after.
  const RING = 1 << 21, FN = 4096, ring = new Float32Array(RING), ringL = new Float32Array(4096), ringR = new Float32Array(4096), fre = new Float32Array(FN), fim = new Float32Array(FN);
  const hann = Float32Array.from({ length: FN }, (_, i) => 0.5 - 0.5 * Math.cos(2 * Math.PI * i / FN));
  let ws = null, wr = 0, wr0 = 0, t0 = 0, liveRate = 48000, media = null, liveEnv = [], track = "";
  function fft(re, im) { const n = re.length;
    for (let i = 1, j = 0; i < n; i++) { let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
    for (let len = 2; len <= n; len <<= 1) { const ang = -2 * Math.PI / len, wc = Math.cos(ang), wsn = Math.sin(ang);
      for (let i = 0; i < n; i += len) { let cr = 1, ci = 0; for (let k = 0; k < len / 2; k++) { const a = i + k, b = a + len / 2, xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
        re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi; const t = cr * wc - ci * wsn; ci = cr * wsn + ci * wc; cr = t; } } } }
  const closeLive = () => { if (ws) { ws.onclose = null; ws.onerror = null; ws.close(); ws = null; } };
  sig.live = (url = (location.port === "47800" ? "ws://" + location.host : "ws://127.0.0.1:47800") + "/pcm") => new Promise((res, rej) => {
    closeLive(); let sock; try { sock = new WebSocket(url); } catch (e) { return rej(e); }
    ws = sock; sock.binaryType = "arraybuffer";
    sock.onopen = () => { if (src) stop(); buf = null; sig.source = "live"; sig.name = "Live"; sig.env = null; sig.playing = true; sig.time = 0; sig.duration = 240; wr = 0; wr0 = 0; t0 = 0; liveEnv = []; track = ""; media = null; res(); };
    sock.onerror = () => rej(new Error("Station is not reachable"));
    sock.onclose = () => { if (sig.source === "live") { sig.name = "Live: the connection to Station was lost"; sig.playing = false; } };
    sock.onmessage = e => {
      if (typeof e.data === "string") { media = JSON.parse(e.data); liveRate = media.rate || liveRate; return; }
      const f = new Float32Array(e.data);
      for (let i = 0; i + 1 < f.length; i += 2) { ring[wr & (RING - 1)] = (f[i] + f[i + 1]) * 0.5; ringL[wr & 4095] = f[i]; ringR[wr & 4095] = f[i + 1]; wr++; }
    };
  });
  function liveUpdate(dt) {
    const m = media || {}, known = !!m.available, playing = known ? !!m.playing : true, timed = known && m.duration_s > 1;
    const nm = known ? ((m.artist ? m.artist + " - " : "") + (m.title || m.app || "Windows audio")) : "Windows audio";
    if (nm !== track) { track = nm; liveEnv = []; t0 = timed ? m.position_s : 0; wr0 = wr; }
    else if (timed && playing && Math.abs(t0 + (wr - wr0) / liveRate - m.position_s) > 1.5) { t0 = m.position_s; wr0 = wr; }   // a seek
    if (!playing) { t0 = sig.time; wr0 = wr; }                 // paused: hold the clock
    sig.playing = playing; sig.name = "Live · " + nm; sig.duration = timed ? m.duration_s : 240;
    const t = t0 + (wr - wr0) / liveRate; sig.time = timed ? Math.min(t, sig.duration) : t % 240;
    for (let i = 0; i < 1024; i++) { const k = (wr - 1024 + i) & 4095; sig.L[i] = ringL[k]; sig.R[i] = ringR[k]; }
    for (let i = 0; i < FN; i++) { const k = wr - FN + i; fre[i] = k >= 0 ? ring[k & (RING - 1)] * hann[i] : 0; fim[i] = 0; }
    fft(fre, fim);
    const hz = liveRate / FN; let lev = 0;
    for (let i = 0; i < NB; i++) { const a = Math.max(1, Math.floor(FMIN * Math.pow(FMAX / FMIN, i / NB) / hz)), b = Math.max(a + 1, Math.ceil(FMIN * Math.pow(FMAX / FMIN, (i + 1) / NB) / hz)); let mx = 0;
      for (let k = a; k < b && k < FN / 2; k++) { const p = fre[k] * fre[k] + fim[k] * fim[k]; if (p > mx) mx = p; }
      const v = Math.max(0, Math.min(1, (10 * Math.log10(mx / (FN * FN / 4) + 1e-12) + 85) / 65)); sig.bands[i] += (v - sig.bands[i]) * 0.5; lev += sig.bands[i]; }
    sig.level = playing ? Math.min(1, lev / NB * 1.6) : 0;
    const e = Math.floor(sig.time * 20); liveEnv[e] = Math.max(liveEnv[e] || 0, sig.level); sig.envRev = Math.floor(performance.now() / 1000);
    const k = 1 - Math.exp(-dt / 0.6); for (let i = 0; i < NB; i++) sig.slow[i] += (sig.bands[i] - sig.slow[i]) * k; sig.slowLevel += (sig.level - sig.slowLevel) * k;
  }
  const loud0 = sig.loud, tg0 = sig.toggle, ug0 = sig.useGenerated, ld0 = sig.load;
  sig.loud = t => sig.source === "live" ? (liveEnv[Math.floor(t * 20)] || 0) : loud0(t);
  sig.toggle = () => { if (sig.source !== "live") tg0(); };
  sig.useGenerated = () => { closeLive(); ug0(); };
  sig.load = f => { closeLive(); return ld0(f); };
'''

patch("signal.js", [
    ("  // ---- additions for round 2: single samples, chroma, onset flux ----", LIVE.lstrip("\n") + "  // ---- additions for round 2: single samples, chroma, onset flux ----"),
    ("  sig.rate = () => buf ? buf.sampleRate : 48000;", '  sig.rate = () => sig.source === "live" ? liveRate : buf ? buf.sampleRate : 48000;'),
    ("  sig.at = n => {                                              // one mono sample by index (the file's own samples, or the generated song at 48 kHz)\n",
     "  sig.at = n => {                                              // one mono sample by index (the file's own samples, or the generated song at 48 kHz)\n"
     '    if (sig.source === "live") { const k = Math.min(wr - 1, wr0 + n - Math.floor(t0 * liveRate)); return k >= 0 && k > wr - RING ? ring[k & (RING - 1)] : 0; }\n'),
    ("    upd0(dt);\n", '    if (sig.source === "live") liveUpdate(dt); else upd0(dt);\n'),
])
patch("lib.js", [("const key = s.name + s.duration;", "const key = s.name + s.duration + (s.envRev || 0);")])
patch("make_shell.py", [
    ("rep('<div class=\"ctl\" id=\"ctl\"></div>'", "rep('<button id=\"gen\">Generated track</button>', '<button id=\"liveBtn\">Live from Windows</button>\\n    <button id=\"gen\">Generated track</button>')\nrep('<div class=\"ctl\" id=\"ctl\"></div>'"),
    ("window.__measure = measure;", '''window.__measure = measure;
const goLive = async () => { $("track").textContent = "Connecting to Station\\u2026";
  try { await sig.live(); replay(); } catch (e) { sig.name = "Live audio not reachable: start Station, then open this board from http://127.0.0.1:47800/dots/" + BOARD + ".html \\u00b7 generated track"; } };
$("liveBtn").onclick = goLive;
if (location.port === "47800") goLive();'''),
    ("<b>M</b> measures the picture and reports the share of pixels that are fully off.", "<b>M</b> measures the picture and reports the share of pixels that are fully off. <b>Live from Windows</b> drives the studies with whatever this PC is playing; it needs Station running and the board opened from Station (see the track line if it cannot connect)."),
])
