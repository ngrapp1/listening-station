# Renderer bake-off, Godot 4 (PLAN.md 1a): the shared scene (../scene.json), driven by the
# engine's stream like the Unreal driver, reporting the same stats and bursts.
extends Node3D

const Station := preload("res://station.gd")

const ROOT := "C:/dev/listening-station/"
const URL := "ws://127.0.0.1:47800/ws?frames=1"

var S: Dictionary
var ws := WebSocketPeer.new()
var platter: Node3D
var arm: Node3D
var cams := {}
var keys: Array[Light3D] = []
var fill: Light3D
var ring_lights: Array[Light3D] = []
var glow_mats := []                 # [material, scene key, table emission]
var dot_mat: BaseMaterial3D
var gel_body: Node3D
var carriage: Node3D                 # the new turntable's carriage (scene_nt.json), child of the boom
var screens := {}                    # new turntable dot windows: material key -> [ShaderMaterial, grid size, last bytes]
var gel_cap: Node3D
var gel_cap_base := Vector3.ZERO
var arm_base := Vector3.ZERO
var record_mat: ShaderMaterial
var pressed_for := ""
var st := Station.new()
var env: Environment
var lamp: OmniLight3D
var refl_vp: SubViewport
var refl_cam: Camera3D
var floor_mat: ShaderMaterial
var studio: ShaderMaterial
var opts := {}          # look options from the command line: -- lamp=0.6 lamp_warm=1 balance=0.3
var burst_id := -1
var burst_left := 0
var burst_index := 0
var frame_ms: Array[float] = []
var gpu_ms: Array[float] = []
var frames := 0
var stat_t := 0.0

# The new turntable's frosted dot windows (SPEC 4, 14E): one data texel per dot, round dots
# (radius 0.38 pitch), ghosts at 7.5 %, a small halo on the dot emission only.
const DOTS_SHADER := """
shader_type spatial;
uniform sampler2D data : filter_nearest;
uniform vec2 grid = vec2(26.0, 10.0);
uniform float aspect = 1.0;           // cell width over height
uniform vec3 frost = vec3(0.80, 0.40, 0.18);     // the body colour, lightened (14E): white dots must read against it
uniform float night = 0.0;
uniform float energy = 2.0;
void fragment() {
	vec2 g = UV * grid;
	vec2 cell = floor(g);
	vec2 f = (fract(g) - 0.5) * vec2(aspect, 1.0);
	float v = texture(data, (cell + 0.5) / grid).r;
	float d = length(f) / 0.38;
	float aa = fwidth(d);
	float disc = 1.0 - smoothstep(1.0 - aa, 1.0 + aa, d);
	vec3 base = mix(frost, vec3(0.012), night);
	vec3 ghost = mix(base, vec3(1.0), 0.075);
	ALBEDO = mix(base, mix(ghost, vec3(1.0), v), disc);
	ROUGHNESS = 0.5;
	EMISSION = vec3(1.0) * energy * v * (disc + 0.3 * exp(-d * d * 1.5));
}
"""

const RADIAL := """
shader_type spatial;
uniform vec3 albedo = vec3(0.01);
uniform float metallic_v = 0.0;
uniform float roughness_v = 0.2;
uniform float aniso = 0.8;      // stretches the highlight radially (the bowtie)
void vertex() {
	vec2 d = normalize(VERTEX.xz + vec2(1e-6));
	TANGENT = normalize(vec3(d.x, 0.0, d.y));    // radial: Godot stretches highlights along the tangent
	BINORMAL = normalize(vec3(-d.y, 0.0, d.x));
}
void fragment() {
	ALBEDO = albedo;
	METALLIC = metallic_v;
	ROUGHNESS = roughness_v;
	ANISOTROPY = aniso;
	ANISOTROPY_FLOW = vec2(0.0, 1.0);
}
"""


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() == 2:
			opts[kv[0]] = kv[1]
	# -- scene=nt loads bakeoff/scene_nt.json (the new turntable); default the Plate
	var scene_file := "bakeoff/scene%s.json" % ("_" + str(opts["scene"]) if opts.has("scene") else "")
	S = JSON.parse_string(FileAccess.get_file_as_string(ROOT + scene_file))
	st.configure(S.get("cantilever", {}))
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Engine.max_fps = 0
	if str(opts.get("aa", "taa")) == "msaa":      # diagnosis: multisample instead of temporal AA
		get_viewport().use_taa = false
		get_viewport().msaa_3d = Viewport.MSAA_4X
	get_window().hdr_output_requested = opt("hdr", 1.0) > 0.5      # HDR to the TV (project default; D3D12 only: Vulkan refuses)
	_environment()
	var plate := _load(S["plate"])
	add_child(plate)
	_hide_old(plate)
	_style(plate)
	for p in S["parts"]:
		var part := _load(p["file"])
		_style(part)
		if p.get("rides_arm", false):          # the carriage: rides the boom, slid along its +x
			carriage = Node3D.new()
			arm.add_child(carriage)
			carriage.add_child(part)
			continue
		var pivot := Node3D.new()
		pivot.position = _v(p["pivot"])
		add_child(pivot)
		pivot.add_child(part)
		if p.get("spin", false):
			platter = pivot
		if p.get("arm", false):
			arm = pivot
	gel_body = plate.find_child("gel_body__gel", true, false)
	gel_cap = plate.find_child("gel_cap_r__gel", true, false)
	if gel_cap:
		gel_cap_base = gel_cap.position
	arm_base = arm.position
	_lights()
	_cameras()
	_markings()
	ws.inbound_buffer_size = 16 << 20      # the hello carries the whole registry
	ws.outbound_buffer_size = 64 << 20     # a 4K PNG frame for bursts
	ws.connect_to_url(URL)


