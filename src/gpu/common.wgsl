// Shared helpers for every face. Prepended after the generated `Params`
// struct and the `Frame` struct. Distances are in device pixels.

const TAU: f32 = 6.283185307179586; // lint-allow: math constant
const PHI: f32 = 1.618033988749895; // lint-allow: math constant

struct VsOut {
  @builtin(position) pos: vec4f,
};

// One triangle covering the viewport.
@vertex
fn vs(@builtin(vertex_index) i: u32) -> VsOut {
  let x = f32((i << 1u) & 2u) * 2.0 - 1.0;
  let y = f32(i & 2u) * 2.0 - 1.0;
  var o: VsOut;
  o.pos = vec4f(x, y, 0.0, 1.0);
  return o;
}

// Coverage of a shape from its signed distance, analytically anti-aliased.
fn cover(d: f32) -> f32 {
  return clamp(0.5 - d / P.scale_aa_width_px, 0.0, 1.0);
}

// Signed distance to a box centred at the origin with half-size b, corner radius r.
fn sd_round_box(p: vec2f, b: vec2f, r: f32) -> f32 {
  let q = abs(p) - b + vec2f(r);
  return length(max(q, vec2f(0.0))) + min(max(q.x, q.y), 0.0) - r;
}

// Vertical stadium (pill) of half-size b: the radius is half the width.
fn sd_pill(p: vec2f, b: vec2f) -> f32 {
  return sd_round_box(p, b, min(b.x, b.y));
}

// Static per-pixel hash in [0, 1) (Dave Hoskins, "hash without sine").
fn hash12(p: vec2f) -> f32 {
  var p3 = fract(vec3f(p.xyx) * 0.1031); // lint-allow: hash constant
  p3 += dot(p3, p3.yzx + 33.33); // lint-allow: hash constant
  return fract((p3.x + p3.y) * p3.z);
}

fn srgb_encode(c: vec3f) -> vec3f {
  let lo = c * 12.92; // lint-allow: sRGB transfer function
  let hi = 1.055 * pow(c, vec3f(1.0 / 2.4)) - 0.055; // lint-allow: sRGB transfer function
  return select(hi, lo, c <= vec3f(0.0031308)); // lint-allow: sRGB transfer function
}

// Ground: very dark, tinted, slow and barely perceptible variation, fine
// static grain. Never pure black (PLAN.md §3 rule 2).
fn ground(px: vec2f) -> vec3f {
  let h = F.res.y;
  let c = (px - 0.5 * F.res) / h;
  var l = P.ground_luma * max(1.0 - P.ground_vignette * dot(c, c), 0.0);
  let t = TAU * F.time / P.ground_variation_period_s;
  let q = TAU * c / P.ground_variation_scale;
  let v = sin(q.x + sin(t)) * cos(q.y / PHI - t);
  l *= 1.0 + P.ground_variation_amp * v;
  l *= 1.0 + P.light_grain * (2.0 * hash12(px) - 1.0);
  return l * vec3f(P.ground_tint_r, P.ground_tint_g, P.ground_tint_b);
}
