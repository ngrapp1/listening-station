// The instrument (PLAN.md §3c), seen top down: every part a 2D signed-distance
// shape with a chamfered edge, lit by one large soft light (Lit) or a faint
// rim light plus emissives (Night).
//
// Geometry is in plinth-height units from the plinth's top-left corner, so
// every position in the registry is independent of screen size.
//
// Dynamic inputs:
//   F.dyn0 = (label angle, blur arc, groove pitch, 0)
//   F.dyn1 = (arm position, cue lift, headshell offset, track progress 0..1)
//   F.dyn2 = (light level 0 Night .. 1 Lit, colourway tint rgb at unit luminance)

const N_UP = vec3f(0.0, 0.0, 1.0);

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

fn dir(a: f32) -> vec2f {
  return vec2f(cos(a), sin(a));
}

// Offset from p to the nearest point of segment ab.
fn seg_offset(p: vec2f, a: vec2f, b: vec2f) -> vec2f {
  let pa = p - a;
  let ba = b - a;
  return pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
}

// Rounded box centred at c, its x half-size along the unit vector `axis`.
fn sd_obox(p: vec2f, c: vec2f, axis: vec2f, half: vec2f, r: f32) -> f32 {
  let q = p - c;
  return sd_round_box(vec2f(dot(q, axis), dot(q, vec2f(-axis.y, axis.x))), half, r);
}

// A box filter over one pixel keeps sinc(width) of a cosine's amplitude.
fn sinc_att(cycles_per_px: f32) -> f32 {
  let x = TAU * 0.5 * cycles_per_px;
  return select(sin(x) / x, 0.0, cycles_per_px >= 1.0);
}

// ------------------------------------------------------------------ light
// Screen axes: x right, y down, z toward the viewer.

fn light_dir() -> vec3f {
  let el = radians(P.light_elevation_deg);
  return vec3f(cos(el) * dir(radians(P.light_azimuth_deg)), sin(el));
}

fn rim_dir() -> vec3f {
  let el = radians(P.light_night_rim_elevation_deg);
  return vec3f(cos(el) * dir(radians(P.light_night_rim_azimuth_deg)), sin(el));
}

fn albedo() -> f32 {
  return select(P.light_graphite_albedo, P.light_white_albedo, round(P.light_variant) == 1.0);
}

// Broad, slow gradient across the object from one very large light.
fn gradient(u: vec2f) -> f32 {
  let c = u - vec2f(P.instrument_aspect, 1.0) * 0.5;
  return max(1.0 + P.light_gradient * dot(c, dir(radians(P.light_azimuth_deg))), 0.0);
}

// Normal of a chamfer sloping down along the outward unit gradient g.
fn chamfer_n(g: vec2f) -> vec3f {
  let a = radians(P.light_chamfer_angle_deg);
  return vec3f(g * sin(a), cos(a));
}

// Normal of a cylinder (or dome) from the offset q to its axis in radii.
// Clamped to the rim outside the shape, so it stays a unit vector: an
// unbounded normal overflows the highlight, and inf × zero coverage is NaN.
fn round_n(q_in: vec2f) -> vec3f {
  let q = q_in / max(1.0, length(q_in));
  return vec3f(q, sqrt(max(1.0 - dot(q, q), 0.0)));
}

// (Lit, Night) luminance of a surface: albedo a, normal n, finish tone, and
// highlight weight hw (1 on chamfers and polished parts, 0 on bead-blasted
// tops, so sharp highlights live on edges only).
fn shade(n: vec3f, a: f32, tone: f32, u: vec2f, hw: f32) -> vec2f {
  let l = light_dir();
  let h = normalize(l + N_UP);
  let diffuse = a * (P.light_ambient + max(dot(n, l), 0.0)) * gradient(u);
  let spec = P.light_specular * pow(max(dot(n, h), 0.0), P.light_shininess) * hw;
  let night = P.light_night_body * tone + P.light_night_rim * pow(max(dot(n, rim_dir()), 0.0), P.light_night_rim_power) * hw;
  return vec2f(P.light_intensity * (diffuse + spec), night);
}

// Area-weighted composite of a raised part over `below`. Components:
// (Lit, Night, tint weight). d: signed distance in px; the chamfer is the band
// of width light.chamfer_px inside the edge.
fn over_part(below: vec3f, d: f32, top: vec3f, edge: vec3f) -> vec3f {
  let cov = cover(d);
  let inner = cover(d + P.light_chamfer_px * F.unit);
  return below * (1.0 - cov) + top * inner + edge * (cov - inner);
}

