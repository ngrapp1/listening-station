// Physical motion (PLAN.md §3d): every moving value is a simulated body
// stepped on a fixed timestep, decoupled from the display rate, and drawn
// interpolated between the last two steps. No tweens, no easing curves.

/// Mass-spring-damper parameterised by natural frequency and damping ratio.
export class Spring {
  x: number;
  v = 0;
  prev: number;
  constructor(x0: number) {
    this.x = x0;
    this.prev = x0;
  }
  step(target: number, dt: number, freqHz: number, zeta: number) {
    const w = 2 * Math.PI * freqHz;
    this.prev = this.x;
    // Semi-implicit Euler: stable for w·dt well below 2.
    const a = w * w * (target - this.x) - 2 * zeta * w * this.v;
    this.v += a * dt;
    this.x += this.v * dt;
  }
  at(alpha: number) {
    return this.prev + (this.x - this.prev) * alpha;
  }
}

/// Accumulates frame time and runs whole simulation steps.
export class FixedStep {
  private acc = 0;
  /// Returns the interpolation factor for rendering.
  run(frameDt: number, rateHz: number, step: (dt: number) => void): number {
    const dt = 1 / rateHz;
    // Never try to catch up more than a quarter second (tab hidden, debugger).
    this.acc = Math.min(this.acc + frameDt, 0.25);
    while (this.acc >= dt) {
      step(dt);
      this.acc -= dt;
    }
    return this.acc / dt;
  }
}
