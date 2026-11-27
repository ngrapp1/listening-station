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
    sig.env = env.map(v => Math.pow(v / pk, 0.6)); sig.duration = buf.duration; sig.source = "file"; sig.name = file.name;
    offset = 0; sig.time = 0; play();
  };
  function play() { if (!buf) return; stop(); src = ctx.createBufferSource(); src.buffer = buf; src.playbackRate.value = sig.speed; src.connect(an); src.start(0, offset); startAt = ctx.currentTime; sig.playing = true; ctx.resume(); }
  function stop() { if (src) { try { src.stop(); } catch (e) {} offset = Math.min(buf.duration, offset + (ctx.currentTime - startAt) * src.playbackRate.value); src = null; } sig.playing = false; }
  sig.toggle = () => { if (sig.source !== "file") { sig.playing = !sig.playing; return; } sig.playing ? stop() : play(); };
  sig.restart = () => { sig.time = 0; if (sig.source === "file") { stop(); offset = 0; play(); } };
  sig.setSpeed = s => { sig.speed = s; if (src) { stop(); play(); } };
  sig.useGenerated = () => { if (src) stop(); buf = null; sig.source = "generated"; sig.name = "Generated track"; sig.env = null; sig.duration = 210; sig.time = 0; sig.playing = true; };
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
  return sig;
}
