// Colour from the cover, board colour-1 (owner, 28 Nov: "2 or 3 different options for the way the station inherits the
// colour from the album"; a ground "that is a full color, and the station readings become tints and shades of that, and
// one that is a more atmospheric application of the color"). Board parameters for now; Station's settings take over
// what the owner keeps.
//   ?cmode=kept   the cover's three main colours, its lightest, and a dark tint of its average (as built)
//   ?cmode=mono   one hue: every ink a tint or shade of the cover's main colour
//   ?cmode=field  the main colour as the ground, full strength; the inks are its tints and shades
//   ?ground=atmos the dark ground lit from behind the disc by a soft glow of the cover's two main colours
{
  const q = new URLSearchParams(location.search), CMODE = q.get("cmode") || "kept", GMODE = q.get("ground") || "";
  const hsv = c => { const [r, g, b] = c, M = Math.max(r, g, b), m = Math.min(r, g, b), d = M - m;
    let h = 0; if (d > 1e-6) h = M === r ? ((g - b) / d) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return [(h * 60 + 360) % 360, M ? d / M : 0, M]; };
  const rgbOf = (h, s, v) => { const f = n => { const k = (n + h / 60) % 6; return v - v * s * Math.max(0, Math.min(k, 4 - k, 1)); }; return [f(5), f(3), f(1)]; };
  const paletteOf0 = paletteOf;
  paletteOf = function (src) {
    const P = paletteOf0(src); if (CMODE === "kept") return P;
    const [h, s] = hsv(P.k1), S = Math.max(0.35, s);
    let k1, k2, k3, kl, kd;
    if (CMODE === "field") { kd = rgbOf(h, S, 0.42); k1 = rgbOf(h, S * 0.35, 0.96); k2 = rgbOf(h, S * 0.6, 0.78); k3 = rgbOf(h, S, 0.2); kl = rgbOf(h, S * 0.1, 0.98); }
    else { k1 = rgbOf(h, S, 0.9); k2 = rgbOf(h, S * 0.55, 0.96); k3 = rgbOf(h, S, 0.62); kl = rgbOf(h, S * 0.16, 0.96); kd = rgbOf(h, S * 0.6, 0.07); }
    return { k1, k2, k3, kl, kd, q: [k1, k2, k3, kl].sort((a, b) => lumOf(a) - lumOf(b)) };
  };
  if (GMODE === "atmos") {
    // a soft light behind the disc, added to the picture (screen), following the palette as it changes
    const glow = document.createElement("div"); glow.style.cssText = "position:absolute;inset:0;pointer-events:none;mix-blend-mode:screen;z-index:2";
    let last = "";
    const follow = () => { requestAnimationFrame(follow); if (!glow.parentNode && typeof stage !== "undefined") stage.append(glow); if (!PAL) return;
      const c = (k, a) => "rgba(" + k.map(v => Math.round(v * 255)).join(",") + "," + a + ")";
      const bg = "radial-gradient(ellipse 62% 75% at 50% 50%, " + c(PAL.k1, 0.32) + " 0%, " + c(PAL.k2, 0.14) + " 42%, rgba(0,0,0,0) 72%)";
      if (bg !== last) { last = bg; glow.style.background = bg; } };
    requestAnimationFrame(follow);
  }
}
