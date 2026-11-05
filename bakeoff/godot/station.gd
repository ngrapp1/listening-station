# The Unreal driver's behaviour, ported for the bake-off (unreal/Station/Source/Station/LSDriver.cpp):
# track clock, platter spin-up and coast, the arm solved on the groove and moved on a damped
# spring with its cue lift, the gel level meter, the Lit/Night blend, and the dot-matrix display.
# Every tunable reads the registry values the engine sends (same ids, same defaults).
extends RefCounted

const PLINTH_D := 384.0
var PIVOT := Vector2(420.0, 318.0)       # the Plate's arm; scene_nt.json's "cantilever" replaces these
var SPINDLE := Vector2(190.0, 194.0)
var ARM_LEN := 268.0
var cantilever := false          # new turntable: the boom points at the spindle, the carriage slides along it
var carriage_mm := 0.0           # carriage distance from the boom's pivot
const GROOVE_OUTER := 146.0
const GROOVE_INNER := 60.0
var REST_DEG := -98.0
const CUE_MM := 6.0
const GEL_CORE_MM := 90.0
const GEL_MODEL_FILL := 0.62
const DISPLAY_W := 96.0
const DISPLAY_D := 170.0
const PX_PER_DOT := 8
const POSITION_JUMP_S := 0.5

# 5 x 7 glyphs, row-major, '1' lit (the driver's table)
const GLYPHS := {
	" ": "00000000000000000000000000000000000",
	"A": "01110100011000111111100011000110001", "B": "11110100011000111110100011000111110", "C": "01110100011000010000100001000101110",
	"D": "11110100011000110001100011000111110", "E": "11111100001000011110100001000011111", "F": "11111100001000011110100001000010000",
	"G": "01110100011000010111100011000101111", "H": "10001100011000111111100011000110001", "I": "01110001000010000100001000010001110",
	"J": "00111000100001000010000101001001100", "K": "10001100101010011000101001001010001", "L": "10000100001000010000100001000011111",
	"M": "10001110111010110101100011000110001", "N": "10001100011100110101100111000110001", "O": "01110100011000110001100011000101110",
	"P": "11110100011000111110100001000010000", "Q": "01110100011000110001101011001001101", "R": "11110100011000111110101001001010001",
	"S": "01111100001000001110000010000111110", "T": "11111001000010000100001000010000100", "U": "10001100011000110001100011000101110",
	"V": "10001100011000110001100010101000100", "W": "10001100011000110101101011010101010", "X": "10001100010101000100010101000110001",
	"Y": "10001100010101000100001000010000100", "Z": "11111000010001000100010001000011111",
	"0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100010001000100011111",
	"3": "11111000100010000010000011000101110", "4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110",
	"6": "00110010001000011110100011000101110", "7": "11111000010001000100010000100001000", "8": "01110100011000101110100011000101110",
	"9": "01110100011000101111000010001001100", ":": "00000011000110000000011000110000000", "-": "00000000000000011111000000000000000",
	".": "00000000000000000000000000110001100", "'": "00100001000100000000000000000000000", "&": "01100100101010001000101011001001101",
	"/": "00000000010001000100010001000000000", "!": "00100001000010000100001000000000100", "?": "01110100010000100010001000000000100",
}
const ADV := 6

var root := "C:/dev/listening-station/"     # set by main.gd from -- root=
var P := {}                   # registry values from the engine
var playing := false
var available := false
var title := ""
var artist := ""
var duration := 0.0
var position := 0.0
var engine_position := 0.0
var rms_db := -120.0
var light_state := "lit"
var art_hash := ""
var art_hsv := Vector3(-1, 0, 0)    # the cover's dominant colour (hue deg, sat, 1); x < 0: none
var art_image: Image = null         # the cover itself (the new turntable's record label)

var platter_angle := 0.0
var omega := 0.0
var arm_x := deg_to_rad(-REST_DEG)
var arm_v := 0.0
var lift := 0.0
var sim_acc := 0.0
var light_x := 1.0
var light_v := 0.0
var meter := 0.0

