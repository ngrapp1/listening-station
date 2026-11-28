// Served by Station, live audio comes as the engine's shared signals (/signals, src-tauri/src/engine/signals.rs: the same
// analysis as signal.js and info.js, ported and checked frame by frame by scripts/signals-parity.mjs). The page no longer
// analyses /pcm itself. Anywhere else (claude.ai, a file, the generated track) the board's own analysis runs as before.
// Also anywhere a recorded frame file is given (?frames=): boards replay songs recorded from Station (docs/signature-1).
if (location.port === "47800" || new URLSearchParams(location.search).has("frames")) {
  const makeSignal0 = makeSignal, trackInfo0 = trackInfo;
  makeSignal = function () {
    const sig = makeSignal0(), up0 = sig.update, ug0 = sig.useGenerated, ld0 = sig.load;
    let ws = null, f = null, fAt = 0;
    // Frames arrive in clumps (measured 27 Nov: 120 a second, but bunched every ~87 ms as the audio arrives), so the face
    // keeps a short queue and plays it out at 120 frames a second, about 100 ms behind the newest; it never lags more
    // than 0.25 s, and catches up by skipping if it ever does.
    const Q = []; let pc = null;
    const playOut = dt => { if (!Q.length) return; const latest = Q[Q.length - 1].n; if (pc === null || pc < latest - 30 || pc > latest) pc = latest - 12; else pc += dt * 120;
      pc = Math.min(pc, latest); while (Q.length > 1 && Q[1].n <= Math.floor(pc)) Q.shift(); f = Q[0]; fAt = performance.now() - (pc - Math.floor(pc)) * 1000 / 120; };
    const close = () => { if (ws) { ws.onclose = null; ws.onerror = null; ws.close(); ws = null; } f = null; };
    // Test mode (milestone step 5): ?frames=<file> plays a scripted frame file (scripts/states-frames.mjs) at 120 frames a
    // second in place of /signals, so every player state can be shown without touching the real player.
    const test = new URLSearchParams(location.search).get("frames");
    const SPD = +(new URLSearchParams(location.search).get("speed") || 1);   // board playback speed: 1, 0.5 or 0.2
    const FHZ = +(new URLSearchParams(location.search).get("hz") || 120);   // frames a second in the file (boards store 60)
    if (test) sig.live = () => fetch(test).then(r => r.text()).then(async t => {
      close(); let F = t.trim().split("\n").map(l => JSON.parse(l)); let t0 = performance.now(); ws = { close() {} };
      // ?next=<file>&nextat=<s>&nextart=<cover>: the next song starts after nextat seconds (the song-change board)
      const nq = new URLSearchParams(location.search), nx = nq.get("next"), n0 = Math.round(+(nq.get("nextat") || 30) * FHZ);
      if (nx) { const t2 = await fetch(nx).then(r => r.text()); F = F.slice(0, n0).concat(t2.trim().split("\n").map(l => JSON.parse(l))); t0 = performance.now(); }
      let switched = false;
      window.__goto = sec => { const done = !(window.__frame && window.__frame.i < F.length - 1); t0 = performance.now() - sec * 1000; if (done) tick(); };   // jump the script to a second
      sig.source = "live"; sig.name = "Live"; sig.env = null; sig.playing = true;
      // __pin: hold an exact frame (measurements)
      const tick = () => { const i = Math.min(F.length - 1, window.__pin ?? Math.floor((performance.now() - t0) / 1000 * FHZ * SPD)); f = F[i]; fAt = performance.now(); window.__frame = { i, state: f.state }; if (nx && !switched && i >= n0) { switched = true; window.ARTSRC = nq.get("nextart") || ""; } if (i < F.length - 1) requestAnimationFrame(tick); };
      tick(); });
    else sig.live = () => new Promise((res, rej) => {
      close(); const s = ws = new WebSocket("ws://" + location.host + "/signals");
      s.onopen = () => { sig.source = "live"; sig.name = "Live"; sig.env = null; sig.playing = true; sig.time = 0; res(); };
      s.onerror = () => rej(new Error("Station is not reachable"));
      s.onclose = () => { if (sig.source === "live") { sig.name = "Live: the connection to Station was lost"; sig.playing = false; } };
      s.onmessage = e => { const m = JSON.parse(e.data); if (m.type === "dial") { dispatchEvent(new CustomEvent("station-dial", { detail: m })); return; } Q.push(m); if (Q.length > 90) Q.splice(0, Q.length - 90); };   // Surface Dial events come on the same socket
    });
    sig.update = dt => {
      if (sig.source !== "live" || !ws) return up0(dt);
      if (!test) playOut(dt);
      if (!f) return;
      sig.bands.set(f.bands); sig.slow.set(f.slow); sig.chroma.set(f.chroma);
      sig.level = f.level; sig.slowLevel = f.slow_level; sig.key = f.key_pc; sig.flux = f.flux; sig.corr = f.corr;
      sig.playing = f.playing; sig.duration = f.duration; sig.name = f.name;
      sig.time = f.time + (f.playing ? (test ? Math.min(1 / FHZ, (performance.now() - fAt) / 1000 * SPD) : Math.min(1 / 60, (performance.now() - fAt) / 1000)) : 0);   // frames come 120 times a second
      sig.meta = { title: f.title, artist: f.artist, album: f.album, app: f.app, device: "", rate: f.rate, bits: 0, album_artist: f.album_artist, subtitle: f.subtitle, genres: f.genres, kind: f.kind, station: f.station, title_from: f.title_from };
      sig.info = { key: f.key, chord: f.chord, bpm: f.bpm, db: f.db, corr: f.corr_s };
      sig.note = f.active ? "engine signals, peak " + Math.round(f.peak_db) + " dB" : "NO SOUND is arriving";
    };
    sig.useGenerated = () => { close(); ug0(); };
    sig.load = file => { close(); return ld0(file); };
    return sig;
  };
  // with no title from the player (radio between songs, system sounds, nothing playing, the connection lost) the label
  // prints nothing: never the page's own name for the source ("Live · Windows audio") (release audit, 28 Nov)
  trackInfo = function (s, self, dt) { const I = trackInfo0(s, self, dt); if (s.source === "live" && s.info) Object.assign(I, s.info);
    if (s.source === "live" && !(s.meta && s.meta.title)) { I.title = ""; I.artist = (s.meta && s.meta.artist) || ""; } return I; };
}
