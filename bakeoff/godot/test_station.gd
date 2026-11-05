# Self-check for station.gd: godot --headless --path . --script test_station.gd
extends SceneTree
const Station := preload("res://station.gd")
func _init() -> void:
	var s := Station.new()
	s.available = true
	s.duration = 200.0
	s.position = 0.0
	var a0: float = rad_to_deg(-s.arm_target()[0])
	s.position = 200.0
	var a1: float = rad_to_deg(-s.arm_target()[0])
	print("arm start %.1f end %.1f rest %.1f" % [a0, a1, rad_to_deg(-s.arm_target()[1])])
	assert(absf(a0 - -117.0) < 4.0 and a1 < a0)
	var t0 = Station.stylus_at(Vector2(0, 0), Vector2(1, 0), 0.7, 0.38)
	assert(absf(t0.distance_to(Vector2(1, 0)) - 0.38) < 1e-5 and absf(t0.length() - 0.7) < 1e-5)
	s.playing = true
	s.engine_position = 0.0
	s.position = 0.0
	for i in 120:
		s.step(1.0 / 60.0)
	print("omega %.3f lift %.3f arm %.1f" % [s.omega, s.lift, rad_to_deg(-s.arm_x)])
	assert(absf(s.omega - 33.333 * TAU / 60.0) < 0.01)
	s.title = "HELLO"
	s.artist = "WORLD"
	var tex := s.draw_screen(0.016)
	print("screen %dx%d lit %d" % [tex.get_width(), tex.get_height(), s.lit.count(1)])
	tex.get_image().save_png("C:/dev/listening-station/ls-data/frames/godot_screen_test.png")
	# cantilever (new turntable): boom points at the spindle; a track change lifts the carriage before it travels
	var c := Station.new()
	c.configure({"tower": [406.0, 196.0], "spindle": [205.0, 196.0], "boom_mm": 165.0, "rest_deg": -90.0})
	c.available = true
	c.playing = true
	c.duration = 200.0
	c.position = 190.0
	c.engine_position = 190.0
	for i in 600:
		c.step(1.0 / 60.0)
	var end_mm := c.carriage_mm
	print("cantilever arm %.1f carriage %.1f lift %.2f" % [rad_to_deg(-c.arm_x), end_mm, c.lift])
	assert(absf(rad_to_deg(-c.arm_x) - -180.0) < 0.5 and c.lift < 0.05 and absf(end_mm - (201.0 - 64.3)) < 2.0)
	c.position = 0.0                       # the next song: back to the lead-in
	c.engine_position = 0.0
	var moved_down := 0.0
	for i in 600:
		var before := c.carriage_mm
		c.step(1.0 / 60.0)
		if c.lift < 0.85:
			moved_down = maxf(moved_down, absf(c.carriage_mm - before))
	print("after change carriage %.1f lift %.2f max travel per frame while down %.3f mm" % [c.carriage_mm, c.lift, moved_down])
	assert(absf(c.carriage_mm - 55.0) < 1.0 and c.lift < 0.05 and moved_down < 0.5)
	c.position = 134.0                     # 2:14 on the time window
	c.duration = 200.0
	c.title = "TEST"
	var tg := c.nt_time_grid()
	var sg := c.nt_strip_grid()
	var rowt := ""
	for k in Station.NT_TIME.x:
		rowt += "#" if tg[3 * Station.NT_TIME.x + k] == 255 else "."
	print("time grid row 3 ", rowt, "  lit ", tg.count(255), "  strip lit ", sg.count(255), " dim ", sg.count(60))
	assert(tg.count(255) > 30 and sg.count(255) > 40 and sg.count(60) > 20)
	# screen states (17I-17K)
	var z := Station.new()
	z.configure({"tower": [406.0, 196.0], "spindle": [205.0, 196.0], "boom_mm": 165.0, "rest_deg": -90.0})
	z.nt_tick(0.1)
	assert(z.nt_state == "startup" and z.nt_strip_grid().count(255) == Station.NT_STRIP.x * Station.NT_STRIP.y)
	z.nt_tick(1.0)
	assert(z.nt_state == "standby" and z.nt_strip_grid().count(255) == 0)
	z.available = true
	z.title = "HELLO"
	z.duration = 200.0
	z.position = 50.0
	z.nt_tick(2.0)
	assert(z.nt_state == "paused")
	z.nt_tick(1.0)                               # past the fold and the wipe: the title in letters
	var paused_lit := z.nt_strip_grid().count(255)
	var colon_a := z.nt_time_grid().count(255)
	z.nt_tick(0.5)
	var colon_b := z.nt_time_grid().count(255)
	z.playing = true
	z.nt_tick(1.0)
	print("states: paused strip lit %d, colon %d/%d, playing %s" % [paused_lit, colon_a, colon_b, z.nt_state])
	assert(paused_lit > 20 and colon_a != colon_b and z.nt_state == "playing")
	quit()
