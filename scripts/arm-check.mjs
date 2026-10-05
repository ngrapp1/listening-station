#!/usr/bin/env node
// Self-check for the tonearm geometry (src/faces/instrument/arm.ts) with the
// registry's default layout: the stylus lands on the groove at every radius,
// the arm has its full length, the cartridge is tangent at the null radius,
// and tracking error stays small across the record.
//   node scripts/arm-check.mjs
import assert from "node:assert/strict";
import { armAngle, offsetAngle, stylusAt, Tonearm } from "../src/faces/instrument/arm.ts";

const p = { x: 1.133, y: 0.124 }; // instrument.pivot_x/y
const s = { x: 0.541, y: 0.508 }; // instrument.platter_x/y
const len = 0.75; // instrument.arm_length
const rDisc = 0.97 * 0.392; // disc_r × platter_r
const inner = 0.4 * rDisc, outer = 0.96 * rDisc; // groove.inner_r/outer_r
const beta = offsetAngle(p, s, len, 0.6 * rDisc); // arm_null_r

let worstErr = 0;
for (let i = 0; i <= 100; i++) {
  const r = inner + ((outer - inner) * i) / 100;
  const t = stylusAt(p, s, len, r);
  assert(t, `radius ${r} reachable`);
  assert(Math.abs(Math.hypot(t.x - s.x, t.y - s.y) - r) < 1e-12, "on the groove");
  assert(Math.abs(Math.hypot(t.x - p.x, t.y - p.y) - len) < 1e-12, "full arm length");
  // Tracking error: angle between the cartridge axis and the groove tangent.
  const a = armAngle(p, s, len, r);
  const hx = Math.cos(a + beta), hy = Math.sin(a + beta);
  const tx = -(s.y - t.y) / r, ty = (s.x - t.x) / r;
  const err = (Math.asin(Math.abs(hx * ty - hy * tx)) * 180) / Math.PI;
  worstErr = Math.max(worstErr, err);
}
const tNull = stylusAt(p, s, len, 0.6 * rDisc);
const aNull = armAngle(p, s, len, 0.6 * rDisc);
const nullErr = Math.abs(Math.cos(aNull + beta) * (s.x - tNull.x) + Math.sin(aNull + beta) * (s.y - tNull.y));
assert(nullErr < 1e-9, "tangent at the null radius");
assert(worstErr < 5, `tracking error ${worstErr}°`);

// Motion: a far move lifts before swinging and lowers once there.
const arm = new Tonearm(0);
const m = { freqHz: 0.6, damping: 1, raiseS: 0.35, lowerS: 1.6, seek: 0.012, swingLift: 0.85 };
let swungBeforeLift = false;
for (let i = 0; i < 240 * 8; i++) {
  arm.step(1 / 240, 1, 1, false, m);
  if (arm.lift < m.swingLift && Math.abs(arm.pos.x) > 1e-9 && i < 50) swungBeforeLift = true;
}
assert(!swungBeforeLift, "held on the cue until lifted");
assert(Math.abs(arm.pos.x - 1) < 0.01 && arm.lift < 0.05, `arrived and lowered (pos ${arm.pos.x}, lift ${arm.lift})`);
console.log(`arm-check: offset ${((beta * 180) / Math.PI).toFixed(2)}°, worst tracking error ${worstErr.toFixed(2)}° across the groove band; lift-swing-lower ok`);
