// Blue-noise threshold map by void-and-cluster (Ulichney 1993), generated
// once at start-up from a fixed seed so every run dithers identically.
// Used for the dither before quantising (PLAN.md §3a "Finish quality").

export const BLUE_NOISE_SIZE = 64;
const SIGMA = 1.5;
const INITIAL_FILL = 0.1;

function mulberry32(seed: number) {
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Returns ranks normalised to (rank + 0.5) / N, row-major, size² entries. */
export function blueNoise(size = BLUE_NOISE_SIZE, seed = 0x1157e): Float32Array {
  const n = size * size;
  // Toroidal Gaussian kernel, indexed by wrapped offset.
  const kernel = new Float32Array(n);
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const dx = Math.min(x, size - x);
      const dy = Math.min(y, size - y);
      kernel[y * size + x] = Math.exp(-(dx * dx + dy * dy) / (2 * SIGMA * SIGMA));
    }
  const energy = new Float32Array(n);
  const bits = new Uint8Array(n);
  const splat = (i: number, sign: number) => {
    const ix = i % size;
    const iy = (i / size) | 0;
    for (let y = 0; y < size; y++) {
      const ky = ((y - iy + size) % size) * size;
      const row = y * size;
      for (let x = 0; x < size; x++) energy[row + x] += sign * kernel[ky + ((x - ix + size) % size)];
    }
  };
  const extreme = (want: number, pickMax: boolean) => {
    let best = -1;
    let bv = pickMax ? -Infinity : Infinity;
    for (let i = 0; i < n; i++) {
      if (bits[i] !== want) continue;
      const e = energy[i];
      if (pickMax ? e > bv : e < bv) (bv = e), (best = i);
    }
    return best;
  };

  // Initial pattern, relaxed until the tightest cluster is the largest void.
  const rnd = mulberry32(seed);
  const ones = Math.floor(n * INITIAL_FILL);
  let placed = 0;
  while (placed < ones) {
    const i = Math.floor(rnd() * n);
    if (!bits[i]) (bits[i] = 1), splat(i, 1), placed++;
  }
  for (;;) {
    const cluster = extreme(1, true);
    bits[cluster] = 0;
    splat(cluster, -1);
    const void_ = extreme(0, false);
    bits[void_] = 1;
    splat(void_, 1);
    if (void_ === cluster) break;
  }

  const rank = new Int32Array(n).fill(-1);
  const initial = bits.slice();
  const initialEnergy = energy.slice();
  // Phase 1: remove tightest clusters, ranking down from ones-1.
  for (let r = ones - 1; r >= 0; r--) {
    const i = extreme(1, true);
    bits[i] = 0;
    splat(i, -1);
    rank[i] = r;
  }
  // Phase 2+3: from the initial pattern, fill the largest voids.
  bits.set(initial);
  energy.set(initialEnergy);
  for (let r = ones; r < n; r++) {
    const i = extreme(0, false);
    bits[i] = 1;
    splat(i, 1);
    rank[i] = r;
  }
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = (rank[i] + 0.5) / n;
  return out;
}