func opt(k: String, d: float) -> float:
	return float(opts[k]) if opts.has(k) else d


func _v(a) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func _load(rel: String) -> Node3D:
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	var err := doc.append_from_file(ROOT + rel, st)
	assert(err == OK, "could not load " + rel)
	return doc.generate_scene(st)


func _hide_old(n: Node) -> void:
	for c in n.get_children():
		for pre in S["hide_prefixes"]:
			if c.name.begins_with(pre):
				c.visible = false
		_hide_old(c)


func _style(n: Node) -> void:
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(i)
			var key := m.resource_name if m else ""
			if key == "dot_time" or key == "dot_strip":
				var sm := ShaderMaterial.new()
				var sh := Shader.new()
				sh.code = DOTS_SHADER
				sm.shader = sh
				var gs: Vector2i = Station.NT_TIME if key == "dot_time" else Station.NT_STRIP
				var mm := Vector2(122.0, 46.0) if key == "dot_time" else Vector2(154.0, 22.0)
				sm.set_shader_parameter("grid", Vector2(gs))
				sm.set_shader_parameter("aspect", (mm.x / gs.x) / (mm.y / gs.y))
				mi.set_surface_override_material(i, sm)
				screens[key] = [sm, gs, PackedByteArray()]
				continue
			var t = S["materials"].get(key)
			if t == null:
				_finish(mi, i, m, key)
				continue
			if key == "vinyl":                     # the grooved band: the ported groove material
				record_mat = ShaderMaterial.new()
				record_mat.shader = load("res://record.gdshader")
				record_mat.set_shader_parameter("albedo", Vector3(t[0], t[1], t[2]))
				record_mat.set_shader_parameter("base_roughness", t[4])
				mi.set_surface_override_material(i, record_mat)
			elif absf(t[5]) > 0.01:
				var sm := ShaderMaterial.new()
				var sh := Shader.new()
				sh.code = RADIAL
				sm.shader = sh
				sm.set_shader_parameter("albedo", Vector3(t[0], t[1], t[2]))
				sm.set_shader_parameter("metallic_v", t[3])
				sm.set_shader_parameter("roughness_v", t[4])
				sm.set_shader_parameter("aniso", absf(t[5]))
				mi.set_surface_override_material(i, sm)
			else:
				var bm := (m.duplicate() if m is BaseMaterial3D else StandardMaterial3D.new()) as BaseMaterial3D
				bm.albedo_color = Color(t[0], t[1], t[2])
				bm.metallic = t[3]
				bm.roughness = t[4]
				if t[6] > 0.0:
					bm.emission_enabled = true
					bm.emission = Color(t[0], t[1], t[2])
					bm.emission_energy_multiplier = t[6]
					if bm.albedo_texture:          # a printed emitter (the dot matrix): dark ground, the print glows
						bm.emission_texture = bm.albedo_texture
						bm.emission = Color(1, 1, 1)
						bm.albedo_color = Color(0.02, 0.02, 0.02)
					if key == "dot_matrix":            # the live screen (Station.draw_screen) is its print
						dot_mat = bm
						bm.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY    # the default (add) washes the screen white
						bm.clearcoat_enabled = true      # idea 11: the dots under clear glass, a real reflection on it
						bm.clearcoat = 1.0
						bm.clearcoat_roughness = 0.03
						bm.emission = Color(1, 1, 1)
						bm.albedo_color = Color(0.02, 0.02, 0.02)
					glow_mats.append([bm, key, t[6]])
				mi.set_surface_override_material(i, bm)
	for c in n.get_children():
		_style(c)


