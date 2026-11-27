// Board 2, light and material: whole pixels behaving like physical things.
const DEMOS = [
  S({ name: "Sequin record", rule: "on or off, two inks",
    opts: [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22]],
    what: "A record whose bowtie highlights are made of glints. Every pixel on the disc is a tiny facet with its own fixed sensitivity; it lights fully when the light's wedge passes over it, so the two highlights (one white, one lamp-amber) are dense at their centre and thin out to single sparks at their edges. The highlights stay where the light is while the facets turn with the record, which is what a real record does. Rings are the song's loudness from the outside in.",
    try: ["Spin at 0: a still record under two lights. Raise it slowly and watch the glints travel through the highlight.", "At full speed every frame is a new set of sparks: that is honest glitter, and it is also flicker. Find the speed where it reads as living, not noisy.", "Highlight width follows the music; set it wide and narrow."],
    spec: [["Facet", "A fixed hash of the pixel's place on the turning record"], ["Grooves", "Every third pixel ring is land and stays dark"], ["Rings", "Density follows the whole-song loudness, outer edge = start"], ["Open question", "Glints that turn are flicker by another name; your no-artefacts rule decides the top speed"]] },
  { show: `uniform float ang, width;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d); vec3 col = gnd;
      if (r < R && r > R * 0.36) {
        float ca = cos(ang), sa = sin(ang); ivec2 q = ivec2(floor(vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y)));
        float h = hash(q), phi = atan(d.y, d.x), u = (R - r) / (R * 0.64);
        bool land = int(r) % 3 == 0; float w = width * (0.4 + 0.9 * slow), m = 0.35 + 0.65 * loud(u);
        float g1 = max(0.0, 1.0 - abs(sin(phi - 0.9)) / w), g2 = max(0.0, 1.0 - abs(sin(phi + 0.7)) / (w * 0.6));
        if (!land && h < g1 * g1 * m) col = INK; else if (!land && h < g2 * g2 * m * 0.8) col = AMBER;
      } else if (r <= R * 0.34 && r > 5.0) { if (bayer(PX) < 0.2 + 0.25 * slow) col = AMBER; }
      o = vec4(col, 1.0); }` }, (s, o, self, dt) => { self.ang = ((self.ang || 0) + dt * o.spin * 3.4907) % 6.2831853; return { ang: self.ang }; }),

  S({ name: "Engraving", rule: "on or off, one ink",
    opts: [["period", "Line spacing (px)", 3, 12, 1, 6], ["lamp", "Moving lamp", 0, 1, 1, 1]],
    what: "The Caged deck drawn the way a banknote is engraved: tone comes only from single-pixel-wide diagonal lines that thicken with the light, then a second set crossing them in brighter areas, then horizontal lines in the highlights. All three directions are exact on the pixel grid, so the lines are never soft. A lamp pool drifts over the picture with the music.",
    try: ["Up close, find where the first lines thicken, where the cross-hatch starts and where the third set joins.", "Line spacing 3 is a fine steel engraving; 10 to 12 is a woodcut.", "Compare with Dithered light on the Round 1 board: same picture, dots there, lines here."],
    spec: [["Lines", "45°, then 135° above 45 % light, then 0° above 75 %"], ["Tone", "Line thickness in whole pixels"], ["Picture", "The Caged deck's Cycles still, sampled per pixel"]] },
  { img: "deck.jpg", show: `uniform float period, lamp;
    void main() { ivec2 p = PX; float l = lum(pic(p));
      vec2 lp = vec2(0.5 + 0.28 * sin(time * 0.21), 0.42 + 0.16 * cos(time * 0.16)) * res; float dd = length(vec2(p) - lp) / res.y, pool = exp(-dd * dd * 5.0);
      l *= mix(1.0, 0.3 + 1.1 * pool * (0.5 + 0.7 * slow), lamp);
      int P = int(period); float fp = float(P);
      bool a = float((p.x + p.y) % P) < l * fp * 0.9 - 0.3;
      bool b = l > 0.45 && float((p.x - p.y + 8192) % P) < (l - 0.45) * fp * 1.3;
      bool c = l > 0.75 && p.y % P == 0;
      o = vec4((a || b || c) ? INK : gnd, 1.0); }` }),

  S({ name: "Contour map", rule: "on or off, two inks",
    opts: [["levels", "Contour lines", 6, 60, 1, 26]],
    what: "The spectrum as a landscape drawn by a surveyor. Eight hills stand in a row from bass to treble, each as high as its part of the spectrum, and the picture is nothing but the contour lines of that terrain, one pixel wide. Every fifth line is amber, like the index contours on a map. As the music changes, the hills rise and fall and the lines breathe.",
    try: ["Watch a chorus arrive: rings appear inside rings as a hill grows.", "60 contour lines is a dense fingerprint; 8 is a few calm loops.", "Up close each line is a single unbroken run of pixels."],
    spec: [["Terrain", "Eight Gaussian hills, height = that band group's 0.6 s level"], ["Line", "Lit where the height crosses a level between a pixel and its right or lower neighbour"], ["Drift", "Hills wander slowly so the map never sits still"]] },
  { show: `uniform float levels;
    float H(vec2 p) { vec2 uv = p / res.y; float a = res.x / res.y, h = 0.15 * uv.y;
      for (int i = 0; i < 8; i++) { float fi = float(i); vec2 c = vec2(a * (fi + 0.5) / 8.0 + 0.05 * sin(time * 0.07 + fi * 2.1), 0.5 + 0.28 * sin(time * 0.05 + fi * 1.3));
        vec2 d = uv - c; h += (0.15 + sband((fi + 0.5) / 8.0)) * exp(-dot(d, d) * 14.0); }
      return h; }
    void main() { vec2 p = vec2(PX); float a = floor(H(p) * levels), b = floor(H(p + vec2(1.0, 0.0)) * levels), c = floor(H(p + vec2(0.0, 1.0)) * levels);
      bool on = a != b || a != c; int idx = int(max(a, max(b, c)));
      o = vec4(on ? (idx % 5 == 0 ? AMBER : INK) : gnd, 1.0); }` }),

  S({ name: "Pin shadows", rule: "any level, never blended",
    opts: [["pitch", "Pin spacing (px)", 12, 48, 1, 24], ["glow", "Ground light", 0.1, 1, 0.05, 0.6]],
    what: "The picture is made by taking light away. A plate is lit by a slowly circling lamp. On it stands a grid of pins, each a single bright pixel, and each casts a shadow one pixel wide, pointing away from the lamp. A pin's height follows its part of the spectrum, so loud bands throw long shadows. With true black on, the shadows are pixels that are fully off inside a lit field.",
    try: ["Watch the shadows swing as the lamp circles, like a field of sundials.", "With true black on, press M: the pixels fully off are the shadows, and nothing else.", "This one has a continuous lit ground, so it will show how evenly the TV holds a dim grey."],
    spec: [["Shadow", "A 1-pixel line from the pin, away from the lamp; longer for taller pins and for pins far from the lamp"], ["Ground", "Lit by the lamp's pool; a level per pixel, no smoothing between pixels"], ["From idea board 1", "Shadow Pins (A2), which you asked to see prototyped"]] },
  { show: `uniform float pitch, glow;
    void main() { vec2 p = vec2(PX) + 0.5; float P = pitch;
      vec2 lamp = res * vec2(0.5 + 0.38 * sin(time * 0.13), 0.5 + 0.34 * cos(time * 0.1));
      float dl = length(p - lamp) / res.y; vec3 col = INK * glow * (0.08 + 0.5 * exp(-dl * dl * 3.0));
      ivec2 cell = ivec2(floor(p / P)); bool shadow = false, head = false;
      for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) { vec2 pin = floor((vec2(cell + ivec2(i, j)) + 0.5) * P) + 0.5;
        float hgt = sband(clamp(pin.x / res.x, 0.0, 1.0)); vec2 dir = normalize(pin - lamp + 0.001);
        float len = min(2.4 * P, hgt * P * 2.2 * (0.4 + length(pin - lamp) / res.y)); vec2 v = p - pin; float t = clamp(dot(v, dir), 0.0, len);
        if (len > 0.5 && length(v - dir * t) < 0.5) shadow = true; if (ivec2(p) == ivec2(pin)) head = true; }
      o = vec4(head ? INK : shadow ? gnd : col, 1.0); }` }),

  S({ name: "Louvre", rule: "any level, never blended",
    opts: [["slat", "Slat spacing (px)", 4, 32, 1, 12], ["open", "Opening", 0, 1, 0.05, 0.5]],
    what: "Light through the slits of a blind. The screen is a stack of slats; each slat has a slit one to three pixels tall, cut into 64 pieces from bass to treble. A piece is open only when its band is loud enough to reach that slat's height, so the open slits pile up into the shape of the spectrum. A warm light moves slowly behind, brighter where it stands.",
    try: ["From the chair it is a hi-fi level display made of light leaks.", "Slat spacing 4 is nearly a solid field; 24 to 32 is a ventilation grille.", "Opening 0 keeps every slit a single pixel tall."],
    spec: [["Slit", "1 px tall, up to 3 px where the band is well above the slat's threshold"], ["Light", "Amber at the top slats, off-white at the bottom, level from the moving pool"], ["Columns", "64 bands with a 2-pixel post between"]] },
  { show: `uniform float slat, open;
    void main() { ivec2 p = PX; int P = int(slat), row = p.y / P, yin = p.y % P; float rows = floor(res.y / slat);
      float x = (float(p.x) + 0.5) / res.x, thr = 1.0 - (float(row) + 0.5) / rows; int seg = int(res.x) / 64;
      bool post = seg > 3 && (p.x % seg) >= seg - 2; float e = sband((floor(x * 64.0) + 0.5) / 64.0);
      int thick = 1 + int(open * 2.0 * clamp((e - thr) * 4.0, 0.0, 1.0));
      bool on = !post && yin < thick && e > thr;
      float pool = 0.35 + 0.65 * exp(-pow((x - 0.5 - 0.3 * sin(time * 0.09)) * 2.2, 2.0));
      o = vec4(on ? mix(AMBER, INK, 1.0 - thr) * pool : gnd, 1.0); }` }),

  S({ name: "Three grains", rule: "on or off, one ink",
    opts: [["tone", "Light", 0.2, 1.5, 0.05, 0.9]],
    what: "One pool of light, shown three ways side by side, to choose a grain. Left: ordered dots (the regular 8 × 8 pattern used so far), which reads as fine cloth. Middle: every pixel with its own random threshold, which reads as bead-blasted metal or film grain. Right: a line screen, which reads as a blind or a CRT. All three light exactly the same share of pixels for the same brightness.",
    try: ["From the chair, which third looks most like a material and least like a computer?", "Up close, look at the faint outer edge of each pool: order, noise and lines fall apart differently.", "Press M with each third in view: the lit share is about the same in all three."],
    spec: [["Left", "Ordered dither, 8 × 8 Bayer"], ["Middle", "Fixed per-pixel random threshold (never changes, so no shimmer)"], ["Right", "Horizontal line screen, 8 px period, thickness = brightness"]] },
  { show: `uniform float tone;
    void main() { ivec2 p = PX; int w = int(res.x) / 3, k = min(2, p.x / w), xx = p.x - k * w;
      vec2 uv = vec2(float(xx) + 0.5, float(p.y) + 0.5) / vec2(float(w), res.y);
      vec2 c = vec2(0.5 + 0.25 * sin(time * 0.17), 0.5 + 0.25 * cos(time * 0.13)), d = (uv - c) * vec2(float(w) / res.y, 1.0);
      float v = tone * (0.15 + 0.85 * slow) * exp(-dot(d, d) * 5.0);
      bool on = k == 0 ? v > bayer(p) : k == 1 ? v > hash(p) : float(p.y % 8) < v * 8.0;
      if (xx >= w - 6) on = false;
      o = vec4(on ? INK : gnd, 1.0); }` }),
];
