// Shared helpers (WebGL2 fallback). Mirrors common.wgsl.

const float TAU = 6.283185307179586; // lint-allow: math constant
const float PHI = 1.618033988749895; // lint-allow: math constant

float cover(float d) {
  return clamp(0.5 - d / p_scale_aa_width_px, 0.0, 1.0);
}

float sd_round_box(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + vec2(r);
  return length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - r;
}

float sd_pill(vec2 p, vec2 b) {
  return sd_round_box(p, b, min(b.x, b.y));
}

float hash12(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031); // lint-allow: hash constant
  p3 += dot(p3, p3.yzx + 33.33); // lint-allow: hash constant
  return fract((p3.x + p3.y) * p3.z);
}

vec3 srgb_encode(vec3 c) {
  vec3 lo = c * 12.92; // lint-allow: sRGB transfer function
  vec3 hi = 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055; // lint-allow: sRGB transfer function
  return mix(hi, lo, vec3(lessThanEqual(c, vec3(0.0031308)))); // lint-allow: sRGB transfer function
}

// Fragment coordinates with a top-left origin, matching WebGPU.
vec2 frag_px() {
  return vec2(gl_FragCoord.x, u_res.y - gl_FragCoord.y);
}
