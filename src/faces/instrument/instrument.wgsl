// The instrument (PLAN.md §3c), seen top down. Milestone 1: flat shapes on
// the plinth grid; light, material and motion come in later milestones.
//
// Geometry is in plinth-height units from the plinth's top-left corner, so
// every position in the registry is independent of screen size.

// Plinth height in device pixels.
fn plinth_px() -> f32 {
  return P.instrument_height * F.res.y;
}

// Pixel position to plinth units.
fn to_plinth(px: vec2f) -> vec2f {
  let h = plinth_px();
  let size = vec2f(P.instrument_aspect, 1.0) * h;
  return (px - 0.5 * (F.res - size)) / h;
}

// Coverage of a shape whose signed distance is in plinth units.
fn cover_u(d: f32) -> f32 {
  return cover(d * plinth_px());
}

fn sd_circle(p: vec2f, r: f32) -> f32 {
  return length(p) - r;
}

// ------------------------------------------------------------ static layer
// Drawn once per change into `static_layer`: rgb is the body, alpha its coverage.

@fragment
fn fs_static(@builtin(position) fc: vec4f) -> @location(0) vec4f {
  let u = to_plinth(fc.xy);
  let half = vec2f(P.instrument_aspect, 1.0) * 0.5;
  let body = sd_round_box(u - half, half, P.instrument_corner_r);

  // Panels: main deck, lower strip, right column.
  var l = P.instrument_body_luma;
  if (u.y > P.instrument_split_y) {
    l = P.instrument_strip_luma;
  }
  if (u.x > P.instrument_split_x) {
    l = P.instrument_column_luma;
  }
  var col = vec3f(l);

  // Hairline part lines between panels.
  let lw = 0.5 * P.instrument_part_line_px * F.unit;
  let h = plinth_px();
  let part_v = abs(u.x - P.instrument_split_x) * h - lw;
  let part_h = abs(u.y - P.instrument_split_y) * h - lw;
  col = mix(col, vec3f(P.instrument_part_line_luma), cover(min(part_v, part_h)));

  // Tonearm pivot plate.
  let pivot = u - vec2f(P.instrument_pivot_x, P.instrument_pivot_y);
  col = mix(col, vec3f(P.instrument_pivot_plate_luma), cover_u(sd_circle(pivot, P.instrument_pivot_plate_r)));

  // Display housing, its black-glass window and the dial.
  let hc = vec2f(P.instrument_housing_x, P.instrument_housing_y);
  col = mix(col, vec3f(P.instrument_housing_luma), cover_u(sd_pill(u - hc, vec2f(P.instrument_housing_w, P.instrument_housing_h))));
  let wc = vec2f(P.instrument_housing_x, P.instrument_window_y);
  col = mix(col, vec3f(P.instrument_window_luma), cover_u(sd_pill(u - wc, vec2f(P.instrument_window_w, P.instrument_window_h))));
  let dc = vec2f(P.instrument_housing_x, P.instrument_dial_y);
  col = mix(col, vec3f(P.instrument_dial_luma), cover_u(sd_circle(u - dc, P.instrument_dial_r)));

  return vec4f(col, cover_u(body));
}

// --------------------------------------------------------------- per frame

@fragment
fn fs(@builtin(position) fc: vec4f) -> @location(0) vec4f {
  let px = fc.xy;
  let u = to_plinth(px);
  let s = textureLoad(static_layer, vec2i(px), 0);
  var col = mix(ground(px), s.rgb, s.a);

  // Platter, record, label, spindle.
  let p = u - vec2f(P.instrument_platter_x, P.instrument_platter_y);
  let r_disc = P.instrument_disc_r * P.instrument_platter_r;
  let r_label = P.instrument_label_size * r_disc;
  col = mix(col, vec3f(P.instrument_platter_luma), cover_u(sd_circle(p, P.instrument_platter_r)));
  col = mix(col, vec3f(P.instrument_disc_luma), cover_u(sd_circle(p, r_disc)));
  // The artwork's inscribed circle is the label.
  let a = textureSampleLevel(art, art_smp, p / (2.0 * r_label) + vec2f(0.5), 0.0).rgb;
  col = mix(col, a * P.instrument_label_luma, cover_u(sd_circle(p, r_label)));
  col = mix(col, vec3f(P.instrument_spindle_luma), cover_u(sd_circle(p, P.instrument_spindle_r)));

  return vec4f(col, 1.0);
}