// Machined concentric ridges at radius r_px from a part's centre.
fn ridged(tone: f32, r_px: f32) -> f32 {
  let pitch = P.light_ridge_pitch_px * F.unit;
  return tone * (1.0 + P.light_ridge_contrast * sinc_att(1.0 / pitch) * cos(TAU * r_px / pitch));
}

// Final colour of a (Lit, Night) pair at the current light level, with the
// colourway tint applied by weight w.
fn resolve(s: vec2f, w: f32) -> vec3f {
  return mix(s.y, s.x, F.dyn2.x) * mix(vec3f(1.0), F.dyn2.yzw, w);
}

fn emissive_scale() -> f32 {
  return mix(P.light_emissive_night, P.light_emissive_lit, F.dyn2.x);
}

// ----------------------------------------------------------- static layer
// Drawn once per change into `static_layer`: (Lit, Night, tint weight) and
// coverage, premultiplied. The light level and tint are applied per frame.

// Static parts.
const PLINTH = 0i;
const PIVOT_PLATE = 1i;
const HOUSING = 2i;
const WINDOW = 3i;
const DIAL = 4i;

fn sd_static(id: i32, u: vec2f) -> f32 {
  switch id {
    case PLINTH: {
      let half = vec2f(P.instrument_aspect, 1.0) * 0.5;
      return sd_round_box(u - half, half, P.instrument_corner_r);
    }
    case PIVOT_PLATE: {
      return sd_circle(u - vec2f(P.instrument_pivot_x, P.instrument_pivot_y), P.instrument_pivot_plate_r);
    }
    case HOUSING: {
      return sd_pill(u - vec2f(P.instrument_housing_x, P.instrument_housing_y), vec2f(P.instrument_housing_w, P.instrument_housing_h));
    }
    case WINDOW: {
      return sd_pill(u - vec2f(P.instrument_housing_x, P.instrument_window_y), vec2f(P.instrument_window_w, P.instrument_window_h));
    }
    default: {
      return sd_circle(u - vec2f(P.instrument_housing_x, P.instrument_dial_y), P.instrument_dial_r);
    }
  }
}

// Outward unit gradient of a static part's distance, one pixel apart.
fn grad_static(id: i32, u: vec2f) -> vec2f {
  let e = 1.0 / plinth_px();
  let g = vec2f(sd_static(id, u + vec2f(e, 0.0)) - sd_static(id, u - vec2f(e, 0.0)), sd_static(id, u + vec2f(0.0, e)) - sd_static(id, u - vec2f(0.0, e)));
  return g / max(length(g), e);
}

// A raised, chamfered part over `below`.
fn add_part(below: vec3f, id: i32, u: vec2f, top_tone: f32, edge_tone: f32) -> vec3f {
  let d = sd_static(id, u) * plinth_px();
  if (d > P.scale_aa_width_px) {
    return below;
  }
  let top = vec3f(shade(N_UP, albedo() * top_tone, top_tone, u, 0.0), 1.0);
  let edge = vec3f(shade(chamfer_n(grad_static(id, u)), albedo() * edge_tone, edge_tone, u, 1.0), 1.0);
  return over_part(below, d, top, edge);
}

// The black-glass display window, recessed into the housing: untinted glass
// holding one soft reflection of the large light, inside a chamfer that
// slopes down into the recess.
fn add_window(below: vec3f, u: vec2f) -> vec3f {
  let d = sd_static(WINDOW, u) * plinth_px();
  if (d > P.scale_aa_width_px) {
    return below;
  }
  let c = (u - vec2f(P.instrument_housing_x, P.instrument_window_y)) / vec2f(P.instrument_window_w, P.instrument_window_h);
  let refl = P.light_glass_reflect * clamp(0.5 + 0.5 * dot(c, dir(radians(P.light_azimuth_deg))), 0.0, 1.0);
  let glass = vec3f(P.light_intensity * (P.light_glass_albedo * P.light_ambient + refl), 0.0, 0.0);
  let t = P.instrument_tone_housing;
  let edge = vec3f(shade(chamfer_n(-grad_static(WINDOW, u)), albedo() * t, t, u, 1.0), 1.0);
  return over_part(below, d, glass, edge);
}

