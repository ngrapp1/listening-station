// Board 5, alchemy: things put together that should not belong.
const DEMOS = [
  { name: "One sample, one pixel", rule: "on or off, one ink",
    init(c) { this.c = c; this.x = c.getContext("2d"); this.resize(); },
    resize() { this.x.fillStyle = GROUND; this.x.fillRect(0, 0, this.c.width, this.c.height); this.n = null; },
    frame(dt, s, o) {
      const x = this.x, W = this.c.width, H = this.c.height, N = W * H, rate = s.rate(), now = Math.floor(s.time * rate);
      if (this.n === null || now < this.n || this.mode !== o.mode) { x.fillStyle = GROUND; x.fillRect(0, 0, W, H); this.n = now - (now % N); this.mode = o.mode; }
      let cnt = Math.min(now - this.n, 200000);
      while (cnt > 0) { const pos = this.n % N, y = Math.floor(pos / W), x0 = pos - y * W, len = Math.min(cnt, W - x0), im = x.createImageData(len, 1), d = im.data;
        for (let i = 0; i < len; i++) { const v = s.at(this.n + i), on = o.mode ? Math.abs(v) * o.gain > bayer(x0 + i, y) : v > 0, c = on ? INK : GR; d[i * 4] = c[0]; d[i * 4 + 1] = c[1]; d[i * 4 + 2] = c[2]; d[i * 4 + 3] = 255; }
        x.putImageData(im, x0, y); this.n += len; cnt -= len; }
      this.secs = N / rate;
    },
    status(s) { return "one screen holds " + (this.secs || 0).toFixed(1) + " s of sound at " + s.rate() + " samples a second"; },
    opts: [["mode", "Pixel shows: 0 sign, 1 loudness", 0, 1, 1, 0], ["gain", "Loudness gain", 0.5, 8, 0.1, 2.5]],
    what: "A 4K screen has 8.3 million pixels. Three minutes of CD sound has 7.9 million samples per channel. So the picture can simply be the sound: every sample gets one pixel, in reading order, lit if the sample is above zero and dark if below. Nothing is analysed. Pitch shows up by itself as stripes and weave, because a steady note repeats every so many pixels; chords make plaids; noise makes grain. On the TV, one screen holds almost exactly a whole song.",
    try: ["Watch the texture change when the chord changes every 8 seconds.", "Switch to loudness: now a pixel lights when the sample is far from zero, and the envelope of each note is visible.", "Load a real song: drums are grain, a held voice or bass note is stripes."],
    spec: [["Mapping", "Sample n goes to pixel n, left to right, top to bottom; starts over at the top when full"], ["On the TV", "8,294,400 pixels = 188 s at 44.1 kHz"], ["Channel", "Left and right averaged"]] },

  S({ name: "Three primaries", rule: "on or off, three pure colours",
    opts: [["sat", "Colour strength", 0, 4, 0.1, 2.2], ["lamp", "Moving lamp", 0, 1, 1, 1]],
    what: "A colour photograph in which no pixel has a colour of its own. Every pixel is assigned to red, green or blue in a fixed diagonal weave, and it is either fully on in that one primary or off. From the chair the eye mixes them into the Caged deck's olive, navy and brass. At the screen there are only pure red, pure green and pure blue points. It is what the TV's own subpixels do, done one level up, in the open.",
    try: ["On the TV, find the distance at which the colours fuse.", "Colour strength 0 gives a grey picture made of three colours; 4 pushes the deck's colours hard.", "Up close, look at the yellow socket: red and green points, no blue."],
    spec: [["Weave", "Primary = (x + 2y) mod 3, so each primary forms diagonal lines"], ["Tone", "Each primary dithered on its own against the 8 × 8 pattern"], ["Brightness", "At most a third of full white, since each pixel shows one primary"]] },
  { img: "deck.jpg", show: `uniform float sat, lamp;
    void main() { ivec2 p = PX; vec3 c = pic(p); float l = lum(c); c = clamp(vec3(l) + (c - vec3(l)) * sat, 0.0, 1.0);
      vec2 lp = vec2(0.5 + 0.28 * sin(time * 0.21), 0.42 + 0.16 * cos(time * 0.16)) * res; float dd = length(vec2(p) - lp) / res.y;
      c *= mix(1.0, 0.45 + 1.0 * exp(-dd * dd * 5.0) * (0.5 + 0.7 * slow), lamp);
      int k = (p.x + p.y * 2) % 3; float v = k == 0 ? c.r : k == 1 ? c.g : c.b;
      o = vec4(v > bayer(p) ? (k == 0 ? vec3(1.0, 0.0, 0.0) : k == 1 ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, 1.0)) : gnd, 1.0); }` }),

  S({ name: "Comb clock", rule: "on or off, two inks",
    opts: [["pitch", "Upper comb pitch (px)", 4, 59, 1, 59], ["teeth", "Tooth length", 0.1, 1, 0.05, 0.6]],
    status(s, o) { return "combs of " + o.pitch + " and " + (o.pitch + 1) + " px: the meeting point crosses " + (o.pitch * (o.pitch + 1)).toLocaleString() + " px in " + (o.pitch + 1) + " s"; },
    what: "A second hand made from two combs and nothing else. The upper comb has a tooth every 59 pixels and never moves. The lower comb has a tooth every 60 pixels and slides one pixel to the left each second. Somewhere, one upper tooth and one lower tooth line up exactly (amber). That meeting point travels 59 pixels a second and crosses 3,540 pixels in exactly one minute: a one-pixel step, magnified 59 times. This is how a vernier caliper reads fractions, and it is also moiré, the effect we normally forbid, used on purpose and kept exact.",
    try: ["On the TV, the amber line crosses the whole screen once a minute. At the desk the stage is narrower than 3,540 pixels, so it is out of sight for part of each minute.", "Lower the pitch to 7: the combs become gratings, and the meeting points become a slow beat pattern.", "Up close, look at the teeth beside the amber one: each is one pixel further out of line than the last."],
    spec: [["Combs", "Pitch p fixed above, pitch p + 1 below, shifted 1 px a second"], ["Meeting point", "Moves p pixels per second; repeats every p × (p + 1) pixels"], ["Flag", "Deliberate moiré. It is stable because every tooth is on a whole pixel; your no-artefacts rule decides whether it stays"]] },
  { show: `uniform float pitch, teeth;
    void main() { ivec2 p = PX; int a = int(pitch), b = a + 1, s = int(time), H = int(res.y);
      bool ca = p.x % a == 0, cb = (p.x + s) % b == 0, top = p.y < H / 2 - 1, bot = p.y > H / 2 + 1;
      vec3 col = gnd; if (ca && cb) col = AMBER; else if ((top && ca) || (bot && cb)) col = INK;
      if (abs(float(p.y) - res.y * 0.5) > res.y * teeth * 0.5) col = gnd;
      o = vec4(col, 1.0); }` }),

  S({ name: "Sediment", rule: "on or off, three inks",
    opts: [["rain", "Rain", 0.1, 8, 0.1, 2.5], ["rate", "Steps a second", 60, 960, 20, 240], ["cell", "Grain size (px)", 1, 4, 1, 1]],
    what: "Statistics done by gravity. Grains fall from the top edge: under every frequency that is sounding, bass on the left and treble on the right, more grains the louder it is. They fall, land, and slide down slopes like real sand. The heaps that build up are the song's long-term spectrum, measured by nothing but accumulation. The grains change colour every 20 seconds, so the heap is layered like rock: position is pitch, depth is time.",
    try: ["Let it run for a minute or more and read the strata: each band of colour is 20 seconds of music.", "A bass-heavy song builds its mountain on the left.", "Up close, watch single grains tumble down the side of a heap and stop."],
    spec: [["Physics", "A block cellular automaton (2 × 2 blocks, alternating offsets): grains fall straight, or diagonally when blocked"], ["Rain", "Chance of a grain per top pixel per step = band level × the setting × 2 %"], ["Colours", "Amber, white, teal, changing every 20 s of song time"]] },
  { cell: "cell", show: `uniform float cell; void main() { float v = texelFetch(prev, G / int(cell), 0).r; o = vec4(v < 0.1 ? gnd : v < 0.5 ? AMBER : v < 0.83 ? INK : TEAL, 1.0); }`,
    sim: `uniform float rain;
    float cellv(ivec2 q) { ivec2 S = ivec2(sres); if (q.x < 0 || q.x >= S.x || q.y < 0) return 1.0; if (q.y >= S.y) return 0.0; return texelFetch(prev, q, 0).r; }
    void main() { ivec2 S = ivec2(sres); if (init > 0.5) { o = vec4(0.0); return; }
      int off = int(tick) & 1; ivec2 b = ((G + off) / 2) * 2 - off, l = G - b; bool wl = b.x < 0, wr = b.x + 1 >= S.x;
      float bl = cellv(b), br = cellv(b + ivec2(1, 0)), tl = cellv(b + ivec2(0, 1)), tr = cellv(b + ivec2(1, 1)), nbl = bl, nbr = br, ntl = tl, ntr = tr;
      if (!wl && tl > 0.1 && bl < 0.1) { nbl = tl; ntl = 0.0; }
      if (!wr && tr > 0.1 && br < 0.1) { nbr = tr; ntr = 0.0; }
      if (!wl && tl > 0.1 && bl > 0.1 && br < 0.1 && tr < 0.1) { nbr = tl; ntl = 0.0; }
      if (!wr && tr > 0.1 && br > 0.1 && bl < 0.1 && tl < 0.1) { nbl = tr; ntr = 0.0; }
      float v = l.y == 0 ? (l.x == 0 ? nbl : nbr) : (l.x == 0 ? ntl : ntr);
      if (G.y == S.y - 1 && v < 0.1 && hash(ivec2(G.x, int(tick))) < band(float(G.x) / sres.x) * rain * 0.02) v = (1.0 + mod(floor(time / 20.0), 3.0)) / 3.0;
      o = vec4(v); }` }, null, stepper(o => o.rate)),

  S({ name: "Gray-code register", rule: "on or off, one ink",
    opts: [["gray", "Code: 0 plain binary, 1 Gray", 0, 1, 1, 1], ["fill", "Dot pitch in a block (px)", 1, 8, 1, 3]],
    what: "The picture is the data and nothing else. Each of the 64 columns is one band of the spectrum; its level is a number from 0 to 255, written downward as eight bits, top bit first. A camera could read the spectrum back from the screen. In plain binary, a level that goes from 127 to 128 changes all eight bits at once, so the display jumps. In Gray code, the code used on rotary encoders, any step of one changes exactly one bit, so the same data moves calmly.",
    try: ["Switch between Gray and plain binary on the same music and watch the lower rows: binary flickers, Gray breathes.", "The top rows are the big picture (loud or not); the bottom rows are fine detail.", "Dot pitch 1 makes solid blocks; 3 or more makes each bit a patch of pinholes and is far less bright."],
    spec: [["Columns", "64 bands, 0.6 s smoothing"], ["Rows", "Bit 7 (128s) at the top to bit 0 (1s) at the bottom"], ["Gray code", "g = v XOR (v shifted right by one)"]] },
  { show: `uniform float gray, fill;
    void main() { ivec2 p = PX; int cw = int(res.x) / 64, ch = int(res.y * 0.8) / 8, f = int(fill); ivec2 q = p - ivec2((int(res.x) - cw * 64) / 2, (int(res.y) - ch * 8) / 2); bool on = false;
      if (q.x >= 0 && q.y >= 0 && q.x < cw * 64 && q.y < ch * 8) { int i = q.x / cw, r = q.y / ch, v = int(sband((float(i) + 0.5) / 64.0) * 255.0 + 0.5), g = gray > 0.5 ? (v ^ (v >> 1)) : v;
        on = ((g >> (7 - r)) & 1) == 1 && (q.x % cw) < cw - 2 && (q.y % ch) < ch - 2 && (q.x % cw) % f == 0 && (q.y % ch) % f == 0; }
      o = vec4(on ? INK : gnd, 1.0); }` }),

  S({ name: "Exclusive or", rule: "on or off, one ink",
    opts: [["period", "Ring spacing (px)", 4, 48, 1, 12], ["duty", "Ring thickness (px)", 1, 24, 1, 2]],
    what: "Three pictures share one screen without any of them being hidden: the time in large figures, rings spreading from the centre, and the spectrum as bars. With only on and off there is no transparency, so they are combined by the one honest rule a single bit allows: a pixel is lit if an odd number of the three pictures want it lit. Where the rings cross a figure they turn dark on light; where bars cross both they flip again. Every layer stays readable through the others.",
    try: ["Follow one ring outward through a figure and a bar: it flips each time it enters a shape.", "Ring thickness equal to half the spacing makes the whole field a strong op-art target.", "Rings move outward 6 pixels a second, always by whole pixels."],
    spec: [["Rule", "lit = time XOR rings XOR bars"], ["Rings", "Centred, moving outward a whole pixel at a time"], ["Bars", "64 bands, up to 70 % of the height"]] },
  { show: FIG + `uniform float period, duty;
    void main() { ivec2 p = PX; int C = figC(); bool A = fig(p, figO(C), C);
      vec2 d = vec2(p) + 0.5 - res * 0.5; int P = int(period); bool B = (int(length(d)) + 65536 - int(time * 6.0)) % P < min(int(duty), P - 1);
      int bw = max(4, int(res.x) / 64); float e = sband((float(p.x / bw) + 0.5) / 64.0);
      bool Cc = float(int(res.y) - p.y) < e * res.y * 0.7 && (p.x % bw) < bw - 2;
      o = vec4(((A != B) != Cc) ? INK : gnd, 1.0); }` }, s => ({ figs: figCodes(mmss(s.time)) })),
];