var cols := 26
var rows := 0
var lit := PackedByteArray()
var scroll := 0.0
var screen_clock := 0.0
var last_line := ""
var last_key := ""
var screen_image: Image
var screen_tex: ImageTexture


func num(id: String, d: float) -> float:
	var v = P.get(id)
	if v is bool:
		return 1.0 if v else 0.0
	return float(v) if v is float or v is int else d


func on_values(v: Dictionary) -> void:
	for k in v:
		P[k] = v[k]
	if v.has("light.state"):
		light_state = str(v["light.state"])


func on_media(m: Dictionary) -> void:
	available = m.get("available", false)
	title = str(m.get("title", ""))
	artist = str(m.get("artist", ""))
	duration = float(m.get("duration_s", 0.0)) if available else 0.0
	_read_art(m.get("artwork"))


# The cover's dominant saturated hue (LSDriver::ReadArt): 24 hue bins weighted by
# saturation x value over ~4k samples, greys and near-black ignored.
func _read_art(art) -> void:
	if not art is Dictionary:
		art_hash = ""
		art_hsv = Vector3(-1, 0, 0)
		art_image = null
		return
	var h := str(art.get("hash", ""))
	if h == art_hash:
		return
	art_hash = h
	art_hsv = Vector3(-1, 0, 0)
	var bytes := Marshalls.base64_to_raw(str(art.get("b64", "")))
	var img := Image.new()
	var err := ERR_FILE_UNRECOGNIZED
	if bytes.size() > 12 and bytes[0] == 0xFF and bytes[1] == 0xD8:
		err = img.load_jpg_from_buffer(bytes)
	elif bytes.size() > 12 and bytes[0] == 0x89 and bytes[1] == 0x50:
		err = img.load_png_from_buffer(bytes)
	elif bytes.size() > 12 and bytes[8] == 0x57 and bytes[9] == 0x45:      # RIFF....WEBP
		err = img.load_webp_from_buffer(bytes)
	if err != OK:
		return
	art_image = img
	var w := img.get_width()
	var n := w * img.get_height()
	var step := maxi(1, n / 4096)
	var bin := PackedFloat32Array(); bin.resize(24)
	var bin_s := PackedFloat32Array(); bin_s.resize(24)
	var bin_x := PackedFloat32Array(); bin_x.resize(24)
	var bin_y := PackedFloat32Array(); bin_y.resize(24)
	for i in range(0, n, step):
		var c := img.get_pixel(i % w, i / w)
		if c.s < 0.25 or c.v < 0.2:
			continue
		var wt := c.s * c.v
		var hue := c.h * 360.0
		var b := clampi(int(hue / 15.0), 0, 23)
		bin[b] += wt
		bin_s[b] += c.s * wt
		bin_x[b] += cos(deg_to_rad(hue)) * wt
		bin_y[b] += sin(deg_to_rad(hue)) * wt
	var best := 0
	for b in range(1, 24):
		if bin[b] > bin[best]:
			best = b
	if bin[best] <= 0.0:
		return
	art_hsv = Vector3(fposmod(rad_to_deg(atan2(bin_y[best], bin_x[best])), 360.0), bin_s[best] / bin[best], 1.0)
	print("art colour: hue %.0f sat %.2f (%s)" % [art_hsv.x, art_hsv.y, title])


func on_frame(f: Dictionary) -> void:
	playing = f.get("playing", false)
	engine_position = float(f.get("position_s", 0.0))
	if absf(engine_position - position) > POSITION_JUMP_S:
		position = engine_position
	var lv = f.get("level", {})
	if lv is Dictionary:
		rms_db = -120.0
		for x in lv.get("rms_dbfs", []):
			if x is float or x is int:
				rms_db = maxf(rms_db, float(x))