@fragment
fn fs_static(@builtin(position) fc: vec4f) -> @location(0) vec4f {
  let u = to_plinth(fc.xy);
  let h = plinth_px();

  // Panels: main deck, lower strip, right column; bead-blasted grain.
  var tone = P.instrument_tone_body;
  if (u.y > P.instrument_split_y) {
    tone = P.instrument_tone_strip;
  }
  if (u.x > P.instrument_split_x) {
    tone = P.instrument_tone_column;
  }
  tone *= 1.0 + P.light_grain * (2.0 * hash12(fc.xy) - 1.0);
  var s = add_part(vec3f(0.0), PLINTH, u, tone, tone);
  let coverage = cover(sd_static(PLINTH, u) * h);

  // Hairline part lines between panels.
  let lw = 0.5 * P.instrument_part_line_px * F.unit;
  let part = min(abs(u.x - P.instrument_split_x), abs(u.y - P.instrument_split_y)) * h - lw;
  s = vec3f(s.xy * mix(1.0, P.instrument_part_line_dark, cover(part)), s.z);

  // Tight, shallow contact shadows beside raised parts (the large light).
  let has_pivot = round(P.instrument_arm_type) == 0.0;
  var near = min(sd_static(HOUSING, u), sd_static(DIAL, u));
  if (has_pivot) {
    near = min(near, sd_static(PIVOT_PLATE, u));
  }
  let ao = 1.0 - clamp(near * h / (P.light_ao_px * F.unit), 0.0, 1.0);
  s.x *= 1.0 - P.light_ao_strength * ao * step(0.0, near);

  // Raised parts. The pivot plate exists only under a pivoted arm.
  if (has_pivot) {
    let r = length(u - vec2f(P.instrument_pivot_x, P.instrument_pivot_y)) * h;
    s = add_part(s, PIVOT_PLATE, u, ridged(P.instrument_tone_pivot, r), P.instrument_tone_pivot);
  }
  s = add_part(s, HOUSING, u, P.instrument_tone_housing, P.instrument_tone_housing);
  s = add_window(s, u);
  let rd = length(u - vec2f(P.instrument_housing_x, P.instrument_dial_y)) * h;
  s = add_part(s, DIAL, u, ridged(P.instrument_tone_dial, rd), P.instrument_tone_dial);

  return vec4f(s, coverage);
}

// ------------------------------------------------------------- the label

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

// Record surface: vinyl with concentric ridges at the groove pitch,
// box-filtered to the pixel, and the fixed reflection wedge.
fn groove(p: vec2f, r_disc: f32) -> vec3f {
  let r = length(p);
  let px = plinth_px();
  var pitch = F.dyn0.z;
  if (pitch <= 0.0) {
    pitch = P.groove_default_pitch_px * F.unit / px;
  }
  let ridge = 1.0 + P.groove_ridge_contrast * sinc_att(1.0 / (px * pitch)) * cos(TAU * r / pitch);
  // Anisotropic reflection: a pair of wedges facing the light.
  let half_turn = TAU * 0.5;
  let az = atan2(p.x, -p.y);
  let off = radians(P.groove_wedge_azimuth_deg);
  let d = abs(fract((az - off) / half_turn + 0.5) - 0.5) * half_turn;
  let x = d / radians(P.groove_wedge_width_deg);
  let wedge = P.groove_wedge_luma * exp(-x * x);
  let band = cover_u(max(r - P.groove_outer_r * r_disc, P.groove_inner_r * r_disc - r));
  let vinyl = P.instrument_disc_luma * mix(P.light_night_record, 1.0, F.dyn2.x);
  return vec3f(vinyl + wedge * band) * mix(1.0, ridge, band);
}

// ------------------------------------------------------- platter and rim

