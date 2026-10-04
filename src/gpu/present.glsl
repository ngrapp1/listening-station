// Final pass (WebGL2 fallback). Mirrors present.wgsl.

uniform sampler2D u_scene;
uniform sampler2D u_noise;
out vec4 outColor;

void main() {
  ivec2 px = ivec2(gl_FragCoord.xy);
  vec3 c = max(texelFetch(u_scene, px, 0).rgb, vec3(0.0));
  vec3 e = srgb_encode(c);
  ivec2 size = textureSize(u_noise, 0);
  ivec2 off = ivec2(fract(vec2(u_frame / PHI, u_frame / (PHI * PHI))) * vec2(size));
  float n = texelFetch(u_noise, (px + off) % size, 0).r - 0.5;
  float levels = exp2(p_light_output_bits) - 1.0;
  outColor = vec4(e + vec3(n * p_light_dither_lsb / levels), 1.0);
}
