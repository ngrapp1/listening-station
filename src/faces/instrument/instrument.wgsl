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

// ------------------------------------------------------------- the label
// F.dyn0 = (label angle, blur arc, groove pitch, 0): the label angle in
// radians (0 upright, clockwise), the arc it turns during this frame's
// exposure, and the groove pitch in plinth units (0: track length unknown).

// Prefix sum at continuous column x of one polar row (cells held constant).
fn polar_prefix(row: i32, x: f32) -> vec3f {
  let last = i32(textureDimensions(polar).x) - 1;
  let k = floor(x);
  let a = textureLoad(polar, vec2i(i32(k), row), 0).rgb;
  let b = textureLoad(polar, vec2i(min(i32(k) + 1, last), row), 0).rgb;
  return mix(a, b, x - k);
}

// Prefix sum at an unwrapped column: whole turns add the row total.
fn polar_sum(row: i32, x: f32, n: f32) -> vec3f {
  let turns = floor(x / n);
  let total = textureLoad(polar, vec2i(i32(n), row), 0).rgb;
  return polar_prefix(row, x - turns * n) + turns * total;
}

// Exact mean of the label colour on the circle at `rho` (fraction of the
// label radius) over label angles [a, a + span]: the analytic box integral of
// the frame's exposure (PLAN.md §3d). span must be positive.
fn label_arc_mean(rho: f32, a: f32, span: f32) -> vec3f {
  let dims = vec2f(textureDimensions(polar));
  let n = dims.x - 1.0;
  let fr = clamp(rho * dims.y - 0.5, 0.0, dims.y - 1.0);
  let r0 = i32(floor(fr));
  let r1 = min(r0 + 1, i32(dims.y) - 1);
  let x1 = a / TAU * n;
  let x2 = (a + span) / TAU * n;
  let m0 = (polar_sum(r0, x2, n) - polar_sum(r0, x1, n)) / (x2 - x1);
  let m1 = (polar_sum(r1, x2, n) - polar_sum(r1, x1, n)) / (x2 - x1);
  return mix(m0, m1, fr - floor(fr));
}

// Label colour at offset p from the spindle (plinth units).
fn label_colour(p: vec2f, r_label: f32) -> vec3f {
  let th = F.dyn0.x;
  let span = F.dyn0.y;
  // At rest or nearly so: the artwork itself, rotated (sharpest).
  let c = cos(th);
  let s = sin(th);
  let q = vec2f(c * p.x + s * p.y, c * p.y - s * p.x);
  let still = textureSampleLevel(art, art_smp, q / (2.0 * r_label) + vec2f(0.5), 0.0).rgb;
  // Moving: the exact mean over the exposure arc, once it spans a polar cell.
  let n = f32(textureDimensions(polar).x) - 1.0;
  let cells = span / TAU * n;
  if (n < 2.0 || cells < 0.5) {
    return still;
  }
  let a = atan2(p.x, -p.y) - th;
  let moving = label_arc_mean(length(p) / r_label, a, span);
  return mix(still, moving, clamp(cells - 0.5, 0.0, 1.0));
}

// -------------------------------------------------------------- the groove

// Record surface between the label and the rim: concentric ridges at the
// groove pitch, box-filtered to the pixel, and the fixed reflection wedge.
fn groove(p: vec2f, r_disc: f32) -> vec3f {
  let r = length(p);
  let px = plinth_px();
  var pitch = F.dyn0.z;
  if (pitch <= 0.0) {
    pitch = P.groove_default_pitch_px * F.unit / px;
  }
  // A cosine box-filtered over one pixel keeps sinc(width) of its amplitude.
  let fw = 1.0 / (px * pitch);
  let half_turn = TAU * 0.5;
  let att = select(sin(half_turn * fw) / (half_turn * fw), 0.0, fw >= 1.0);
  let ridge = 1.0 + P.groove_ridge_contrast * att * cos(TAU * r / pitch);
  // Anisotropic reflection: a bright pair of wedges facing the light.
  let az = atan2(p.x, -p.y);
  let off = radians(P.groove_wedge_azimuth_deg);
  let d = abs(fract((az - off) / half_turn + 0.5) - 0.5) * half_turn;
  let x = d / radians(P.groove_wedge_width_deg);
  let wedge = P.groove_wedge_luma * exp(-x * x);
  let band = max(r - P.groove_outer_r * r_disc, P.groove_inner_r * r_disc - r);
  return vec3f(P.instrument_disc_luma + wedge * cover_u(band)) * mix(1.0, ridge, cover_u(band));
}

// --------------------------------------------------------------- per frame

@fragment
fn fs(@builtin(position) fc: vec4f) -> @location(0) vec4f {
  let px = fc.xy;
  let u = to_plinth(px);
  let st = textureLoad(static_layer, vec2i(px), 0);
  var col = mix(ground(px), st.rgb, st.a);

  // Platter, record, label, spindle.
  let p = u - vec2f(P.instrument_platter_x, P.instrument_platter_y);
  let r_disc = P.instrument_disc_r * P.instrument_platter_r;
  let r_label = P.instrument_label_size * r_disc;
  col = mix(col, vec3f(P.instrument_platter_luma), cover_u(sd_circle(p, P.instrument_platter_r)));
  col = mix(col, groove(p, r_disc), cover_u(sd_circle(p, r_disc)));
  col = mix(col, label_colour(p, r_label) * P.instrument_label_luma, cover_u(sd_circle(p, r_label)));
  col = mix(col, vec3f(P.instrument_spindle_luma), cover_u(sd_circle(p, P.instrument_spindle_r)));

  return vec4f(col, 1.0);
}
