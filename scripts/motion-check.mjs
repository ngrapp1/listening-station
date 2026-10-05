#!/usr/bin/env node
// Self-check for the platter model (src/motion.ts): spin-up reaches speed,
// rotation holds the target rate, and every coast lands the label upright.
//   node scripts/motion-check.mjs
import assert from "node:assert/strict";
import { Platter } from "../src/motion.ts";

const rate = (33.333 * 2 * Math.PI) / 60;
const p = new Platter();
p.set(true, 0, rate, 0.8, 3);
assert(Math.abs(p.omega(0.8) - rate) < 1e-12, "at speed after spin-up");
const revPerMin = ((p.angle(70) - p.angle(10)) / (2 * Math.PI)) * (60 / 60);
assert(Math.abs(revPerMin - 33.333) < 1e-9, `rpm ${revPerMin}`);

let worst = 0;
for (let i = 0; i < 1000; i++) {
  const t = 5 + i * 0.0137;
  const q = new Platter();
  q.set(true, 0, rate, 0.8, 3);
  q.set(false, t, rate, 0.8, 3);
  const rest = q.angle(t + 60);
  const off = Math.abs(rest / (2 * Math.PI) - Math.round(rest / (2 * Math.PI))) * 360;
  worst = Math.max(worst, off);
  assert.equal(q.omega(t + 60), 0, "stopped exactly");
  // Coasting never runs backwards.
  for (let s = 0; s < 20; s += 0.05) assert(q.angle(t + s + 0.05) >= q.angle(t + s) - 1e-12);
}
assert(worst < 1e-6, `worst rest angle ${worst}°`);
console.log(`motion-check: rpm ${revPerMin.toFixed(6)}, worst rest angle off upright ${worst.toExponential(2)}° over 1000 stops`);