# The stylus of a pivoted arm on the groove of radius r (arm.ts), screen units (y down).
static func stylus_at(p: Vector2, s: Vector2, length: float, r: float) -> Variant:
	var d := s - p
	var dl := d.length()
	if dl == 0.0:
		return null
	var a := (length * length - r * r + dl * dl) / (2.0 * dl)
	var h2 := length * length - a * a
	if h2 < 0.0:
		return null
	var h := sqrt(h2)
	return Vector2(p.x + (a * d.x + h * d.y) / dl, p.y + (a * d.y - h * d.x) / dl)


func configure(c: Dictionary) -> void:
	if c.is_empty():
		return
	cantilever = true
	PIVOT = Vector2(c["tower"][0], c["tower"][1])
	SPINDLE = Vector2(c["spindle"][0], c["spindle"][1])
	ARM_LEN = c["boom_mm"]
	REST_DEG = c["rest_deg"]
	arm_x = deg_to_rad(-REST_DEG)
	carriage_mm = PIVOT.distance_to(SPINDLE) - GROOVE_OUTER


func groove_r() -> float:
	var frac := clampf(position / duration, 0.0, 1.0) if duration > 0.0 else 0.0
	return GROOVE_OUTER - frac * (GROOVE_OUTER - GROOVE_INNER)


func arm_target() -> Array:
	var p := Vector2(PIVOT.x / PLINTH_D, (PLINTH_D - PIVOT.y) / PLINTH_D)
	var s := Vector2(SPINDLE.x / PLINTH_D, (PLINTH_D - SPINDLE.y) / PLINTH_D)
	var length := ARM_LEN / PLINTH_D
	var rest := -deg_to_rad(REST_DEG)
	var target := rest
	if available and cantilever:
		target = atan2(s.y - p.y, s.x - p.x)
	elif available:
		var r := groove_r() / PLINTH_D
		var t = stylus_at(p, s, length, r)
		if t != null:
			target = atan2(t.y - p.y, t.x - p.x)
	return [target, rest, length]


# Advances the motion; returns the light mix (0 Night .. 1 Lit).
func step(dt: float) -> float:
	if cantilever:
		nt_tick(dt)
	if playing:
		position += dt
	position += (engine_position - position) * (1.0 - exp(-dt / num("motion.clock_lock_s", 2.0)))
	var rate := num("motion.platter_rpm", 33.333) * TAU / 60.0
	var want := rate if playing else 0.0
	var acc := rate / (num("motion.spinup_s", 0.8) if want > omega else num("motion.coast_s", 3.0))
	omega = minf(want, omega + acc * dt) if want > omega else maxf(want, omega - acc * dt)
	platter_angle = fmod(platter_angle + omega * dt, TAU)
	var at := arm_target()
	var target: float = at[0]
	var travel: float = at[2]
	var want_lift := (not playing) if available else false
	var sim_dt := 1.0 / num("motion.sim_rate_hz", 480.0)
	var arm_w := TAU * num("motion.arm_freq_hz", 0.6)
	var arm_z := num("motion.arm_damping", 1.0)
	var light_w := 4.74 / num("light.transition_s", 4.0)
	var light_want := 1.0 if light_state == "lit" else 0.0
	# cantilever: the carriage tracks the groove; a jump (new song, seek) lifts it, moves it, lowers it
	var want_mm := PIVOT.distance_to(SPINDLE) - (groove_r() if available else GROOVE_OUTER)
	var car_tau := num("motion.carriage_s", 0.5)
	sim_acc += dt
	while sim_acc >= sim_dt:
		sim_acc -= sim_dt
		var car_far := cantilever and absf(want_mm - carriage_mm) > num("motion.carriage_seek_mm", 2.0)
		var far := absf(target - arm_x) * travel > num("motion.arm_seek", 0.012) or car_far
		var goal := 1.0 if want_lift or far else 0.0
		var tau := num("motion.arm_raise_s", 0.35) if goal > lift else num("motion.arm_lower_s", 1.6)
		lift += (goal - lift) * (1.0 - exp(-sim_dt / tau))
		if cantilever and (not car_far or lift >= num("motion.arm_swing_lift", 0.85)):
			carriage_mm += (want_mm - carriage_mm) * (1.0 - exp(-sim_dt / car_tau))
		if not far or lift >= num("motion.arm_swing_lift", 0.85):
			arm_v += (arm_w * arm_w * (target - arm_x) - 2.0 * arm_z * arm_w * arm_v) * sim_dt
			arm_x += arm_v * sim_dt
		else:
			arm_v = 0.0
		light_v += (light_w * light_w * (light_want - light_x) - 2.0 * light_w * light_v) * sim_dt
		light_x += light_v * sim_dt
	var floor_db := num("motion.meter_floor_db", -42.0)
	var meter_want := clampf((rms_db - floor_db) / (num("motion.meter_ceiling_db", -8.0) - floor_db), 0.0, 1.0) if playing else 0.0
	var mtau := num("motion.meter_attack_s", 0.08) if meter_want > meter else num("motion.meter_release_s", 0.7)
	meter += (meter_want - meter) * (1.0 - exp(-dt / mtau))
	return clampf(light_x, 0.0, 1.0)


