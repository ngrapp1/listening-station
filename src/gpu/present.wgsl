// Final pass: linear 16-bit float scene → display encoding, with blue-noise
// dither applied before the display chain quantises (PLAN.md §3a).

@group(0) @binding(2) var scene: texture_2d<f32>;
@group(0) @binding(3) var noise: texture_2d<f32>;

@fragment
fn fs(@builtin(position) fc: vec4f) -> @location(0) vec4f {
  let px = vec2i(fc.xy);
  let c = max(textureLoad(scene, px, 0).rgb, vec3f(0.0));
  let e = srgb_encode(c);
  // New noise offset every frame along the golden-ratio sequence.
  let size = vec2i(textureDimensions(noise));
  let off = vec2i(fract(vec2f(F.frame / PHI, F.frame / (PHI * PHI))) * vec2f(size));
  let n = textureLoad(noise, (px + off) % size, 0).r - 0.5;
  let levels = exp2(P.light_output_bits) - 1.0;
  return vec4f(e + vec3f(n * P.light_dither_lsb / levels), 1.0);
}