# Fidelity pass (owner, 27 Oct; design/fidelity/README.md): finishes on the model's own materials.
const STUDIO_LIT := 1.0
const HORIZON := 0.0
const STUDIO = """
shader_type sky;
uniform float energy = 1.0;
uniform vec3 tint = vec3(1.0, 0.98, 0.95);
uniform float horizon = 0.0;         // a pale band low down: stands in for the white plinth the chrome would mirror
void sky() {
	vec3 d = EYEDIR;
	float up = clamp(d.y, -1.0, 1.0);
	vec3 c = vec3(0.03) + vec3(0.06) * smoothstep(-0.1, 0.6, up);          // dim room, a little brighter above
	// two long softboxes above-left and above-right of the deck, and a faint top light
	float a = atan(d.z, d.x);
	float box1 = smoothstep(0.10, 0.02, abs(a - 2.6)) * smoothstep(0.35, 0.55, up) * smoothstep(0.95, 0.8, up);
	float box2 = smoothstep(0.10, 0.02, abs(a - 0.5)) * smoothstep(0.35, 0.55, up) * smoothstep(0.95, 0.8, up);
	float top = smoothstep(0.93, 0.99, up) * 0.6;
	c += vec3(2.5) * (box1 + box2) + vec3(1.2) * top;
	c += vec3(horizon) * smoothstep(0.05, -0.2, up);         // everything below: the pale plinth
	COLOR = c * tint * energy;
}
"""
const FLOOR_Y := -0.0067
const FLOOR_REFL := 0.0
const FLOOR = """
shader_type spatial;
uniform float rough = 0.22;
uniform sampler2D refl : filter_linear, repeat_disable;   // the planar reflection (mirrored camera)
uniform float refl_strength = 0.3;
uniform float blur = 0.004;
void fragment() {
	ALBEDO = vec3(0.022);
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	// the mirrored camera's image is flipped left-right; a small blur softens it
	vec2 uv = vec2(1.0 - SCREEN_UV.x, SCREEN_UV.y);
	vec3 r = texture(refl, uv).rgb * 0.4;
	r += (texture(refl, uv + vec2(blur, 0.0)).rgb + texture(refl, uv - vec2(blur, 0.0)).rgb
		+ texture(refl, uv + vec2(0.0, blur)).rgb + texture(refl, uv - vec2(0.0, blur)).rgb) * 0.15;
	float fres = mix(0.35, 1.0, pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0));
	EMISSION = r * refl_strength * fres;
}
void light() {
	DIFFUSE_LIGHT += clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
}
"""
const FLOOR_ROUGH := 0.22
const TOP_GLOSS := 0.6           # idea 12: clear coat on the white plate, so the Night ring reflects in it
const METER_GLASS := {           # ideas 16/17: the level meter's glass (-- meter=frosted|ribbed|clear)
	"frosted": [0.55, 0.6],      # alpha, roughness
	"clear": [0.14, 0.02],
}
const RIBBED := """
shader_type spatial;
render_mode blend_mix, cull_back;
uniform float pitch_mm = 0.8;
void fragment() {
	vec3 w = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = 6.2831853 * w.x * 1000.0 / pitch_mm;          // ribs across the capsule's length (world x)
	vec3 n_world = normalize(vec3(sin(k) * 0.35, 0.0, 0.0));
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(n_world, 0.0)).xyz);
	ALBEDO = vec3(1.0);
	ALPHA = 0.32;
	ROUGHNESS = 0.08;
	SPECULAR = 0.7;
	CLEARCOAT = 1.0;
}
"""


func _finish(mi: MeshInstance3D, i: int, m: Material, key: String) -> void:
	if not m is BaseMaterial3D:
		return
	if key == "white_plate":
		var bm := m.duplicate() as BaseMaterial3D
		bm.clearcoat_enabled = true
		bm.clearcoat = opt("gloss", TOP_GLOSS)
		bm.clearcoat_roughness = 0.08
		mi.set_surface_override_material(i, bm)
	elif key == "capsule_glass":
		var kind := str(opts.get("meter", "ribbed"))      # owner chose ribbed (17), 27 Oct
		if kind == "ribbed":
			var sm := ShaderMaterial.new()
			var sh := Shader.new()
			sh.code = RIBBED
			sm.shader = sh
			mi.set_surface_override_material(i, sm)
		elif METER_GLASS.has(kind):
			var bm := m.duplicate() as BaseMaterial3D
			bm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			bm.albedo_color = Color(1, 1, 1, METER_GLASS[kind][0])
			bm.roughness = METER_GLASS[kind][1]
			mi.set_surface_override_material(i, bm)