# ---------------------------------------------------------------- display

func _dot(c: int, r: int) -> void:
	if c >= 0 and c < cols and r >= 0 and r < rows:
		lit[r * cols + c] = 1


static func text_cols(s: String) -> int:
	var w := 0
	for ch in s:
		w += 3 if ch == ":" else ADV
	return w


func _stamp(s: String, c0: int, r0: int) -> void:
	var c := c0
	for ch in s:
		var g: String = GLYPHS.get(ch, GLYPHS[" "])
		var narrow := ch == ":"
		for r in 7:
			for k in 5:
				if g[r * 5 + k] == "1":
					_dot(c + k - (1 if narrow else 0), r0 + r)
		c += 3 if narrow else ADV


func _centred(s: String, r0: int) -> void:
	_stamp(s, roundi((cols - text_cols(s) + 1) / 2.0), r0)


static func fmt_time(s: float) -> String:
	var t := maxi(0, roundi(s))
	return "%d:%02d" % [t / 60, t % 60]


# Draws the screen texture when the lit pattern changed; returns it.
func draw_screen(dt: float) -> ImageTexture:
	cols = maxi(8, roundi(num("display.dot_cols", 26)))
	var w := cols * PX_PER_DOT
	var h := roundi(DISPLAY_D / DISPLAY_W * w)
	rows = h / PX_PER_DOT
	lit = PackedByteArray()
	lit.resize(cols * rows)
	var rad := cols / 2.0
	var top := roundi(rad)
	var bottom := rows - roundi(rad)
	screen_clock += dt
	var mr := roundi(rad / 2.0) - 3
	var mc := roundi(cols / 2.0) - 3
	if playing:
		for r in 7:
			for k in mini(r, 6 - r) + 1:
				_dot(mc + k + 1, mr + r)
	else:
		for r in 7:
			for k in [1, 2, 4, 5]:
				_dot(mc + k, mr + r)
	var line := title
	if artist != "":
		line = artist if line == "" else line + " - " + artist
	line = line.to_upper() if available else ""
	if line != last_line:
		last_line = line
		scroll = 0.0
	var span := text_cols(line)
	if span <= cols:
		_centred(line, top)
	else:
		var gap := ADV * 3
		scroll = fmod(scroll + dt * num("display.marquee_cols_per_s", 5.0), float(span + gap))
		var x := -floori(scroll)
		_stamp(line, x, top)
		_stamp(line, x + span + gap, top)
	var blink := num("display.blink_s", 1.0)
	if (playing or fmod(screen_clock, blink) < blink / 2.0) and (duration > 0.0 or playing):
		_centred(fmt_time(position), top + 9)
	var frac := minf(1.0, position / duration) if duration > 0.0 else 0.0
	for k in roundi((cols - 4) * frac):
		_dot(2 + k, top + 18)
	_centred(str(floori(num("motion.platter_rpm", 33.333))), bottom + 2)
	var fill_r := num("display.dot_fill", 0.68)
	var off := num("display.dot_off_luma", 0.08)
	var key := "%d:%d:%.3f:%.3f:%s" % [w, h, fill_r, off, lit.hex_encode()]
	if key == last_key and screen_tex != null:
		return screen_tex
	last_key = key
	if screen_image == null or screen_image.get_width() != w or screen_image.get_height() != h:
		screen_image = Image.create(w, h, false, Image.FORMAT_RGBA8)
	screen_image.fill(Color.BLACK)
	var dot_r := PX_PER_DOT * fill_r / 2.0
	var cap_r := w / 2.0
	var off_c := Color(off, off, off)
	for r in rows:
		var y := (r + 0.5) * PX_PER_DOT + (h - rows * PX_PER_DOT) / 2.0
		for k in cols:
			var x := (k + 0.5) * PX_PER_DOT
			var cy := clampf(y, cap_r, h - cap_r)
			if sqrt((x - cap_r) ** 2 + (y - cy) ** 2) > cap_r - PX_PER_DOT * 0.5:
				continue
			var c := Color.WHITE if lit[r * cols + k] == 1 else off_c
			for py in range(floori(y - dot_r), ceili(y + dot_r) + 1):
				for px in range(floori(x - dot_r), ceili(x + dot_r) + 1):
					if py >= 0 and py < h and px >= 0 and px < w and (px + 0.5 - x) ** 2 + (py + 0.5 - y) ** 2 <= dot_r * dot_r:
						screen_image.set_pixel(px, py, c)
	if screen_tex == null:
		screen_tex = ImageTexture.create_from_image(screen_image)
	else:
		screen_tex.update(screen_image)
	return screen_tex


