// Colour from the cover (boards colour-1 and colour-2, owner 28 Nov: all kept). How the station takes its colours from
// the cover, the Lathe's "cmode" option (lathe.colour_mode):
//   0 as the cover: its three main colours, its lightest, and a dark tint of its average as the ground (as built)
//   1 one hue: every ink a tint or shade of the cover's main colour
//   2 colour ground: the main colour fills the ground at full strength; the inks are its tints and shades
//   3 subtle colour ground: the same, quieter (owner: "a more subtle version of the color ground")
// The atmosphere (a linear gradient outside the record) is drawn in the Lathe's shader (s1.js, "atmo").
{
  const hsv = c => { const [r, g, b] = c, M = Math.max(r, g, b), m = Math.min(r, g, b), d = M - m;
    let h = 0; if (d > 1e-6) h = M === r ? ((g - b) / d) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return [(h * 60 + 360) % 360, M ? d / M : 0, M]; };
  const rgbOf = (h, s, v) => { const f = n => { const k = (n + h / 60) % 6; return v - v * s * Math.max(0, Math.min(k, 4 - k, 1)); }; return [f(5), f(3), f(1)]; };
  const mode = () => (typeof opts !== "undefined" && opts[0] && +opts[0].cmode) || 0;
  const paletteOf0 = paletteOf;
  paletteOf = function (src) {
    const P = paletteOf0(src), m = mode(); if (!m) return P;
    const [h, s] = hsv(P.k1), S = Math.max(0.35, s);
    let k1, k2, k3, kl, kd;
    // every ink lighter than the ground (the Field look, focus audit 28 Nov: a dark shade made the groove vanish into the ground)
    if (m === 2) { kd = rgbOf(h, S, 0.42); k1 = rgbOf(h, S * 0.35, 0.96); k2 = rgbOf(h, S * 0.6, 0.82); k3 = rgbOf(h, S * 0.75, 0.68); kl = rgbOf(h, S * 0.1, 0.98); }
    else if (m === 3) { kd = rgbOf(h, S * 0.75, 0.2); k1 = rgbOf(h, S * 0.45, 0.92); k2 = rgbOf(h, S * 0.7, 0.66); k3 = rgbOf(h, S * 0.9, 0.42); kl = rgbOf(h, S * 0.12, 0.96); }
    else { k1 = rgbOf(h, S, 0.9); k2 = rgbOf(h, S * 0.55, 0.96); k3 = rgbOf(h, S, 0.62); kl = rgbOf(h, S * 0.16, 0.96); kd = rgbOf(h, S * 0.6, 0.07); }
    return { k1, k2, k3, kl, kd, q: [k1, k2, k3, kl].sort((a, b) => lumOf(a) - lumOf(b)) };
  };
  // a change of mode rebuilds the palette from the current cover (and crossfades to it, as a new song's colours do)
  let seen = null;
  setInterval(() => { const m = mode(); if (seen === null) { seen = m; return; } if (m !== seen) { seen = m; setCol(colIx); } }, 250);
}
