// The instrument's colourway (PLAN.md §3c): one low-chroma tint taken from
// the album artwork, applied to the whole object, crossfaded in OKLab.
// Palette clustering for Pressings (Phase 2b) will replace artworkHue.

export type Rgb = [number, number, number];

/// Linear sRGB to OKLab (Björn Ottosson, 2020).
export function toOklab([r, g, b]: Rgb): Rgb {
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}

/// OKLab to linear sRGB.
export function fromOklab([L, a, b]: Rgb): Rgb {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
}

const luminance = ([r, g, b]: Rgb) => 0.2126 * r + 0.7152 * g + 0.0722 * b;
const srgbToLinear = (c: number) => {
  const x = c / 255;
  return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
};

/// Sample size for the artwork's hue: plenty for one mean.
const HUE_SAMPLES = 32;

/// The artwork's dominant hue as an OKLab (a, b) direction, and its mean
/// chroma. Summing (a, b) weights each pixel by its chroma, so grey areas do
/// not dilute the hue.
export function artworkHue(img: ImageBitmap): { a: number; b: number; chroma: number } {
  const cv = new OffscreenCanvas(HUE_SAMPLES, HUE_SAMPLES);
  const ctx = cv.getContext("2d")!;
  ctx.drawImage(img, 0, 0, HUE_SAMPLES, HUE_SAMPLES);
  const px = ctx.getImageData(0, 0, HUE_SAMPLES, HUE_SAMPLES).data;
  let sa = 0;
  let sb = 0;
  let sc = 0;
  const n = HUE_SAMPLES * HUE_SAMPLES;
  for (let i = 0; i < n; i++) {
    const [, a, b] = toOklab([srgbToLinear(px[i * 4]), srgbToLinear(px[i * 4 + 1]), srgbToLinear(px[i * 4 + 2])]);
    sa += a;
    sb += b;
    sc += Math.hypot(a, b);
  }
  const len = Math.hypot(sa, sb);
  return len > 0 ? { a: sa / len, b: sb / len, chroma: sc / n } : { a: 0, b: 0, chroma: 0 };
}

/// Current tint, eased toward its target in OKLab (a, b) at fixed lightness.
export class Colourway {
  private a = 0;
  private b = 0;
  private ta = 0;
  private tb = 0;
  private hue = { a: 0, b: 0, chroma: 0 };

  setArtwork(img: ImageBitmap | null) {
    this.hue = img ? artworkHue(img) : { a: 0, b: 0, chroma: 0 };
  }

  /// Advance the crossfade; returns the tint as linear RGB at unit luminance.
  step(dt: number, tintChroma: number, chromaRef: number, lightness: number, crossfadeS: number): Rgb {
    const c = tintChroma * Math.min(1, this.hue.chroma / chromaRef);
    this.ta = this.hue.a * c;
    this.tb = this.hue.b * c;
    const k = 1 - Math.exp(-dt / crossfadeS);
    this.a += (this.ta - this.a) * k;
    this.b += (this.tb - this.b) * k;
    const rgb = fromOklab([lightness, this.a, this.b]).map((v) => Math.max(0, v)) as Rgb;
    const y = luminance(rgb);
    return y > 0 ? (rgb.map((v) => v / y) as Rgb) : [1, 1, 1];
  }
}