func _environment() -> void:
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0, 0, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.12, 0.12, 0.12)
	env.ambient_light_energy = 0.0          # Unreal's dark studio dome gives almost nothing
	# A studio for the chrome to reflect (Unreal's chrome reflects its dome): a reflections-only
	# sky with two softbox strips, faded with the light level. Screen-space reflections are off.
	studio = ShaderMaterial.new()
	var ss := Shader.new()
	ss.code = STUDIO
	studio.shader = ss
	var sky := Sky.new()
	sky.sky_material = studio
	env.sky = sky
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 0.8
	env.sdfgi_enabled = true
	env.ssr_enabled = opt("ssr", 0.0) > 0.5      # off: smeared and ghosted the chrome, sparkled the record (27 Oct)
	env.ssao_enabled = true
	env.glow_enabled = true
	env.glow_intensity = GLOW
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(3, 3)
	ground.mesh = pm
	# Idea 13: a floor that softly reflects the object and the room, without the lamps'
	# highlights (they pooled into white blobs): diffuse-only direct light, reflections kept.
	var fm := ShaderMaterial.new()
	var fs := Shader.new()
	fs.code = FLOOR
	fm.shader = fs
	fm.set_shader_parameter("rough", opt("floor_rough", FLOOR_ROUGH))
	ground.material_override = fm
	ground.position.y = FLOOR_Y                           # the plinth stands on its feet (FOOT_H 6 mm + pads)
	ground.layers = 2                                     # the reflection camera does not see the floor
	add_child(ground)
	# Idea 13: a planar reflection. A second camera, mirrored in the floor, renders the scene at
	# half resolution; the floor shows it softly. Light stays correct (it is the real scene).
	if opt("floor_refl", FLOOR_REFL) <= 0.0:              # off by default: subtle here, ~17 fps
		return
	refl_vp = SubViewport.new()
	refl_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(refl_vp)
	refl_cam = Camera3D.new()
	refl_cam.cull_mask = 0xFFFFF & ~2
	refl_vp.add_child(refl_cam)
	refl_cam.current = true
	fm.set_shader_parameter("refl", refl_vp.get_texture())
	fm.set_shader_parameter("refl_strength", opt("floor_refl", FLOOR_REFL))
	floor_mat = fm


func _dir(az_deg: float, el_deg: float) -> Vector3:
	# Unreal's azimuth in its xy plane; its y is glTF z
	var a := deg_to_rad(az_deg)
	var e := deg_to_rad(el_deg)
	return Vector3(cos(e) * cos(a), sin(e), cos(e) * sin(a))


func _lights() -> void:
	var L = S["lights"]
	var c := _v(S["record_centre"])
	for az in L["keys"]["azimuth_deg"]:
		var k := OmniLight3D.new()
		k.position = c + _dir(az, L["keys"]["elevation_deg"]) * L["keys"]["distance_m"]
		k.light_color = Color(L["keys"]["rgb"][0], L["keys"]["rgb"][1], L["keys"]["rgb"][2])
		k.light_energy = 0.94
		# Godot's light size also widens the specular lobe far past Unreal's source radius (it
		# washed the screen, bezel and chrome white): point keys, shadows softened by blur instead.
		k.light_size = KEY_SIZE_M
		k.shadow_blur = KEY_SHADOW_BLUR
		k.omni_range = 4.0
		k.shadow_enabled = true
		add_child(k)
		keys.append(k)
	var f := OmniLight3D.new()
	f.position = _dir(L["fill"]["azimuth_deg"], L["fill"]["elevation_deg"]) * L["fill"]["distance_m"]
	f.light_energy = 0.6
	f.light_size = L["fill"]["size_m"] / 2.0
	f.light_specular = L["fill"]["specular"]
	f.omni_range = 6.0
	add_child(f)
	fill = f
	var rc := _v(L["ring"]["centre"])
	for i in int(L["ring"]["count"]):           # all 48: fewer, stronger lights showed as hot spots at Night
		var t: float = TAU * i / L["ring"]["count"]
		var r := OmniLight3D.new()
		r.position = rc + Vector3(cos(t) * L["ring"]["radius_m"], 0.004, sin(t) * L["ring"]["radius_m"])
		r.light_color = Color(1.0, 0.6, 0.3)
		r.light_energy = 0.0
		r.omni_range = 0.25
		add_child(r)
		ring_lights.append(r)
	# The lamp (look_board.py's Akari): a soft light close above-left of the record. Its falloff
	# across the record makes one bowtie lobe brighter than the other (owner: the "heartbeat").
	lamp = OmniLight3D.new()
	lamp.position = c + Vector3(-0.30, 0.45, 0.22)
	lamp.light_color = LAMP_WARM
	lamp.light_size = opt("lamp_size", 0.05)
	lamp.light_specular = opt("lamp_spec", LAMP_SPEC)      # the bowtie peak, without lifting the diffuse
	lamp.shadow_enabled = true
	lamp.shadow_blur = KEY_SHADOW_BLUR
	lamp.omni_range = 4.0
	add_child(lamp)


func _cameras() -> void:
	for name in S["cameras"]:
		var c = S["cameras"][name]
		var cam := Camera3D.new()
		cam.keep_aspect = Camera3D.KEEP_WIDTH
		cam.fov = c["fov_h_deg"]
		cam.near = 0.05
		cam.far = 50.0
		add_child(cam)
		cam.look_at_from_position(_v(c["position"]), _v(c["look_at"]), _v(c["up"]))
		cams[name] = cam
	cams[str(opts.get("cam", "top"))].current = true


func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_V:
			var to_hero: bool = cams["top"].current
			cams["hero" if to_hero else "top"].current = true
		elif e.keycode == KEY_F:
			var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)


func _on_message(msg: Dictionary) -> void:
	var t: String = msg.get("type", "")
	if t == "hello":
		_params(msg["bootstrap"].get("values", {}), true)
		_media(msg["bootstrap"].get("media", {}))
	elif t == "frame":
		st.on_frame(msg)
	elif t == "media":
		_media(msg.get("media", {}))
	elif t == "params":
		_params(msg.get("values", {}), false)


