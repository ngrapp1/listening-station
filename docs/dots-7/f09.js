// Board: Pinscreen (round 5, Objects board)
{ const LIGHT = hf => hf + `
    uniform float pitch;
    void main() { int P = int(pitch); ivec2 cell = G / P, q = G - cell * P; int s = P >= 6 ? 2 : 1, m = (P - s) / 2; vec3 col = gnd;
      if (q.x >= m && q.x < m + s && q.y >= m && q.y < m + s) { float p = HGT(cell), pl = HGT(max(cell - ivec2(1, 0), ivec2(0))); col = pl > p + 0.08 ? INK * 0.04 : (p > 0.92 ? AMBER : INK) * (0.1 + 0.9 * p); }
      o = vec4(col, 1.0); }`;
  swap(DEMOS[3],
    TS({ name: "Pressed time", rule: "any level, never blended",
      opts: [["pitch", "Pin pitch (px at 1080)", 3, 12, 1, 5], ["fall", "Pins sinking back", 0.001, 0.05, 0.001, 0.004], ["press", "Type pressure", 0.2, 1, 0.05, 0.75]],
      what: "One pixel is the head of a pin, and the running time is pressed into the pinscreen from behind like a hand. Every dot of the Rewind figures of the elapsed time, and of the title above them, is a block that pushes its pins forward; the music's eight hills push the rest. Pins rise at once and sink back slowly, so when the seconds change, the new figure stands up sharp and the old one leaves a fading impression behind it: you can read the time, and the few seconds before it, in relief, lit from the left.",
      try: ["Watch the last digit: a trail of the previous seconds sinking behind the current one.", "Pins sinking back 0.001 keeps a long ghost of the past minute; 0.03 keeps the time clean.", "Type pressure 0.3 lets the music's hills rise above the type; 1 keeps the type on top."],
      spec: [["Push", "Height = max(itself, hills, type pressure × type mask); otherwise sinks by the slider each step"], ["Type", "Title (1 dot = 1 pin) and elapsed time (1 dot = 2 × 2 pins) on the pin grid"], ["Light", "Raking from the left: level 0.1 + 0.9 × height, dark when the pin to the left is taller; the tallest pins amber"], ["Change", "The hills alone → the track pressed in, with memory"]] },
    { cell: "pitch", sim: `uniform float fall, press;
      void main() { vec4 c = old(ivec2(0)); if (init > 0.5) { o = vec4(0.0); return; } vec2 uv = (vec2(G) + 0.5) / sres; float a = sres.x / sres.y, h = 0.0;
        for (int i = 0; i < 8; i++) { float fi = float(i); vec2 cc = vec2((fi + 0.5) / 8.0 + 0.06 * sin(time * 0.07 + fi * 2.1), 0.5 + 0.3 * sin(time * 0.05 + fi * 1.3)), dd = (uv - cc) * vec2(a, 1.0); h += band((fi + 0.5) / 8.0) * exp(-dot(dd, dd) * 18.0); }
        h = max(clamp(h, 0.0, 1.0) * 0.7, mk(ivec2(G.x, int(sres.y) - 1 - G.y)) > 0.6 ? press : 0.0); o = vec4(h > c.r ? h : max(0.0, c.r - fall), 0.0, 0.0, 1.0); }`,
      show: LIGHT("float HGT(ivec2 c) { return texelFetch(prev, c, 0).r; }") },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), cols = Math.ceil(self.c.width / P), rows = Math.ceil(self.c.height / P), I = trackInfo(s, self, dt);
      return { pitch: P, mrows: upMask(self, cols, rows, I, G => layout(G, I, [[{ k: "title", m: 1, al: "c" }], [{ k: "time", m: 2, al: "c" }]], { x: 4, y: Math.floor(rows * 0.25), w: cols - 8, h: Math.floor(rows * 0.5) }, 4)) }; }, stepper(60)),
    TS({ name: "Stereo hand", rule: "any level, never blended",
      opts: [["pitch", "Pin pitch (px at 1080)", 3, 12, 1, 5], ["fall", "Pins sinking back (per s)", 0.05, 2, 0.05, 0.4], ["gain", "Gain", 0.5, 4, 0.1, 2.4]],
      what: "One pixel is the head of a pin, and the hand pressing from behind is the stereo image. Every sample of the music lands on a pin, exactly as a grain is struck on the Phosphor scope: mid up, side across. The pins it lands on are pushed fully forward and then sink back over a second or so, so the pinscreen shows the goniometer's figure as a relief that builds where the sound dwells and relaxes where it has moved on. A mono voice presses a narrow vertical ridge; wide reverb presses a broad, soft dome.",
      try: ["Compare a mono recording (one ridge) with a wide mix (a broad shape).", "Pins sinking back 2 per second follows the sound tightly; 0.1 keeps a long-exposure relief.", "Gain 4 spreads the figure across the screen."],
      spec: [["Press", "Every one of the newest 1,024 samples sets its pin to full height"], ["Sink", "Each pin loses the slider's amount per second"], ["Heights", "Kept on the page and uploaded each frame as a picture, one texel per pin"], ["From", "Pinscreen + Phosphor scope"]] },
    { show: LIGHT("float HGT(ivec2 c) { return texelFetch(img, ivec2(c.x, int(imgres.y) - 1 - c.y), 0).r; }") },
    (s, o, self, dt) => { const P = px1080(self.c, o.pitch), cols = Math.ceil(self.c.width / P), rows = Math.ceil(self.c.height / P);
      if (!self.hc || self.hc.width !== cols || self.hc.height !== rows || self.gh !== self.g) { self.gh = self.g; self.hc = Object.assign(document.createElement("canvas"), { width: cols, height: rows }); self.hv = new Float32Array(cols * rows); self.id = self.hc.getContext("2d").createImageData(cols, rows); }
      const hv = self.hv, k = Math.exp(-dt * o.fall * 3); for (let i = 0; i < hv.length; i++) hv[i] *= k;
      const cx = cols / 2, cy = rows / 2, R = rows * 0.42; for (let i = 0; i < 1024; i++) { const m = (s.L[i] + s.R[i]) * 0.7071, d = (s.L[i] - s.R[i]) * 0.7071, x = Math.round(cx + d * R * o.gain), y = Math.round(cy - m * R * o.gain); if (x >= 0 && y >= 0 && x < cols && y < rows) hv[y * cols + x] = 1; }
      const D = self.id.data; for (let i = 0; i < hv.length; i++) { D[i * 4] = hv[i] * 255; D[i * 4 + 3] = 255; } self.hc.getContext("2d").putImageData(self.id, 0, 0); self.g.setImg(self.hc);
      return { pitch: P, mrows: rows }; }));
}
