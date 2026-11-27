// Board: Coloured shadows (round 3, Colour board)
{ const LAMPS3 = `vec2 lampAt(int L) { float fl = float(L); return res * vec2(0.5 + 0.36 * sin(time * (0.11 - 0.025 * fl) + fl * 2.1), 0.5 + 0.32 * cos(time * (0.09 + 0.02 * fl) + fl * 1.7)); }
    float reg(int L) { return L == 0 ? sband(0.1) + 0.5 * band(0.08) : L == 1 ? sband(0.45) + 0.5 * band(0.45) : sband(0.85) + 0.5 * band(0.85); }`;
  swap(DEMOS[2],
    TS({ name: "Register lamps", rule: "any level, never blended",
      opts: [["pitch", "Pin spacing (px at 1080)", 12, 48, 1, 22], ["glow", "Lamp light", 0.1, 1.5, 0.05, 0.8]],
      what: "One pixel is a pin head or a point of the plate, and each of the three coloured lamps is one register of the music: the first cover colour is the bass, the second the middle, the third the treble. A lamp is as bright as its register is loud, so the plate's colour is the balance of the sound, and a shadow appears only when its lamp is on: when the bass stops, its coloured shadows vanish. The pins stand in a log-frequency grid, low notes on the left, each as tall as its own band, so loud bands cast long shadows of all three colours.",
      try: ["A bass solo: one lamp, one colour of shadow. A full band: three-coloured shadows everywhere.", "Pin spacing 12 makes a dense field of sundials; 40 a few big ones.", "Lamp light 0.2 for a dim night version where only loud registers show."],
      spec: [["Lamps", "Cover colours 1, 2, 3 ← bass, mids, treble; brightness 0.6 s level + half the instant level"], ["Pins", "Height = the band of their column, log 40 Hz to 16 kHz"], ["Shadow", "1 px line from each pin away from each lamp, length ∝ pin height and distance from the lamp; it removes only that lamp's light"], ["Change", "Lamps answer to registers instead of glowing steadily"]] },
    { show: LAMPS3 + `uniform float pitch, glow;
      void main() { vec2 p = vec2(PX) + 0.5; float P = pitch; vec3 col = vec3(0.0); ivec2 cell = ivec2(floor(p / P)); bool head = false;
        for (int L = 0; L < 3; L++) { vec2 lamp = lampAt(L); float dl = length(p - lamp) / res.y, br = reg(L); bool sh = false;
          for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { vec2 pin = floor((vec2(cell + ivec2(i, j)) + 0.5) * P) + 0.5; float hgt = band(clamp(pin.x / res.x, 0.0, 1.0)); vec2 dir = normalize(pin - lamp + 0.001);
            float len = min(1.9 * P, hgt * P * 2.4 * (0.4 + length(pin - lamp) / res.y)); vec2 v = p - pin; float t = clamp(dot(v, dir), 0.0, len);
            if (len > 0.5 && length(v - dir * t) < 0.5) sh = true; if (ivec2(p) == ivec2(pin)) head = true; }
          if (!sh) col += (L == 0 ? k1 : L == 1 ? k2 : k3) * glow * br * (0.06 + 0.6 * exp(-dl * dl * 3.0)); }
        o = vec4(head ? kl : min(col, vec3(1.0)), 1.0); }` }, (s, o, self) => ({ pitch: px1080(self.c, o.pitch), mrows: 0 })),
    TS({ name: "Shadow type", rule: "any level, never blended",
      opts: [["pitch", "Pin spacing (px at 1080)", 6, 20, 1, 10], ["glow", "Lamp light", 0.1, 1.5, 0.05, 0.85], ["tall", "Pin height", 0.3, 2, 0.05, 1]],
      what: "One pixel is a pin head or a point of the plate, and the pins stand only where the title's dots are: every dot of every Doto letter and Rewind figure is one pin. The three cover-coloured lamps circle above, one per register. The pin heads are tiny; what you read is their shadows, three coloured strokes from every pin, so the title and the running time are written in shadow and colour, re-drawn as the lamps move, longer and darker when the music is loud. It is the idea of Kumi Yamashita's Light and Shadow, where the image exists only in what is blocked.",
      try: ["Watch the letters' shadows swing as the lamps orbit: the words stay legible from any lamp angle.", "Pin height 2 throws long shadows that smear the letters into calligraphy; 0.4 keeps them crisp.", "Pin spacing 6 makes a long title fit; 16 makes a few big letters."],
      spec: [["Pins", "One per lit dot of the title (top) and elapsed time (below), on a pitch grid"], ["Height", "Pin height × (0.3 + loudness)"], ["Lamps", "As Register lamps: three cover colours, brightness by register"], ["Precedent", "Kumi Yamashita, Light and Shadow"]] },
    { show: LAMPS3 + `uniform float pitch, glow, tall;
      void main() { vec2 p = vec2(PX) + 0.5; float P = pitch; vec3 col = vec3(0.0); ivec2 cell = ivec2(floor(p / P)); bool head = false;
        for (int L = 0; L < 3; L++) { vec2 lamp = lampAt(L); float dl = length(p - lamp) / res.y, br = reg(L); bool sh = false;
          for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) { ivec2 c = cell + ivec2(i, j); if (mk(c) < 0.6) continue; vec2 pin = floor((vec2(c) + 0.5) * P) + 0.5, dir = normalize(pin - lamp + 0.001);
            float len = min(3.0 * P, tall * P * 2.2 * (0.3 + level) * (0.5 + length(pin - lamp) / res.y)); vec2 v = p - pin; float t = clamp(dot(v, dir), 0.0, len);
            if (length(v - dir * t) < 0.5) sh = true; if (ivec2(p) == ivec2(pin)) head = true; }
          if (!sh) col += (L == 0 ? k1 : L == 1 ? k2 : k3) * glow * (0.25 + br) * (0.06 + 0.55 * exp(-dl * dl * 3.0)); }
        o = vec4(head ? kl : min(col, vec3(1.0)), 1.0); }` },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, cols = Math.floor(W / P), rows = Math.floor(H / P), I = trackInfo(s, self, dt);
      return { pitch: P, mrows: upMask(self, cols, rows, I, G => layout(G, I, [[{ k: "title", m: 1, al: "c" }], [{ k: "time", m: 2, al: "c" }]], { x: 4, y: Math.floor(rows * 0.22), w: cols - 8, h: Math.floor(rows * 0.6) }, 5)) }; }));
}
