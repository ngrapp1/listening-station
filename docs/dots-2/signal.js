// The music every dot demo reads. Two sources behind one shape:
//   generated: a made-up 3:30 song (intro, verses, choruses, break, outro; four chords, kick, hats, stereo field)
//   file: any audio file dropped on the board, played through Web Audio and analysed live; its whole-song
//         loudness is computed once from the decoded samples (for the spiral).
// sig.update(dt) -> fills sig.bands (64 log bands 40 Hz-16 kHz, 0..1), sig.slow (same, smoothed 0.6 s),
// sig.level (0..1), sig.L / sig.R (1024 samples), sig.time, sig.duration; sig.loud(t) -> 0..1 at song time t.
const NB = 64, FMIN = 40, FMAX = 16000;
const bandHz = i => FMIN * Math.pow(FMAX / FMIN, (i + 0.5) / NB);
function makeSignal() {
  const sig = { bands: new Float32Array(NB), slow: new Float32Array(NB), level: 0, slowLevel: 0, L: new Float32Array(1024), R: new Float32Array(1024),
                time: 0, duration: 210, speed: 1, source: "generated", name: "Generated track", env: null, playing: true };
  // ---- generated song ----
  const CH = [[220, 277.2, 329.6], [196, 246.9, 293.7], [174.6, 220, 261.6], [164.8, 207.7, 246.9]];   // A, G, F, E
  const section = t => {                                       // loudness of the song's structure at time t
    const s = [[0, .25], [16, .55], [48, .85], [72, .55], [104, .9], [128, .3], [144, .95], [184, .6], [200, .15], [210, 0]];
    for (let i = 0; i < s.length - 1; i++) if (t < s[i + 1][0]) { const f = (t - s[i][0]) / (s[i + 1][0] - s[i][0]); return s[i][1] + (s[i + 1][1] - s[i][1]) * Math.min(1, f * 4); }
    return 0;
  };
  function genFrame(t) {
    const amp = section(t), chord = CH[Math.floor(t / 8) % 4], beat = (t * 2) % 1, kick = amp > .4 ? Math.exp(-beat * 9) : 0;
    const hat = amp > .5 ? Math.exp(-((t * 4 + .5) % 1) * 14) : 0;
    for (let i = 0; i < NB; i++) {
      const f = bandHz(i), lf = Math.log2(f); let v = 0.04 + 0.02 * Math.sin(i * 1.7 + t * .3);
      for (const n of chord) for (let h = 1; h <= 4; h++) { const d = lf - Math.log2(n * h); v += amp * Math.exp(-d * d * 60) / h; }
      v += kick * Math.exp(-Math.pow((lf - Math.log2(55)) / .5, 2)) * .9 + hat * Math.exp(-Math.pow((lf - Math.log2(9000)) / .8, 2)) * .5;
      sig.bands[i] = Math.min(1, v);
    }
    sig.level = Math.min(1, amp * (.75 + .25 * kick));
    const w = 0.35 * amp + 0.05, ph = t * .21;                 // stereo: the chord with drifting phase between channels
    for (let k = 0; k < 1024; k++) {
      const s = k / 48000; let l = 0, r = 0;
      chord.forEach((n, j) => { l += Math.sin(2 * Math.PI * n * (s + t)) / 3; r += Math.sin(2 * Math.PI * n * (s + t) + ph * (j + 1) + j) / 3; });
      const kk = kick * Math.sin(2 * Math.PI * 55 * s) * .6;
      sig.L[k] = w * l + kk * .5; sig.R[k] = w * r + kk * .5;
    }
  }
  // ---- file ----
  let ctx, an, aL, aR, buf, src, startAt = 0, offset = 0, fd;
  sig.load = async file => {
    ctx = ctx || new AudioContext();
    buf = await ctx.decodeAudioData(await file.arrayBuffer());
    an = ctx.createAnalyser(); an.fftSize = 8192; an.smoothingTimeConstant = 0.6;
    const sp = ctx.createChannelSplitter(2); aL = ctx.createAnalyser(); aR = ctx.createAnalyser(); aL.fftSize = aR.fftSize = 1024;
    sp.connect(aL, 0); sp.connect(aR, 1); an.connect(ctx.destination); an.connect(sp);
    fd = new Float32Array(an.frequencyBinCount);
    const ch = [0, Math.min(1, buf.numberOfChannels - 1)].map(c => buf.getChannelData(c)), hop = Math.round(buf.sampleRate / 20), env = [];
    for (let i = 0; i < ch[0].length; i += hop) { let s = 0; for (let j = i; j < Math.min(i + hop, ch[0].length); j++) s += ch[0][j] * ch[0][j] + ch[1][j] * ch[1][j]; env.push(Math.sqrt(s / hop / 2)); }
    const pk = Math.max(...env.map(v => v || 0)) || 1;
    sig.env = env.map(v => Math.pow(v / pk, 0.6)); sig.duration = buf.duration; sig.source = "file"; sig.name = file.name; sig.meta = { title: file.name.replace(/\.[A-Za-z0-9]{2,4}$/, ""), artist: "", album: "", app: "File", device: "", rate: buf.sampleRate, bits: 0 };
    offset = 0; sig.time = 0; play();
  };
  function play() { if (!buf) return; stop(); src = ctx.createBufferSource(); src.buffer = buf; src.playbackRate.value = sig.speed; src.connect(an); src.start(0, offset); startAt = ctx.currentTime; sig.playing = true; ctx.resume(); }
  function stop() { if (src) { try { src.stop(); } catch (e) {} offset = Math.min(buf.duration, offset + (ctx.currentTime - startAt) * src.playbackRate.value); src = null; } sig.playing = false; }
  sig.toggle = () => { if (sig.source !== "file") { sig.playing = !sig.playing; return; } sig.playing ? stop() : play(); };
  sig.restart = () => { sig.time = 0; if (sig.source === "file") { stop(); offset = 0; play(); } };
  sig.setSpeed = s => { sig.speed = s; if (src) { stop(); play(); } };
  sig.useGenerated = () => { if (src) stop(); buf = null; sig.source = "generated"; sig.name = "Generated track"; sig.meta = { title: "Generated track", artist: "Listening Station", album: "Test signal", app: "Station", device: "", rate: 0, bits: 0 }; sig.env = null; sig.duration = 210; sig.time = 0; sig.playing = true; };
  sig.loud = t => sig.env ? (sig.env[Math.min(sig.env.length - 1, Math.max(0, Math.floor(t * 20)))] || 0) : Math.min(1, section(t) * (0.85 + 0.15 * Math.sin(t * 3.1) * Math.sin(t * .7)));
  sig.update = dt => {
    if (sig.source === "file") {
      if (sig.playing && src) sig.time = Math.min(buf.duration, offset + (ctx.currentTime - startAt) * src.playbackRate.value);
      an.getFloatFrequencyData(fd); aL.getFloatTimeDomainData(sig.L); aR.getFloatTimeDomainData(sig.R);
      const hz = ctx.sampleRate / an.fftSize; let lev = 0;
      for (let i = 0; i < NB; i++) {
        const a = Math.max(1, Math.floor(FMIN * Math.pow(FMAX / FMIN, i / NB) / hz)), b = Math.max(a + 1, Math.ceil(FMIN * Math.pow(FMAX / FMIN, (i + 1) / NB) / hz));
        let m = -200; for (let k = a; k < b && k < fd.length; k++) m = Math.max(m, fd[k]);
        sig.bands[i] = Math.max(0, Math.min(1, (m + 85) / 65)); lev += sig.bands[i];
      }
      sig.level = sig.playing ? Math.min(1, lev / NB * 1.6) : 0;
    } else {
      if (sig.playing) sig.time = (sig.time + dt * sig.speed) % sig.duration;
      genFrame(sig.time);
    }
    const k = 1 - Math.exp(-dt / 0.6);                         // the slow time scale of PLAN.md §3.1
    for (let i = 0; i < NB; i++) sig.slow[i] += (sig.bands[i] - sig.slow[i]) * k;
    sig.slowLevel += (sig.level - sig.slowLevel) * k;
  };
  // ---- live: whatever Windows is playing, from Station's /pcm stream (interleaved stereo f32 blocks) ----
  // The song clock runs on the samples received, anchored to the position Windows reports, so every sample a
  // study asks for has arrived. ponytail: sample counter is a 32-bit index, good for 12 hours; reconnect after.
  const RING = 1 << 21, FN = 4096, ring = new Float32Array(RING), ringL = new Float32Array(4096), ringR = new Float32Array(4096), fre = new Float32Array(FN), fim = new Float32Array(FN);
  const hann = Float32Array.from({ length: FN }, (_, i) => 0.5 - 0.5 * Math.cos(2 * Math.PI * i / FN));
  let ws = null, wr = 0, wr0 = 0, t0 = 0, liveRate = 48000, media = null, liveEnv = [], track = "", lastSound = 0, device = "", bits = 0;
  function fft(re, im) { const n = re.length;
    for (let i = 1, j = 0; i < n; i++) { let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
    for (let len = 2; len <= n; len <<= 1) { const ang = -2 * Math.PI / len, wc = Math.cos(ang), wsn = Math.sin(ang);
      for (let i = 0; i < n; i += len) { let cr = 1, ci = 0; for (let k = 0; k < len / 2; k++) { const a = i + k, b = a + len / 2, xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
        re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi; const t = cr * wc - ci * wsn; ci = cr * wsn + ci * wc; cr = t; } } } }
  const closeLive = () => { if (ws) { ws.onclose = null; ws.onerror = null; ws.close(); ws = null; } };
  sig.live = (url = (location.port === "47800" ? "ws://" + location.host : "ws://127.0.0.1:47800") + "/pcm") => new Promise((res, rej) => {
    closeLive(); let sock; try { sock = new WebSocket(url); } catch (e) { return rej(e); }
    ws = sock; sock.binaryType = "arraybuffer";
    sock.onopen = () => { if (src) stop(); buf = null; sig.source = "live"; sig.name = "Live"; sig.env = null; sig.playing = true; sig.time = 0; sig.duration = 240; wr = 0; wr0 = 0; t0 = 0; liveEnv = []; track = ""; media = null; lastSound = 0;
      fetch(url.replace(/^ws/, "http").replace("/pcm", "/api/state")).then(r => r.json()).then(d => { device = d.engine.format.device || ""; bits = d.engine.format.device_bits || 0; }).catch(() => {}); res(); };
    sock.onerror = () => rej(new Error("Station is not reachable"));
    sock.onclose = () => { if (sig.source === "live") { sig.name = "Live: the connection to Station was lost"; sig.playing = false; } };
    sock.onmessage = e => {
      if (typeof e.data === "string") { const m = JSON.parse(e.data); if (m.type === "dial") { sig.dial = m; (sig.dialEvents = sig.dialEvents || []).push(m); return; } if (m.type === "lights") { sig.lights = m.lamps; return; } media = m; liveRate = media.rate || liveRate; return; }
      const f = new Float32Array(e.data);
      for (let i = 0; i + 1 < f.length; i += 2) { ring[wr & (RING - 1)] = (f[i] + f[i + 1]) * 0.5; ringL[wr & 4095] = f[i]; ringR[wr & 4095] = f[i + 1]; wr++; }
    };
  });
  function liveUpdate(dt) {
    // The picture follows the sound that arrives, never the player's play/pause flag alone: Windows can report
    // another app's paused session while music is playing.
    let pk = 0; for (let i = 0; i < 1024; i++) { const k = (wr - 1024 + i) & 4095; sig.L[i] = ringL[k]; sig.R[i] = ringR[k]; pk = Math.max(pk, Math.abs(ringL[k]), Math.abs(ringR[k])); }
    if (pk > 0.0005) lastSound = performance.now();
    const active = performance.now() - lastSound < 1500;
    const m = media || {}, known = !!m.available, playing = known ? (!!m.playing || active) : true, timed = known && m.duration_s > 1;
    const nm = known ? ((m.artist ? m.artist + " - " : "") + (m.title || m.app || "Windows audio")) : "Windows audio";
    if (nm !== track) { track = nm; liveEnv = []; t0 = timed ? m.position_s : 0; wr0 = wr; }
    else if (timed && m.playing && Math.abs(t0 + (wr - wr0) / liveRate - m.position_s) > 1.5) { t0 = m.position_s; wr0 = wr; }   // a seek
    if (!playing) { t0 = sig.time; wr0 = wr; }                 // paused and silent: hold the clock
    sig.playing = playing; sig.name = "Live · " + nm; sig.duration = timed ? m.duration_s : 240;
    sig.meta = { title: m.title || (known ? m.app : "") || "Windows audio", artist: m.artist || "", album: m.album || "", app: m.app || "", device, rate: liveRate, bits };
    sig.note = active ? "sound arriving, peak " + (20 * Math.log10(pk + 1e-9)).toFixed(0) + " dB" : !wr ? "waiting for Station" :
      "NO SOUND is arriving from " + (device || "the default Windows output") + (known && !m.playing ? " (" + (m.app || "the player") + " is paused)" : ": is the music playing on a different output device?");
    const t = t0 + (wr - wr0) / liveRate; sig.time = timed ? Math.min(t, sig.duration) : t % 240;
    for (let i = 0; i < FN; i++) { const k = wr - FN + i; fre[i] = k >= 0 ? ring[k & (RING - 1)] * hann[i] : 0; fim[i] = 0; }
    fft(fre, fim);
    const hz = liveRate / FN; let lev = 0;
    for (let i = 0; i < NB; i++) { const a = Math.max(1, Math.floor(FMIN * Math.pow(FMAX / FMIN, i / NB) / hz)), b = Math.max(a + 1, Math.ceil(FMIN * Math.pow(FMAX / FMIN, (i + 1) / NB) / hz)); let mx = 0;
      for (let k = a; k < b && k < FN / 2; k++) { const p = fre[k] * fre[k] + fim[k] * fim[k]; if (p > mx) mx = p; }
      const v = Math.max(0, Math.min(1, (10 * Math.log10(mx / (FN * FN / 4) + 1e-12) + 85) / 65)); sig.bands[i] += (v - sig.bands[i]) * 0.5; lev += sig.bands[i]; }
    sig.level = Math.min(1, lev / NB * 1.6);
    const e = Math.floor(sig.time * 20); liveEnv[e] = Math.max(liveEnv[e] || 0, sig.level); sig.envRev = Math.floor(performance.now() / 1000);
    const k = 1 - Math.exp(-dt / 0.6); for (let i = 0; i < NB; i++) sig.slow[i] += (sig.bands[i] - sig.slow[i]) * k; sig.slowLevel += (sig.level - sig.slowLevel) * k;
  }
  const loud0 = sig.loud, tg0 = sig.toggle, ug0 = sig.useGenerated, ld0 = sig.load;
  sig.loud = t => sig.source === "live" ? (liveEnv[Math.floor(t * 20)] || 0) : loud0(t);
  sig.toggle = () => { if (sig.source !== "live") tg0(); };
  sig.useGenerated = () => { closeLive(); ug0(); };
  sig.load = f => { closeLive(); return ld0(f); };
  // ---- additions for round 2: single samples, chroma, onset flux ----
  let cBuf = null, cA = null, cB = null;
  sig.rate = () => sig.source === "live" ? liveRate : buf ? buf.sampleRate : 48000;
  sig.at = n => {                                              // one mono sample by index (the file's own samples, or the generated song at 48 kHz)
    if (sig.source === "live") { const k = Math.min(wr - 1, wr0 + n - Math.floor(t0 * liveRate)); return k >= 0 && k > wr - RING ? ring[k & (RING - 1)] : 0; }
    if (buf) { if (cBuf !== buf) { cBuf = buf; cA = buf.getChannelData(0); cB = buf.getChannelData(Math.min(1, buf.numberOfChannels - 1)); } return n >= 0 && n < cA.length ? (cA[n] + cB[n]) * 0.5 : 0; }
    const t = n / 48000, amp = section(t), ch = CH[Math.floor(t / 8) % 4], beat = (t * 2) % 1;
    let v = Math.sin(6.2831853 * ch[0] * t) + Math.sin(6.2831853 * ch[1] * t) + Math.sin(6.2831853 * ch[2] * t), h = Math.imul(n, 0x9E3779B1) >>> 0; h ^= h >>> 15;
    return amp * (0.28 * v / 3 + (amp > .4 ? Math.exp(-beat * 9) * Math.sin(6.2831853 * 55 * t) * 0.45 : 0)) + (amp > .5 ? ((h & 1023) / 1023 - 0.5) * 0.04 * Math.exp(-((t * 4 + .5) % 1) * 14) : 0);
  };
  sig.chroma = new Float32Array(12); sig.key = 0; sig.flux = 0; sig.corr = 0;
  const cAcc = new Float32Array(12); let pLev = 0; const upd0 = sig.update;
  sig.update = dt => {
    if (sig.source === "live") liveUpdate(dt); else upd0(dt);
    const c = new Float32Array(12); let mx = 1e-6;
    for (let i = 0; i < NB; i++) { const f = bandHz(i); if (f < 80 || f > 4000) continue; const pc = ((Math.round(12 * Math.log2(f / 261.63)) % 12) + 12) % 12; c[pc] += sig.slow[i] * sig.slow[i]; }
    for (let k = 0; k < 12; k++) mx = Math.max(mx, c[k]);
    let best = 0; for (let k = 0; k < 12; k++) { sig.chroma[k] = c[k] / mx; cAcc[k] += sig.chroma[k] * dt; if (cAcc[k] > cAcc[best]) best = k; }
    sig.key = best;
    const kf = 1 - Math.exp(-dt / 0.25); sig.flux += (Math.min(1, Math.max(0, sig.level - pLev) * 6) - sig.flux) * kf; pLev = sig.level;
    let lr = 0, ll = 0, rr = 0; for (let k = 0; k < 1024; k++) { lr += sig.L[k] * sig.R[k]; ll += sig.L[k] * sig.L[k]; rr += sig.R[k] * sig.R[k]; }
    sig.corr += ((ll * rr > 1e-12 ? lr / Math.sqrt(ll * rr) : 0) - sig.corr) * kf;
  };
  return sig;
}
