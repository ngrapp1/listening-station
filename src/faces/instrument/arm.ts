// Tonearm geometry and motion (PLAN.md §3c, §3d). Plinth units, screen
// angles in radians (0 = +x, positive clockwise because screen y points down).

import { Spring } from "../../motion.ts";

export interface Pt {
  x: number;
  y: number;
}

/// Stylus position of a pivoted arm of effective length `len` (pivot `p`)
/// on the groove of radius `r` around the spindle `s`: the intersection of the
/// two circles on the far side of the pivot-to-spindle line (the arm hangs
/// toward the front of the plinth). Null when the radius is out of reach.
export function stylusAt(p: Pt, s: Pt, len: number, r: number): Pt | null {
  const dx = s.x - p.x;
  const dy = s.y - p.y;
  const d = Math.hypot(dx, dy);
  const a = (len * len - r * r + d * d) / (2 * d);
  const h2 = len * len - a * a;
  if (h2 < 0 || d === 0) return null;
  const h = Math.sqrt(h2);
  // base − h·perp, where perp is (−dy, dx)/d: the solution with
  // cross(s − p, t − p) < 0.
  return { x: p.x + (a * dx + h * dy) / d, y: p.y + (a * dy - h * dx) / d };
}

/// Arm angle (pivot to stylus) for a groove radius, or null if unreachable.
export function armAngle(p: Pt, s: Pt, len: number, r: number): number | null {
  const t = stylusAt(p, s, len, r);
  return t && Math.atan2(t.y - p.y, t.x - p.x);
}

/// Headshell offset angle: the fixed rotation from the arm line to the
/// cartridge axis that makes the cartridge tangent to the groove at the null
/// radius (zero tracking error there, small elsewhere, as on a real arm).
export function offsetAngle(p: Pt, s: Pt, len: number, rNull: number): number {
  const t = stylusAt(p, s, len, rNull);
  if (!t) return 0;
  const ux = (t.x - p.x) / len;
  const uy = (t.y - p.y) / len;
  // Groove tangent at t, oriented along the arm.
  let tx = -(s.y - t.y);
  let ty = s.x - t.x;
  if (tx * ux + ty * uy < 0) {
    tx = -tx;
    ty = -ty;
  }
  return Math.atan2(ux * ty - uy * tx, ux * tx + uy * ty);
}

export interface ArmMotion {
  freqHz: number;
  damping: number;
  raiseS: number;
  lowerS: number;
  /// Stylus travel (plinth units) beyond which the arm lifts before moving.
  seek: number;
  /// Lift reached before a far move may start swinging.
  swingLift: number;
}

/// Arm position (an angle or a radius, depending on the arm type) on a
/// spring, and cue lift on a first-order damper: quick up, slow hydraulic
/// down. A far move lifts first, swings, then lowers; it never teleports.
export class Tonearm {
  readonly pos: Spring;
  lift = 0;
  private prevLift = 0;

  constructor(pos0: number) {
    this.pos = new Spring(pos0);
  }

  /// `travel`: plinth units of stylus movement per unit of position.
  step(dt: number, target: number, travel: number, wantLift: boolean, m: ArmMotion) {
    const far = Math.abs(target - this.pos.x) * travel > m.seek;
    const goal = wantLift || far ? 1 : 0;
    const tau = goal > this.lift ? m.raiseS : m.lowerS;
    this.prevLift = this.lift;
    this.lift += (goal - this.lift) * (1 - Math.exp(-dt / tau));
    if (!far || this.lift >= m.swingLift) {
      this.pos.step(target, dt, m.freqHz, m.damping);
    } else {
      // Held on the cue until lifted.
      this.pos.prev = this.pos.x;
      this.pos.v = 0;
    }
  }

  liftAt(alpha: number) {
    return this.prevLift + (this.lift - this.prevLift) * alpha;
  }
}
