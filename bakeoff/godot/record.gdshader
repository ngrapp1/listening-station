// The record's grooved band: a port of the Unreal master material's groove
// (unreal/scripts/materials.py, M_LS_Surface), same maths and same defaults.
// The mesh is centred on its pivot, the record lying in the model's xz plane.
shader_type spatial;

uniform vec3 albedo = vec3(0.008);
uniform float base_roughness = 0.16;
uniform float base_aniso = 0.0;          // Unreal convention: (ax - ay) / (ax + ay), tangent = the circle
uniform float pitch_mm = 0.1;            // set per song (the pressing)
uniform float r_in_mm = 62.5;
uniform float r_out_mm = 146.0;
uniform float tilt = 0.35;
uniform float fade = 1.0;                // 1: resolved/filtered grooves; 0: raw walls
uniform float min_px = 0.0;
uniform float resolve_px = 3.0;
uniform float spread = 3.0;
uniform float seed = 0.0;                // set per song
uniform float life = 0.0;
uniform float life_freq = 1.0;

varying vec3 mpos;

void vertex() {
	mpos = VERTEX;
	vec2 d = normalize(VERTEX.xz + vec2(1e-6));
	TANGENT = normalize(vec3(d.x, 0.0, d.y));        // Godot stretches along the tangent: make it radial
	BINORMAL = normalize(vec3(-d.y, 0.0, d.x));
}

float rnd(float k) { return fract(seed * k); }
float ssine(float a, float f, float k1, float k2) {
	return sin(a * f * (0.75 + rnd(k1) * 0.5) + rnd(k2) * 6.2831853);
}

void fragment() {
	float r = length(mpos.xz) * 1000.0;                               // mm
	float fw = fwidth(r);                                              // mm per pixel
	float p_true = max(pitch_mm, 0.001);
	float p = mix(p_true, max(p_true, fw * min_px), fade);
	float t = fract(r / p);
	float square = 1.0 - round(t) * 2.0;
	float wave = sin(t * 6.2831853);
	float wall = mix(square, wave, fade);
	float waves = ssine(r, 0.37, 13.17, 7.31) + ssine(r, 0.83, 29.93, 17.77) + ssine(r, 1.91, 53.11, 41.43) + ssine(r, 0.153, 71.59, 97.13);
	float sharp = clamp(waves * 1.5 + 0.5, 0.0, 1.0);
	float loud = 0.65 + (sharp - 0.5) * 0.7;
	float inside = clamp((r - r_in_mm) * 1000.0, 0.0, 1.0) * clamp((r_out_mm - r) * 1000.0, 0.0, 1.0);
	float mask = inside * clamp(pitch_mm * 100000.0, 0.0, 1.0);
	float resolved = clamp(p / max(fw * resolve_px, 1e-6) - 1.0, 0.0, 1.0);
	float sub = fade * (1.0 - resolved);
	float th = atan(mpos.z, mpos.x);
	float glint = sin(th * round(life_freq * 23.0) + r * 0.9 + rnd(31.7) * 6.2831853) * sin(th * round(life_freq * 37.0) - r * 0.37 + rnd(57.3) * 6.2831853);
	float slope = tilt * loud * mask * max(1.0 + life * glint * sharp, 0.0);
	float amt = wall * slope * (1.0 - sub);
	// the wall tilts the normal radially
	vec3 radial_view = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(normalize(vec3(mpos.x, 0.0, mpos.z) + vec3(1e-6)), 0.0)).xyz);
	NORMAL = normalize(NORMAL + radial_view * amt);
	// filtered grooves: alpha across the grooves (radial) grows by spread x slope^2
	float base_r = base_roughness + mask * (loud - 0.65) * 0.12;
	float a0 = base_r * base_r;
	float ax = max(a0 * (1.0 + base_aniso), 1e-4);                  // along the circle
	float ay0 = a0 * (1.0 - base_aniso);
	float ay = sqrt(ay0 * ay0 + spread * sub * slope * slope);        // across the grooves
	// Godot: alpha_t = alpha / aspect (tangent = radial), alpha_b = alpha * aspect, aspect = sqrt(1 - 0.9 a)
	float alpha = sqrt(ax * ay);
	float aspect2 = clamp(ax / ay, 0.1, 1.0);
	ALBEDO = albedo;
	METALLIC = 0.0;
	ROUGHNESS = sqrt(alpha);
	ANISOTROPY = clamp((1.0 - aspect2) / 0.9, 0.0, 1.0);
	ANISOTROPY_FLOW = vec2(1.0, 0.0);
}
