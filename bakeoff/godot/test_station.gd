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
	quit()
