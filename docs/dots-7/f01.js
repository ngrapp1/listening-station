// Board: Marbled pressing (round 3, Colour board)
{ const LABEL = (s, o, self, dt) => { const P = px1080(self.c, o.pitch), W = self.c.width, H = self.c.height, I = trackInfo(s, self, dt), RL = Math.floor(H * 0.47) * 0.38;
    return { ang: spin(o, self, dt), P, mrows: upMask(self, Math.floor(W / P), Math.floor(H / P), I, G => labelText(G, I, W / 2 / P, H / 2 / P, RL / P)) }; };
  const BODY = `uniform float ang, width, marble, P;
    void main() { vec2 d = vec2(PX) + 0.5 - res * 0.5; float R = floor(res.y * 0.47), r = length(d); vec3 col = gnd;
      if (r < R && r > R * 0.4) { float ca = cos(ang), sa = sin(ang); vec2 rd = vec2(ca * d.x + sa * d.y, -sa * d.x + ca * d.y); float h = hash(ivec2(floor(rd))), phi = atan(d.y, d.x), f = (R - r) / (R * 0.6);
        bool land = int(r) % 3 == 0; float mb = fbm(rd / R * marble + 11.0); int z = mb < 0.44 ? 0 : mb < 0.56 ? 1 : 2; vec3 wax = z == 0 ? k1 : z == 1 ? k2 : k3;
        COLOUR }
      else if (r <= R * 0.38 && r > R * 0.035) col = mk(PX / int(P)) > 0.6 ? gnd : kl * 0.42;
      o = vec4(col, 1.0); }`;
  const OPTS = [["spin", "Spin (1 = 33⅓ rpm)", 0, 1, 0.01, 0.06], ["width", "Highlight width", 0.05, 0.6, 0.01, 0.22], ["marble", "Marbling scale", 1, 12, 0.5, 4], ["pitch", "Label print pitch (px at 1080)", 1, 4, 1, 2]];
  swap(DEMOS[0],
    TS({ name: "Frequency rings", rule: "on or off, the cover's colours", opts: OPTS,
      what: "One pixel is a facet of the coloured wax, and its ring is a frequency. A real record's grooves run from the start at the rim to the end at the label; here the rings are the spectrum instead, bass at the rim and treble at the label, so a facet catches the lamp as often as its ring's frequency is loud right now. A kick drum lights the outer band of the bowtie, cymbals the inner band, and the marbling of the wax colours them. The label is printed like a real one: the title round the top, the artist round the bottom, the running time large above the spindle, time left, tempo, key and chord below.",
      try: ["Watch the bowtie break into bands: each band of the highlight is a register of the music.", "Print pitch 1 is the finest label print; 3 to 4 reads from the far side of the room.", "Press C: the same record pressed in another cover's colours."],
      spec: [["Ring", "Radius → band, 40 Hz at the rim to 16 kHz at the label edge"], ["Facet lit", "Fixed sensitivity below highlight² × (0.6 × band now + 0.6 × band over 0.6 s)"], ["Label", "Doto letters and Rewind figures, curved on the arcs; paper = lightest cover colour at 42 %, print = off"], ["Change", "Glints follow the spectrum, not the song's loudness map"]] },
    { show: REC + BODY.replace("COLOUR", `float e = band(f) * 0.6 + sband(f) * 0.6, w = width * (0.5 + 0.8 * e), g1 = bow(phi, 0.9, w), g2 = bow(phi, -0.7, w * 0.6);
        if (!land && h < g1 * g1 * e) col = wax; else if (!land && h < g2 * g2 * e * 0.8) col = kl;`) }, LABEL),
    TS({ name: "Colour by register", rule: "on or off, the cover's colours", opts: OPTS,
      what: "One pixel is a facet of the coloured wax, and each of the wax's three colours answers to its own register. Facets in the cover's first colour flare with the bass, the second with the middle, the third with the treble, wherever they lie in the marbling. So the record's highlight changes colour with the music: a bass line warms the bowtie toward one colour, a vocal toward another, cymbals toward the third. The marbling turns with the vinyl, the lamps stay put, and the label carries the track in print as on Frequency rings.",
      try: ["Solo bass, then drums with cymbals: the highlight changes colour.", "Marbling 1 gives big pools of a single colour that flare in turn; 12 a fine speckle that shimmers between colours.", "Spin 0: the colours still change, only the light moves."],
      spec: [["Wax", "Fixed marbling chooses colour 1, 2 or 3 per facet"], ["Register", "Colour 1 ← 40 to 250 Hz, 2 ← 250 Hz to 2 kHz, 3 ← 2 to 16 kHz; each facet's glint chance × (0.2 + 1.3 × its register)"], ["Second lamp", "Lightest cover colour, follows the overall level"], ["Label", "As on Frequency rings"]] },
    { show: REC + BODY.replace("COLOUR", `float e = z == 0 ? sband(0.1) + band(0.08) * 0.4 : z == 1 ? sband(0.45) + band(0.45) * 0.4 : sband(0.85) + band(0.85) * 0.4, w = width * (0.4 + 0.9 * slow), g1 = bow(phi, 0.9, w), g2 = bow(phi, -0.7, w * 0.6), m = 0.35 + 0.65 * loud((R - r) / (R * 0.6));
        if (!land && h < g1 * g1 * m * (0.2 + 1.3 * e)) col = wax; else if (!land && h < g2 * g2 * m * 0.8 * slow * 1.4) col = kl;`) }, LABEL));
}