func _media(m: Dictionary) -> void:
	st.on_media(m)
	_press(str(m.get("title", "")), str(m.get("artist", "")))


# Every song presses its own record (as LSDriver::PressRecord): groove pitch cut for the
# track's length across the band, banding seeded from the title and artist.
func _press(title: String, artist: String) -> void:
	var duration_s := st.duration
	var key := "%s|%s|%d" % [title, artist, roundi(duration_s)]
	if record_mat == null or key == pressed_for:
		return
	pressed_for = key
	var seed := float(posmod((title + "|" + artist).hash(), 100003)) / 100003.0
	var pitch := 0.1
	if duration_s > 0.0:
		pitch = clampf((146.0 - 62.5) / (duration_s * S["rpm"] / 60.0), 0.05, 2.0)
	record_mat.set_shader_parameter("seed", seed)
	record_mat.set_shader_parameter("pitch_mm", pitch)


func _params(v: Dictionary, first: bool) -> void:
	st.on_values(v)
	if first:
		st.light_x = 1.0 if st.light_state == "lit" else 0.0
	if v.has("system.capture_burst"):
		var b := int(v["system.capture_burst"])
		if first:
			burst_id = b
		elif b != burst_id:
			burst_id = b
			burst_left = int(S["measure"]["burst_frames"])
			burst_index = 0


# The reflection camera: the active camera mirrored in the floor plane (up flipped as well,
# which mirrors the image left-right; the floor shader flips it back).
func _mirror() -> void:
	var cam := get_viewport().get_camera_3d()
	var vs := get_viewport().get_visible_rect().size
	var want := Vector2i(int(vs.x * 0.5), int(vs.y * 0.5))
	if refl_vp.size != want:
		refl_vp.size = want
	refl_cam.fov = cam.fov
	refl_cam.keep_aspect = cam.keep_aspect
	refl_cam.near = cam.near
	refl_cam.far = cam.far
	var t := cam.global_transform
	var m := Vector3(1, -1, 1)
	var pos := t.origin * m + Vector3(0, 2.0 * FLOOR_Y, 0)
	var fwd := (-t.basis.z) * m
	var up := t.basis.y * m
	refl_cam.global_transform = Transform3D(Basis.looking_at(fwd, up), pos)


func _process(dt: float) -> void:
	ws.poll()
	if ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		while ws.get_available_packet_count() > 0:
			var d = JSON.parse_string(ws.get_packet().get_string_from_utf8())
			if d is Dictionary:
				_on_message(d)
	elif ws.get_ready_state() == WebSocketPeer.STATE_CLOSED:
		ws.connect_to_url(URL)
	_drive(dt)
	if mark_labels:
		_measure(dt)
	if refl_vp:
		_mirror()
	# stats, the same shape the Unreal driver sends
	frames += 1
	frame_ms.append(dt * 1000.0)
	gpu_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))
	stat_t += dt
	if stat_t >= 1.0:
		_send_stats()
		stat_t = 0.0
	if burst_left > 0:
		_capture()


# The driver's Tick, applied: Unreal yaw is Godot -rotation.y, its z (cm) is y (m).
# Night .. Lit strengths are the driver's (LSDriver.h), scaled to this scene's Lit
# calibration: Lit keeps the table emissions and the calibrated key and fill energies.
const KEY_LIT := 0.94
const LAMP_WARM := Color(1.0, 0.74, 0.48)     # ~2700 K, as look_board.py
const LAMP := 0.6                  # owner chose the warm lamp (variant C), 27 Oct
const LAMP_SPEC := 3.0            # owner, 27 Oct, in HDR: the bowtie peak above white
const LAMP_SAT := 0.6              # a tint, not a gel: the cover's saturation is capped
const ROOM_LIT := 0.03        # Lit only; compromise: arm base wants more, knob less (Unreal 92 / 57)
# Emissive units differ between the engines: Night ring core and halo calibrated to an Unreal
# Night burst (core > 200 of 255: 2.8 % of pixels, halo 30-200: 2.9 %).
const RING_EMISSION_NIGHT := 2.5
const GLOW := 0.06
const KEY_SIZE_M := 0.05            # Godot widens specular by light size far more than Unreal; 20 cm washed the screen white
const KEY_SHADOW_BLUR := 3.0        # stands in for Unreal's 20 cm source radius in the shadows
const FILL_LIT := 0.6
const RING := Vector2(14, 3)
const DOTS := Vector2(4, 2)
const GEL := Vector2(3, 0.3)
const RING_LIGHT_NIGHT := 0.08       # owner, 27 Oct: the object glows out of the dark (Unreal parity was 0.007)
const RING_NIGHT_RGB := Color(1, 0.42, 0.12)
const RING_LIT_RGB := Color(1, 0.97, 0.92)

