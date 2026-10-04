// Debug face (Phase 0): ground + a stereo level meter as the object.
// F.dyn0 = (rms L dB, rms R dB, held peak L dB, held peak R dB), already
// smoothed by the face's physical meter model.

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

// Fraction of the meter span for a dB value.
fn meter_frac(db: f32) -> f32 {
  return clamp((db + P.debug_meter_range_db) / P.debug_meter_range_db, 0.0, 1.0);
}

@fragment
fn fs(@builtin(position) fc: vec4f) -> @location(0) vec4f {
  let px = fc.xy;
  let h = F.res.y;
  let stroke = P.scale_stroke_min_px * F.unit;
  var col = ground(px);

  // Meter geometry, all derived from registry values.
  let mh = P.debug_meter_height * h;
  let top = 0.5 * (h - mh);
  let bottom = top + mh;
  let w = P.debug_meter_width * h;
  let gap = P.debug_meter_gap * h;
  let cx = P.debug_meter_x * F.res.x;
  let fill_l = min(P.debug_meter_fill_luma, P.light_emissive_peak);
  let peak_l = min(P.debug_meter_peak_luma, P.light_emissive_peak);

  for (var ch = 0; ch < 2; ch++) {
    let side = f32(ch) * 2.0 - 1.0;
    let bx = cx + side * 0.5 * (gap + w);
    let p = px - vec2f(bx, 0.5 * (top + bottom));
    let track = sd_pill(p, vec2f(0.5 * w, 0.5 * mh));
    col = mix(col, vec3f(P.debug_meter_track_luma), cover(track));

    let lvl = select(F.dyn0.y, F.dyn0.x, ch == 0);
    let pk = select(F.dyn0.w, F.dyn0.z, ch == 0);
    let fill_top = bottom - meter_frac(lvl) * mh;
    let fill = max(track, fill_top - px.y);
    col = mix(col, vec3f(fill_l), cover(fill));

    let py = bottom - meter_frac(pk) * mh;
    let peak = max(sd_pill(px - vec2f(bx, py), vec2f(0.5 * w, 0.5 * stroke)), track);
    col = mix(col, vec3f(peak_l), cover(peak) * step(P.debug_meter_tick_db, pk + P.debug_meter_range_db));
  }

  // Scale ticks to the left of the meter, one per `debug_meter_tick_db`.
  let db_here = (bottom - px.y) / mh * P.debug_meter_range_db - P.debug_meter_range_db;
  let k = clamp(round(db_here / P.debug_meter_tick_db) * P.debug_meter_tick_db, -P.debug_meter_range_db, 0.0);
  let ty = bottom - meter_frac(k) * mh;
  let tx1 = cx - gap - w;
  let tick = sd_round_box(px - vec2f(tx1 - 0.5 * w, ty), vec2f(0.5 * w, 0.5 * stroke), 0.5 * stroke);
  col = mix(col, vec3f(P.debug_meter_tick_luma), cover(tick));

  // Walk-up detail: hairline registration marks in the four corners.
  if (P.walkup_registration_marks_on > 0.5) {
    let m = P.scale_margin * h;
    let len = P.walkup_registration_marks_len_px * F.unit;
    let lp = min(px, F.res - px) - vec2f(m);
    let hseg = sd_round_box(lp - vec2f(0.5 * len, 0.0), vec2f(0.5 * len, 0.5 * stroke), 0.5 * stroke);
    let vseg = sd_round_box(lp - vec2f(0.0, 0.5 * len), vec2f(0.5 * stroke, 0.5 * len), 0.5 * stroke);
    col = mix(col, vec3f(P.walkup_registration_marks_luma), cover(min(hseg, vseg)));
  }

  return vec4f(col, 1.0);
}