# ---------------------------------------------------------------- new turntable screens (SPEC 4)
# Two frosted dot windows, one byte per dot (255 lit, 0 ghost); main.gd's dot shader draws them.
const NT_TIME := Vector2i(26, 10)      # time window, 122 x 46 mm at ~4.6 mm pitch
const NT_STRIP := Vector2i(77, 11)     # session strip, 154 x 22 mm at 2 mm pitch
var _dotg := {}


func _dot_glyphs() -> Dictionary:
	if _dotg.is_empty():
		var j = JSON.parse_string(FileAccess.get_file_as_string(root + "design/fidelity/dot_glyphs.json"))
		_dotg = j["glyphs"]
	return _dotg


func _figs_cols(s: String) -> int:
	var n := 0
	for ch in s:
		n += (1 if ch == ":" or ch == "." or ch == " " else 5) + 1
	return n - 1


# Stamps Rewind's dot figures into a grid of width w at (c0, r0).
func _figs(g: PackedByteArray, w: int, s: String, c0: int, r0: int) -> void:
	var G := _dot_glyphs()
	var c := c0
	for ch in s:
		var bits: String = G.get(ch, G[" "])
		var n := 1 if bits.length() == 7 else 5
		for r in 7:
			for k in n:
				if bits[r * n + k] == "1" and c + k >= 0 and c + k < w:
					g[(r0 + r) * w + c + k] = 255
		c += n + 1


# ---- screen states (SPEC rounds 16-17: 17I strip states, 17J transitions, 17K time window modes)
var nt_clock := 0.0                  # seconds since the turntable started
var nt_state := "startup"
var nt_state_t := 0.0                # when the current state began
var nt_title := ""
var nt_change_t := -100.0            # when the title last changed


func nt_tick(dt: float) -> void:
	nt_clock += dt
	if title != nt_title:
		if nt_title != "":
			nt_change_t = nt_clock
		nt_title = title
	var want := "playing"
	if nt_clock < 0.4:
		want = "startup"
	elif not available:
		want = "standby"
	elif nt_clock - nt_change_t < 1.0:
		want = "between"
	elif not playing:
		want = "paused"
	if want != nt_state:
		nt_state = want
		nt_state_t = nt_clock


func _since() -> float:
	return nt_clock - nt_state_t


