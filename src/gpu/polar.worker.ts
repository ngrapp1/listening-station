// Polar prefix sums of the artwork's inscribed circle (PLAN.md §3d: rotational
// motion blur integrated analytically). Row r is the circle at radius
// (r + 0.5) / ROWS of the label radius; column k holds the sum of the first k
// angular samples, linear RGB. The mean over any arc is then a difference of
// two interpolated entries, exact for samples held constant across their cell.
// Runs in a worker so a track change never stalls the display loop.

import { POLAR_COLS, POLAR_ROWS } from "./polar";

const toLinear = new Float32Array(256).map((_, i) => {
  const c = i / 255;
  return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
});

function build(img: ImageBitmap): Float32Array {
  const w = img.width;
  const h = img.height;
  const cv = new OffscreenCanvas(w, h);
  const ctx = cv.getContext("2d")!;
  ctx.drawImage(img, 0, 0);
  const px = ctx.getImageData(0, 0, w, h).data;
  const lin = (x: number, y: number, c: number) => toLinear[px[(y * w + x) * 4 + c]];
  const stride = (POLAR_COLS + 1) * 4;
  const out = new Float32Array(POLAR_ROWS * stride);
  for (let r = 0; r < POLAR_ROWS; r++) {
    const rad = (r + 0.5) / POLAR_ROWS;
    const sum = [0, 0, 0];
    for (let k = 0; k <= POLAR_COLS; k++) {
      const o = r * stride + k * 4;
      out[o] = sum[0];
      out[o + 1] = sum[1];
      out[o + 2] = sum[2];
      out[o + 3] = 1;
      if (k === POLAR_COLS) break;
      // Angle 0 points up (label upright), increasing clockwise on screen.
      const a = ((k + 0.5) / POLAR_COLS) * 2 * Math.PI;
      const fx = (0.5 + 0.5 * rad * Math.sin(a)) * w - 0.5;
      const fy = (0.5 - 0.5 * rad * Math.cos(a)) * h - 0.5;
      const x0 = Math.max(0, Math.min(w - 1, Math.floor(fx)));
      const y0 = Math.max(0, Math.min(h - 1, Math.floor(fy)));
      const x1 = Math.min(w - 1, x0 + 1);
      const y1 = Math.min(h - 1, y0 + 1);
      const tx = Math.max(0, Math.min(1, fx - x0));
      const ty = Math.max(0, Math.min(1, fy - y0));
      for (let c = 0; c < 3; c++) {
        const top = lin(x0, y0, c) * (1 - tx) + lin(x1, y0, c) * tx;
        const bot = lin(x0, y1, c) * (1 - tx) + lin(x1, y1, c) * tx;
        sum[c] += top * (1 - ty) + bot * ty;
      }
    }
  }
  return out;
}

self.onmessage = (e: MessageEvent<{ id: number; img: ImageBitmap }>) => {
  const data = build(e.data.img);
  e.data.img.close();
  (self as unknown as Worker).postMessage({ id: e.data.id, data }, [data.buffer]);
};
