// Round 4, board 2: Extremes. Each study pushes one thing as far as it goes: brightness, darkness, scale, motion, violence, rawness.
const COLS = [16, 32, 48, 64, 80, 96, 128, 160, 192, 240, 320, 384, 480, 640, 768, 960, 1280, 1920, 3840];
const DEMOS = [
  XS({ name: "Negative", rule: "any level, never blended",
    opts: [["dens", "Darkness", 0.2, 3, 0.1, 1.4], ["glare", "Cover brightness", 0.1, 1, 0.05, 1]],
    what: "Everything inverted: the whole screen is the cover at full brightness, and the music is darkness. Sound punches true-black holes into the picture, pixel by pixel: low notes on the left, high on the right, louder bands taller and denser. Silence is a blazing cover; a loud chorus is mostly black. On a 50-inch mini-LED in a dark room this is close to a light box, which is the point and also the risk.",
    try: ["Try it in the dark first. Then lower Cover brightness until it stops hurting, and note the number.", "Press M during a loud passage and during a quiet one: the share of fully off pixels is the song's loudness.", "Darkness 3 lets a loud track black out the screen almost completely."],
    spec: [["Light", "The cover cropped to fill the screen, at the smallest whole-number scale that fills it"], ["Holes", "Each pixel has a fixed threshold; it goes to exactly 0 when the darkness at its place passes it"], ["Darkness", "Dust spectrum turned inside out: band level and spread, both from the music"], ["Warning", "Full-screen white at peak brightness; the TV's limiter may dim it"]] },
  { show: `uniform float dens, glare;
    void main() { ivec2 p = PX; vec3 c = cvFill(p, kCover()); vec2 uv = (vec2(p) + 0.5) / res; float y = abs(uv.y - 0.5) * 2.0, e = sband(uv.x), n = band(uv.x);
      float d = pow(e, 1.2) * exp(-y * 2.5 / (0.15 + n)) * dens;
      o = vec4(hash(p) < d ? vec3(0.0) : c * glare, 1.0); }` }),

  XS({ name: "Eclipse", rule: "on or off, the cover's own pixels",
    opts: [["corona", "Corona", 0.2, 2, 0.05, 1], ["path", "Moon's path", 1.2, 3, 0.05, 2.2]],
    what: "Every song is a total eclipse of its cover. The cover is the sun, a disc at whole-pixel scale. A true-black moon crosses it over the length of the track: the sun is a crescent in the first minutes, disappears at the middle of the song, and returns at the end. At totality the corona blazes out: single-pixel streamers in the colours of the cover's rim, their length by direction set by the spectrum, bass at the sides and treble at the top and bottom. Outside the corona there is nothing, and the moon itself is just missing light.",
    try: ["Play a track to its middle. Totality is the moment of the song.", "Use Replay and 0.5× speed on the generated track to watch a whole eclipse.", "Corona 2 throws streamers across the whole screen at totality."],
    spec: [["Sun", "The cover inside a circle, at the largest whole-number scale that fits 62 % of the height"], ["Moon", "A black disc 1.5 % larger than the sun, crossing at the speed that puts totality at the middle of the song"], ["Corona", "One-pixel rays, one per pixel of the sun's rim; length = random × that direction's band × closeness to totality"], ["Colour", "Each ray takes the colour of the cover's pixel at its foot"]] },
  { show: `uniform float corona, path;
    void main() { ivec2 p = PX; int K = kFit(0.62); float R = float(K) * imgres.y * 0.5; vec2 c0 = res * 0.5, d = vec2(p) + 0.5 - c0; float r = length(d);
      float now = clamp(time / max(dur, 1.0), 0.0, 1.0); vec2 mc = c0 + vec2((now - 0.5) * 2.0 * R * path, (now - 0.5) * R * 0.3 * path);
      float tot = smoothstep(0.82, 1.0, 1.0 - clamp(length(mc - c0) / (2.0 * R), 0.0, 1.0)); vec3 col = gnd;
      if (length(vec2(p) + 0.5 - mc) < R * 1.015) col = gnd;
      else if (r < R) col = cvP(p, K).rgb;
      else { float phi = atan(d.y, d.x), f = abs(abs(phi) / 3.14159265 - 0.5) * 2.0, ray = floor((phi / 6.2831853 + 0.5) * floor(6.2831853 * R));
        float len = R * (0.04 + 1.1 * pow(hash(ivec2(int(ray), 7)), 3.0) * (0.25 + 1.6 * sband(1.0 - f))) * (0.12 + 0.88 * tot) * corona, t = (r - R) / max(len, 1.0);
        if (t < 1.0 && hash(p) < (1.0 - t) * (1.0 - t) * (0.25 + 0.75 * tot)) { col = cvP(ivec2(c0 + d / r * (R - 2.0 * float(K))), K).rgb; if (dot(col, col) < 0.02) col = kl; } }
      o = vec4(col, 1.0); }` }),

  XS({ name: "Sixteen by nine", rule: "any level, never blended",
    opts: [["size", "Pixels across (16 … 3840)", 0, 18, 1, 0], ["react", "Music sets the light", 0, 1, 0.05, 0.8]],
    status(s, o) { return COLS[o.size] + " × " + COLS[o.size] * 9 / 16 + " pixels"; },
    what: "The other end of 'a pixel is a pixel'. The screen is cut into 16 × 9 pixels, each 240 device pixels square on the TV: 144 pixels for the whole wall. Each one is a flat block of the cover's colour at that place, and its brightness is its column's part of the spectrum, so the bass is the left of the wall and the treble the right. The slider runs up through every size that divides the 4K screen exactly, to 3840 across, where each pixel is a pixel again. Somewhere between, the cover becomes recognisable; find where.",
    try: ["From the chair at 16 × 9 it is a coloured light wall, not a picture. Raise the slider step by step and stop where the cover appears.", "Music sets the light 0 shows the cover still, so you can study the scales alone.", "On the TV every step is exact; on a smaller screen the blocks may differ by one pixel."],
    spec: [["Sizes", "16, 32, 48, 64, 80, 96, 128, 160, 192, 240, 320, 384, 480, 640, 768, 960, 1280, 1920, 3840 across, each dividing 3840 × 2160"], ["Colour", "The cover's pixel at the block's centre, the cover cropped to 16 : 9"], ["Light", "One level per block: (1 − react) + react × 1.6 × that column's band"], ["Opposite of", "Every study so far, which lit single pixels"]] },
  { show: `uniform float cols, react;
    void main() { vec2 p = vec2(PX) + 0.5; float cw = res.x / cols, rows = max(1.0, floor(res.y / cw + 0.5)); vec2 cell = floor(p / vec2(cw, res.y / rows)), uv = (cell + 0.5) / vec2(cols, rows);
      vec2 n = imgres; float sc = max(res.x / n.x, res.y / n.y); ivec2 q = clamp(ivec2(floor((uv * res - (res - n * sc) * 0.5) / sc)), ivec2(0), ivec2(n) - 1);
      vec3 c = texelFetch(img, q, 0).rgb; o = vec4(min(vec3(1.0), c * mix(1.0, 1.6 * sband(uv.x), react)), 1.0); }` }, (s, o) => ({ cols: COLS[o.size] })),

  XS({ name: "Approach", rule: "on or off, the cover's own pixels",
    opts: [["zoom", "Speed toward you", 0.1, 2, 0.05, 1], ["twist", "Twist", 0, 1, 0.05, 0.4], ["cell", "Cell size (px)", 1, 4, 1, 2]],
    what: "Every hit in the music fires a copy of the cover at you. The cover sits small in the centre at its own size. On each hit, a copy of it is stamped there and from then on the whole picture expands outward, faster when the music is louder, and turns with the brightness of the sound. Nothing is resampled smoothly: as a copy comes closer, each of its pixels is simply repeated, so the pixels themselves visibly grow from one device pixel to blocks dozens wide before they leave the screen. A tunnel of covers, made of honest pixels getting bigger.",
    try: ["On a track with a steady kick, the copies come in a rhythm, like rings through a tunnel.", "Speed 2 on a loud track is a hyperspace jump; 0.2 is a slow drift.", "Look at the edge of the screen: the cover's pixels are as big as your hand there."],
    spec: [["Feedback", "Each step every pixel takes the pixel nearer the centre at 1 / (1 + speed × (0.0015 + 0.03 × loudness²)), rotated by the twist"], ["Sampling", "Nearest pixel only, so growing pixels repeat instead of blurring"], ["Copies", "The cover is stamped in the centre on every hit and at the start"], ["Flag", "Everything moves all the time; this tests your no-trails and no-flicker rules on purpose"]] },
  { cell: "cell", sim: `uniform float zoom, twist, hit, cent;
    void main() { vec2 c = sres * 0.5, p = vec2(G) + 0.5 - c; float z = 1.0 + zoom * (0.0015 + 0.03 * level * level), a = (cent - 0.5) * 0.03 * twist;
      ivec2 qi = ivec2(floor(mat2(cos(a), -sin(a), sin(a), cos(a)) * p / z + c)); vec4 v = inside(qi) ? texelFetch(prev, qi, 0) : vec4(0.0);
      if (init > 0.5) v = vec4(0.0); if (init > 0.5 || hit > 0.95) { vec4 cv = cvG(G); if (cv.a > 0.5) v = cv; }
      o = v; }`,
    show: `uniform float cell; void main() { vec4 c = texelFetch(prev, G / int(cell), 0); o = vec4(c.a > 0.5 ? c.rgb : gnd, 1.0); }` },
  (s, o, self, dt) => { const h = hitEnv(s, self, dt, 0.02); let w = 0, t = 0; for (let i = 0; i < 64; i++) { w += s.bands[i]; t += s.bands[i] * i / 63; } return { hit: h, cent: w > 0.01 ? t / w : 0.5 }; }, stepper(60)),

  XS({ name: "Shatter", rule: "on or off, the cover's own pixels",
    opts: [["pane", "Shard size (px)", 40, 320, 4, 140], ["far", "How far they fly", 0.2, 1.4, 0.05, 0.9], ["back", "Time to reassemble (s)", 0.3, 8, 0.1, 2.5]],
    what: "The cover is a pane of glass, and every hit breaks it. It is cut into irregular shards; on a hit they all fly outward from the centre, each in its own direction and distance, then drift back and lock together exactly, pixel for pixel, until the next hit breaks it again with a new fracture. Between shards, while they are apart, there is only true black. Each shard moves in whole pixels and is never scaled or rotated, so the picture inside it is always the cover's own pixels.",
    try: ["A track with sparse, heavy hits gives clear breaks and calm returns. A busy one keeps it in pieces.", "Time to reassemble 0.3 snaps back at once; 8 lets the pieces hang in the air between hits.", "Shard size 40 is a sugar-glass smash; 300 is a few big slabs."],
    spec: [["Shards", "Nearest of a jittered grid of points"], ["Flight", "Direction: random, bent outward from the centre; distance: random × how far × (time since hit envelope)²; whole pixels"], ["Hit", "The bass bands jump 0.2 above their 0.6 s average"], ["New fracture", "The random directions change on every hit"]] },
  { show: `uniform float pane, far, E, seed;
    vec2 sd(ivec2 c) { return (vec2(c) + 0.15 + 0.7 * vec2(hash(c), hash(c + ivec2(31, 17)))) * pane; }
    ivec2 own(vec2 q) { ivec2 ci = ivec2(floor(q / pane)), b = ci; float f = 1e9; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { ivec2 c = ci + ivec2(i, j); float d = length(q - sd(c)); if (d < f) { f = d; b = c; } } return b; }
    vec2 off(ivec2 c) { int sv = int(seed); float a = hash(c + ivec2(sv * 13, 5)) * 6.2831853, m = far * pane * (0.3 + 0.7 * hash(c + ivec2(9, sv * 7)));
      vec2 dir = normalize(vec2(cos(a), sin(a)) + normalize(sd(c) - res * 0.5 + 0.01) * 1.5); return floor(dir * m * E * E + 0.5); }
    void main() { vec2 p = vec2(PX) + 0.5; ivec2 ci = ivec2(floor(p / pane)); vec3 col = gnd; int K = kFit(0.9);
      if (E < 0.002) { vec4 v = cvP(PX, K); o = vec4(v.a > 0.5 ? v.rgb : gnd, 1.0); return; }
      for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { ivec2 c = ci + ivec2(i, j); vec2 q = p - off(c); if (length(q - sd(c)) < 1.45 * pane && own(q) == c) { vec4 v = cvP(ivec2(floor(q)), K); if (v.a > 0.5) col = v.rgb; } }
      o = vec4(col, 1.0); }` },
  (s, o, self, dt) => { const n0 = self.hitN || 0; hitEnv(s, self, dt); if ((self.hitN || 0) !== n0) self.E = 1; self.E = (self.E || 0) * Math.exp(-dt / o.back); return { E: self.E, seed: self.hitN || 0 }; }),

  XS({ name: "Shear", rule: "on or off, the cover's own pixels",
    opts: [["gain", "Tear", 0, 2, 0.05, 0.6], ["slab", "Slab height (px)", 1, 64, 1, 6]],
    what: "The raw sound, applied straight to the picture. The cover is cut into horizontal slabs, and each slab is pushed left or right by the left channel's actual waveform at that moment: the top slab by the first sample of the last 21 milliseconds, the bottom slab by the last. Columns are pushed up and down by the right channel the same way. Nothing is smoothed or averaged. The cover shakes, tears and reassembles 144 times a second in the exact shape of the sound, and in silence it is perfectly still.",
    try: ["Pause the music: the cover is pristine. Press play: it tears.", "A pure tone gives a smooth sine-shaped bend; drums give jagged tears; a bass note bends the whole picture slowly.", "Slab height 1 makes every row independent; 64 tears it into a few big strips."],
    spec: [["Rows", "Shift = left-channel sample × tear × a quarter of the screen height, rounded to whole pixels"], ["Columns", "Half that, from the right channel"], ["Samples", "The newest 1024 samples, spread over the height"], ["Flag", "This is deliberate frame-to-frame change; it tests your no-flicker rule on purpose"]] },
  { show: `uniform float gain, slab;
    void main() { ivec2 p = PX; int S = int(slab), ry = p.y / S * S, rx = p.x / S * S;
      float wl = wav(int(float(ry) / res.y * 1023.0)).x, wr = wav(int(float(rx) / res.x * 1023.0)).y;
      ivec2 sh = ivec2(int(floor(wl * gain * res.y * 0.25 + 0.5)), int(floor(wr * gain * res.y * 0.125 + 0.5)));
      vec4 v = cvP(p - sh, kFit(0.9)); o = vec4(v.a > 0.5 ? v.rgb : gnd, 1.0); }` }),
];
