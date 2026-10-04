// Debug face (WebGL2 fallback). Mirrors debug.wgsl line for line.

out vec4 outColor;

vec3 ground(vec2 px) {
  float h = u_res.y;
  vec2 c = (px - 0.5 * u_res) / h;
  float l = p_ground_luma * max(1.0 - p_ground_vignette * dot(c, c), 0.0);
  float t = TAU * u_time / p_ground_variation_period_s;
  vec2 q = TAU * c / p_ground_variation_scale;
  float v = sin(q.x + sin(t)) * cos(q.y / PHI - t);
  l *= 1.0 + p_ground_variation_amp * v;
  l *= 1.0 + p_light_grain * (2.0 * hash12(px) - 1.0);
  return l * vec3(p_ground_tint_r, p_ground_tint_g, p_ground_tint_b);
}

float meter_frac(float db) {
  return clamp((db + p_debug_meter_range_db) / p_debug_meter_range_db, 0.0, 1.0);
}

void main() {
  vec2 px = frag_px();
  float h = u_res.y;
  float stroke = p_scale_stroke_min_px * u_unit;
  vec3 col = ground(px);

  float mh = p_debug_meter_height * h;
  float top = 0.5 * (h - mh);
  float bottom = top + mh;
  float w = p_debug_meter_width * h;
  float gap = p_debug_meter_gap * h;
  float cx = p_debug_meter_x * u_res.x;
  float fill_l = min(p_debug_meter_fill_luma, p_light_emissive_peak);
  float peak_l = min(p_debug_meter_peak_luma, p_light_emissive_peak);

  for (int ch = 0; ch < 2; ch++) {
    float side = float(ch) * 2.0 - 1.0;
    float bx = cx + side * 0.5 * (gap + w);
    vec2 p = px - vec2(bx, 0.5 * (top + bottom));
    float track = sd_pill(p, vec2(0.5 * w, 0.5 * mh));
    col = mix(col, vec3(p_debug_meter_track_luma), cover(track));

    float lvl = ch == 0 ? u_dyn[0].x : u_dyn[0].y;
    float pk = ch == 0 ? u_dyn[0].z : u_dyn[0].w;
    float fill_top = bottom - meter_frac(lvl) * mh;
    float fill = max(track, fill_top - px.y);
    col = mix(col, vec3(fill_l), cover(fill));

    float py = bottom - meter_frac(pk) * mh;
    float peak = max(sd_pill(px - vec2(bx, py), vec2(0.5 * w, 0.5 * stroke)), track);
    col = mix(col, vec3(peak_l), cover(peak) * step(p_debug_meter_tick_db, pk + p_debug_meter_range_db));
  }

  float db_here = (bottom - px.y) / mh * p_debug_meter_range_db - p_debug_meter_range_db;
  float k = clamp(round(db_here / p_debug_meter_tick_db) * p_debug_meter_tick_db, -p_debug_meter_range_db, 0.0);
  float ty = bottom - meter_frac(k) * mh;
  float tx1 = cx - gap - w;
  float tick = sd_round_box(px - vec2(tx1 - 0.5 * w, ty), vec2(0.5 * w, 0.5 * stroke), 0.5 * stroke);
  col = mix(col, vec3(p_debug_meter_tick_luma), cover(tick));

  if (p_walkup_registration_marks_on > 0.5) {
    float m = p_scale_margin * h;
    float len = p_walkup_registration_marks_len_px * u_unit;
    vec2 lp = min(px, u_res - px) - vec2(m);
    float hseg = sd_round_box(lp - vec2(0.5 * len, 0.0), vec2(0.5 * len, 0.5 * stroke), 0.5 * stroke);
    float vseg = sd_round_box(lp - vec2(0.0, 0.5 * len), vec2(0.5 * stroke, 0.5 * len), 0.5 * stroke);
    col = mix(col, vec3(p_walkup_registration_marks_luma), cover(min(hseg, vseg)));
  }

  outColor = vec4(col, 1.0);
}