// Rim light arcs (Night's main light shape): track progress, clockwise
// from 12 o'clock, in instrument.rim_arc_count arcs. Soft radial falloff
// and capped peak for the mini-LED (PLAN.md §3c).
fn rim_arcs(p: vec2f) -> f32 {
  let r = length(p);
  let x = (r - P.instrument_rim_arc_r * P.instrument_platter_r) / P.instrument_rim_arc_w;
  let glow = exp(-x * x);
  let turn_px = TAU * r * plinth_px();
  let az = fract(atan2(p.x, -p.y) / TAU);
  let seg = 1.0 / P.instrument_rim_arc_count;
  let half_gap = 0.5 * radians(P.instrument_rim_arc_gap_deg) / TAU;
  let in_seg = fract(az / seg) * seg;
  let along = clamp(0.5 + min(in_seg - half_gap, seg - half_gap - in_seg) * turn_px / P.scale_aa_width_px, 0.0, 1.0);
  let reached = clamp(0.5 + (F.dyn1.w - az) * turn_px / P.scale_aa_width_px, 0.0, 1.0);
  let level = mix(P.instrument_rim_arc_unlit, 1.0, reached);
  return min(P.instrument_rim_arc_luma, P.light_emissive_peak) * emissive_scale() * glow * along * level;
}

// ------------------------------------------------------------- the tonearm
// Position is the arm angle (pivoted) or the stylus radius (linear, none).

struct Arm {
  tube: f32,
  tube_q: vec2f,
  counter: f32,
  counter_q: vec2f,
  head: f32,
  head_c: vec2f,
  head_axis: vec2f,
  head_half: vec2f,
  tip: vec2f,
}

// Signed distances (plinth units) of the arm's parts at plinth point u, and
// the offsets that give the round parts their normals.
fn arm_parts(u: vec2f) -> Arm {
  let kind = round(P.instrument_arm_type);
  let spindle = vec2f(P.instrument_platter_x, P.instrument_platter_y);
  let r_disc = P.instrument_disc_r * P.instrument_platter_r;
  var a: Arm;
  a.tube = 1.0;
  a.counter = 1.0;
  a.head = 1.0;
  if (kind == 0.0) {
    let pv = vec2f(P.instrument_pivot_x, P.instrument_pivot_y);
    let ud = dir(F.dyn1.x);
    a.tip = pv + P.instrument_arm_length * ud;
    a.head_axis = dir(F.dyn1.x + F.dyn1.z);
    let elbow = a.tip - P.instrument_headshell_len * a.head_axis;
    a.tube_q = seg_offset(u, pv, elbow) / P.instrument_arm_tube_r;
    a.tube = (length(a.tube_q) - 1.0) * P.instrument_arm_tube_r;
    a.counter_q = seg_offset(u, pv, pv - P.instrument_arm_counter_len * ud) / P.instrument_arm_counter_r;
    a.counter = (length(a.counter_q) - 1.0) * P.instrument_arm_counter_r;
    a.head_c = 0.5 * (elbow + a.tip);
    a.head_half = vec2f(0.5 * P.instrument_headshell_len, P.instrument_headshell_w);
    a.head = sd_obox(u, a.head_c, a.head_axis, a.head_half, 0.5 * P.instrument_headshell_w);
  } else if (kind == 1.0) {
    let rd = dir(radians(P.instrument_linear_rail_deg));
    let far = r_disc + P.instrument_linear_rest + P.instrument_carriage_w;
    a.tube_q = seg_offset(u, spindle + rd * P.groove_inner_r * r_disc, spindle + rd * far) / P.instrument_linear_rail_w;
    a.tube = (length(a.tube_q) - 1.0) * P.instrument_linear_rail_w;
    a.tip = spindle + rd * F.dyn1.x;
    a.head_c = a.tip;
    a.head_axis = rd;
    a.head_half = vec2f(P.instrument_carriage_w);
    a.head = sd_obox(u, a.head_c, rd, a.head_half, 0.5 * P.instrument_carriage_w);
  } else {
    a.tip = spindle + dir(radians(P.instrument_playhead_angle_deg)) * F.dyn1.x;
  }
  return a;
}

// Outward unit gradient of the headshell (or carriage) box.
fn head_grad(a: Arm, u: vec2f) -> vec2f {
  let e = 1.0 / plinth_px();
  let r = 0.5 * a.head_half.y;
  let g = vec2f(
    sd_obox(u + vec2f(e, 0.0), a.head_c, a.head_axis, a.head_half, r) - sd_obox(u - vec2f(e, 0.0), a.head_c, a.head_axis, a.head_half, r),
    sd_obox(u + vec2f(0.0, e), a.head_c, a.head_axis, a.head_half, r) - sd_obox(u - vec2f(0.0, e), a.head_c, a.head_axis, a.head_half, r));
  return g / max(length(g), e);
}