# 5x7 letters (the driver set) into a grid; v = dot value (255 lit)
func _letters(g: PackedByteArray, w: int, h: int, s: String, c0: int, r0: int, v: int, max_col := 9999) -> void:
	var c := c0
	for ch in s.to_upper().replace("·", "-"):
		var gl: String = GLYPHS.get(ch, GLYPHS[" "])
		for r in 7:
			for k in 5:
				var x := c + k
				if gl[r * 5 + k] == "1" and x >= 0 and x < w and x < max_col and r0 + r < h:
					g[(r0 + r) * w + x] = v
		c += ADV


func nt_time_grid() -> PackedByteArray:
	var w := NT_TIME.x
	var g := PackedByteArray()
	g.resize(w * NT_TIME.y)
	var r0 := (NT_TIME.y - 7) / 2
	match nt_state:
		"startup":
			g.fill(255)
		"standby":                                   # a dim wall clock, drifting 1 dot every 10 min (3 x 2 orbit)
			var tm := Time.get_time_dict_from_system()
			var t := "%d:%02d" % [tm.hour, tm.minute]
			var o := int(Time.get_unix_time_from_system() / 600.0) % 6
			_figs(g, w, t, (w - _figs_cols(t)) / 2 - 1 + o % 3, r0 - 1 + o / 3)
			for i in g.size():
				if g[i] == 255:
					g[i] = 64
		_:
			var t := fmt_time(position)
			if nt_state == "paused" and fmod(nt_clock, 1.0) >= 0.5:
				t = t.replace(":", " ")              # the colon blinks at 1 Hz while paused
			_figs(g, w, t, (w - _figs_cols(t)) / 2, r0)
	return g


func _wave(g: PackedByteArray, w: int, c0: int, frac: float, fold: float, draw: float) -> void:
	var seed := float(hash(title) % 1000) * 0.01
	var mid := NT_STRIP.y / 2
	for c in range(c0, w):
		var i := c - c0
		var x := float(i) / float(w - c0)
		if x > draw:
			break
		var h := int(round((1 + int(4.0 * absf(sin(i * 0.71 + seed) * cos(i * 0.23 + seed * 0.3)))) * fold))
		for r in range(mid - h, mid + h + 1):
			g[r * w + c] = 255 if x < frac else 60


# Duration + waveform playing; title in letters paused (fold 0.3 s, wipe 0.3 s); the new title for the
# cut between songs; all dots at start-up; blank in standby. Long titles scroll at 12 dots/s after 2 s.
func nt_strip_grid() -> PackedByteArray:
	var w := NT_STRIP.x
	var g := PackedByteArray()
	g.resize(w * NT_STRIP.y)
	var t := _since()
	match nt_state:
		"startup":
			g.fill(255)
			return g
		"standby":
			return g
	var d := fmt_time(duration)
	var frac := clampf(position / duration, 0.0, 1.0) if duration > 0.0 else 0.0
	var c0 := _figs_cols(d) + 3
	if nt_state == "playing":
		_figs(g, w, d, 1, 2)
		_wave(g, w, c0, frac, 1.0, clampf(t / 0.6, 0.0, 1.0) if nt_clock - nt_change_t < 1.6 else 1.0)
		return g
	if nt_state == "paused" and t < 0.3:
		_figs(g, w, d, 1, 2)
		_wave(g, w, c0, frac, 1.0 - t / 0.3, 1.0)
		return g
	var words := (title + (" - " + artist if artist != "" and nt_state == "paused" else "")).to_upper()
	var cols := words.length() * ADV
	var off := 0
	var tt := t - (0.3 if nt_state == "paused" else 0.0)
	if cols > w - 2:                                  # scroll: wait 2 s, 12 dots/s, hold 3 s at the end, repeat
		var span := float(cols - (w - 2))
		var cycle := 2.0 + span / 12.0 + 3.0
		var u := fmod(maxf(tt, 0.0), cycle)
		off = int(clampf((u - 2.0) * 12.0, 0.0, span))
	var reveal := w if nt_state == "between" else int(clampf(tt / 0.3, 0.0, 1.0) * w)
	_letters(g, w, NT_STRIP.y, words, 1 - off, 2, 255, reveal)
	return g