func _drive(dt: float) -> void:
	var l := st.step(dt)
	var room := Color.WHITE * ROOM_LIT * l     # Unreal's studio dome: what the chrome reflects; dark at Night
	if not room.is_equal_approx(env.background_color):     # only on change: an environment write is not free
		env.background_color = room
	platter.rotation.y = -st.platter_angle
	arm.position = arm_base + Vector3(0, Station.CUE_MM / 1000.0 * st.lift, 0)
	arm.rotation.y = -st.arm_x
	var fill_v := maxf(st.meter, 0.002)
	if gel_body:
		gel_body.scale.x = fill_v / Station.GEL_MODEL_FILL
		gel_cap.position = gel_cap_base + Vector3(Station.GEL_CORE_MM * (fill_v - Station.GEL_MODEL_FILL) / 1000.0, 0, 0)
	if carriage:
		carriage.position.x = st.carriage_mm / 1000.0
	var ring := lerpf(RING.x, RING.y, l)
	var rgb := RING_NIGHT_RGB.lerp(RING_LIT_RGB, l)
	var bal := opt("balance", 0.0)          # uneven keys: the first brighter, the second dimmer
	for i in keys.size():
		var k := keys[i]
		k.light_energy = KEY_LIT * l * (1.0 + bal if i == 0 else 1.0 - bal)
		k.visible = l > 0.001
	fill.light_energy = FILL_LIT * l * st.num("light.fill_gain", 0.35) / 0.35
	fill.visible = l > 0.001
	lamp.light_energy = opt("lamp", LAMP) * l
	studio.set_shader_parameter("energy", opt("studio", STUDIO_LIT) * l)
	studio.set_shader_parameter("horizon", opt("horizon", HORIZON))
	# the lamp takes on the ambient colour (owner, 27 Oct): the cover's hue, warm 2700 K without one
	var want := LAMP_WARM
	if st.art_hsv.x >= 0.0 and opt("lamp_art", 1.0) > 0.5:
		want = Color.from_hsv(st.art_hsv.x / 360.0, minf(st.art_hsv.y, LAMP_SAT), 1.0)
	if opts.has("lamp_hue"):          # preview a cover colour: -- lamp_hue=210
		want = Color.from_hsv(opt("lamp_hue", 0.0) / 360.0, LAMP_SAT, 1.0)
	lamp.light_color = lamp.light_color.lerp(want, 1.0 - exp(-dt / st.num("light.ground_transition_s", 2.0)))
	lamp.visible = lamp.light_energy > 0.0
	for r in ring_lights:
		r.light_energy = opt("ring_spill", RING_LIGHT_NIGHT) * ring / RING.x * 0.25      # same total as the old 12 lights
		r.light_color = rgb
	for g in glow_mats:
		var m: BaseMaterial3D = g[0]
		match g[1]:
			"dot_matrix":
				m.emission_energy_multiplier = g[2] * lerpf(DOTS.x, DOTS.y, l) / DOTS.y
			"gel":
				m.emission_energy_multiplier = lerpf(GEL.x, GEL.y, l)
			_:
				m.emission_energy_multiplier = g[2] * ring / RING.y * lerpf(RING_EMISSION_NIGHT, 1.0, l)
				m.emission = rgb
	for key in screens:
		var sc: Array = screens[key]
		var bytes := st.nt_time_grid() if key == "dot_time" else st.nt_strip_grid()
		if bytes != sc[2]:                 # redraw only on change
			sc[2] = bytes
			sc[0].set_shader_parameter("data", ImageTexture.create_from_image(Image.create_from_data(sc[1].x, sc[1].y, false, Image.FORMAT_L8, bytes)))
		sc[0].set_shader_parameter("night", 1.0 - l)
		sc[0].set_shader_parameter("energy", lerpf(DOTS.x, DOTS.y, l) * 0.5)
	if dot_mat:
		var tex := st.draw_screen(dt)
		dot_mat.emission_texture = tex
		dot_mat.albedo_texture = tex


func _pct(a: Array[float], p: float) -> float:
	var s := a.duplicate()
	s.sort()
	return s[clampi(int(s.size() * p), 0, s.size() - 1)] if s.size() else 0.0


func _send_stats() -> void:
	if frames < 1000:
		print("hdr supported %s requested %s enabled %s max %.0f ref %.0f nits" % [DisplayServer.window_is_hdr_output_supported(), DisplayServer.window_is_hdr_output_requested(), DisplayServer.window_is_hdr_output_enabled(), DisplayServer.window_get_hdr_output_current_max_luminance(), DisplayServer.window_get_hdr_output_current_reference_luminance()])
	var sz := get_viewport().get_visible_rect().size
	var msg := {"cmd": "stats", "fps": frame_ms.size() / maxf(stat_t, 0.001), "p50": _pct(frame_ms, 0.5), "p999": _pct(frame_ms, 0.999),
		"frames": frames, "dropped": 0, "renderer": "godot", "output": "native 100%", "width": int(sz.x), "height": int(sz.y),
		"gpu_p50": _pct(gpu_ms, 0.5), "gpu_max": _pct(gpu_ms, 1.0)}
	print("motion pos %.1f/%.1f rms %.1f meter %.2f lift %.2f arm %.1f carriage %.1f mm light %.2f" % [st.position, st.duration, st.rms_db, st.meter, st.lift, rad_to_deg(-st.arm_x), st.carriage_mm, st.light_x])
	if ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		ws.send_text(JSON.stringify(msg))
	frame_ms.clear()
	gpu_ms.clear()