// Arm in polished metal, its shadow from the large light (offset and softened
// with lift: the only cue to height top down), and the red playhead.
fn draw_arm(col_in: vec3f, u: vec2f) -> vec3f {
  var col = col_in;
  let h = plinth_px();
  let lift = F.dyn1.y;
  let off_px = (P.instrument_arm_shadow_px + lift * P.instrument_arm_lift_shadow_px) * F.unit;
  let sh = arm_parts(u - dir(radians(P.instrument_arm_shadow_deg)) * off_px / h);
  let ds = min(min(sh.tube, sh.head), sh.counter) * h;
  let soft = P.scale_aa_width_px + 0.5 * off_px;
  col *= 1.0 - F.dyn2.x * P.instrument_arm_shadow * clamp(0.5 - ds / soft, 0.0, 1.0);

  let a = arm_parts(u);
  if (min(min(a.tube, a.head), a.counter) * h < P.scale_aa_width_px) {
    let t = P.instrument_tone_arm;
    let alb = P.light_polished_albedo * t;
    col = mix(col, resolve(shade(round_n(a.counter_q), alb, t, u, 1.0), 1.0), cover_u(a.counter));
    col = mix(col, resolve(shade(round_n(a.tube_q), alb, t, u, 1.0), 1.0), cover_u(a.tube));
    let top = vec3f(shade(N_UP, alb, t, u, 0.0), 1.0);
    let edge = vec3f(shade(chamfer_n(head_grad(a, u)), alb, t, u, 1.0), 1.0);
    let hs = over_part(vec3f(0.0), a.head * h, top, edge);
    col = col * (1.0 - cover_u(a.head)) + resolve(hs.xy, 1.0);
  }
  // Red means "now" (PLAN.md §3c). A bare mark fades while cued up.
  let red = vec3f(P.instrument_playhead_red, P.instrument_playhead_green, P.instrument_playhead_blue);
  let fade = select(1.0, 1.0 - lift, round(P.instrument_arm_type) == 2.0);
  return mix(col, red, fade * cover_u(sd_circle(u - a.tip, P.instrument_playhead_r)));
}

// --------------------------------------------------------------- per frame

@fragment
fn fs(@builtin(position) fc: vec4f) -> @location(0) vec4f {
  let px = fc.xy;
  let u = to_plinth(px);
  let h = plinth_px();
  let tint = F.dyn2.yzw;

  // Static body over the ground; both carry the colourway.
  let st = textureLoad(static_layer, vec2i(px), 0);
  let w = select(0.0, st.z / st.w, st.w > 0.0);
  var col = ground(px) * mix(vec3f(1.0), tint, P.palette_ground_tint) * (1.0 - st.w) + mix(st.y, st.x, F.dyn2.x) * mix(vec3f(1.0), tint, w);

  // Platter: a raised, chamfered disc, then its rim light arcs.
  let p = u - vec2f(P.instrument_platter_x, P.instrument_platter_y);
  let rp = length(p);
  let dp = (rp - P.instrument_platter_r) * h;
  if (dp < P.scale_aa_width_px) {
    let t = P.instrument_tone_platter;
    let top = vec3f(shade(N_UP, albedo() * t, t, u, 0.0), 1.0);
    let edge = vec3f(shade(chamfer_n(p / max(rp, 1.0 / h)), albedo() * t, t, u, 1.0), 1.0);
    let s = over_part(vec3f(0.0), dp, top, edge);
    col = col * (1.0 - cover(dp)) + resolve(s.xy, 1.0);
  }
  // Emissive light adds to the surface beneath it but never past the peak.
  col = min(col + vec3f(rim_arcs(p)), max(col, vec3f(P.light_emissive_peak)));

  // Record, label, spindle.
  let r_disc = P.instrument_disc_r * P.instrument_platter_r;
  let r_label = P.instrument_label_size * r_disc;
  col = mix(col, groove(p, r_disc), cover_u(rp - r_disc));
  let label = label_colour(p, r_label) * P.instrument_label_luma * mix(P.light_night_label, 1.0, F.dyn2.x);
  col = mix(col, label, cover_u(rp - r_label));
  let t = P.instrument_tone_arm;
  let spindle = shade(round_n(p / P.instrument_spindle_r), P.light_polished_albedo * t, t, u, 1.0);
  col = mix(col, resolve(spindle, 1.0), cover_u(rp - P.instrument_spindle_r));

  col = draw_arm(col, u);
  return vec4f(col, 1.0);
}
