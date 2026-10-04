// Frame delivery statistics (PLAN.md §3d "Frame delivery"): percentiles of
// the display-frame interval and a dropped-frame count, reported to the engine.

const WINDOW = 6000;
/// An interval this many times the median counts as a dropped frame.
export const DROP_FACTOR = 1.5;

export class FrameStats {
  private iv = new Float64Array(WINDOW);
  private n = 0;
  private last = 0;
  private med = 0;
  frames = 0;
  dropped = 0;

  tick(now: number) {
    if (this.last) {
      const d = now - this.last;
      this.iv[this.n % WINDOW] = d;
      this.n++;
      // The median is refreshed periodically; sorting every frame is wasteful.
      if (this.n % 120 === 60) this.med = this.percentile(50);
      if (this.med && d > DROP_FACTOR * this.med) this.dropped++;
    }
    this.last = now;
    this.frames++;
  }

  percentile(p: number): number {
    const k = Math.min(this.n, WINDOW);
    if (!k) return 0;
    const s = Array.from(this.iv.subarray(0, k)).sort((a, b) => a - b);
    return s[Math.min(k - 1, Math.floor((p / 100) * k))];
  }
}