func _capture() -> void:
	# one frame per drawn frame; written straight to the engine's frames folder
	# (a 4K PNG is too big to send per frame without stalling the socket)
	burst_left -= 1
	var idx := burst_index
	burst_index += 1
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(ROOT + "ls-data/frames/bake_godot_%02d.png" % idx)


# ---------------------------------------------------------------- new turntable markings (SPEC 5, round 15)
# Michroma legends laid on their surfaces, live system values filled in, compliance boxes, screw rings,
# the refresh-locked platter strobe and the boom scale. All data in scene_nt.json.
var mark_labels: Array = []          # [Label3D, template]
var live := {}                       # token -> value
var strobe_rows: Array = []          # [MultiMeshInstance3D, rpm, r_mm]
var wf_dt: Array[float] = []         # frame times while playing: the station's own W&F measurement
var wf_done := false
var wf_sum := 0.0
var mark_font: FontFile


func _pm(x: float, y: float, z: float) -> Vector3:      # plinth mm to scene metres
	return Vector3((x - 320.0) / 1000.0, z / 1000.0, -(y - 192.0) / 1000.0)


func _engrave_font() -> FontFile:
	var f := FontFile.new()
	f.load_dynamic_font(ROOT + S["fonts"]["engrave"])
	var fb := FontFile.new()
	fb.load_dynamic_font(S["fonts"]["fallback"])
	f.fallbacks = [fb]
	return f


func _ink() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.96, 0.95, 0.93)
	m.roughness = 0.6
	return m


func _flat_box(parent: Node3D, pos: Vector3, size: Vector3, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)


# A flat legend: cap height in mm (Michroma cap height is ~0.72 em).
func _legend(parent: Node3D, text: String, cap_mm: float, align: int) -> Label3D:
	var l := Label3D.new()
	l.font = mark_font
	l.font_size = 64
	l.pixel_size = cap_mm / 1000.0 / 0.72 / 64.0
	l.shaded = true
	l.double_sided = false
	l.alpha_cut = Label3D.ALPHA_CUT_OPAQUE_PREPASS
	l.modulate = Color(0.96, 0.95, 0.93)
	l.outline_size = 0
	l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC     # fine print shimmered without mipmaps
	l.horizontal_alignment = align
	l.text = text
	parent.add_child(l)
	return l


func _markings() -> void:
	if not S.has("markings"):
		return
	mark_font = _engrave_font()
	var ink := _ink()
	var aligns := {"left": HORIZONTAL_ALIGNMENT_LEFT, "center": HORIZONTAL_ALIGNMENT_CENTER, "right": HORIZONTAL_ALIGNMENT_RIGHT}
	for d in S["markings"]:
		var l := _legend(self, "", d["cap_mm"], aligns[d["align"]])
		var a: Array = d["at"]
		match str(d["face"]):
			"top":
				l.position = _pm(a[0], a[1], a[2])
				l.basis = Basis(Vector3.UP, deg_to_rad(d["yaw"])) * Basis(Vector3.RIGHT, -PI / 2)
			"front":                                # at = [x, height]
				l.position = _pm(a[0], -0.05, a[1])
			"right":
				l.position = _pm(a[0], a[1], a[2])
				l.basis = Basis(Vector3.UP, PI / 2)
			"bottom":
				l.position = _pm(a[0], a[1], a[2])
				l.basis = Basis(Vector3.RIGHT, PI / 2)
		mark_labels.append([l, str(d["text"])])
	for b in S.get("marking_boxes", []):           # compliance boxes: four 0.2 mm lines each
		var x: float = b["at"][0]
		var y: float = b["at"][1]
		var w: float = b["w"]
		var h: float = b["h"]
		for e in [[x + w / 2, y, w, 0.2], [x + w / 2, y + h, w, 0.2], [x, y + h / 2, 0.2, h], [x + w, y + h / 2, 0.2, h]]:
			_flat_box(self, _pm(e[0], e[1], 40.03), Vector3(e[2] / 1000.0, 0.00004, e[3] / 1000.0), ink)
	for r in S.get("screw_rings", []):             # 15J: ring, sequence number, torque
		var tm := TorusMesh.new()
		tm.inner_radius = 0.0039
		tm.outer_radius = 0.0041
		var mi := MeshInstance3D.new()
		mi.mesh = tm
		mi.material_override = ink
		mi.scale = Vector3(1, 0.02, 1)
		mi.position = _pm(r["at"][0], r["at"][1], 40.02)
		add_child(mi)
		var sx: float = r["at"][0] + (5.5 if r["at"][0] < 600 else -14.0)
		for t in [[str(int(r["n"])), 1.6, 0.0], ["0.6 N·M", 1.0, -2.6]]:
			var l := _legend(self, t[0], t[1], HORIZONTAL_ALIGNMENT_LEFT)
			l.position = _pm(sx, r["at"][1] + 0.6 + t[2], 40.05)
			l.basis = Basis(Vector3.RIGHT, -PI / 2)
	if S.has("strobe") and platter:
		for row in S["strobe"]["rows"]:
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			var cm := CylinderMesh.new()
			cm.top_radius = S["strobe"]["dot_mm"] / 2000.0
			cm.bottom_radius = cm.top_radius
			cm.height = 0.00005
			cm.radial_segments = 16
			var dm := StandardMaterial3D.new()
			dm.albedo_color = Color(0.03, 0.03, 0.03)
			dm.roughness = 0.7
			cm.material = dm
			mm.mesh = cm
			var inst := MultiMeshInstance3D.new()
			inst.multimesh = mm
			platter.add_child(inst)
			strobe_rows.append([inst, float(row["rpm"]), float(row["r_mm"])])
		_strobe_counts()
	if S.has("boom_scale") and arm:
		var bs = S["boom_scale"]
		var d: float = bs["from_mm"]
		while d <= float(bs["to_mm"]) + 0.01:
			var major := roundi(d) % int(bs["label_every"]) == 0
			_flat_box(arm, Vector3(d / 1000.0, bs["top_mm"] / 1000.0 + 0.00002, 0.003 if major else 0.0035), Vector3(0.0002, 0.00004, 0.003 if major else 0.002), ink)
			if major:
				var l := _legend(arm, str(roundi(d)), 1.4, HORIZONTAL_ALIGNMENT_CENTER)
				l.position = Vector3(d / 1000.0, bs["top_mm"] / 1000.0 + 0.00004, -0.0025)
				l.basis = Basis(Vector3.UP, PI) * Basis(Vector3.RIGHT, -PI / 2)      # reads upright with the boom over the record (180°)
			d += float(bs["tick_mm"])
	var id = S.get("identity", {})
	for k in id:
		live[k] = str(id[k])
	live["speed_err"] = "MEASURING"
	live["wf"] = "MEASURING"
	_display_live()
	_fill_marks()
	var hr := HTTPRequest.new()                    # the audio format, from Station
	add_child(hr)
	hr.request_completed.connect(_on_format)
	hr.request("http://127.0.0.1:47800/api/state")


