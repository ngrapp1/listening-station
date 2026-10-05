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

/// The face's view of the audio clock (PLAN.md §3d: rotation follows the
/// audio clock, not frame count). Engine frames carry the clock at ~120 Hz
/// with delivery jitter; this local clock runs at display rate and is steered
/// toward the extrapolated engine clock by a rate correction, so it is smooth
/// frame to frame and never drifts from the audio.
export class AudioClock {
  private refClock = 0;
  private refAt = 0;
  private started = false;
  now = 0;

  onFrame(clockS: number, atMs: number) {
    this.refClock = clockS;
    this.refAt = atMs;
    if (!this.started) {
      this.now = clockS;
      this.started = true;
    }
  }

  /// The engine's clock extrapolated to `atMs` (what the local clock tracks).
  engine(atMs: number): number {
    return this.refClock + (atMs - this.refAt) / 1000;
  }

  /// `jumpS`: beyond this error the clock jumps (source switch, stall).
  tick(dt: number, atMs: number, lockS: number, maxSlew: number, jumpS: number): number {
    if (!this.started) return this.now;
    const engine = this.engine(atMs);
    const err = engine - this.now;
    if (Math.abs(err) > jumpS) this.now = engine;
    else this.now += dt * (1 + Math.max(-maxSlew, Math.min(maxSlew, err / lockS)));
    return this.now;
  }
}

/// Platter rotation as exact piecewise motion in clock time: constant
/// acceleration from (t0, a0, w0) until t1, constant speed after. Spin-up is
/// torque limited (constant acceleration to speed); a stop is a friction coast
/// (constant deceleration) whose rate is solved so the total angle ends on a
/// whole turn: the label lands upright with no correction at the end.
/// Angles in radians, unwrapped; 0 is label upright, positive clockwise.
export class Platter {
  private t0 = 0;
  private a0 = 0;
  private w0 = 0;
  private acc = 0;
  private t1 = 0;
  /// Speed after t1, held exactly (no rounding residue from the ramp).
  private w1 = 0;
  playing = false;

  angle(t: number): number {
    const s = Math.min(t, this.t1) - this.t0;
    const a1 = this.a0 + this.w0 * s + 0.5 * this.acc * s * s;
    return a1 + this.w1 * Math.max(0, t - this.t1);
  }

  omega(t: number): number {
    return t >= this.t1 ? this.w1 : this.w0 + this.acc * (t - this.t0);
  }

  /// `rate`: target speed in rad/s; `spinupS`: time from rest to speed;
  /// `coastS`: nominal time to coast from speed to rest.
  set(play: boolean, t: number, rate: number, spinupS: number, coastS: number) {
    const a = this.angle(t);
    const w = this.omega(t);
    this.playing = play;
    this.t0 = t;
    this.a0 = a;
    this.w0 = w;
    if (play) {
      const acc = rate / spinupS;
      this.acc = w <= rate ? acc : -acc;
      this.t1 = t + Math.abs(rate - w) / acc;
      this.w1 = rate;
      return;
    }
    this.w1 = 0;
    if (w <= 0) {
      this.acc = 0;
      this.t1 = t;
      return;
    }
    // Nominal coast distance, then the nearest whole turn ahead of it.
    const turn = 2 * Math.PI;
    const nominal = (w * w) / (2 * (rate / coastS));
    let end = turn * Math.round((a + nominal) / turn);
    if (end <= a) end += turn;
    const dist = end - a;
    this.acc = -(w * w) / (2 * dist);
    this.t1 = t + (2 * dist) / w;
  }
}