func _on_format(_result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if code != 200:
		return
	var j = JSON.parse_string(body.get_string_from_utf8())
	if not (j is Dictionary):
		return
	var fm = j.get("engine", {}).get("format", {})
	if fm is Dictionary and fm.has("sample_rate"):
		var sr := int(fm["sample_rate"])
		live["rate"] = str(sr / 1000) if sr % 1000 == 0 else "%.1f" % (sr / 1000.0)
		live["bits"] = str(int(fm["device_bits"])) if fm.get("device_bits") != null else "--"
		_fill_marks()


func _display_live() -> void:
	var sz := DisplayServer.screen_get_size()
	live["w"] = str(sz.x)
	live["h"] = str(sz.y)
	live["hz"] = str(roundi(DisplayServer.screen_get_refresh_rate()))
	var on := DisplayServer.window_is_hdr_output_enabled()
	live["peak"] = str(roundi(DisplayServer.window_get_hdr_output_current_max_luminance())) if on else "SDR"
	live["hdr"] = ("PQ " + live["peak"]) if on else "SDR"
	for k in ["rate", "bits"]:
		if not live.has(k):
			live[k] = "--"


func _fill_marks() -> void:
	for p in mark_labels:
		var t: String = p[1]
		for k in live:
			t = t.replace("{" + k + "}", live[k])
		p[0].text = t


# Dots per row = refresh x 60 / rpm, so each row stands still at its speed (15D).
func _strobe_counts() -> void:
	var hz := DisplayServer.screen_get_refresh_rate()
	if hz <= 0.0:
		hz = 120.0
	for row in strobe_rows:
		var n := roundi(hz * 60.0 / row[1])
		var mm: MultiMesh = row[0].multimesh
		mm.instance_count = n
		var r: float = row[2] / 1000.0
		for i in n:
			var t := TAU * i / n
			mm.set_instance_transform(i, Transform3D(Basis(), Vector3(cos(t) * r, 0.004 + 0.00003, sin(t) * r)))


# The test record's W&F: rms of frame-time deviation over the first 60 s of playing (the visual flutter).
func _measure(dt: float) -> void:
	if wf_done or not st.playing:
		return
	wf_dt.append(dt)
	wf_sum += dt
	if wf_sum < 60.0:
		return
	var mean := wf_sum / wf_dt.size()
	var acc := 0.0
	for v in wf_dt:
		acc += (v - mean) * (v - mean)
	live["wf"] = "%.2f %%" % (100.0 * sqrt(acc / wf_dt.size()) / mean)
	live["speed_err"] = "+0.00 %"        # the drive is the frame clock: no speed error by construction
	wf_done = true
	_fill_marks()
